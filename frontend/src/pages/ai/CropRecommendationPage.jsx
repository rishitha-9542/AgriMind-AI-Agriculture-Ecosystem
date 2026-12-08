import { useCallback, useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, Sprout } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import {
  ErrorAlert,
  LoadingState,
  PaginationBar,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

const INITIAL_INPUTS = {
  nitrogen: '90',
  phosphorus: '42',
  potassium: '43',
  ph: '6.5',
  temperature_c: '24.5',
  humidity_pct: '80',
  rainfall_mm: '200',
  farm_id: '',
  plot_id: '',
};

export default function CropRecommendationPage() {
  const { loading: authLoading, hasPermission } = useAuth();
  const [modelStatus, setModelStatus] = useState(null);
  const [farms, setFarms] = useState([]);
  const [plots, setPlots] = useState([]);
  const [form, setForm] = useState(INITIAL_INPUTS);
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState({ items: [], pagination: null });
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [fbRating, setFbRating] = useState(5);
  const [fbStatus, setFbStatus] = useState('adopted');
  const [fbCrop, setFbCrop] = useState('');
  const [fbSaving, setFbSaving] = useState(false);
  const [accuracySummary, setAccuracySummary] = useState(null);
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
      setModelStatus(statusRes.data.data.crop_recommendation);
      setFarms(farmsRes.data.data.items || []);
      setPlots(plotsRes.data.data.items || []);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load AI Crop Advisor.'));
    } finally {
      setLoading(false);
    }
  }, []);

  const loadHistory = useCallback(async (targetPage) => {
    try {
      const res = await apiClient.get('/ai/crop-recommendations', {
        params: { page: targetPage, per_page: 10 },
      });
      setHistory(res.data.data);
      const sumRes = await apiClient.get('/ai/feedback/accuracy-summary').catch(() => null);
      if (sumRes?.data?.data) {
        setAccuracySummary(sumRes.data.data);
      }
    } catch {
      // Handled gracefully if history permission unavailable
    }
  }, []);

  useEffect(() => {
    if (!authLoading) {
      loadInitial();
      loadHistory(page);
    }
  }, [authLoading, loadInitial, loadHistory, page]);

  const filteredPlots = form.farm_id
    ? plots.filter((p) => String(p.farm_id) === String(form.farm_id))
    : plots;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setSubmitting(true);
    try {
      const res = await apiClient.post('/ai/crop-recommend', {
        nitrogen: Number(form.nitrogen),
        phosphorus: Number(form.phosphorus),
        potassium: Number(form.potassium),
        ph: Number(form.ph),
        temperature_c: Number(form.temperature_c),
        humidity_pct: Number(form.humidity_pct),
        rainfall_mm: Number(form.rainfall_mm),
        farm_id: form.farm_id ? Number(form.farm_id) : null,
        plot_id: form.plot_id ? Number(form.plot_id) : null,
      });
      setResult(res.data.data);
      setSuccess(`Recommended crop: ${res.data.data.recommended_crop}`);
      loadHistory(1);
      setPage(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Prediction failed.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleLoadExplanation = async (recId) => {
    setError('');
    try {
      const res = await apiClient.get(`/ai/crop-recommendations/${recId}/explain`);
      const exp = res.data?.data;
      if (exp) {
        setResult((prev) => ({
          ...(prev || {}),
          id: exp.recommendation_id,
          recommended_crop: exp.recommended_crop,
          confidence_score: exp.confidence_score,
          model_version: exp.model_version,
          explanation: exp.explanation,
          top_candidates: prev?.top_candidates || [{ crop: exp.recommended_crop, confidence: exp.confidence_score }],
        }));
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load feature explanation.'));
    }
  };

  const handleSubmitFeedback = async (e) => {
    e.preventDefault();
    if (!result?.id) return;
    setFbSaving(true);
    setError('');
    try {
      await apiClient.post('/ai/feedback', {
        recommendation_id: result.id,
        rating_1_to_5: Number(fbRating),
        adoption_status: fbStatus,
        actual_crop_grown: fbCrop || undefined,
      });
      setSuccess('Outcome feedback recorded. Thank you for calibrating AgriMind accuracy.');
      setFbCrop('');
      loadHistory(page);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to save recommendation feedback.'));
    } finally {
      setFbSaving(false);
    }
  };

  if (loading) return <LoadingState message="Loading AI Crop Advisor..." />;

  const modelReady = Boolean(modelStatus?.ready);

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>AI Crop Recommendation & Soil Analysis</h1>
          <p className="muted">
            Predict suitable crops from NPK nutrients, soil pH, and local climate parameters using the local Scikit-learn
            model.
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
              <strong>Local Model Not Trained (MODEL_NOT_TRAINED):</strong> {modelStatus?.message} Place your CSV at{' '}
              <code>ml/datasets/raw/crop_recommendation.csv</code> and run{' '}
              <code>python ml/training/train_crop_model.py</code>.
            </div>
          </div>
        </div>
      )}

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      <div className="two-col-grid">
        <section className="card">
          <h2>Soil & Environmental Inputs</h2>
          <form onSubmit={handleSubmit} className="form-grid">
            <label className="form-field">
              <span>Nitrogen (N, kg/ha) *</span>
              <input
                type="number"
                step="0.1"
                min="0"
                max="500"
                value={form.nitrogen}
                onChange={(e) => setForm({ ...form, nitrogen: e.target.value })}
                required
              />
            </label>
            <label className="form-field">
              <span>Phosphorus (P, kg/ha) *</span>
              <input
                type="number"
                step="0.1"
                min="0"
                max="500"
                value={form.phosphorus}
                onChange={(e) => setForm({ ...form, phosphorus: e.target.value })}
                required
              />
            </label>
            <label className="form-field">
              <span>Potassium (K, kg/ha) *</span>
              <input
                type="number"
                step="0.1"
                min="0"
                max="500"
                value={form.potassium}
                onChange={(e) => setForm({ ...form, potassium: e.target.value })}
                required
              />
            </label>
            <label className="form-field">
              <span>Soil pH (0–14) *</span>
              <input
                type="number"
                step="0.1"
                min="0"
                max="14"
                value={form.ph}
                onChange={(e) => setForm({ ...form, ph: e.target.value })}
                required
              />
            </label>
            <label className="form-field">
              <span>Temperature (°C) *</span>
              <input
                type="number"
                step="0.1"
                min="-20"
                max="65"
                value={form.temperature_c}
                onChange={(e) => setForm({ ...form, temperature_c: e.target.value })}
                required
              />
            </label>
            <label className="form-field">
              <span>Humidity (%) *</span>
              <input
                type="number"
                step="0.1"
                min="0"
                max="100"
                value={form.humidity_pct}
                onChange={(e) => setForm({ ...form, humidity_pct: e.target.value })}
                required
              />
            </label>
            <label className="form-field">
              <span>Rainfall (mm) *</span>
              <input
                type="number"
                step="0.1"
                min="0"
                max="5000"
                value={form.rainfall_mm}
                onChange={(e) => setForm({ ...form, rainfall_mm: e.target.value })}
                required
              />
            </label>
            <label className="form-field">
              <span>Link Farm (Optional)</span>
              <select
                value={form.farm_id}
                onChange={(e) => setForm({ ...form, farm_id: e.target.value, plot_id: '' })}
              >
                <option value="">None</option>
                {farms.map((f) => (
                  <option key={f.id} value={String(f.id)}>
                    {f.name}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field form-span-2">
              <span>Link Plot (Optional)</span>
              <select value={form.plot_id} onChange={(e) => setForm({ ...form, plot_id: e.target.value })}>
                <option value="">None</option>
                {filteredPlots.map((p) => (
                  <option key={p.id} value={String(p.id)}>
                    {p.name} ({p.plot_code})
                  </option>
                ))}
              </select>
            </label>
            <div className="form-span-2">
              <button type="submit" className="btn btn-primary btn-full" disabled={!canPredict || submitting || !modelReady}>
                <Sprout size={16} /> {submitting ? 'Analyzing...' : 'Predict Suitable Crop'}
              </button>
            </div>
          </form>
        </section>

        <section className="card">
          <h2>Recommendation & Soil Diagnostics</h2>
          {!result ? (
            <p className="muted">
              Submit soil and climate readings to view top crop suitability predictions and nutrient diagnostics.
            </p>
          ) : (
            <div className="page-stack">
              <div className="ai-result-highlight">
                <div>
                  <span className="muted-sm">Top Recommended Crop</span>
                  <h3 className="capitalize">{result.recommended_crop}</h3>
                </div>
                <div className="ai-confidence-pill">
                  {(result.confidence_score * 100).toFixed(1)}% confidence • <code>{result.model_version}</code>
                </div>
              </div>

              <div>
                <strong>Top Suitability Candidates</strong>
                <div className="candidates-list">
                  {(result.top_candidates || []).map((cand) => (
                    <div key={cand.crop} className="candidate-row">
                      <span className="capitalize">{cand.crop}</span>
                      <div className="progress-track">
                        <div className="progress-fill" style={{ width: `${Math.round(cand.confidence * 100)}%` }} />
                      </div>
                      <span>{(cand.confidence * 100).toFixed(1)}%</span>
                    </div>
                  ))}
                </div>
              </div>

              <div>
                <strong>Soil & Environmental Analysis</strong>
                <p className="muted-sm">{result.soil_analysis?.fertility_summary}</p>
                <div className="table-wrap">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Parameter</th>
                        <th>Value</th>
                        <th>Status</th>
                        <th>Agronomy Note</th>
                      </tr>
                    </thead>
                    <tbody>
                      {Object.entries(result.soil_analysis?.parameters || {}).map(([key, item]) => (
                        <tr key={key}>
                          <td className="capitalize">{key.replace('_', ' ')}</td>
                          <td>
                            {item.value} {item.unit}
                          </td>
                          <td>
                            <StatusBadge
                              status={item.status === 'optimal' ? 'active' : 'preparing'}
                              label={item.status}
                            />
                          </td>
                          <td className="muted-sm">{item.note}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {(result.explanation || result.soil_analysis?.explanation) && (
                <div>
                  <strong>Explainable Feature Drivers</strong>
                  <p className="muted-sm">
                    {(result.explanation || result.soil_analysis?.explanation).summary}
                  </p>
                  <div className="table-wrap">
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>Feature</th>
                          <th>Model Weight</th>
                          <th>Alignment</th>
                          <th>Direction</th>
                          <th>Adjustment Guidance</th>
                        </tr>
                      </thead>
                      <tbody>
                        {((result.explanation || result.soil_analysis?.explanation).feature_contributions || []).map((c) => (
                          <tr key={c.feature}>
                            <td className="capitalize">{c.feature.replace('_', ' ')}</td>
                            <td>{c.model_importance_pct}%</td>
                            <td>{c.alignment_score_pct}%</td>
                            <td>
                              <StatusBadge
                                status={c.impact_direction === 'positive' ? 'optimal' : 'warning'}
                                label={c.impact_direction}
                              />
                            </td>
                            <td className="muted-sm">{c.guidance}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              {result.id && canPredict && (
                <form className="card" style={{ padding: '0.75rem', marginTop: '0.75rem' }} onSubmit={handleSubmitFeedback}>
                  <strong>Outcome Feedback Loop</strong>
                  {accuracySummary && accuracySummary.total_feedback > 0 && (
                    <p className="muted-sm">
                      Verified feedback: {accuracySummary.total_feedback} | Avg rating: {accuracySummary.avg_rating}/5 | Adoption:{' '}
                      {accuracySummary.adoption_rate_pct}%
                    </p>
                  )}
                  <div className="form-row-2" style={{ marginTop: '0.5rem' }}>
                    <label>
                      Rating
                      <select value={fbRating} onChange={(e) => setFbRating(Number(e.target.value))}>
                        {[5, 4, 3, 2, 1].map((n) => (
                          <option key={n} value={n}>
                            {n} / 5
                          </option>
                        ))}
                      </select>
                    </label>
                    <label>
                      Adoption
                      <select value={fbStatus} onChange={(e) => setFbStatus(e.target.value)}>
                        <option value="adopted">Adopted</option>
                        <option value="partially_adopted">Partially Adopted</option>
                        <option value="skipped">Skipped</option>
                        <option value="inaccurate">Inaccurate</option>
                      </select>
                    </label>
                  </div>
                  <div className="form-row-2" style={{ marginTop: '0.5rem', alignItems: 'end' }}>
                    <label>
                      Actual Crop Grown
                      <input
                        type="text"
                        placeholder={result.recommended_crop}
                        value={fbCrop}
                        onChange={(e) => setFbCrop(e.target.value)}
                      />
                    </label>
                    <button type="submit" className="btn btn-secondary btn-sm" disabled={fbSaving}>
                      {fbSaving ? 'Saving...' : 'Submit Feedback'}
                    </button>
                  </div>
                </form>
              )}
            </div>
          )}
        </section>
      </div>

      <section className="card">
        <h2>Recommendation History</h2>
        {history.items.length === 0 ? (
          <p className="muted">No crop recommendations recorded yet.</p>
        ) : (
          <>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Recommended Crop</th>
                    <th>Confidence</th>
                    <th>NPK / pH</th>
                    <th>Climate</th>
                    <th>Farm / Plot</th>
                    <th>Model</th>
                    <th>Date</th>
                    <th>Explain</th>
                  </tr>
                </thead>
                <tbody>
                  {history.items.map((item) => (
                    <tr key={item.id}>
                      <td className="capitalize">
                        <strong>{item.recommended_crop}</strong>
                      </td>
                      <td>{(item.confidence_score * 100).toFixed(1)}%</td>
                      <td className="muted-sm">
                        N:{item.inputs.nitrogen} P:{item.inputs.phosphorus} K:{item.inputs.potassium} | pH:{item.inputs.ph}
                      </td>
                      <td className="muted-sm">
                        {item.inputs.temperature_c}°C, {item.inputs.humidity_pct}%, {item.inputs.rainfall_mm}mm
                      </td>
                      <td className="muted-sm">
                        {item.farm_name || '—'} {item.plot_name ? `/ ${item.plot_name}` : ''}
                      </td>
                      <td>
                        <code>{item.model_version}</code>
                      </td>
                      <td className="muted-sm">{new Date(item.created_at).toLocaleString()}</td>
                      <td>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => handleLoadExplanation(item.id)}
                        >
                          Explain
                        </button>
                      </td>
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
