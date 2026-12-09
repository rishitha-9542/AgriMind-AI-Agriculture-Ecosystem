import { useCallback, useEffect, useMemo, useState } from 'react';
import { Activity, Cpu, ShieldCheck } from 'lucide-react';
import { extractErrorMessage } from '../../api/client';
import { observabilityApi } from '../../api/observability';
import DataTable from '../../components/common/DataTable';
import { ErrorAlert, LoadingState, StatCard, StatusBadge } from '../../components/common/UiComponents';

export default function SystemObservabilityPage() {
  const [openApi, setOpenApi] = useState(null);
  const [queryProfile, setQueryProfile] = useState(null);
  const [merkle, setMerkle] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [oaRes, qpRes, mkRes] = await Promise.all([
        observabilityApi.getOpenApi(),
        observabilityApi.getQueryProfile(),
        observabilityApi.getAuditMerkle(200),
      ]);
      setOpenApi(oaRes.data || null);
      setQueryProfile(qpRes.data?.data || null);
      setMerkle(mkRes.data?.data || null);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const endpointRows = useMemo(() => {
    if (!openApi?.paths) return [];
    const rows = [];
    for (const [path, methods] of Object.entries(openApi.paths)) {
      for (const [method, meta] of Object.entries(methods)) {
        rows.push({
          id: `${method}:${path}`,
          method: method.toUpperCase(),
          path,
          tag: meta.tags?.[0] || 'core',
          summary: meta.summary || '',
        });
      }
    }
    return rows;
  }, [openApi]);

  if (loading) return <LoadingState message="Inspecting API routes, query profile, and audit Merkle tree..." />;

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>System Observability &amp; API Explorer</h1>
          <p className="muted">Live OpenAPI 3.1 endpoint catalog, SQL profiler &amp; SHA-256 audit Merkle verification.</p>
        </div>
      </div>
      <ErrorAlert message={error} onDismiss={() => setError('')} />

      <div className="stats-grid">
        <StatCard title="OpenAPI Operations" value={endpointRows.length} icon={Cpu} />
        <StatCard title="Audit Records Sealed" value={merkle?.records_sealed ?? 0} icon={ShieldCheck} />
        <StatCard title="Slow Queries Logged" value={queryProfile?.slow_count ?? 0} icon={Activity} />
        <StatCard
          title="Audit Chain Integrity"
          value={merkle?.chain_verification?.valid ? 'VERIFIED' : 'CHECK'}
          subtitle={merkle?.merkle_root_sha256 ? `${merkle.merkle_root_sha256.slice(0, 16)}...` : ''}
        />
      </div>

      <div className="card">
        <h3>Registered REST API Endpoints (OpenAPI {openApi?.openapi || '3.1.0'})</h3>
        <DataTable
          rows={endpointRows}
          exportFilename="agrimind-openapi-routes.csv"
          columns={[
            { key: 'method', label: 'Method', render: (r) => <StatusBadge status={r.method === 'GET' ? 'active' : 'warning'} label={r.method} /> },
            { key: 'path', label: 'Path' },
            { key: 'tag', label: 'Blueprint' },
            { key: 'summary', label: 'Summary' },
          ]}
        />
      </div>
    </div>
  );
}
