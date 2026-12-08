import { useCallback, useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, ScanSearch, Upload } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import {
  ErrorAlert,
  LoadingState,
  PaginationBar,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

export default function DiseaseDetectionPage() {
  const { loading: authLoading, hasPermission } = useAuth();
  const [modelStatus, setModelStatus] = useState(null);
  const [farms, setFarms] = useState([]);
  const [plots, setPlots] = useState([]);
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState('');
  const [farmId, setFarmId] = useState('');
  const [plotId, setPlotId] = useState('');
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState({ items: [], pagination: null });
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [fbRating, setFbRating] = useState(5);
  const [fbStatus, setFbStatus] = useState('adopted');
  const [fbNotes, setFbNotes] = useState('');
  const [fbSaving, setFbSaving] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const canPredict = hasPermission('ai:predict');

  const loadInitial = useCallback(async () => {
    setLoading(true);
    try {
      const [statusRes, farmsRes, plotsRes] = await Promise.all([
        apiClient.get('/ai/models/status'),
        apiClient.get('/farms', { params: { page: 1, per_page: 50 } }),
        apiClient.get('/plots', { params: { page: 1, per_page: 100 } }),
      ]);
      setModelStatus(statusRes.data.data.disease_detection);
      setFarms(farmsRes.data.data.items || []);
      setPlots(plotsRes.data.data.items || []);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load Disease Scanner.'));
    } finally {
      setLoading(false);
    }
  }, []);

  const loadHistory = useCallback(async (targetPage) => {
    try {
      const res = await apiClient.get('/ai/disease-detections', {
        params: { page: targetPage, per_page: 10 },
      });
      setHistory(res.data.data);
    } catch {
      // Handled gracefully
    }
  }, []);

  useEffect(() => {
    if (!authLoading) {
      loadInitial();
      loadHistory(page);
    }
  }, [authLoading, loadInitial, loadHistory, page]);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
    setError('');
  };

  const filteredPlots = farmId ? plots.filter((p) => String(p.farm_id) === String(farmId)) : plots;

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      setError('Please select a leaf image to scan.');
      return;
    }
    setError('');
    setSuccess('');
    setSubmitting(true);
    try {
      const formData = new FormData();
      formData.append('image', selectedFile);
      if (farmId) formData.append('farm_id', farmId);
      if (plotId) formData.append('plot_id', plotId);

      const res = await apiClient.post('/ai/disease-detect', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setResult(res.data.data);
      setSuccess(`Scan complete: ${res.data.data.predicted_disease}`);
      loadHistory(1);
      setPage(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Disease scan failed.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmitDiseaseFeedback = async (e) => {
    e.preventDefault();
    if (!result?.id) return;
    setFbSaving(true);
    setError('');
    try {
      await apiClient.post('/ai/feedback', {
        detection_id: result.id,
        rating_1_to_5: Number(fbRating),
        adoption_status: fbStatus,
        outcome_notes: fbNotes || undefined,
      });
      setSuccess('Treatment outcome feedback logged.');
      setFbNotes('');
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to submit scan feedback.'));
    } finally {
      setFbSaving(false);
    }
  };

  if (loading) return <LoadingState message="Loading Disease Scanner..." />;

  const modelReady = Boolean(modelStatus?.ready);

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>AI Crop Disease Detection</h1>
          <p className="muted">
            Upload a leaf image for local TensorFlow CNN classification, OpenCV lesion severity assessment, and treatment
            guidance.
          </p>
        </div>
        {modelReady ? (
          <span className="badge badge-success">
            <CheckCircle2 size={14} /> Model Ready ({modelStatus.active_model?.version})
          </span>
        ) : (
          <span className="badge badge-warning">Model Not Trained</span>
        )}
      </div>

      {!modelReady && (
        <div className="alert alert-info" role="status">
          <div className="title-inline">
            <AlertTriangle size={18} />
            <div>
              <strong>Local CNN Not Trained (MODEL_NOT_TRAINED):</strong> {modelStatus?.message} Place labeled folders under{' '}
              <code>ml/datasets/raw/plant_disease/</code> and run <code>python ml/training/train_disease_model.py</code>.
            </div>
          </div>
        </div>
      )}

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      <div className="two-col-grid">
        <section className="card">
          <h2>Upload Leaf Sample</h2>
          <form onSubmit={handleSubmit} className="form-stack">
            <label className="upload-dropzone">
              <Upload size={24} />
              <span>{selectedFile ? selectedFile.name : 'Choose JPG, PNG, or WEBP leaf image'}</span>
              <input type="file" accept="image/png,image/jpeg,image/webp" hidden onChange={handleFileChange} />
            </label>

            {previewUrl && (
              <div className="leaf-preview-box">
                <img src={previewUrl} alt="Selected leaf preview" className="leaf-preview-img" />
              </div>
            )}

            <div className="form-grid">
              <label className="form-field">
                <span>Link Farm (Optional)</span>
                <select value={farmId} onChange={(e) => { setFarmId(e.target.value); setPlotId(''); }}>
                  <option value="">None</option>
                  {farms.map((f) => (
                    <option key={f.id} value={String(f.id)}>
                      {f.name}
                    </option>
                  ))}
                </select>
              </label>

              <label className="form-field">
                <span>Link Plot (Optional)</span>
                <select value={plotId} onChange={(e) => setPlotId(e.target.value)}>
                  <option value="">None</option>
                  {filteredPlots.map((p) => (
                    <option key={p.id} value={String(p.id)}>
                      {p.name} ({p.plot_code})
                    </option>
                  ))}
                </select>
              </label>
            </div>

            <button type="submit" className="btn btn-primary btn-full" disabled={!canPredict || submitting || !modelReady}>
              <ScanSearch size={16} /> {submitting ? 'Scanning Leaf...' : 'Analyze Leaf Disease'}
            </button>
          </form>
        </section>

        <section className="card">
          <h2>Diagnosis, Severity & Treatment</h2>
          {!result ? (
            <p className="muted">Upload a leaf photo to inspect disease classification, severity, and treatment advice.</p>
          ) : (
            <div className="page-stack">
              <div className="ai-result-highlight">
                <div>
                  <span className="muted-sm">{result.crop_name || 'Leaf Diagnosis'}</span>
                  <h3>{result.treatment_advice?.disease_display_name || result.predicted_disease}</h3>
                </div>
                <div className="title-inline">
                  <StatusBadge
                    status={
                      result.severity_level === 'healthy'
                        ? 'active'
                        : result.severity_level === 'severe'
                        ? 'failed'
                        : 'preparing'
                    }
                    label={`Severity: ${result.severity_level}`}
                  />
                  <span>{(result.confidence_score * 100).toFixed(1)}%</span>
                </div>
              </div>

              <div className="detail-grid-3">
                <div>
                  <span className="muted-sm">Affected Leaf Area</span>
                  <strong>{result.affected_area_pct}%</strong>
                </div>
                <div>
                  <span className="muted-sm">Image Quality</span>
                  <strong>
                    {result.image_quality?.width}×{result.image_quality?.height}px
                    {result.image_quality?.is_blurry ? ' (Blurry)' : ' (Sharp)'}
                  </strong>
                </div>
                <div>
                  <span className="muted-sm">Model Version</span>
                  <strong>
                    <code>{result.model_version}</code>
                  </strong>
                </div>
              </div>

              {(result.confidence_report || result.treatment_advice?.confidence_report) && (() => {
                const cal = result.confidence_report || result.treatment_advice?.confidence_report;
                return (
                  <div className="card-inset">
                    <div className="btn-row" style={{ justifyContent: 'space-between' }}>
                      <strong>Confidence Calibration Telemetry</strong>
                      <StatusBadge
                        status={cal.confidence_tier === 'high' ? 'optimal' : cal.review_recommended ? 'warning' : 'info'}
                        label={cal.confidence_tier}
                      />
                    </div>
                    <p className="muted-sm">
                      Margin vs runner-up: <strong>{(cal.runner_up_margin * 100).toFixed(1)}%</strong> • Entropy:{' '}
                      <strong>{cal.normalized_entropy}</strong>
                      {cal.differential_diagnosis
                        ? ` • Differential: ${cal.differential_diagnosis.disease} (${(
                            cal.differential_diagnosis.confidence * 100
                          ).toFixed(1)}%)`
                        : ''}
                    </p>
                    {cal.review_recommended && cal.review_reasons?.length > 0 && (
                      <ul className="advice-list">
                        {cal.review_reasons.map((r) => (
                          <li key={r}>{r}</li>
                        ))}
                      </ul>
                    )}
                  </div>
                );
              })()}

              <div>
                <strong>Top Predictions</strong>
                <div className="candidates-list">
                  {(result.top_predictions || []).map((cand) => (
                    <div key={cand.disease} className="candidate-row">
                      <span>{cand.disease}</span>
                      <div className="progress-track">
                        <div className="progress-fill" style={{ width: `${Math.round(cand.confidence * 100)}%` }} />
                      </div>
                      <span>{(cand.confidence * 100).toFixed(1)}%</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="advice-box">
                <div>
                  <strong>Symptoms</strong>
                  <p className="muted-sm">{result.treatment_advice?.symptoms}</p>
                </div>
                <div>
                  <strong>Organic Treatment</strong>
                  <ul className="advice-list">
                    {(result.treatment_advice?.organic_treatment || []).map((step) => (
                      <li key={step}>{step}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <strong>Chemical / Agronomic Control</strong>
                  <ul className="advice-list">
                    {(result.treatment_advice?.chemical_treatment || []).map((step) => (
                      <li key={step}>{step}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <strong>Prevention</strong>
                  <ul className="advice-list">
                    {(result.treatment_advice?.prevention || []).map((step) => (
                      <li key={step}>{step}</li>
                    ))}
                  </ul>
                </div>
              </div>

              {result.id && canPredict && (
                <form className="card" style={{ padding: '0.75rem', marginTop: '0.75rem' }} onSubmit={handleSubmitDiseaseFeedback}>
                  <strong>Treatment Outcome Feedback</strong>
                  <div className="form-row-2" style={{ marginTop: '0.5rem' }}>
                    <label>
                      Diagnosis Rating
                      <select value={fbRating} onChange={(e) => setFbRating(Number(e.target.value))}>
                        {[5, 4, 3, 2, 1].map((n) => (
                          <option key={n} value={n}>
                            {n} / 5
                          </option>
                        ))}
                      </select>
                    </label>
                    <label>
                      Action Taken
                      <select value={fbStatus} onChange={(e) => setFbStatus(e.target.value)}>
                        <option value="adopted">Treatment Applied</option>
                        <option value="partially_adopted">Partial Action</option>
                        <option value="skipped">Skipped</option>
                        <option value="inaccurate">Misdiagnosis</option>
                      </select>
                    </label>
                  </div>
                  <div className="form-row-2" style={{ marginTop: '0.5rem', alignItems: 'end' }}>
                    <label>
                      Recovery Notes
                      <input
                        type="text"
                        placeholder="e.g. Symptoms cleared in 7 days"
                        value={fbNotes}
                        onChange={(e) => setFbNotes(e.target.value)}
                      />
                    </label>
                    <button type="submit" className="btn btn-secondary btn-sm" disabled={fbSaving}>
                      {fbSaving ? 'Saving...' : 'Submit Scan Feedback'}
                    </button>
                  </div>
                </form>
              )}
            </div>
          )}
        </section>
      </div>

      <section className="card">
        <h2>Detection History</h2>
        {history.items.length === 0 ? (
          <p className="muted">No leaf scans recorded yet.</p>
        ) : (
          <>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Sample</th>
                    <th>Predicted Disease</th>
                    <th>Confidence</th>
                    <th>Severity</th>
                    <th>Affected Area</th>
                    <th>Model</th>
                    <th>Date</th>
                  </tr>
                </thead>
                <tbody>
                  {history.items.map((item) => (
                    <tr key={item.id}>
                      <td>
                        <img src={item.image_url} alt={item.predicted_disease} className="leaf-thumb" />
                      </td>
                      <td>
                        <strong>{item.predicted_disease}</strong>
                        <div className="muted-sm">{item.farm_name || 'Standalone scan'}</div>
                      </td>
                      <td>{(item.confidence_score * 100).toFixed(1)}%</td>
                      <td>
                        <StatusBadge
                          status={
                            item.severity_level === 'healthy'
                              ? 'active'
                              : item.severity_level === 'severe'
                              ? 'failed'
                              : 'preparing'
                          }
                          label={item.severity_level}
                        />
                      </td>
                      <td>{item.affected_area_pct}%</td>
                      <td>
                        <code>{item.model_version}</code>
                      </td>
                      <td className="muted-sm">{new Date(item.created_at).toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <PaginationBar pagination={history.pagination} onPageChange={setPage} />
          </>
        )}
      </section>
    </div>
  );
}
