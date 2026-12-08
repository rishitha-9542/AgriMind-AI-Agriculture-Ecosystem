import { useCallback, useEffect, useState } from 'react';
import { Bug, CheckCircle2, Radar, ShieldAlert, Sparkles } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { diseaseIntelApi } from '../../api/diseaseIntel';
import {
  ErrorAlert,
  LoadingState,
  StatCard,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

export default function DiseaseOutbreakPage() {
  const { loading: authLoading } = useAuth();
  const [activeTab, setActiveTab] = useState('radar');
  const [farms, setFarms] = useState([]);
  const [selectedFarmId, setSelectedFarmId] = useState('');
  const [outbreaks, setOutbreaks] = useState([]);
  const [protocols, setProtocols] = useState([]);
  const [anomalies, setAnomalies] = useState([]);

  const [alertForm, setAlertForm] = useState({
    district: 'Nashik',
    state: 'Maharashtra',
    crop_name: 'Tomato',
    disease_name: 'Late Blight',
    confirmed_cases_count: 3,
  });

  const [protoForm, setProtoForm] = useState({
    crop_name: 'Tomato',
    target_disease: 'Late Blight',
  });

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [farmsRes, outbreaksRes, protocolsRes, anomaliesRes] = await Promise.all([
        apiClient.get('/farms', { params: { per_page: 50 } }).then((r) => r.data.data.items || []),
        diseaseIntelApi.listOutbreaks(),
        diseaseIntelApi.listProtocols(),
        apiClient
          .get('/ai/anomalies')
          .then((r) => r.data.data.items || [])
          .catch(() => []),
      ]);
      setFarms(farmsRes);
      setOutbreaks(outbreaksRes || []);
      setProtocols(protocolsRes || []);
      setAnomalies(anomaliesRes || []);
      if (farmsRes.length > 0 && !selectedFarmId) {
        setSelectedFarmId(String(farmsRes[0].id));
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load Disease Outbreak Intelligence.'));
    } finally {
      setLoading(false);
    }
  }, [selectedFarmId]);

  useEffect(() => {
    if (!authLoading) {
      loadWorkspace();
    }
  }, [authLoading]);

  const handleScanDistrict = async () => {
    if (!selectedFarmId) return;
    setBusy(true);
    setError('');
    setSuccess('');
    try {
      const res = await diseaseIntelApi.scanDistrictOutbreaks(selectedFarmId);
      setSuccess(
        `Scanned ${res.district}: ${res.scanned_positive_cases} positive leaf diagnosis(es), ${res.generated_alerts.length} alert(s) issued.`
      );
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to run regional outbreak scan.'));
    } finally {
      setBusy(false);
    }
  };

  const handleScanAnomalies = async () => {
    if (!selectedFarmId) return;
    setBusy(true);
    setError('');
    try {
      const res = await apiClient.post('/ai/anomalies/scan', { farm_id: Number(selectedFarmId) });
      const data = res.data.data;
      setSuccess(`Anomaly scan complete on ${data.farm_name}: ${data.new_flags_created} new statistical flag(s).`);
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to scan farm anomalies.'));
    } finally {
      setBusy(false);
    }
  };

  const handleResolveAnomaly = async (anomalyId) => {
    setBusy(true);
    setError('');
    try {
      await apiClient.post(`/ai/anomalies/${anomalyId}/status`, { status: 'resolved' });
      setSuccess('Anomaly flag marked resolved.');
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to resolve anomaly flag.'));
    } finally {
      setBusy(false);
    }
  };

  const handleCreateOutbreak = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      const created = await diseaseIntelApi.createOutbreak({
        ...alertForm,
        farm_id: selectedFarmId ? Number(selectedFarmId) : null,
        confirmed_cases_count: Number(alertForm.confirmed_cases_count),
      });
      setSuccess(`Outbreak alert recorded (${created.disease_name}, Risk: ${created.epidemic_risk_score}/100).`);
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to create disease outbreak alert.'));
    } finally {
      setBusy(false);
    }
  };

  const handleGenerateProtocol = async (e) => {
    e.preventDefault();
    if (!selectedFarmId) return;
    setBusy(true);
    setError('');
    try {
      const created = await diseaseIntelApi.generateProtocol({
        farm_id: Number(selectedFarmId),
        crop_name: protoForm.crop_name,
        target_disease: protoForm.target_disease,
      });
      setSuccess(`FRAC anti-resistance schedule generated (${created.frac_codes_used.join(' → ')}).`);
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to generate preventive spray protocol.'));
    } finally {
      setBusy(false);
    }
  };

  const handleAdvanceStep = async (protocolId) => {
    setBusy(true);
    setError('');
    try {
      await diseaseIntelApi.advanceStep(protocolId);
      setSuccess('Spray cycle step marked completed.');
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to update spray protocol progress.'));
    } finally {
      setBusy(false);
    }
  };

  if (loading && outbreaks.length === 0 && farms.length === 0) {
    return <LoadingState message="Loading Disease Outbreak Radar & FRAC Planner..." />;
  }

  const activeAlerts = outbreaks.filter((o) => o.status === 'active').length;
  const criticalAlerts = outbreaks.filter((o) => o.severity_tier === 'critical').length;
  const activeProtocols = protocols.filter((p) => p.status !== 'completed').length;

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Crop Disease Intelligence & Outbreak Radar</h1>
          <p className="muted">
            Aggregate district leaf disease clusters, score epidemic risk with weather humidity, and enforce non-repeating FRAC fungicide rotation.
          </p>
        </div>
        <div className="header-actions">
          <select
            className="select-inline"
            value={selectedFarmId}
            onChange={(e) => setSelectedFarmId(e.target.value)}
            aria-label="Select farm for outbreak scan"
          >
            {farms.map((f) => (
              <option key={f.id} value={f.id}>
                {f.name} ({f.district})
              </option>
            ))}
          </select>
          <button
            type="button"
            className="btn btn-primary"
            onClick={handleScanDistrict}
            disabled={busy || !selectedFarmId}
          >
            <Radar size={16} /> Scan District Outbreaks
          </button>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      <div className="stats-grid">
        <StatCard title="Tracked Outbreaks" value={outbreaks.length} icon={Bug} />
        <StatCard title="Active Regional Alerts" value={activeAlerts} icon={ShieldAlert} />
        <StatCard title="Critical Epidemic Tier" value={criticalAlerts} icon={Radar} />
        <StatCard title="Active FRAC Protocols" value={activeProtocols} icon={CheckCircle2} />
      </div>

      <div className="tabs-bar">
        <button
          type="button"
          className={`tab-btn ${activeTab === 'radar' ? 'active' : ''}`}
          onClick={() => setActiveTab('radar')}
        >
          Outbreak Radar ({outbreaks.length})
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'protocols' ? 'active' : ''}`}
          onClick={() => setActiveTab('protocols')}
        >
          FRAC Spray Protocols ({protocols.length})
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'anomalies' ? 'active' : ''}`}
          onClick={() => setActiveTab('anomalies')}
        >
          Agronomic Anomaly Radar ({anomalies.filter((a) => a.status === 'open').length})
        </button>
      </div>

      {activeTab === 'radar' && (
        <div className="split-grid">
          <form className="card" onSubmit={handleCreateOutbreak}>
            <h3>Report Field Outbreak Cluster</h3>
            <div className="form-grid">
              <label>
                District *
                <input
                  required
                  value={alertForm.district}
                  onChange={(e) => setAlertForm({ ...alertForm, district: e.target.value })}
                />
              </label>
              <label>
                State *
                <input
                  required
                  value={alertForm.state}
                  onChange={(e) => setAlertForm({ ...alertForm, state: e.target.value })}
                />
              </label>
              <label>
                Crop *
                <input
                  required
                  value={alertForm.crop_name}
                  onChange={(e) => setAlertForm({ ...alertForm, crop_name: e.target.value })}
                />
              </label>
              <label>
                Disease *
                <input
                  required
                  value={alertForm.disease_name}
                  onChange={(e) => setAlertForm({ ...alertForm, disease_name: e.target.value })}
                />
              </label>
              <label>
                Confirmed Cases
                <input
                  type="number"
                  min="1"
                  value={alertForm.confirmed_cases_count}
                  onChange={(e) => setAlertForm({ ...alertForm, confirmed_cases_count: e.target.value })}
                />
              </label>
            </div>
            <div className="form-actions">
              <button type="submit" className="btn btn-primary" disabled={busy}>
                Publish Alert & Score Risk
              </button>
            </div>
          </form>

          <div className="card">
            <h3>Active Regional Epidemic Signals</h3>
            {outbreaks.length === 0 ? (
              <p className="muted">No outbreak clusters detected.</p>
            ) : (
              <div className="list-stack">
                {outbreaks.map((o) => (
                  <div key={o.id} className="list-item">
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <strong>
                        {o.disease_name} ({o.crop_name}) — {o.district}
                      </strong>
                      <StatusBadge
                        status={o.severity_tier}
                        label={`${o.severity_tier} · ${o.epidemic_risk_score}/100`}
                      />
                    </div>
                    <p className="muted-sm">{o.advisory_summary}</p>
                    <span className="muted-sm">
                      Cases: {o.confirmed_cases_count} · Weather Factor: {o.weather_risk_factor}x
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {activeTab === 'protocols' && (
        <div className="split-grid">
          <form className="card" onSubmit={handleGenerateProtocol}>
            <h3>Generate Non-Repeating FRAC Spray Calendar</h3>
            <div className="form-grid">
              <label>
                Crop *
                <input
                  required
                  value={protoForm.crop_name}
                  onChange={(e) => setProtoForm({ ...protoForm, crop_name: e.target.value })}
                />
              </label>
              <label>
                Target Disease *
                <select
                  value={protoForm.target_disease}
                  onChange={(e) => setProtoForm({ ...protoForm, target_disease: e.target.value })}
                >
                  <option value="Late Blight">Late Blight</option>
                  <option value="Early Blight">Early Blight</option>
                  <option value="Powdery Mildew">Powdery Mildew</option>
                  <option value="Leaf Rust">Leaf Rust</option>
                </select>
              </label>
            </div>
            <div className="form-actions">
              <button type="submit" className="btn btn-primary" disabled={busy || !selectedFarmId}>
                <Sparkles size={15} /> Build FRAC Rotation Schedule
              </button>
            </div>
          </form>

          <div className="card">
            <h3>Preventive Spray Protocols</h3>
            <div className="list-stack">
              {protocols.map((pr) => (
                <div key={pr.id} className="list-item">
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <strong>{pr.protocol_name}</strong>
                    <StatusBadge
                      status={pr.status}
                      label={`${pr.completed_steps_count}/${pr.total_steps_count} Done`}
                    />
                  </div>
                  <p className="muted-sm">
                    FRAC Sequence: <code>{(pr.frac_codes_used || []).join(' → ')}</code> · Spray Window:{' '}
                    <StatusBadge status={pr.spray_window_status} />
                  </p>
                  <ul className="muted-sm" style={{ paddingLeft: '1.2rem', marginTop: '0.35rem' }}>
                    {(pr.application_steps || []).map((step) => (
                      <li key={step.step}>
                        Day +{step.scheduled_day_offset}: {step.agent} [{step.frac_code}] — {step.dose}{' '}
                        {step.completed ? '✓' : ''}
                      </li>
                    ))}
                  </ul>
                  {pr.status !== 'completed' && (
                    <button
                      type="button"
                      className="btn btn-secondary"
                      style={{ marginTop: '0.5rem' }}
                      onClick={() => handleAdvanceStep(pr.id)}
                    >
                      Mark Next Spray Completed
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {activeTab === 'anomalies' && (
        <div className="card">
          <div className="page-header" style={{ marginBottom: '0.75rem' }}>
            <div>
              <h3>Multivariate Z-Score &amp; IQR Anomaly Radar</h3>
              <p className="muted-sm">
                Scans farm soil salinity/nitrogen tests, irrigation volumes, and leaf lesion percentages for statistical
                outliers.
              </p>
            </div>
            <button
              type="button"
              className="btn btn-primary"
              onClick={handleScanAnomalies}
              disabled={busy || !selectedFarmId}
            >
              Scan Farm Anomalies
            </button>
          </div>
          {anomalies.length === 0 ? (
            <p className="muted">No statistical anomalies flagged yet.</p>
          ) : (
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Domain</th>
                    <th>Metric</th>
                    <th>Observed vs Baseline</th>
                    <th>Z-Score</th>
                    <th>Severity</th>
                    <th>Status</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {anomalies.map((flag) => (
                    <tr key={flag.id}>
                      <td className="capitalize">{flag.domain}</td>
                      <td>
                        <strong>{flag.metric_name}</strong>
                        <div className="muted-sm">{flag.summary}</div>
                      </td>
                      <td>
                        {flag.observed_value} vs {flag.baseline_mean}
                      </td>
                      <td>{flag.z_score}σ</td>
                      <td>
                        <StatusBadge
                          status={flag.severity === 'critical' ? 'failed' : flag.severity === 'high' ? 'warning' : 'preparing'}
                          label={flag.severity}
                        />
                      </td>
                      <td>
                        <StatusBadge status={flag.status === 'resolved' ? 'active' : 'warning'} label={flag.status} />
                      </td>
                      <td>
                        {flag.status !== 'resolved' && (
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm"
                            onClick={() => handleResolveAnomaly(flag.id)}
                          >
                            Resolve
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
