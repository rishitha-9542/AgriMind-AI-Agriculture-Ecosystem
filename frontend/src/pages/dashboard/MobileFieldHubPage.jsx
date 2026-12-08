import { useCallback, useEffect, useState } from 'react';
import { CloudOff, Droplets, NotebookPen, RefreshCw, Smartphone, Sprout, Wifi } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import {
  ErrorAlert,
  LoadingState,
  StatCard,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';
import {
  enqueueCapture,
  getQueuedCaptures,
  removeSyncedCaptures,
} from '../../utils/offlineQueue';

export default function MobileFieldHubPage() {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [statusMessage, setStatusMessage] = useState('');
  const [isOffline, setIsOffline] = useState(typeof navigator !== 'undefined' ? !navigator.onLine : false);
  const [simulateOffline, setSimulateOffline] = useState(false);

  const [summary, setSummary] = useState({ farms: [], plots: [], recent_captures: [] });
  const [queued, setQueued] = useState(() => getQueuedCaptures());
  const [form, setForm] = useState({
    farm_id: '',
    plot_id: '',
    capture_type: 'irrigation_log',
    volume_liters: '450',
    duration_minutes: '30',
    notes: '',
  });

  const effectiveOffline = isOffline || simulateOffline;

  const loadSummary = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await apiClient.get('/dashboard/mobile-summary');
      const data = res.data?.data || {};
      setSummary(data);
      const farms = data.farms || [];
      const plots = data.plots || [];
      setForm((prev) => ({
        ...prev,
        farm_id: prev.farm_id || (farms[0] ? String(farms[0].id) : ''),
        plot_id: prev.plot_id || (plots[0] ? String(plots[0].id) : ''),
      }));
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to refresh field summary (queued captures remain safe offline).'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSummary();
    const goOnline = () => setIsOffline(false);
    const goOffline = () => setIsOffline(true);
    window.addEventListener('online', goOnline);
    window.addEventListener('offline', goOffline);
    return () => {
      window.removeEventListener('online', goOnline);
      window.removeEventListener('offline', goOffline);
    };
  }, [loadSummary]);

  const handleSyncQueue = async () => {
    if (queued.length === 0) return;
    if (effectiveOffline) {
      setError('Device is in offline mode. Switch online to flush pending captures.');
      return;
    }
    setError('');
    setStatusMessage('');
    try {
      const batchUuid = `WEB-${Date.now()}`;
      const res = await apiClient.post('/dashboard/mobile-sync', {
        device_label: 'Mobile Responsive Browser',
        batch_uuid: batchUuid,
        items: queued,
      });
      const result = res.data?.data || {};
      const processedIds = (result.results || [])
        .filter((r) => r.sync_status === 'applied' || r.sync_status === 'duplicate')
        .map((r) => r.offline_client_id);
      const remaining = removeSyncedCaptures(processedIds);
      setQueued(remaining);
      const batch = result.batch || {};
      setStatusMessage(
        `Synced batch: ${batch.applied_items_count || 0} applied, ${batch.duplicate_skipped_count || 0} duplicates skipped.`
      );
      await loadSummary();
    } catch (err) {
      setError(extractErrorMessage(err, 'Batch sync failed; items remain safely stored in local outbox.'));
    }
  };

  const handleCaptureSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setStatusMessage('');

    const payload =
      form.capture_type === 'irrigation_log'
        ? {
            volume_liters: Number(form.volume_liters),
            duration_minutes: Number(form.duration_minutes),
            notes: form.notes || 'Quick mobile water log',
          }
        : {
            notes: form.notes || 'Field observation recorded from Mobile Field Hub',
          };

    const nextQueue = enqueueCapture({
      farm_id: form.farm_id ? Number(form.farm_id) : undefined,
      plot_id: form.plot_id ? Number(form.plot_id) : undefined,
      capture_type: form.capture_type,
      payload,
    });
    setQueued(nextQueue);
    setForm((prev) => ({ ...prev, notes: '' }));

    if (effectiveOffline) {
      setStatusMessage('Saved offline in persistent local outbox. Sync automatically when signal returns.');
      return;
    }

    try {
      const res = await apiClient.post('/dashboard/mobile-sync', {
        device_label: 'Mobile Field Direct',
        items: [nextQueue[0]],
      });
      const synced = res.data?.data?.results || [];
      const okIds = synced
        .filter((r) => r.sync_status === 'applied' || r.sync_status === 'duplicate')
        .map((r) => r.offline_client_id);
      setQueued(removeSyncedCaptures(okIds));
      setStatusMessage('Field capture uploaded immediately to AgriMind.');
      await loadSummary();
    } catch (err) {
      setStatusMessage('Connection unavailable; capture safely queued in offline outbox.');
    }
  };

  const handleResolveConflict = async (captureId, resolution) => {
    setError('');
    setStatusMessage('');
    try {
      const res = await apiClient.post(`/dashboard/mobile-captures/${captureId}/resolve-conflict`, { resolution });
      const resolved = res.data?.data;
      setStatusMessage(`Conflict #${captureId} resolved (${resolved?.sync_status || resolution}).`);
      await loadSummary();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to resolve offline sync conflict.'));
    }
  };

  const filteredPlots = (summary.plots || []).filter(
    (p) => !form.farm_id || String(p.farm_id) === String(form.farm_id)
  );

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Mobile Field Hub & Offline Sync</h1>
          <p className="muted">
            Touch-optimized pocket console for capturing irrigation logs, crop notes, and field checks even without signal.
          </p>
        </div>
        <div className="header-actions">
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => setSimulateOffline((prev) => !prev)}
          >
            {effectiveOffline ? <CloudOff size={16} /> : <Wifi size={16} />}
            {simulateOffline ? 'Switch Online' : 'Simulate Offline'}
          </button>
          <button
            type="button"
            className="btn btn-primary"
            disabled={queued.length === 0}
            onClick={handleSyncQueue}
          >
            <RefreshCw size={16} /> Sync Outbox ({queued.length})
          </button>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={statusMessage} onDismiss={() => setStatusMessage('')} />

      <div className="stats-grid">
        <StatCard
          title="Connectivity Mode"
          value={effectiveOffline ? 'Offline Queue' : 'Online Live'}
          subtitle={simulateOffline ? 'Simulated field deadzone' : 'Auto-sync ready'}
          icon={effectiveOffline ? CloudOff : Wifi}
        />
        <StatCard title="Pending Outbox" value={queued.length} subtitle="Stored locally" icon={Smartphone} />
        <StatCard
          title="Unread Alerts"
          value={summary.unread_notifications_count || 0}
          subtitle={`${summary.active_weather_advisories_count || 0} weather advisories`}
          icon={Sprout}
        />
        <StatCard
          title="Synced Captures"
          value={(summary.recent_captures || []).length}
          subtitle="Recent verified field logs"
          icon={NotebookPen}
        />
      </div>

      {loading ? (
        <LoadingState message="Preparing compact field packet..." />
      ) : (
        <div className="two-col-grid">
          <div className="card">
            <h3>
              <Droplets size={18} /> Quick Touch Field Capture
            </h3>
            <form className="form-stack" onSubmit={handleCaptureSubmit}>
              <div className="two-col-grid">
                <label>
                  Farm
                  <select
                    value={form.farm_id}
                    onChange={(e) => setForm({ ...form, farm_id: e.target.value, plot_id: '' })}
                  >
                    {(summary.farms || []).map((f) => (
                      <option key={f.id} value={f.id}>
                        {f.name}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Plot
                  <select value={form.plot_id} onChange={(e) => setForm({ ...form, plot_id: e.target.value })}>
                    <option value="">Select Plot</option>
                    {filteredPlots.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name}
                      </option>
                    ))}
                  </select>
                </label>
              </div>

              <label>
                Capture Type
                <select
                  value={form.capture_type}
                  onChange={(e) => setForm({ ...form, capture_type: e.target.value })}
                >
                  <option value="irrigation_log">Irrigation Water Log</option>
                  <option value="crop_health_note">Crop Health Observation</option>
                  <option value="scouting_note">Quick Scouting Report</option>
                </select>
              </label>

              {form.capture_type === 'irrigation_log' && (
                <div className="two-col-grid">
                  <label>
                    Volume (Liters)
                    <input
                      type="number"
                      min="1"
                      value={form.volume_liters}
                      onChange={(e) => setForm({ ...form, volume_liters: e.target.value })}
                    />
                  </label>
                  <label>
                    Duration (Minutes)
                    <input
                      type="number"
                      min="1"
                      value={form.duration_minutes}
                      onChange={(e) => setForm({ ...form, duration_minutes: e.target.value })}
                    />
                  </label>
                </div>
              )}

              <label>
                Field Notes
                <textarea
                  rows={3}
                  value={form.notes}
                  onChange={(e) => setForm({ ...form, notes: e.target.value })}
                  placeholder="Soil surface moisture, emitter flow, or leaf symptom notes..."
                />
              </label>

              <button type="submit" className="btn btn-primary btn-full">
                {effectiveOffline ? 'Queue Capture Offline' : 'Save & Sync Field Capture'}
              </button>
            </form>
          </div>

          <div className="page-stack">
            <div className="card">
              <h3>Local Offline Outbox ({queued.length})</h3>
              {queued.length === 0 ? (
                <div className="empty-state">
                  <strong>Outbox Empty</strong>
                  <p className="muted">All field captures have been uploaded cleanly.</p>
                </div>
              ) : (
                <div className="list-stack">
                  {queued.map((item) => (
                    <div key={item.offline_client_id} className="list-row-card">
                      <div>
                        <StatusBadge status="pending" label="Queued Offline" />{' '}
                        <strong>{item.capture_type}</strong>
                        <p className="muted">
                          Client ID: {item.offline_client_id} | Plot #{item.plot_id || '-'}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="card">
              <h3>Recent Server-Synced Captures ({(summary.recent_captures || []).length})</h3>
              <div className="list-stack">
                {(summary.recent_captures || []).map((cap) => (
                  <div key={cap.id} className="list-row-card">
                    <div>
                      <StatusBadge
                        status={cap.sync_status === 'conflict_pending' ? 'warning' : 'completed'}
                        label={cap.sync_status}
                      />{' '}
                      <strong>{cap.capture_type}</strong>
                      <p className="muted">{cap.notes}</p>
                    </div>
                    {cap.sync_status === 'conflict_pending' && (
                      <div className="btn-row">
                        <button
                          type="button"
                          className="btn btn-primary btn-sm"
                          onClick={() => handleResolveConflict(cap.id, 'accept_client')}
                        >
                          Apply Client Override
                        </button>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => handleResolveConflict(cap.id, 'keep_server')}
                        >
                          Keep Server State
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
