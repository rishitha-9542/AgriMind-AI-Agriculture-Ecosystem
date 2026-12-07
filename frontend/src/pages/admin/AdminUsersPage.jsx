import { useCallback, useEffect, useState } from 'react';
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

export default function AdminUsersPage() {
  const { user: currentUser } = useAuth();
  const [users, setUsers] = useState([]);
  const [pagination, setPagination] = useState(null);
  const [page, setPage] = useState(1);
  const [filters, setFilters] = useState({ search: '', role: '', is_active: '' });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    password: '',
    role: 'farmer',
    phone: '',
    is_active: true,
  });

  const loadUsers = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiClient.get('/admin/users', {
        params: {
          page,
          per_page: 15,
          search: filters.search || undefined,
          role: filters.role || undefined,
          is_active: filters.is_active || undefined,
        },
      });
      setUsers(res.data.data.items);
      setPagination(res.data.data.pagination);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [page, filters]);

  useEffect(() => {
    loadUsers();
  }, [loadUsers]);

  const handleCreateUser = async (e) => {
    e.preventDefault();
    setError('');
    try {
      await apiClient.post('/admin/users', {
        ...form,
        phone: form.phone || null,
      });
      setModalOpen(false);
      setForm({ full_name: '', email: '', password: '', role: 'farmer', phone: '', is_active: true });
      setSuccess('User account created.');
      loadUsers();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleToggleStatus = async (target) => {
    setError('');
    try {
      await apiClient.patch(`/admin/users/${target.id}/status`, { is_active: !target.is_active });
      setSuccess(`Updated account status for ${target.email}.`);
      loadUsers();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleChangeRole = async (target, newRole) => {
    setError('');
    try {
      await apiClient.patch(`/admin/users/${target.id}/role`, { role: newRole });
      setSuccess(`Updated role for ${target.email} to ${newRole}.`);
      loadUsers();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>User Management</h1>
          <p className="muted">Create users, assign roles, and activate or deactivate platform accounts.</p>
        </div>
        <button type="button" className="btn btn-primary" onClick={() => setModalOpen(true)}>
          <Plus size={16} /> Create User
        </button>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      <div className="card filter-bar">
        <div className="input-with-icon">
          <Search size={16} />
          <input
            type="text"
            placeholder="Search name or email..."
            value={filters.search}
            onChange={(e) => {
              setPage(1);
              setFilters({ ...filters, search: e.target.value });
            }}
          />
        </div>
        <select
          value={filters.role}
          onChange={(e) => {
            setPage(1);
            setFilters({ ...filters, role: e.target.value });
          }}
        >
          <option value="">All Roles</option>
          <option value="admin">Admin</option>
          <option value="farmer">Farmer</option>
          <option value="agronomist">Agronomist</option>
          <option value="field_officer">Field Officer</option>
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
      </div>

      {loading ? (
        <LoadingState message="Loading users..." />
      ) : (
        <div className="card">
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>User</th>
                  <th>Role</th>
                  <th>Status</th>
                  <th>Last Login</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.id}>
                    <td>
                      <strong>{u.full_name}</strong>
                      <div className="muted-sm">{u.email}</div>
                    </td>
                    <td>
                      <select
                        value={u.role}
                        onChange={(e) => handleChangeRole(u, e.target.value)}
                        aria-label={`Role for ${u.email}`}
                      >
                        <option value="admin">Admin</option>
                        <option value="farmer">Farmer</option>
                        <option value="agronomist">Agronomist</option>
                        <option value="field_officer">Field Officer</option>
                      </select>
                    </td>
                    <td>
                      <StatusBadge status={u.is_active ? 'active' : 'inactive'} />
                    </td>
                    <td className="muted-sm">
                      {u.last_login_at ? new Date(u.last_login_at).toLocaleString() : 'Never'}
                    </td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        disabled={u.id === currentUser?.id}
                        onClick={() => handleToggleStatus(u)}
                      >
                        {u.is_active ? 'Deactivate' : 'Activate'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <PaginationBar pagination={pagination} onPageChange={setPage} />
        </div>
      )}

      <Modal title="Create Platform User" isOpen={modalOpen} onClose={() => setModalOpen(false)}>
        <form onSubmit={handleCreateUser} className="form-grid">
          <label className="form-field">
            <span>Full Name *</span>
            <input
              type="text"
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              required
            />
          </label>
          <label className="form-field">
            <span>Email *</span>
            <input
              type="email"
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              required
            />
          </label>
          <label className="form-field">
            <span>Role *</span>
            <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>
              <option value="farmer">Farmer</option>
              <option value="agronomist">Agronomist</option>
              <option value="field_officer">Field Officer</option>
              <option value="admin">Admin</option>
            </select>
          </label>
          <label className="form-field">
            <span>Phone</span>
            <input
              type="text"
              value={form.phone}
              onChange={(e) => setForm({ ...form, phone: e.target.value })}
            />
          </label>
          <label className="form-field form-span-2">
            <span>Initial Password *</span>
            <input
              type="password"
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              placeholder="Min 8 chars, upper, lower, digit"
              required
            />
          </label>
          <div className="form-span-2 modal-actions">
            <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary">
              Create User
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
