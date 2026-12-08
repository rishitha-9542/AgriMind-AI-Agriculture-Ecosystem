import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Edit3, Plus } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import {
  ErrorAlert,
  LoadingState,
  Modal,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

export default function FarmDetailPage() {
  const { farmId } = useParams();
  const { user, loading: authLoading, hasPermission } = useAuth();
  const [farm, setFarm] = useState(null);
  const [aiBriefing, setAiBriefing] = useState(null);
  const [officers, setOfficers] = useState([]);
  const [selectedOfficerId, setSelectedOfficerId] = useState('');
  const [metadata, setMetadata] = useState({ soil_types: [], irrigation_types: [], plot_statuses: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [editOpen, setEditOpen] = useState(false);
  const [plotModalOpen, setPlotModalOpen] = useState(false);
  const [farmForm, setFarmForm] = useState({});
  const [plotForm, setPlotForm] = useState({
    name: '',
    area_acres: '',
    length_meters: '',
    width_meters: '',
    soil_type: 'Loamy',
    irrigation_type: 'Drip',
    current_crop: '',
    crop_variety: '',
    status: 'active',
    notes: '',
  });

  const canAssignOfficer = hasPermission('farms:manage_all');

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const requests = [
        apiClient.get(`/farms/${farmId}`),
        apiClient.get('/plots/metadata'),
        Promise.resolve(apiClient.get(`/ai/farms/${farmId}/insights`)).catch(() => null),
      ];
      if (canAssignOfficer) {
        requests.push(apiClient.get('/farms/field-officers'));
      }
      const [farmRes, metaRes, briefingRes, officersRes] = await Promise.all(requests);
      const f = farmRes.data.data;
      setFarm(f);
      setAiBriefing(briefingRes?.data?.data || null);
      setSelectedOfficerId(f.assigned_officer_id ? String(f.assigned_officer_id) : '');
      setMetadata(metaRes.data.data);
      if (officersRes) {
        setOfficers(officersRes.data.data || []);
      }
      setFarmForm({
        name: f.name,
        district: f.district,
        state: f.state,
        village_or_city: f.village_or_city || '',
        total_area_acres: f.total_area_acres,
        primary_water_source: f.primary_water_source || '',
        ownership_type: f.ownership_type,
        assigned_officer_id: f.assigned_officer_id ? String(f.assigned_officer_id) : '',
        description: f.description || '',
      });
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to load farm details.'));
    } finally {
      setLoading(false);
    }
  }, [farmId, canAssignOfficer]);

  useEffect(() => {
    if (!authLoading) {
      loadData();
    }
  }, [authLoading, loadData]);

  const canModifyFarm =
    hasPermission('farms:manage_all') ||
    (hasPermission('farms:manage_own') && farm?.owner_id === user?.id) ||
    (hasPermission('farms:manage_assigned') && farm?.assigned_officer_id === user?.id);

  const canModifyPlots =
    hasPermission('plots:manage_all') ||
    (hasPermission('plots:manage_own') && farm?.owner_id === user?.id) ||
    (hasPermission('plots:manage_assigned') && farm?.assigned_officer_id === user?.id);

  const handleUpdateFarm = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const payload = {
        ...farmForm,
        total_area_acres: Number(farmForm.total_area_acres),
        village_or_city: farmForm.village_or_city || null,
        primary_water_source: farmForm.primary_water_source || null,
        description: farmForm.description || null,
      };
      if (canAssignOfficer) {
        payload.assigned_officer_id = farmForm.assigned_officer_id ? Number(farmForm.assigned_officer_id) : null;
      } else {
        delete payload.assigned_officer_id;
      }
      const res = await apiClient.put(`/farms/${farmId}`, payload);
      setFarm(res.data.data);
      setSelectedOfficerId(res.data.data.assigned_officer_id ? String(res.data.data.assigned_officer_id) : '');
      setEditOpen(false);
      setSuccess('Farm updated successfully.');
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleAssignmentSave = async (officerIdValue) => {
    setError('');
    setSuccess('');
    try {
      const res = await apiClient.put(`/farms/${farmId}`, {
        assigned_officer_id: officerIdValue ? Number(officerIdValue) : null,
      });
      setFarm(res.data.data);
      setSelectedOfficerId(res.data.data.assigned_officer_id ? String(res.data.data.assigned_officer_id) : '');
      setSuccess(
        res.data.data.assigned_officer_name
          ? `Assigned ${res.data.data.assigned_officer_name} to this farm.`
          : 'Field Officer assignment removed.'
      );
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleToggleStatus = async () => {
    setError('');
    try {
      const res = await apiClient.patch(`/farms/${farmId}/status`, { is_active: !farm.is_active });
      setFarm(res.data.data);
      setSuccess(`Farm ${res.data.data.is_active ? 'activated' : 'deactivated'}.`);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleCreatePlot = async (e) => {
    e.preventDefault();
    setError('');
    try {
      await apiClient.post(`/farms/${farmId}/plots`, {
        name: plotForm.name,
        area_acres: Number(plotForm.area_acres),
        length_meters: plotForm.length_meters ? Number(plotForm.length_meters) : null,
        width_meters: plotForm.width_meters ? Number(plotForm.width_meters) : null,
        soil_type: plotForm.soil_type,
        irrigation_type: plotForm.irrigation_type,
        current_crop: plotForm.current_crop || null,
        crop_variety: plotForm.crop_variety || null,
        status: plotForm.status,
        notes: plotForm.notes || null,
      });
      setPlotModalOpen(false);
      setPlotForm({
        name: '',
        area_acres: '',
        length_meters: '',
        width_meters: '',
        soil_type: 'Loamy',
        irrigation_type: 'Drip',
        current_crop: '',
        crop_variety: '',
        status: 'active',
        notes: '',
      });
      setSuccess('Plot created successfully.');
      loadData();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  if (loading) return <LoadingState message="Loading farm..." />;
  if (!farm) return <ErrorAlert message={error || 'Farm not found.'} />;

  const allocatedAcres = (farm.plots || []).reduce((sum, p) => sum + Number(p.area_acres || 0), 0);

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <Link to="/farms" className="back-link">
            <ArrowLeft size={16} /> Back to Farms
          </Link>
          <div className="title-inline">
            <h1>{farm.name}</h1>
            <StatusBadge status={farm.is_active ? 'active' : 'inactive'} />
          </div>
          <p className="muted">
            <code>{farm.farm_code}</code> • {farm.district}, {farm.state} • Owner: {farm.owner_name}
          </p>
        </div>

        {(canModifyFarm || canModifyPlots) && (
          <div className="header-actions">
            {canModifyFarm && (
              <>
                <button type="button" className="btn btn-secondary" onClick={() => setEditOpen(true)}>
                  <Edit3 size={16} /> Edit Farm
                </button>
                <button type="button" className="btn btn-secondary" onClick={handleToggleStatus}>
                  {farm.is_active ? 'Deactivate' : 'Activate'}
                </button>
              </>
            )}
            {canModifyPlots && (
              <button type="button" className="btn btn-primary" onClick={() => setPlotModalOpen(true)}>
                <Plus size={16} /> Add Plot
              </button>
            )}
          </div>
        )}
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      <div className="card detail-grid">
        <div>
          <span className="muted-sm">Total Area</span>
          <strong>{farm.total_area_acres} acres</strong>
        </div>
        <div>
          <span className="muted-sm">Allocated to Plots</span>
          <strong>
            {allocatedAcres.toFixed(2)} / {farm.total_area_acres} acres
          </strong>
        </div>
        <div>
          <span className="muted-sm">Water Source</span>
          <strong>{farm.primary_water_source || 'Not specified'}</strong>
        </div>
        <div>
          <span className="muted-sm">Ownership</span>
          <strong className="capitalize">{farm.ownership_type}</strong>
        </div>
        <div>
          <span className="muted-sm">Assigned Field Officer</span>
          <strong>{farm.assigned_officer_name || 'Unassigned'}</strong>
        </div>
      </div>

      {canAssignOfficer && (
        <section className="card inline-assign-card">
          <div>
            <h2>Field Officer Assignment</h2>
            <p className="muted-sm">Assign, reassign, or unassign the Field Officer responsible for this farm.</p>
          </div>
          <div className="inline-assign-controls">
            <select
              aria-label="Assigned Field Officer"
              value={selectedOfficerId}
              onChange={(e) => setSelectedOfficerId(e.target.value)}
            >
              <option value="">Unassigned</option>
              {officers.map((officer) => (
                <option key={officer.id} value={String(officer.id)}>
                  {officer.full_name} ({officer.email})
                </option>
              ))}
            </select>
            <button
              type="button"
              className="btn btn-primary btn-sm"
              onClick={() => handleAssignmentSave(selectedOfficerId)}
            >
              Save Assignment
            </button>
            {farm.assigned_officer_id && (
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => handleAssignmentSave('')}
              >
                Remove
              </button>
            )}
          </div>
        </section>
      )}

      {aiBriefing && (
        <section className="card">
          <div className="card-header">
            <h2>AI Agronomy Briefing</h2>
            <StatusBadge
              status={
                aiBriefing.readiness_tier === 'optimal'
                  ? 'active'
                  : aiBriefing.readiness_tier === 'action_required'
                  ? 'failed'
                  : 'warning'
              }
              label={aiBriefing.readiness_tier.replace('_', ' ')}
            />
          </div>
          <div className="detail-grid" style={{ marginBottom: '0.75rem' }}>
            <div>
              <span className="muted-sm">Open Anomalies</span>
              <strong>{aiBriefing.open_anomaly_count}</strong>
            </div>
            <div>
              <span className="muted-sm">Active Outbreaks</span>
              <strong>{aiBriefing.active_outbreak_count}</strong>
            </div>
            <div>
              <span className="muted-sm">Soil Trajectory</span>
              <strong>
                {aiBriefing.lowest_soil_trajectory_score !== null
                  ? `${aiBriefing.lowest_soil_trajectory_score}/100`
                  : '—'}
              </strong>
            </div>
            <div>
              <span className="muted-sm">Latest P50 Forecast</span>
              <strong>
                {aiBriefing.latest_forecasts?.[0]
                  ? `${aiBriefing.latest_forecasts[0].crop_name} (${aiBriefing.latest_forecasts[0].p50_kg_per_acre} kg/ac)`
                  : '—'}
              </strong>
            </div>
          </div>
          {aiBriefing.priority_actions?.length > 0 && (
            <ul className="advice-list">
              {aiBriefing.priority_actions.map((action, idx) => (
                <li key={idx}>{action}</li>
              ))}
            </ul>
          )}
        </section>
      )}

      <section className="card">
        <div className="card-header">
          <h2>Plots ({farm.plots?.length || 0})</h2>
        </div>
        {!farm.plots || farm.plots.length === 0 ? (
          <p className="muted">No plots added to this farm yet.</p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Code</th>
                  <th>Plot Name</th>
                  <th>Area</th>
                  <th>Soil</th>
                  <th>Irrigation</th>
                  <th>Current Crop</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {farm.plots.map((plot) => (
                  <tr key={plot.id}>
                    <td>
                      <code>{plot.plot_code}</code>
                    </td>
                    <td>
                      <Link to={`/plots/${plot.id}`} className="list-title-link">
                        {plot.name}
                      </Link>
                    </td>
                    <td>{plot.area_acres} ac</td>
                    <td>{plot.soil_type}</td>
                    <td>{plot.irrigation_type}</td>
                    <td>{plot.current_crop || '—'}</td>
                    <td>
                      <StatusBadge status={plot.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <Modal title="Edit Farm Details" isOpen={editOpen} onClose={() => setEditOpen(false)}>
        <form onSubmit={handleUpdateFarm} className="form-grid">
          <label className="form-field">
            <span>Farm Name *</span>
            <input
              type="text"
              value={farmForm.name || ''}
              onChange={(e) => setFarmForm({ ...farmForm, name: e.target.value })}
              required
            />
          </label>
          <label className="form-field">
            <span>Total Area (Acres) *</span>
            <input
              type="number"
              step="0.01"
              value={farmForm.total_area_acres || ''}
              onChange={(e) => setFarmForm({ ...farmForm, total_area_acres: e.target.value })}
              required
            />
          </label>
          <label className="form-field">
            <span>District *</span>
            <input
              type="text"
              value={farmForm.district || ''}
              onChange={(e) => setFarmForm({ ...farmForm, district: e.target.value })}
              required
            />
          </label>
          <label className="form-field">
            <span>State *</span>
            <input
              type="text"
              value={farmForm.state || ''}
              onChange={(e) => setFarmForm({ ...farmForm, state: e.target.value })}
              required
            />
          </label>
          <label className="form-field form-span-2">
            <span>Primary Water Source</span>
            <input
              type="text"
              value={farmForm.primary_water_source || ''}
              onChange={(e) => setFarmForm({ ...farmForm, primary_water_source: e.target.value })}
            />
          </label>
          {canAssignOfficer && (
            <label className="form-field form-span-2">
              <span>Assigned Field Officer</span>
              <select
                value={farmForm.assigned_officer_id || ''}
                onChange={(e) => setFarmForm({ ...farmForm, assigned_officer_id: e.target.value })}
              >
                <option value="">Unassigned</option>
                {officers.map((officer) => (
                  <option key={officer.id} value={String(officer.id)}>
                    {officer.full_name} ({officer.email})
                  </option>
                ))}
              </select>
            </label>
          )}
          <div className="form-span-2 modal-actions">
            <button type="button" className="btn btn-secondary" onClick={() => setEditOpen(false)}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary">
              Save Changes
            </button>
          </div>
        </form>
      </Modal>

      <Modal title="Add New Plot" isOpen={plotModalOpen} onClose={() => setPlotModalOpen(false)}>
        <form onSubmit={handleCreatePlot} className="form-grid">
          <label className="form-field">
            <span>Plot Name *</span>
            <input
              type="text"
              value={plotForm.name}
              onChange={(e) => setPlotForm({ ...plotForm, name: e.target.value })}
              required
            />
          </label>
          <label className="form-field">
            <span>Area (Acres) *</span>
            <input
              type="number"
              step="0.01"
              min="0.01"
              value={plotForm.area_acres}
              onChange={(e) => setPlotForm({ ...plotForm, area_acres: e.target.value })}
              required
            />
          </label>
          <label className="form-field">
            <span>Length (meters)</span>
            <input
              type="number"
              step="0.1"
              value={plotForm.length_meters}
              onChange={(e) => setPlotForm({ ...plotForm, length_meters: e.target.value })}
            />
          </label>
          <label className="form-field">
            <span>Width (meters)</span>
            <input
              type="number"
              step="0.1"
              value={plotForm.width_meters}
              onChange={(e) => setPlotForm({ ...plotForm, width_meters: e.target.value })}
            />
          </label>
          <label className="form-field">
            <span>Soil Type *</span>
            <select
              value={plotForm.soil_type}
              onChange={(e) => setPlotForm({ ...plotForm, soil_type: e.target.value })}
            >
              {metadata.soil_types.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </label>
          <label className="form-field">
            <span>Irrigation Type *</span>
            <select
              value={plotForm.irrigation_type}
              onChange={(e) => setPlotForm({ ...plotForm, irrigation_type: e.target.value })}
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
              value={plotForm.current_crop}
              onChange={(e) => setPlotForm({ ...plotForm, current_crop: e.target.value })}
            />
          </label>
          <label className="form-field">
            <span>Status</span>
            <select value={plotForm.status} onChange={(e) => setPlotForm({ ...plotForm, status: e.target.value })}>
              {metadata.plot_statuses.map((st) => (
                <option key={st} value={st}>
                  {st}
                </option>
              ))}
            </select>
          </label>
          <label className="form-field form-span-2">
            <span>Notes</span>
            <textarea
              rows={2}
              value={plotForm.notes}
              onChange={(e) => setPlotForm({ ...plotForm, notes: e.target.value })}
            />
          </label>
          <div className="form-span-2 modal-actions">
            <button type="button" className="btn btn-secondary" onClick={() => setPlotModalOpen(false)}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary">
              Create Plot
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
