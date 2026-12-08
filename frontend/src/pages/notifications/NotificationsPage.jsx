import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  Archive,
  Bell,
  CheckCheck,
  Clock,
  RefreshCw,
  Send,
  SlidersHorizontal,
} from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import {
  ErrorAlert,
  LoadingState,
  StatCard,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';

const CATEGORY_OPTIONS = ['weather', 'iot', 'disease', 'inventory', 'cold_chain', 'finance', 'automation', 'system'];

export default function NotificationsPage() {
  const { hasPermission } = useAuth();
  const canManage = hasPermission('notifications:manage');

  const [tab, setTab] = useState('inbox');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [statusMessage, setStatusMessage] = useState('');

  const [notifications, setNotifications] = useState([]);
  const [summary, setSummary] = useState({ unread_count: 0, critical_unread: 0, warning_unread: 0, by_category: {} });
  const [digest, setDigest] = useState(null);
  const [farms, setFarms] = useState([]);

  const [categoryFilter, setCategoryFilter] = useState('');
  const [severityFilter, setSeverityFilter] = useState('');
  const [unreadOnly, setUnreadOnly] = useState(false);

  const [prefs, setPrefs] = useState({
    in_app_enabled: true,
    email_digest_enabled: true,
    sms_critical_enabled: false,
    min_severity: 'info',
    digest_frequency: 'daily',
    quiet_hours_start: '',
    quiet_hours_end: '',
    muted_categories: [],
    currently_in_quiet_hours: false,
  });

  const [newAlert, setNewAlert] = useState({
    farm_id: '',
    category: 'system',
    severity: 'warning',
    title: '',
    message: '',
    action_url: '',
  });

  const loadInbox = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const params = new URLSearchParams();
      if (categoryFilter) params.set('category', categoryFilter);
      if (severityFilter) params.set('severity', severityFilter);
      if (unreadOnly) params.set('unread_only', 'true');
      const qs = params.toString() ? `?${params.toString()}` : '';

      const [inboxRes, digestRes, prefRes, farmRes] = await Promise.all([
        apiClient.get(`/notifications${qs}`),
        apiClient.get('/notifications/digest'),
        apiClient.get('/notifications/preferences'),
        apiClient.get('/farms'),
      ]);

      const inboxData = inboxRes.data?.data || {};
      setNotifications(inboxData.items || []);
      if (inboxData.unread_summary) {
        setSummary(inboxData.unread_summary);
      }
      setDigest(digestRes.data?.data || null);
      const loadedPref = prefRes.data?.data;
      if (loadedPref) {
        setPrefs({
          ...loadedPref,
          quiet_hours_start: loadedPref.quiet_hours_start || '',
          quiet_hours_end: loadedPref.quiet_hours_end || '',
          muted_categories: loadedPref.muted_categories || [],
        });
      }
      setFarms(farmRes.data?.data?.items || []);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load notification center.'));
    } finally {
      setLoading(false);
    }
  }, [categoryFilter, severityFilter, unreadOnly]);

  useEffect(() => {
    loadInbox();
  }, [loadInbox]);

  const handleSyncAlerts = async () => {
    setError('');
    setStatusMessage('');
    try {
      const res = await apiClient.post('/notifications/sync-alerts', {});
      const data = res.data?.data || {};
      setStatusMessage(`Synced ${data.created_total || 0} new cross-module alerts.`);
      await loadInbox();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to sync cross-module alerts.'));
    }
  };

  const handleMarkRead = async (id) => {
    setError('');
    try {
      await apiClient.patch(`/notifications/${id}/read`, {});
      await loadInbox();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to mark alert read.'));
    }
  };

  const handleMarkAllRead = async () => {
    setError('');
    setStatusMessage('');
    try {
      const res = await apiClient.post('/notifications/mark-all-read', {
        category: categoryFilter || undefined,
      });
      setStatusMessage(`Marked ${res.data?.data?.marked_read_count || 0} alerts as read.`);
      await loadInbox();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to mark all alerts read.'));
    }
  };

  const handleArchive = async (id) => {
    setError('');
    try {
      await apiClient.delete(`/notifications/${id}`);
      await loadInbox();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to archive alert.'));
    }
  };

  const handleSavePreferences = async (event) => {
    event.preventDefault();
    setError('');
    setStatusMessage('');
    try {
      const res = await apiClient.put('/notifications/preferences', {
        in_app_enabled: prefs.in_app_enabled,
        email_digest_enabled: prefs.email_digest_enabled,
        sms_critical_enabled: prefs.sms_critical_enabled,
        min_severity: prefs.min_severity,
        digest_frequency: prefs.digest_frequency,
        quiet_hours_start: prefs.quiet_hours_start || null,
        quiet_hours_end: prefs.quiet_hours_end || null,
        muted_categories: prefs.muted_categories,
      });
      if (res.data?.data) {
        setPrefs({
          ...res.data.data,
          quiet_hours_start: res.data.data.quiet_hours_start || '',
          quiet_hours_end: res.data.data.quiet_hours_end || '',
        });
      }
      setStatusMessage('Notification delivery preferences updated.');
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to update notification preferences.'));
    }
  };

  const toggleMutedCategory = (cat) => {
    setPrefs((prev) => {
      const exists = prev.muted_categories.includes(cat);
      return {
        ...prev,
        muted_categories: exists
          ? prev.muted_categories.filter((c) => c !== cat)
          : [...prev.muted_categories, cat],
      };
    });
  };

  const handleCreateAlert = async (event) => {
    event.preventDefault();
    setError('');
    setStatusMessage('');
    try {
      await apiClient.post('/notifications', {
        ...newAlert,
        farm_id: newAlert.farm_id ? Number(newAlert.farm_id) : undefined,
      });
      setNewAlert({ farm_id: '', category: 'system', severity: 'warning', title: '', message: '', action_url: '' });
      setStatusMessage('Custom operational alert queued.');
      await loadInbox();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to create alert.'));
    }
  };

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Unified Notification Center</h1>
          <p className="muted">
            Real-time alerts synced from Weather, IoT Sensors, Outbreak Radar, Cold Chain, and Low Inventory.
          </p>
        </div>
        <div className="header-actions">
          {canManage && (
            <button type="button" className="btn btn-primary" onClick={handleSyncAlerts}>
              <RefreshCw size={16} /> Sync Live Alerts
            </button>
          )}
          <button type="button" className="btn btn-secondary" onClick={handleMarkAllRead}>
            <CheckCheck size={16} /> Mark All Read
          </button>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={statusMessage} onDismiss={() => setStatusMessage('')} />

      <div className="stats-grid">
        <StatCard title="Unread Alerts" value={summary.unread_count || 0} subtitle="Inbox total" icon={Bell} />
        <StatCard
          title="Critical Escalations"
          value={summary.critical_unread || 0}
          subtitle="Immediate attention"
          icon={AlertTriangle}
        />
        <StatCard
          title="Warning Signals"
          value={summary.warning_unread || 0}
          subtitle="Operational watch"
          icon={Clock}
        />
        <StatCard
          title="Quiet Hours"
          value={prefs.quiet_hours_start && prefs.quiet_hours_end ? `${prefs.quiet_hours_start}-${prefs.quiet_hours_end}` : 'Off'}
          subtitle={prefs.currently_in_quiet_hours ? 'Currently deferred' : `Digest: ${prefs.digest_frequency}`}
          icon={SlidersHorizontal}
        />
      </div>

      <div className="tabs-bar">
        <button type="button" className={`tab-btn ${tab === 'inbox' ? 'active' : ''}`} onClick={() => setTab('inbox')}>
          Alert Inbox ({notifications.length})
        </button>
        <button type="button" className={`tab-btn ${tab === 'digest' ? 'active' : ''}`} onClick={() => setTab('digest')}>
          Priority Digest
        </button>
        <button
          type="button"
          className={`tab-btn ${tab === 'preferences' ? 'active' : ''}`}
          onClick={() => setTab('preferences')}
        >
          Delivery Preferences
        </button>
      </div>

      {loading ? (
        <LoadingState message="Loading notification feed..." />
      ) : tab === 'inbox' ? (
        <div className="two-col-grid">
          <div className="card">
            <div className="card-header">
              <h3>Operational Feed</h3>
              <div className="btn-row">
                <select
                  aria-label="Filter by category"
                  value={categoryFilter}
                  onChange={(e) => setCategoryFilter(e.target.value)}
                >
                  <option value="">All Categories</option>
                  {CATEGORY_OPTIONS.map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
                <select
                  aria-label="Filter by severity"
                  value={severityFilter}
                  onChange={(e) => setSeverityFilter(e.target.value)}
                >
                  <option value="">All Severities</option>
                  <option value="critical">Critical</option>
                  <option value="warning">Warning</option>
                  <option value="info">Info</option>
                </select>
                <label className="checkbox-inline">
                  <input type="checkbox" checked={unreadOnly} onChange={(e) => setUnreadOnly(e.target.checked)} /> Unread
                </label>
              </div>
            </div>

            {notifications.length === 0 ? (
              <div className="empty-state">
                <strong>Inbox Clear</strong>
                <p className="muted">No alerts match the current filter. Sync live modules to pull recent field signals.</p>
              </div>
            ) : (
              <div className="list-stack">
                {notifications.map((item) => (
                  <div key={item.id} className={`list-row-card ${item.is_read ? '' : 'unread-highlight'}`}>
                    <div className="list-row-main">
                      <div className="btn-row">
                        <StatusBadge status={item.severity} label={item.severity} />
                        <StatusBadge status="info" label={item.category} />
                        {item.channel === 'digest' && <StatusBadge status="pending" label="Quiet Digest" />}
                        {item.farm_name && <span className="muted">{item.farm_name}</span>}
                      </div>
                      <strong>{item.title}</strong>
                      <p className="muted">{item.message}</p>
                    </div>
                    <div className="btn-row">
                      {item.action_url && (
                        <Link to={item.action_url} className="btn btn-secondary btn-sm">
                          Open
                        </Link>
                      )}
                      {!item.is_read && (
                        <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleMarkRead(item.id)}>
                          Mark Read
                        </button>
                      )}
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        onClick={() => handleArchive(item.id)}
                        title="Archive alert"
                      >
                        <Archive size={14} />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {canManage && (
            <div className="card">
              <h3>Broadcast Operational Alert</h3>
              <form className="form-stack" onSubmit={handleCreateAlert}>
                <label>
                  Farm (Optional)
                  <select value={newAlert.farm_id} onChange={(e) => setNewAlert({ ...newAlert, farm_id: e.target.value })}>
                    <option value="">All Accessible Farms</option>
                    {farms.map((f) => (
                      <option key={f.id} value={f.id}>
                        {f.name}
                      </option>
                    ))}
                  </select>
                </label>
                <div className="two-col-grid">
                  <label>
                    Category
                    <select
                      value={newAlert.category}
                      onChange={(e) => setNewAlert({ ...newAlert, category: e.target.value })}
                    >
                      {CATEGORY_OPTIONS.map((c) => (
                        <option key={c} value={c}>
                          {c}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Severity
                    <select
                      value={newAlert.severity}
                      onChange={(e) => setNewAlert({ ...newAlert, severity: e.target.value })}
                    >
                      <option value="info">info</option>
                      <option value="warning">warning</option>
                      <option value="critical">critical</option>
                    </select>
                  </label>
                </div>
                <label>
                  Title
                  <input
                    required
                    value={newAlert.title}
                    onChange={(e) => setNewAlert({ ...newAlert, title: e.target.value })}
                    placeholder="e.g. Pump House Maintenance Window"
                  />
                </label>
                <label>
                  Message
                  <textarea
                    required
                    rows={3}
                    value={newAlert.message}
                    onChange={(e) => setNewAlert({ ...newAlert, message: e.target.value })}
                    placeholder="Actionable field guidance..."
                  />
                </label>
                <label>
                  Action Route (Optional)
                  <input
                    value={newAlert.action_url}
                    onChange={(e) => setNewAlert({ ...newAlert, action_url: e.target.value })}
                    placeholder="/irrigation"
                  />
                </label>
                <button type="submit" className="btn btn-primary">
                  <Send size={16} /> Dispatch Alert
                </button>
              </form>
            </div>
          )}
        </div>
      ) : tab === 'digest' ? (
        <div className="card">
          <h3>Severity-Ranked Action Digest ({digest?.unread_total || 0} unread)</h3>
          <p className="muted">
            Frequency: <strong>{digest?.digest_frequency || 'daily'}</strong> | Quiet Hours Deferred:{' '}
            <strong>{digest?.deferred_quiet_hours_count || 0}</strong>
          </p>
          {(digest?.priority_items || []).length === 0 ? (
            <div className="empty-state">
              <strong>No Unread Digest Items</strong>
              <p className="muted">All urgent alerts have been acknowledged.</p>
            </div>
          ) : (
            <div className="list-stack">
              {digest.priority_items.map((item) => (
                <div key={item.id} className="list-row-card">
                  <div>
                    <StatusBadge status={item.severity} label={item.severity} />{' '}
                    <strong>{item.title}</strong>
                    <p className="muted">{item.message}</p>
                  </div>
                  <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleMarkRead(item.id)}>
                    Acknowledge
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      ) : (
        <div className="card">
          <h3>Delivery Preferences & Quiet Hours</h3>
          <form className="form-stack" onSubmit={handleSavePreferences}>
            <div className="two-col-grid">
              <label>
                Minimum Non-Critical Severity
                <select
                  value={prefs.min_severity}
                  onChange={(e) => setPrefs({ ...prefs, min_severity: e.target.value })}
                >
                  <option value="info">All Alerts (Info+)</option>
                  <option value="warning">Warning & Critical Only</option>
                  <option value="critical">Critical Only</option>
                </select>
              </label>
              <label>
                Digest Frequency
                <select
                  value={prefs.digest_frequency}
                  onChange={(e) => setPrefs({ ...prefs, digest_frequency: e.target.value })}
                >
                  <option value="realtime">Realtime</option>
                  <option value="daily">Daily Summary</option>
                  <option value="weekly">Weekly Summary</option>
                </select>
              </label>
              <label>
                Quiet Hours Start (UTC HH:MM)
                <input
                  value={prefs.quiet_hours_start}
                  onChange={(e) => setPrefs({ ...prefs, quiet_hours_start: e.target.value })}
                  placeholder="22:00"
                />
              </label>
              <label>
                Quiet Hours End (UTC HH:MM)
                <input
                  value={prefs.quiet_hours_end}
                  onChange={(e) => setPrefs({ ...prefs, quiet_hours_end: e.target.value })}
                  placeholder="06:00"
                />
              </label>
            </div>

            <div className="btn-row">
              <label className="checkbox-inline">
                <input
                  type="checkbox"
                  checked={prefs.in_app_enabled}
                  onChange={(e) => setPrefs({ ...prefs, in_app_enabled: e.target.checked })}
                />{' '}
                In-App Alerts
              </label>
              <label className="checkbox-inline">
                <input
                  type="checkbox"
                  checked={prefs.email_digest_enabled}
                  onChange={(e) => setPrefs({ ...prefs, email_digest_enabled: e.target.checked })}
                />{' '}
                Email Digest
              </label>
              <label className="checkbox-inline">
                <input
                  type="checkbox"
                  checked={prefs.sms_critical_enabled}
                  onChange={(e) => setPrefs({ ...prefs, sms_critical_enabled: e.target.checked })}
                />{' '}
                SMS for Critical Escalations
              </label>
            </div>

            <div>
              <strong>Mute Non-Critical Categories</strong>
              <div className="btn-row" style={{ marginTop: 8, flexWrap: 'wrap' }}>
                {CATEGORY_OPTIONS.map((cat) => (
                  <label key={cat} className="checkbox-inline">
                    <input
                      type="checkbox"
                      checked={prefs.muted_categories.includes(cat)}
                      onChange={() => toggleMutedCategory(cat)}
                    />{' '}
                    {cat}
                  </label>
                ))}
              </div>
            </div>

            <button type="submit" className="btn btn-primary">
              Save Preferences
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
