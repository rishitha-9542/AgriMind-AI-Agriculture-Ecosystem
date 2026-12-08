import { useCallback, useEffect, useState } from 'react';
import { RefreshCw } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { ErrorAlert, LoadingState, StatusBadge, SuccessAlert } from '../../components/common/UiComponents';

export default function AiModelsPage() {
  const [statusMap, setStatusMap] = useState({});
  const [models, setModels] = useState([]);
  const [monitoring, setMonitoring] = useState({ snapshots: [], rollback_candidates: {} });
  const [driftReports, setDriftReports] = useState([]);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadRegistry = useCallback(async () => {
    setLoading(true);
    try {
      const [statusRes, modelsRes, monRes, driftRes] = await Promise.all([
        apiClient.get('/ai/models/status'),
        apiClient.get('/ai/models'),
        apiClient.get('/ai/models/monitoring').catch(() => ({ data: { data: { snapshots: [], rollback_candidates: {} } } })),
        Promise.resolve(apiClient.get('/ai/models/drift-reports')).catch(() => ({ data: { data: { items: [] } } })),
      ]);
      setStatusMap(statusRes.data.data || {});
      setModels(modelsRes.data.data || []);
      setMonitoring(monRes.data?.data || { snapshots: [], rollback_candidates: {} });
      setDriftReports(driftRes?.data?.data?.items || []);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load AI model registry.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadRegistry();
  }, [loadRegistry]);

  const handleSync = async () => {
    setError('');
    setSuccess('');
    setSyncing(true);
    try {
      const res = await apiClient.post('/ai/models/sync');
      const count = res.data.data.registered?.length || 0;
      setSuccess(`Synced ${count} local model artifact(s) from ml/models/.`);
      loadRegistry();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSyncing(false);
    }
  };

  const handleActivate = async (model) => {
    setError('');
    setSuccess('');
    try {
      await apiClient.patch(`/ai/models/${model.id}/activate`);
      setSuccess(`Activated ${model.task_type} ${model.version}.`);
      loadRegistry();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleCaptureSnapshot = async (model) => {
    setError('');
    setSuccess('');
    try {
      const res = await apiClient.post(`/ai/models/${model.id}/health-snapshot`, {});
      const snap = res.data?.data;
      setSuccess(`Snapshot captured for ${model.version}: ${snap?.health_status} (${snap?.predictions_total} predictions).`);
      loadRegistry();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleRollback = async (taskType) => {
    setError('');
    setSuccess('');
    try {
      const res = await apiClient.post('/ai/models/rollback', { task_type: taskType });
      setSuccess(`Rolled back ${taskType} to ${res.data?.data?.version}.`);
      loadRegistry();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleRunDriftCheck = async (model) => {
    setError('');
    setSuccess('');
    try {
      const res = await apiClient.post(`/ai/models/${model.id}/drift-check`, {});
      const rep = res.data?.data;
      setSuccess(`Drift evaluation for ${model.version}: ${rep?.drift_status} (PSI: ${rep?.overall_psi}).`);
      loadRegistry();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  if (loading) return <LoadingState message="Loading local AI model registry..." />;

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Local AI Model Registry</h1>
          <p className="muted">Inspect local Scikit-learn and TensorFlow model versions, metrics, and active bindings.</p>
        </div>
        <button type="button" className="btn btn-primary" onClick={handleSync} disabled={syncing}>
          <RefreshCw size={16} /> {syncing ? 'Syncing...' : 'Sync Local Models'}
        </button>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      <div className="two-col-grid">
        {Object.entries(statusMap).map(([task, info]) => (
          <section key={task} className="card">
            <div className="card-header">
              <h2 className="capitalize">{task.replace('_', ' ')}</h2>
              <StatusBadge status={info.ready ? 'active' : 'preparing'} label={info.status} />
            </div>
            <p className="muted-sm">{info.message}</p>
            {info.active_model && (
              <div className="muted-sm" style={{ marginTop: '0.5rem' }}>
                Active: <code>{info.active_model.version}</code> ({info.active_model.algorithm})
              </div>
            )}
          </section>
        ))}
      </div>

      <section className="card">
        <h2>Registered Local Versions</h2>
        {models.length === 0 ? (
          <p className="muted">
            No models registered yet. Train a model under <code>ml/training/</code> and click &ldquo;Sync Local
            Models&rdquo;.
          </p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Task</th>
                  <th>Version</th>
                  <th>Algorithm</th>
                  <th>Accuracy / F1</th>
                  <th>Artifact</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {models.map((m) => (
                  <tr key={m.id}>
                    <td className="capitalize">{m.task_type.replace('_', ' ')}</td>
                    <td>
                      <code>{m.version}</code>
                    </td>
                    <td>{m.algorithm}</td>
                    <td className="muted-sm">
                      Acc: {m.metrics?.accuracy ?? '—'} | F1: {m.metrics?.f1_macro ?? '—'}
                    </td>
                    <td>
                      <StatusBadge status={m.artifact_exists ? 'active' : 'failed'} label={m.artifact_exists ? 'Present' : 'Missing'} />
                    </td>
                    <td>
                      <StatusBadge status={m.is_active ? 'active' : 'inactive'} label={m.is_active ? 'Active' : 'Standby'} />
                    </td>
                    <td>
                      <div className="btn-row">
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          disabled={m.is_active || !m.artifact_exists}
                          onClick={() => handleActivate(m)}
                        >
                          Activate
                        </button>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => handleCaptureSnapshot(m)}
                        >
                          Snapshot Health
                        </button>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => handleRunDriftCheck(m)}
                        >
                          Check Drift
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="card">
        <div className="card-header">
          <h2>Production Health Snapshots & Rollback</h2>
          <div className="btn-row">
            {Object.entries(monitoring.rollback_candidates || {}).map(([taskType, list]) =>
              list.length > 0 ? (
                <button
                  key={taskType}
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => handleRollback(taskType)}
                >
                  Rollback {taskType.replace('_', ' ')}
                </button>
              ) : null
            )}
          </div>
        </div>
        {(monitoring.snapshots || []).length === 0 ? (
          <p className="muted">No health snapshots captured yet.</p>
        ) : (
          <div className="list-stack">
            {monitoring.snapshots.map((s) => (
              <div key={s.id} className="list-row-card">
                <div className="list-row-main">
                  <div className="btn-row">
                    <StatusBadge
                      status={s.health_status === 'healthy' ? 'optimal' : s.health_status === 'degraded' ? 'critical' : 'info'}
                      label={s.health_status}
                    />
                    <strong>
                      {s.task_type} <code>{s.model_version}</code>
                    </strong>
                  </div>
                  <p className="muted-sm">
                    Traffic: {s.predictions_total} • Avg Conf: {(s.avg_confidence * 100).toFixed(1)}% • Low Conf Rate:{' '}
                    {s.low_confidence_rate_pct}%
                  </p>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="card">
        <div className="card-header">
          <h2>Feature &amp; Prediction Drift (PSI)</h2>
        </div>
        {driftReports.length === 0 ? (
          <p className="muted">No drift evaluations recorded yet.</p>
        ) : (
          <div className="list-stack">
            {driftReports.map((d) => (
              <div key={d.id} className="list-row-card">
                <div className="list-row-main">
                  <div className="btn-row">
                    <StatusBadge
                      status={d.drift_status === 'stable' ? 'optimal' : d.drift_status === 'significant_drift' ? 'critical' : 'warning'}
                      label={d.drift_status}
                    />
                    <strong>
                      {d.task_type} <code>{d.model_version}</code>
                    </strong>
                    {d.retraining_recommended && <StatusBadge status="warning" label="Retrain Advised" />}
                  </div>
                  <p className="muted-sm">
                    Samples: {d.sample_size} • Overall PSI: {d.overall_psi} • Avg Confidence:{' '}
                    {(d.avg_confidence * 100).toFixed(1)}%
                  </p>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
