import { useCallback, useEffect, useState } from 'react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { ErrorAlert, LoadingState, SuccessAlert } from '../../components/common/UiComponents';

export default function AdminRolesPage() {
  const [roles, setRoles] = useState([]);
  const [allPermissions, setAllPermissions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadRoles = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiClient.get('/admin/roles');
      setRoles(res.data.data.roles);
      setAllPermissions(res.data.data.all_permissions);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadRoles();
  }, [loadRoles]);

  const togglePermission = (roleId, perm) => {
    setRoles((prev) =>
      prev.map((r) => {
        if (r.id !== roleId) return r;
        const exists = r.permissions.includes(perm);
        return {
          ...r,
          permissions: exists ? r.permissions.filter((p) => p !== perm) : [...r.permissions, perm],
        };
      })
    );
  };

  const handleSaveRole = async (role) => {
    setError('');
    setSuccess('');
    try {
      await apiClient.put(`/admin/roles/${role.id}/permissions`, { permissions: role.permissions });
      setSuccess(`Permissions updated for role "${role.display_name}".`);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  if (loading) return <LoadingState message="Loading roles & permissions..." />;

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Roles & RBAC Permissions</h1>
          <p className="muted">Configure granular permissions for Admin, Farmer, Agronomist, and Field Officer roles.</p>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      <div className="roles-grid">
        {roles.map((role) => (
          <section key={role.id} className="card role-card">
            <div className="card-header">
              <div>
                <h2>{role.display_name}</h2>
                <p className="muted-sm">{role.description}</p>
              </div>
              <button type="button" className="btn btn-primary btn-sm" onClick={() => handleSaveRole(role)}>
                Save
              </button>
            </div>

            <div className="permissions-list">
              {allPermissions.map((perm) => (
                <label key={perm} className="checkbox-item">
                  <input
                    type="checkbox"
                    checked={role.permissions.includes(perm)}
                    onChange={() => togglePermission(role.id, perm)}
                  />
                  <code>{perm}</code>
                </label>
              ))}
            </div>
          </section>
        ))}
      </div>
    </div>
  );
}
