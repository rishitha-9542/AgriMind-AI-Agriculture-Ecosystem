import { useCallback, useEffect, useState } from 'react';
import { Search } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { ErrorAlert, LoadingState, PaginationBar, StatusBadge } from '../../components/common/UiComponents';

export default function AdminAuditLogsPage() {
  const [logs, setLogs] = useState([]);
  const [pagination, setPagination] = useState(null);
  const [page, setPage] = useState(1);
  const [filters, setFilters] = useState({ search: '', action: '', entity_type: '', status: '' });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadLogs = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiClient.get('/admin/audit-logs', {
        params: {
          page,
          per_page: 25,
          search: filters.search || undefined,
          action: filters.action || undefined,
          entity_type: filters.entity_type || undefined,
          status: filters.status || undefined,
        },
      });
      setLogs(res.data.data.items);
      setPagination(res.data.data.pagination);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [page, filters]);

  useEffect(() => {
    loadLogs();
  }, [loadLogs]);

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Security & Activity Audit Logs</h1>
          <p className="muted">Immutable trail of logins, role changes, profile updates, and farm/plot operations.</p>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />

      <div className="card filter-bar">
        <div className="input-with-icon">
          <Search size={16} />
          <input
            type="text"
            placeholder="Search actor email, action..."
            value={filters.search}
            onChange={(e) => {
              setPage(1);
              setFilters({ ...filters, search: e.target.value });
            }}
          />
        </div>
        <input
          type="text"
          placeholder="Action (e.g., auth.login)"
          value={filters.action}
          onChange={(e) => {
            setPage(1);
            setFilters({ ...filters, action: e.target.value });
          }}
        />
        <select
          value={filters.entity_type}
          onChange={(e) => {
            setPage(1);
            setFilters({ ...filters, entity_type: e.target.value });
          }}
        >
          <option value="">All Entities</option>
          <option value="user">User</option>
          <option value="role">Role</option>
          <option value="user_profile">Profile</option>
          <option value="farm">Farm</option>
          <option value="farm_plot">Farm Plot</option>
        </select>
        <select
          value={filters.status}
          onChange={(e) => {
            setPage(1);
            setFilters({ ...filters, status: e.target.value });
          }}
        >
          <option value="">All Outcomes</option>
          <option value="success">Success</option>
          <option value="failed">Failed</option>
        </select>
      </div>

      {loading ? (
        <LoadingState message="Loading audit logs..." />
      ) : (
        <div className="card">
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Timestamp</th>
                  <th>Actor</th>
                  <th>Action</th>
                  <th>Entity</th>
                  <th>Status</th>
                  <th>Details</th>
                </tr>
              </thead>
              <tbody>
                {logs.map((entry) => (
                  <tr key={entry.id}>
                    <td className="muted-sm">{new Date(entry.created_at).toLocaleString()}</td>
                    <td>
                      <div>{entry.actor_name || 'System / Anonymous'}</div>
                      <div className="muted-sm">{entry.actor_email || entry.ip_address || '—'}</div>
                    </td>
                    <td>
                      <code>{entry.action}</code>
                    </td>
                    <td>
                      {entry.entity_type} {entry.entity_id ? `#${entry.entity_id}` : ''}
                    </td>
                    <td>
                      <StatusBadge status={entry.status} />
                    </td>
                    <td className="muted-sm">
                      <code>{JSON.stringify(entry.details)}</code>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <PaginationBar pagination={pagination} onPageChange={setPage} />
        </div>
      )}
    </div>
  );
}
