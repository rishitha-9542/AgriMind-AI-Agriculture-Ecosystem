import { useCallback, useEffect, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  Download,
  FileSpreadsheet,
  Gauge,
  Play,
  ShieldCheck,
  Tractor,
  Users,
} from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import {
  ErrorAlert,
  LoadingState,
  StatCard,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

const REPORT_DOMAINS = [
  'executive_summary',
  'farm_compliance',
  'financial_audit',
  'iot_reliability',
  'quota_utilization',
];

export default function EnterpriseReportsPage() {
  const { hasPermission } = useAuth();
  const canManage = hasPermission('reports:manage');

  const [tab, setTab] = useState('reports');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [statusMessage, setStatusMessage] = useState('');

  const [definitions, setDefinitions] = useState([]);
  const [runs, setRuns] = useState([]);
  const [latestSnapshot, setLatestSnapshot] = useState(null);
  const [quotaData, setQuotaData] = useState(null);
  const [qualityRuns, setQualityRuns] = useState([]);
  const [incidents, setIncidents] = useState([]);
  const [complianceBundle, setComplianceBundle] = useState(null);
  const [usageSnapshots, setUsageSnapshots] = useState([]);

  const [newDef, setNewDef] = useState({
    title: '',
    report_domain: 'farm_compliance',
    cadence: 'weekly',
    output_format: 'csv',
  });

  const [quotaForm, setQuotaForm] = useState({
    tier_name: 'enterprise_standard',
    max_farms: 500,
    max_plots: 2500,
    max_iot_devices: 5000,
    max_users: 1000,
    api_rate_limit_rpm: 600,
    retention_days: 365,
    notes: '',
  });

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [defRes, runRes, quotaRes, qualRes, incRes, meterRes] = await Promise.all([
        apiClient.get('/reports/definitions'),
        apiClient.get('/reports/runs'),
        apiClient.get('/reports/quotas'),
        apiClient.get('/reports/governance/diagnostics'),
        apiClient.get('/reports/governance/incidents'),
        Promise.resolve(apiClient.get('/reports/quotas/usage-snapshots')).catch(() => null),
      ]);
      setDefinitions(defRes.data?.data?.items || []);
      setRuns(runRes.data?.data?.items || []);
      setQualityRuns(qualRes.data?.data?.items || []);
      setIncidents(incRes.data?.data?.items || []);
      setUsageSnapshots(meterRes?.data?.data?.items || []);
      const qd = quotaRes.data?.data || null;
      setQuotaData(qd);
      if (qd?.quota) {
        setQuotaForm({
          tier_name: qd.quota.tier_name,
          max_farms: qd.quota.max_farms,
          max_plots: qd.quota.max_plots,
          max_iot_devices: qd.quota.max_iot_devices,
          max_users: qd.quota.max_users,
          api_rate_limit_rpm: qd.quota.api_rate_limit_rpm,
          retention_days: qd.quota.retention_days,
          notes: qd.quota.notes || '',
        });
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load enterprise reporting workspace.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadWorkspace();
  }, [loadWorkspace]);

  const handleCreateDefinition = async (e) => {
    e.preventDefault();
    setError('');
    setStatusMessage('');
    try {
      await apiClient.post('/reports/definitions', newDef);
      setNewDef({ title: '', report_domain: 'farm_compliance', cadence: 'weekly', output_format: 'csv' });
      setStatusMessage('Scheduled report definition created.');
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to create report definition.'));
    }
  };

  const handleRunReport = async (payload) => {
    setError('');
    setStatusMessage('');
    try {
      const res = await apiClient.post('/reports/run', payload);
      const snapshot = res.data?.data;
      setLatestSnapshot(snapshot);
      setStatusMessage(`Generated ${snapshot?.report_domain} report (${snapshot?.row_count || 0} rows).`);
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to execute report snapshot.'));
    }
  };

  const handleExportCsv = async (runId) => {
    setError('');
    try {
      const res = await apiClient.get(`/reports/runs/${runId}/export`, { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `agrimind_report_${runId}.csv`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to export report CSV.'));
    }
  };

  const handleUpdateQuotas = async (e) => {
    e.preventDefault();
    setError('');
    setStatusMessage('');
    try {
      const res = await apiClient.put('/reports/quotas', {
        ...quotaForm,
        max_farms: Number(quotaForm.max_farms),
        max_plots: Number(quotaForm.max_plots),
        max_iot_devices: Number(quotaForm.max_iot_devices),
        max_users: Number(quotaForm.max_users),
        api_rate_limit_rpm: Number(quotaForm.api_rate_limit_rpm),
        retention_days: Number(quotaForm.retention_days),
      });
      setQuotaData(res.data?.data || null);
      setStatusMessage('Organization quota limits updated.');
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to update organization quotas.'));
    }
  };

  const handleRunDiagnostics = async () => {
    setError('');
    setStatusMessage('');
    try {
      const res = await apiClient.post('/reports/governance/diagnostics', {
        scope: 'platform',
        auto_open_incidents: true,
      });
      const diag = res.data?.data || {};
      setStatusMessage(
        `Diagnostics score: ${diag.overall_score_pct ?? 100}% (${diag.total_issues_found ?? 0} issues found).`
      );
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to run governance diagnostics.'));
    }
  };

  const handleUpdateIncident = async (incidentId, status) => {
    setError('');
    try {
      await apiClient.patch(`/reports/governance/incidents/${incidentId}`, {
        status,
        resolution_notes: status === 'resolved' ? 'Resolved by Admin governance review' : 'Acknowledged',
      });
      setStatusMessage(`Incident #${incidentId} marked ${status}.`);
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to update SLA incident.'));
    }
  };

  const handleFetchComplianceBundle = async () => {
    setError('');
    try {
      const res = await apiClient.get('/reports/governance/unified-bundle');
      setComplianceBundle(res.data?.data || null);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to fetch compliance bundle.'));
    }
  };

  const handleDownloadComplianceCsv = async () => {
    setError('');
    try {
      const res = await apiClient.get('/reports/governance/unified-bundle.csv', { responseType: 'blob' });
      const blob = new Blob([res.data], { type: 'text/csv;charset=utf-8;' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'agrimind_unified_compliance_bundle.csv';
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      setStatusMessage('Unified ESG & Governance compliance CSV exported.');
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to export compliance CSV.'));
    }
  };

  const handleCaptureUsageSnapshot = async () => {
    setError('');
    setStatusMessage('');
    try {
      const res = await apiClient.post('/reports/quotas/meter', {});
      const snap = res.data?.data;
      if (snap) {
        setUsageSnapshots((prev) => [snap, ...prev]);
        setStatusMessage(
          `Captured metering snapshot ${snap.snapshot_code} (Peak quota utilization ${snap.peak_utilization_pct}%).`
        );
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to capture tenant metering snapshot.'));
    }
  };

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Enterprise Operations & Compliance Reports</h1>
          <p className="muted">
            Generate cross-farm compliance snapshots, telemetry audits, CSV governance exports, and tenant capacity controls.
          </p>
        </div>
        {canManage && (
          <div className="header-actions">
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => handleRunReport({ report_domain: 'executive_summary' })}
            >
              <Play size={16} /> Run Executive Snapshot
            </button>
          </div>
        )}
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={statusMessage} onDismiss={() => setStatusMessage('')} />

      <div className="stats-grid">
        <StatCard
          title="Farms Used"
          value={`${quotaData?.usage?.farms ?? 0} / ${quotaData?.quota?.max_farms ?? '-'}`}
          subtitle={`${quotaData?.utilization_pct?.farms ?? 0}% capacity`}
          icon={Tractor}
        />
        <StatCard
          title="Plots Used"
          value={`${quotaData?.usage?.plots ?? 0} / ${quotaData?.quota?.max_plots ?? '-'}`}
          subtitle={`${quotaData?.utilization_pct?.plots ?? 0}% capacity`}
          icon={Gauge}
        />
        <StatCard
          title="Registered Users"
          value={`${quotaData?.usage?.users ?? 0} / ${quotaData?.quota?.max_users ?? '-'}`}
          subtitle={`${quotaData?.utilization_pct?.users ?? 0}% capacity`}
          icon={Users}
        />
        <StatCard
          title="Generated Runs"
          value={runs.length}
          subtitle={`${definitions.length} saved schedules`}
          icon={FileSpreadsheet}
        />
      </div>

      <div className="tabs-bar">
        <button type="button" className={`tab-btn ${tab === 'reports' ? 'active' : ''}`} onClick={() => setTab('reports')}>
          Reports & Snapshots ({runs.length})
        </button>
        <button type="button" className={`tab-btn ${tab === 'quotas' ? 'active' : ''}`} onClick={() => setTab('quotas')}>
          Tenant Quotas & Tier ({quotaData?.quota?.tier_name || 'standard'})
        </button>
        <button
          type="button"
          className={`tab-btn ${tab === 'governance' ? 'active' : ''}`}
          onClick={() => setTab('governance')}
        >
          Data Quality & SLA ({incidents.filter((i) => i.status !== 'resolved').length})
        </button>
      </div>

      {loading ? (
        <LoadingState message="Loading enterprise metrics..." />
      ) : tab === 'reports' ? (
        <div className="two-col-grid">
          <div className="card">
            <h3>Saved Report Definitions ({definitions.length})</h3>
            {definitions.length === 0 ? (
              <div className="empty-state">
                <strong>No Scheduled Templates Yet</strong>
                <p className="muted">Create reusable executive, farm compliance, or financial audit definitions.</p>
              </div>
            ) : (
              <div className="list-stack">
                {definitions.map((d) => (
                  <div key={d.id} className="list-row-card">
                    <div className="list-row-main">
                      <div className="btn-row">
                        <StatusBadge status="info" label={d.report_domain} />
                        <StatusBadge status="active" label={d.cadence} />
                      </div>
                      <strong>{d.title}</strong>
                      <p className="muted">
                        Code: {d.report_code} | Format: {d.output_format.toUpperCase()}
                      </p>
                    </div>
                    {canManage && (
                      <button
                        type="button"
                        className="btn btn-primary btn-sm"
                        onClick={() => handleRunReport({ definition_id: d.id })}
                      >
                        Run Now
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}

            <h3 style={{ marginTop: 20 }}>Recent Snapshot Runs</h3>
            <div className="list-stack">
              {runs.map((run) => (
                <div key={run.id} className="list-row-card">
                  <div>
                    <StatusBadge status="completed" label={run.status} />{' '}
                    <strong>{run.definition_title || run.report_domain}</strong>
                    <p className="muted">
                      Rows: {run.row_count} | Domain: {run.report_domain}
                    </p>
                  </div>
                  <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleExportCsv(run.id)}>
                    <Download size={14} /> Export CSV
                  </button>
                </div>
              ))}
            </div>
          </div>

          <div className="page-stack">
            {canManage && (
              <div className="card">
                <h3>New Scheduled Report</h3>
                <form className="form-stack" onSubmit={handleCreateDefinition}>
                  <label>
                    Report Title
                    <input
                      required
                      value={newDef.title}
                      onChange={(e) => setNewDef({ ...newDef, title: e.target.value })}
                      placeholder="Weekly District Farm Compliance Audit"
                    />
                  </label>
                  <div className="two-col-grid">
                    <label>
                      Domain
                      <select
                        value={newDef.report_domain}
                        onChange={(e) => setNewDef({ ...newDef, report_domain: e.target.value })}
                      >
                        {REPORT_DOMAINS.map((dom) => (
                          <option key={dom} value={dom}>
                            {dom}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label>
                      Cadence
                      <select value={newDef.cadence} onChange={(e) => setNewDef({ ...newDef, cadence: e.target.value })}>
                        <option value="on_demand">on_demand</option>
                        <option value="daily">daily</option>
                        <option value="weekly">weekly</option>
                        <option value="monthly">monthly</option>
                      </select>
                    </label>
                  </div>
                  <button type="submit" className="btn btn-primary">
                    Save Report Definition
                  </button>
                </form>
              </div>
            )}

            {latestSnapshot && (
              <div className="card">
                <h3>Latest Snapshot Preview: {latestSnapshot.report_domain}</h3>
                <pre className="muted" style={{ whiteSpace: 'pre-wrap', fontSize: 12 }}>
                  {JSON.stringify(latestSnapshot.summary_metrics, null, 2)}
                </pre>
              </div>
            )}
          </div>
        </div>
      ) : tab === 'quotas' ? (
        <div className="card">
          <h3>
            <ShieldCheck size={18} /> Platform Quota Limits & Retention Policy
          </h3>
          {(quotaData?.breached_limits || []).length > 0 && (
            <ErrorAlert message={`Breached tenant limits: ${quotaData.breached_limits.join(', ')}`} />
          )}
          <form className="form-stack" onSubmit={handleUpdateQuotas}>
            <div className="two-col-grid">
              <label>
                Enterprise Tier Name
                <input
                  value={quotaForm.tier_name}
                  onChange={(e) => setQuotaForm({ ...quotaForm, tier_name: e.target.value })}
                />
              </label>
              <label>
                Audit Retention (Days)
                <input
                  type="number"
                  value={quotaForm.retention_days}
                  onChange={(e) => setQuotaForm({ ...quotaForm, retention_days: e.target.value })}
                />
              </label>
              <label>
                Max Farms
                <input
                  type="number"
                  value={quotaForm.max_farms}
                  onChange={(e) => setQuotaForm({ ...quotaForm, max_farms: e.target.value })}
                />
              </label>
              <label>
                Max Plots
                <input
                  type="number"
                  value={quotaForm.max_plots}
                  onChange={(e) => setQuotaForm({ ...quotaForm, max_plots: e.target.value })}
                />
              </label>
              <label>
                Max IoT Devices
                <input
                  type="number"
                  value={quotaForm.max_iot_devices}
                  onChange={(e) => setQuotaForm({ ...quotaForm, max_iot_devices: e.target.value })}
                />
              </label>
              <label>
                Max Users
                <input
                  type="number"
                  value={quotaForm.max_users}
                  onChange={(e) => setQuotaForm({ ...quotaForm, max_users: e.target.value })}
                />
              </label>
            </div>
            <label>
              Governance Notes
              <input
                value={quotaForm.notes}
                onChange={(e) => setQuotaForm({ ...quotaForm, notes: e.target.value })}
              />
            </label>
            {canManage && (
              <div className="btn-row">
                <button type="submit" className="btn btn-primary">
                  Update Tenant Quotas
                </button>
                <button type="button" className="btn btn-secondary" onClick={handleCaptureUsageSnapshot}>
                  Capture Tenant Usage Snapshot
                </button>
              </div>
            )}
          </form>

          <div style={{ marginTop: '1rem' }}>
            <h4>Metering &amp; Quota Utilization Snapshots ({usageSnapshots.length})</h4>
            {usageSnapshots.length === 0 ? (
              <p className="muted-sm">No usage metering snapshots captured yet.</p>
            ) : (
              <div className="table-wrap" style={{ marginTop: '0.5rem' }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Snapshot</th>
                      <th>Tier</th>
                      <th>Resources (Farms/Plots/IoT)</th>
                      <th>Storage Est.</th>
                      <th>Peak Utilization</th>
                    </tr>
                  </thead>
                  <tbody>
                    {usageSnapshots.map((s) => (
                      <tr key={s.id}>
                        <td><strong>{s.snapshot_code}</strong></td>
                        <td>{s.tier_name}</td>
                        <td>{s.farms_count} / {s.plots_count} / {s.iot_devices_count}</td>
                        <td>{s.storage_estimate_mb} MB</td>
                        <td>{s.peak_utilization_pct}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="two-col-grid">
          <div className="card">
            <div className="card-header">
              <h3>
                <Activity size={18} /> Platform Data Quality Scans ({qualityRuns.length})
              </h3>
              <div className="btn-row">
                {canManage && (
                  <button type="button" className="btn btn-primary btn-sm" onClick={handleRunDiagnostics}>
                    Run Diagnostics Scan
                  </button>
                )}
                <button type="button" className="btn btn-secondary btn-sm" onClick={handleFetchComplianceBundle}>
                  Load Compliance Bundle
                </button>
                <button type="button" className="btn btn-secondary btn-sm" onClick={handleDownloadComplianceCsv}>
                  <Download size={14} /> Export ESG Compliance CSV
                </button>
              </div>
            </div>

            {qualityRuns.length === 0 ? (
              <div className="empty-state">
                <strong>No Diagnostics Scans Recorded</strong>
                <p className="muted">Run a scan to audit soil coverage, IoT heartbeats, expiring policies, and loans.</p>
              </div>
            ) : (
              <div className="list-stack">
                {qualityRuns.slice(0, 5).map((qr) => (
                  <div key={qr.id} className="list-row-card">
                    <div className="list-row-main">
                      <div className="btn-row">
                        <StatusBadge
                          status={qr.overall_score_pct >= 85 ? 'optimal' : 'warning'}
                          label={`Health ${qr.overall_score_pct}%`}
                        />
                        <span className="muted">Issues: {qr.total_issues_found} ({qr.critical_issues_count} critical)</span>
                      </div>
                      <ul className="muted" style={{ margin: '6px 0 0 16px', padding: 0 }}>
                        {(qr.checks_breakdown || []).map((chk) => (
                          <li key={chk.check}>
                            {chk.check}: {chk.issue_count} / {chk.checked_count}
                          </li>
                        ))}
                      </ul>
                    </div>
                  </div>
                ))}
              </div>
            )}

            {complianceBundle && (
              <div style={{ marginTop: 16 }}>
                <strong>Live Governance Bundle Snapshot</strong>
                <pre className="muted" style={{ whiteSpace: 'pre-wrap', fontSize: 12 }}>
                  {JSON.stringify(
                    {
                      unresolved_sla_incidents: complianceBundle.unresolved_sla_incidents,
                      tier_name: complianceBundle.quota_status?.quota?.tier_name,
                      latest_score: complianceBundle.latest_quality_run?.overall_score_pct,
                      minted_tco2e: complianceBundle.esg_carbon?.total_minted_tco2e ?? 0,
                      gst_invoices: complianceBundle.risk_and_finance?.gst_invoices_issued ?? 0,
                    },
                    null,
                    2
                  )}
                </pre>
              </div>
            )}
          </div>

          <div className="card">
            <h3>
              <AlertTriangle size={18} /> SLA Breach Incidents ({incidents.length})
            </h3>
            {incidents.length === 0 ? (
              <div className="empty-state">
                <strong>No SLA Breach Incidents</strong>
                <p className="muted">All operational invariants are currently within SLA thresholds.</p>
              </div>
            ) : (
              <div className="list-stack">
                {incidents.map((inc) => (
                  <div key={inc.id} className="list-row-card">
                    <div className="list-row-main">
                      <div className="btn-row">
                        <StatusBadge status={inc.severity} label={inc.severity} />
                        <StatusBadge status={inc.status === 'resolved' ? 'completed' : 'warning'} label={inc.status} />
                        <span className="muted">{inc.incident_code}</span>
                      </div>
                      <strong>{inc.title}</strong>
                      <p className="muted">{inc.category} | {inc.entity_type} #{inc.entity_id}</p>
                    </div>
                    {canManage && inc.status !== 'resolved' && (
                      <div className="btn-row">
                        {inc.status === 'open' && (
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm"
                            onClick={() => handleUpdateIncident(inc.id, 'acknowledged')}
                          >
                            Acknowledge
                          </button>
                        )}
                        <button
                          type="button"
                          className="btn btn-primary btn-sm"
                          onClick={() => handleUpdateIncident(inc.id, 'resolved')}
                        >
                          Resolve
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
