import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, Trash2 } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { ErrorAlert, LoadingState, StatusBadge, SuccessAlert } from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

export default function PlotDetailPage() {
  const { plotId } = useParams();
  const navigate = useNavigate();
  const { hasPermission } = useAuth();
  const [plot, setPlot] = useState(null);
  const [metadata, setMetadata] = useState({ soil_types: [], irrigation_types: [], plot_statuses: [] });
  const [form, setForm] = useState({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadPlot = useCallback(async () => {
    setLoading(true);
    try {
      const [plotRes, metaRes] = await Promise.all([
        apiClient.get(`/plots/${plotId}`),
        apiClient.get('/plots/metadata'),
      ]);
      const p = plotRes.data.data;
      setPlot(p);
      setMetadata(metaRes.data.data);
      setForm({
        name: p.name || '',
        area_acres: p.area_acres || '',
        length_meters: p.length_meters ?? '',
        width_meters: p.width_meters ?? '',
        soil_type: p.soil_type || 'Loamy',
        irrigation_type: p.irrigation_type || 'Drip',
        current_crop: p.current_crop || '',
        crop_variety: p.crop_variety || '',
        planting_date: p.planting_date || '',
        expected_harvest_date: p.expected_harvest_date || '',
        status: p.status || 'active',
        notes: p.notes || '',
        change_notes: '',
      });
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load plot.'));
    } finally {
      setLoading(false);
    }
  }, [plotId]);

  useEffect(() => {
    loadPlot();
  }, [loadPlot]);

  const canFullManagePlot =
    hasPermission('plots:manage_all') || hasPermission('plots:manage_own') || hasPermission('plots:manage_assigned');
  const isAgronomistOnly = !canFullManagePlot && hasPermission('plots:update_crop');
  const canDeletePlot = hasPermission('plots:manage_all') || hasPermission('plots:manage_own');

  const handleSave = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setSaving(true);
    try {
      const payload = isAgronomistOnly
        ? {
            current_crop: form.current_crop || null,
            crop_variety: form.crop_variety || null,
            planting_date: form.planting_date || null,
            expected_harvest_date: form.expected_harvest_date || null,
            status: form.status,
            notes: form.notes || null,
            change_notes: form.change_notes || null,
          }
        : {
            name: form.name,
            area_acres: Number(form.area_acres),
            length_meters: form.length_meters !== '' ? Number(form.length_meters) : null,
            width_meters: form.width_meters !== '' ? Number(form.width_meters) : null,
            soil_type: form.soil_type,
            irrigation_type: form.irrigation_type,
            current_crop: form.current_crop || null,
            crop_variety: form.crop_variety || null,
            planting_date: form.planting_date || null,
            expected_harvest_date: form.expected_harvest_date || null,
            status: form.status,
            notes: form.notes || null,
            change_notes: form.change_notes || null,
          };
      const res = await apiClient.put(`/plots/${plotId}`, payload);
      setPlot(res.data.data);
      setForm((prev) => ({ ...prev, change_notes: '' }));
      setSuccess('Plot updated and history recorded.');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!window.confirm('Delete this plot permanently?')) return;
    try {
      await apiClient.delete(`/plots/${plotId}`);
      navigate(`/farms/${plot.farm_id}`);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  if (loading) return <LoadingState message="Loading plot details..." />;
  if (!plot) return <ErrorAlert message={error || 'Plot not found.'} />;

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <Link to={`/farms/${plot.farm_id}`} className="back-link">
            <ArrowLeft size={16} /> Back to {plot.farm_name}
          </Link>
          <div className="title-inline">
            <h1>{plot.name}</h1>
            <StatusBadge status={plot.status} />
          </div>
          <p className="muted">
            <code>{plot.plot_code}</code> • {plot.area_acres} acres • {plot.soil_type} soil • {plot.irrigation_type}{' '}
            irrigation
          </p>
        </div>

        {canDeletePlot && (
          <button type="button" className="btn btn-danger" onClick={handleDelete}>
            <Trash2 size={16} /> Delete Plot
          </button>
        )}
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      <div className="two-col-grid">
        <section className="card">
          <h2>Plot Details & Crop Plan</h2>
          <form onSubmit={handleSave} className="form-grid">
            <label className="form-field">
              <span>Plot Name</span>
              <input
                type="text"
                disabled={isAgronomistOnly}
                value={form.name || ''}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                required
              />
            </label>
            <label className="form-field">
              <span>Area (Acres)</span>
              <input
                type="number"
                step="0.01"
                disabled={isAgronomistOnly}
                value={form.area_acres || ''}
                onChange={(e) => setForm({ ...form, area_acres: e.target.value })}
                required
              />
            </label>
            <label className="form-field">
              <span>Length (m)</span>
              <input
                type="number"
                step="0.1"
                disabled={isAgronomistOnly}
                value={form.length_meters ?? ''}
                onChange={(e) => setForm({ ...form, length_meters: e.target.value })}
              />
            </label>
            <label className="form-field">
              <span>Width (m)</span>
              <input
                type="number"
                step="0.1"
                disabled={isAgronomistOnly}
                value={form.width_meters ?? ''}
                onChange={(e) => setForm({ ...form, width_meters: e.target.value })}
              />
            </label>
            <label className="form-field">
              <span>Soil Type</span>
              <select
                disabled={isAgronomistOnly}
                value={form.soil_type || 'Loamy'}
                onChange={(e) => setForm({ ...form, soil_type: e.target.value })}
              >
                {metadata.soil_types.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Irrigation Type</span>
              <select
                disabled={isAgronomistOnly}
                value={form.irrigation_type || 'Drip'}
                onChange={(e) => setForm({ ...form, irrigation_type: e.target.value })}
              >
                {metadata.irrigation_types.map((i) => (
                  <option key={i} value={i}>
                    {i}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Current Crop</span>
              <input
                type="text"
                value={form.current_crop || ''}
                onChange={(e) => setForm({ ...form, current_crop: e.target.value })}
              />
            </label>
            <label className="form-field">
              <span>Crop Variety</span>
              <input
                type="text"
                value={form.crop_variety || ''}
                onChange={(e) => setForm({ ...form, crop_variety: e.target.value })}
              />
            </label>
            <label className="form-field">
              <span>Planting Date</span>
              <input
                type="date"
                value={form.planting_date || ''}
                onChange={(e) => setForm({ ...form, planting_date: e.target.value })}
              />
            </label>
            <label className="form-field">
              <span>Expected Harvest Date</span>
              <input
                type="date"
                value={form.expected_harvest_date || ''}
                onChange={(e) => setForm({ ...form, expected_harvest_date: e.target.value })}
              />
            </label>
            <label className="form-field">
              <span>Status</span>
              <select value={form.status || 'active'} onChange={(e) => setForm({ ...form, status: e.target.value })}>
                {metadata.plot_statuses.map((st) => (
                  <option key={st} value={st}>
                    {st}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Change Reason (Logged in History)</span>
              <input
                type="text"
                placeholder="e.g., Seasonal crop rotation"
                value={form.change_notes || ''}
                onChange={(e) => setForm({ ...form, change_notes: e.target.value })}
              />
            </label>
            <label className="form-field form-span-2">
              <span>Notes</span>
              <textarea
                rows={2}
                value={form.notes || ''}
                onChange={(e) => setForm({ ...form, notes: e.target.value })}
              />
            </label>
            <div className="form-span-2">
              <button type="submit" className="btn btn-primary" disabled={saving}>
                {saving ? 'Saving...' : 'Update Plot'}
              </button>
            </div>
          </form>
        </section>

        <section className="card">
          <h2>Plot Status & Crop History</h2>
          {!plot.history || plot.history.length === 0 ? (
            <p className="muted">No history entries yet.</p>
          ) : (
            <ul className="timeline-list">
              {plot.history.map((h) => (
                <li key={h.id} className="timeline-item">
                  <div className="timeline-head">
                    <StatusBadge status={h.new_status || h.event_type} label={h.event_type} />
                    <span className="muted-sm">{new Date(h.created_at).toLocaleString()}</span>
                  </div>
                  <div className="timeline-body">
                    {h.previous_status !== h.new_status && h.new_status && (
                      <div>
                        Status: <strong>{h.previous_status || 'none'}</strong> → <strong>{h.new_status}</strong>
                      </div>
                    )}
                    {h.previous_crop !== h.new_crop && (
                      <div>
                        Crop: <strong>{h.previous_crop || 'none'}</strong> → <strong>{h.new_crop || 'none'}</strong>
                      </div>
                    )}
                    {h.notes && <div className="muted-sm">{h.notes}</div>}
                    {h.changed_by_name && <div className="muted-sm">Updated by: {h.changed_by_name}</div>}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
