import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Plus, Search } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import {
  ErrorAlert,
  LoadingState,
  Modal,
  PaginationBar,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

const INITIAL_FARM = {
  name: '',
  district: '',
  state: '',
  village_or_city: '',
  location_address: '',
  total_area_acres: '',
  primary_water_source: '',
  ownership_type: 'owned',
  assigned_officer_id: '',
  description: '',
};

export default function FarmsPage() {
  const { loading: authLoading, hasPermission } = useAuth();
  const [farms, setFarms] = useState([]);
  const [officers, setOfficers] = useState([]);
  const [pagination, setPagination] = useState(null);
  const [page, setPage] = useState(1);
  const [filters, setFilters] = useState({
    search: '',
    state: '',
    ownership_type: '',
    is_active: '',
    assigned_to_me: false,
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState(INITIAL_FARM);
  const [saving, setSaving] = useState(false);

  const canCreate = hasPermission('farms:manage_all') || hasPermission('farms:manage_own');
  const canAssignOfficer = hasPermission('farms:manage_all');
  const canFilterAssigned = hasPermission('farms:read_assigned');

  const fetchFarms = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await apiClient.get('/farms', {
        params: {
          page,
          per_page: 12,
          search: filters.search || undefined,
          state: filters.state || undefined,
          ownership_type: filters.ownership_type || undefined,
          is_active: filters.is_active || undefined,
          assigned_to_me: filters.assigned_to_me ? 'true' : undefined,
        },
      });
      setFarms(res.data.data.items);
      setPagination(res.data.data.pagination);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load farms.'));
    } finally {
      setLoading(false);
    }
  }, [page, filters]);

  useEffect(() => {
    if (!authLoading) {
      fetchFarms();
    }
  }, [authLoading, fetchFarms]);

  useEffect(() => {
    if (authLoading || !canAssignOfficer) return;
    apiClient
      .get('/farms/field-officers')
      .then((res) => setOfficers(res.data.data || []))
      .catch(() => setOfficers([]));
  }, [authLoading, canAssignOfficer]);

  const handleCreateFarm = async (e) => {
    e.preventDefault();
    setError('');
    setSaving(true);
    try {
      await apiClient.post('/farms', {
        ...form,
        total_area_acres: Number(form.total_area_acres),
        village_or_city: form.village_or_city || null,
        location_address: form.location_address || null,
        primary_water_source: form.primary_water_source || null,
        assigned_officer_id: form.assigned_officer_id ? Number(form.assigned_officer_id) : null,
        description: form.description || null,
      });
      setModalOpen(false);
      setForm(INITIAL_FARM);
      setSuccess('Farm registered successfully.');
      fetchFarms();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Farms Directory</h1>
          <p className="muted">Manage agricultural holdings, locations, acreage, and plot capacity.</p>
        </div>
        {canCreate && (
          <button type="button" className="btn btn-primary" onClick={() => setModalOpen(true)}>
            <Plus size={16} /> Register Farm
          </button>
        )}
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      <div className="card filter-bar">
        <div className="input-with-icon">
          <Search size={16} />
          <input
            type="text"
            placeholder="Search name, code, district..."
            value={filters.search}
            onChange={(e) => {
              setPage(1);
              setFilters({ ...filters, search: e.target.value });
            }}
          />
        </div>
        <input
          type="text"
          placeholder="Filter by state"
          value={filters.state}
          onChange={(e) => {
            setPage(1);
            setFilters({ ...filters, state: e.target.value });
          }}
        />
        <select
          value={filters.ownership_type}
          onChange={(e) => {
            setPage(1);
            setFilters({ ...filters, ownership_type: e.target.value });
          }}
        >
          <option value="">All Ownership</option>
          <option value="owned">Owned</option>
          <option value="leased">Leased</option>
          <option value="cooperative">Cooperative</option>
        </select>
        <select
          value={filters.is_active}
          onChange={(e) => {
            setPage(1);
            setFilters({ ...filters, is_active: e.target.value });
          }}
        >
          <option value="">All Statuses</option>
          <option value="true">Active</option>
          <option value="false">Inactive</option>
        </select>
        {canFilterAssigned && (
          <label className="checkbox-item filter-toggle">
            <input
              type="checkbox"
              checked={filters.assigned_to_me}
              onChange={(e) => {
                setPage(1);
                setFilters({ ...filters, assigned_to_me: e.target.checked });
              }}
            />
            <span>Assigned to me</span>
          </label>
        )}
      </div>

      {loading ? (
        <LoadingState message="Loading farms..." />
      ) : farms.length === 0 ? (
        <div className="card empty-box">
          <p className="muted">No farms found matching your criteria.</p>
        </div>
      ) : (
        <div className="card">
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Code</th>
                  <th>Farm Name</th>
                  <th>Location</th>
                  <th>Area</th>
                  <th>Plots</th>
                  <th>Field Officer</th>
                  <th>Ownership</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {farms.map((farm) => (
                  <tr key={farm.id}>
                    <td>
                      <code>{farm.farm_code}</code>
                    </td>
                    <td>
                      <Link to={`/farms/${farm.id}`} className="list-title-link">
                        {farm.name}
                      </Link>
                      <div className="muted-sm">Owner: {farm.owner_name}</div>
                    </td>
                    <td>
                      {farm.district}, {farm.state}
                    </td>
                    <td>{farm.total_area_acres} ac</td>
                    <td>{farm.plots_count}</td>
                    <td>{farm.assigned_officer_name || 'Unassigned'}</td>
                    <td className="capitalize">{farm.ownership_type}</td>
                    <td>
                      <StatusBadge status={farm.is_active ? 'active' : 'inactive'} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <PaginationBar pagination={pagination} onPageChange={setPage} />
        </div>
      )}

      <Modal title="Register New Farm" isOpen={modalOpen} onClose={() => setModalOpen(false)}>
        <form onSubmit={handleCreateFarm} className="form-grid">
          <label className="form-field">
            <span>Farm Name *</span>
            <input
              type="text"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              required
            />
          </label>
          <label className="form-field">
            <span>Total Area (Acres) *</span>
            <input
              type="number"
              step="0.01"
              min="0.01"
              value={form.total_area_acres}
              onChange={(e) => setForm({ ...form, total_area_acres: e.target.value })}
              required
            />
          </label>
          <label className="form-field">
            <span>District *</span>
            <input
              type="text"
              value={form.district}
              onChange={(e) => setForm({ ...form, district: e.target.value })}
              required
            />
          </label>
          <label className="form-field">
            <span>State *</span>
            <input
              type="text"
              value={form.state}
              onChange={(e) => setForm({ ...form, state: e.target.value })}
              required
            />
          </label>
          <label className="form-field">
            <span>Village / City</span>
            <input
              type="text"
              value={form.village_or_city}
              onChange={(e) => setForm({ ...form, village_or_city: e.target.value })}
            />
          </label>
          <label className="form-field">
            <span>Ownership Type</span>
            <select
              value={form.ownership_type}
              onChange={(e) => setForm({ ...form, ownership_type: e.target.value })}
            >
              <option value="owned">Owned</option>
              <option value="leased">Leased</option>
              <option value="cooperative">Cooperative</option>
            </select>
          </label>
          <label className="form-field form-span-2">
            <span>Primary Water Source</span>
            <input
              type="text"
              placeholder="Borewell, Canal, Rainfed..."
              value={form.primary_water_source}
              onChange={(e) => setForm({ ...form, primary_water_source: e.target.value })}
            />
          </label>
          {canAssignOfficer && (
            <label className="form-field form-span-2">
              <span>Assign Field Officer</span>
              <select
                value={form.assigned_officer_id}
                onChange={(e) => setForm({ ...form, assigned_officer_id: e.target.value })}
              >
                <option value="">Unassigned</option>
                {officers.map((officer) => (
                  <option key={officer.id} value={officer.id}>
                    {officer.full_name} ({officer.email})
                  </option>
                ))}
              </select>
            </label>
          )}
          <label className="form-field form-span-2">
            <span>Address / Notes</span>
            <textarea
              rows={2}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
            />
          </label>
          <div className="form-span-2 modal-actions">
            <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={saving}>
              {saving ? 'Saving...' : 'Create Farm'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
