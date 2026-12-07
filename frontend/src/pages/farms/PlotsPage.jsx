import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Search } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { ErrorAlert, LoadingState, PaginationBar, StatusBadge } from '../../components/common/UiComponents';

export default function PlotsPage() {
  const [plots, setPlots] = useState([]);
  const [metadata, setMetadata] = useState({ soil_types: [], irrigation_types: [], plot_statuses: [] });
  const [pagination, setPagination] = useState(null);
  const [page, setPage] = useState(1);
  const [filters, setFilters] = useState({ search: '', status: '', soil_type: '', irrigation_type: '' });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadPlots = useCallback(async () => {
    setLoading(true);
    try {
      const [plotsRes, metaRes] = await Promise.all([
        apiClient.get('/plots', {
          params: {
            page,
            per_page: 12,
            search: filters.search || undefined,
            status: filters.status || undefined,
            soil_type: filters.soil_type || undefined,
            irrigation_type: filters.irrigation_type || undefined,
          },
        }),
        apiClient.get('/plots/metadata'),
      ]);
      setPlots(plotsRes.data.data.items);
      setPagination(plotsRes.data.data.pagination);
      setMetadata(metaRes.data.data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load plots.'));
    } finally {
      setLoading(false);
    }
  }, [page, filters]);

  useEffect(() => {
    loadPlots();
  }, [loadPlots]);

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Plots Directory</h1>
          <p className="muted">Inspect cultivable plots, soil profiles, irrigation systems, and active crops.</p>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />

      <div className="card filter-bar">
        <div className="input-with-icon">
          <Search size={16} />
          <input
            type="text"
            placeholder="Search plot name, code, crop..."
            value={filters.search}
            onChange={(e) => {
              setPage(1);
              setFilters({ ...filters, search: e.target.value });
            }}
          />
        </div>
        <select
          value={filters.status}
          onChange={(e) => {
            setPage(1);
            setFilters({ ...filters, status: e.target.value });
          }}
        >
          <option value="">All Statuses</option>
          {metadata.plot_statuses.map((st) => (
            <option key={st} value={st}>
              {st}
            </option>
          ))}
        </select>
        <select
          value={filters.soil_type}
          onChange={(e) => {
            setPage(1);
            setFilters({ ...filters, soil_type: e.target.value });
          }}
        >
          <option value="">All Soil Types</option>
          {metadata.soil_types.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
        <select
          value={filters.irrigation_type}
          onChange={(e) => {
            setPage(1);
            setFilters({ ...filters, irrigation_type: e.target.value });
          }}
        >
          <option value="">All Irrigation</option>
          {metadata.irrigation_types.map((i) => (
            <option key={i} value={i}>
              {i}
            </option>
          ))}
        </select>
      </div>

      {loading ? (
        <LoadingState message="Loading plots..." />
      ) : plots.length === 0 ? (
        <div className="card empty-box">
          <p className="muted">No plots found. Open a farm to add plots.</p>
        </div>
      ) : (
        <div className="card">
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Plot</th>
                  <th>Farm</th>
                  <th>Area</th>
                  <th>Soil</th>
                  <th>Irrigation</th>
                  <th>Crop</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {plots.map((plot) => (
                  <tr key={plot.id}>
                    <td>
                      <Link to={`/plots/${plot.id}`} className="list-title-link">
                        {plot.name}
                      </Link>
                      <div className="muted-sm">
                        <code>{plot.plot_code}</code>
                      </div>
                    </td>
                    <td>
                      <Link to={`/farms/${plot.farm_id}`}>{plot.farm_name}</Link>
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
          <PaginationBar pagination={pagination} onPageChange={setPage} />
        </div>
      )}
    </div>
  );
}
