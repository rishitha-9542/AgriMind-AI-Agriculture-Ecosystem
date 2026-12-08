import { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, Layers, Repeat, Sliders, Sparkles } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { aiRotationApi } from '../../api/aiRotation';
import {
  ErrorAlert,
  LoadingState,
  StatCard,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

const CROP_OPTIONS = [
  'Rice',
  'Wheat',
  'Maize',
  'Chickpea',
  'Lentil',
  'Mungbean',
  'Soybean',
  'Groundnut',
  'Mustard',
  'Cotton',
  'Tomato',
  'Onion',
];

export default function CropRotationPage() {
  const { loading: authLoading } = useAuth();
  const [activeTab, setActiveTab] = useState('planner');
  const [plots, setPlots] = useState([]);
  const [plans, setPlans] = useState([]);

  const [selectedPlotId, setSelectedPlotId] = useState('');
  const [planName, setPlanName] = useState('3-Season Sustainable Rotation');
  const [crops, setCrops] = useState(['Rice', 'Chickpea', 'Mungbean']);
  const [seasonLabels, setSeasonLabels] = useState(['Kharif', 'Rabi', 'Zaid']);
  const [recommendation, setRecommendation] = useState(null);

  const [simForm, setSimForm] = useState({
    crop_name: 'Wheat',
    area_acres: 3.0,
    rainfall_deviation_pct: 0,
    input_cost_inflation_pct: 5,
    market_price_shift_pct: 0,
  });
  const [simResult, setSimResult] = useState(null);
  const [yieldForecasts, setYieldForecasts] = useState([]);
  const [yieldForm, setYieldForm] = useState({ crop_name: 'Wheat', irrigated: true });
  const [latestForecast, setLatestForecast] = useState(null);

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [plotsRes, plansRes, forecastsRes] = await Promise.all([
        apiClient.get('/plots', { params: { per_page: 50 } }).then((r) => r.data.data.items || []),
        aiRotationApi.listPlans(),
        apiClient
          .get('/ai/yield-forecasts')
          .then((r) => r.data.data.items || [])
          .catch(() => []),
      ]);
      setPlots(plotsRes);
      setPlans(plansRes || []);
      setYieldForecasts(forecastsRes || []);
      if (forecastsRes?.length > 0 && !latestForecast) {
        setLatestForecast(forecastsRes[0]);
      }
      if (plotsRes.length > 0 && !selectedPlotId) {
        setSelectedPlotId(String(plotsRes[0].id));
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load Crop Rotation & Yield Planner.'));
    } finally {
      setLoading(false);
    }
  }, [selectedPlotId]);

  useEffect(() => {
    if (!authLoading) {
      loadWorkspace();
    }
  }, [authLoading]);

  const handleSuggestSequence = async () => {
    if (!selectedPlotId) return;
    setBusy(true);
    setError('');
    try {
      const rec = await aiRotationApi.recommendSequence(selectedPlotId);
      setRecommendation(rec);
      if (rec.seasons?.length >= 2) {
        setCrops(rec.seasons.map((s) => s.crop_name));
        setSeasonLabels(rec.seasons.map((s) => s.season_label));
      }
      setSuccess(
        `AI Agronomic Sequence computed (Compatibility ${rec.rotation_score}/100, N Credit +${rec.nitrogen_credit_kg_ha} kg/ha).`
      );
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to generate rotation recommendation.'));
    } finally {
      setBusy(false);
    }
  };

  const handleSavePlan = async (e) => {
    e.preventDefault();
    if (!selectedPlotId) return;
    setBusy(true);
    setError('');
    setSuccess('');
    try {
      const saved = await aiRotationApi.createPlan({
        plot_id: Number(selectedPlotId),
        plan_name: planName,
        crops,
        season_labels: seasonLabels,
      });
      setSuccess(`Rotation plan '${saved.plan_name}' saved (Score: ${saved.rotation_score}/100).`);
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to save rotation plan.'));
    } finally {
      setBusy(false);
    }
  };

  const handleActivatePlan = async (planId) => {
    setBusy(true);
    setError('');
    try {
      const updated = await aiRotationApi.activatePlan(planId, true);
      setSuccess(`Plan '${updated.plan_name}' activated and Season 1 crop synced to plot history.`);
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to activate rotation plan.'));
    } finally {
      setBusy(false);
    }
  };

  const handleRunSimulation = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      const res = await aiRotationApi.simulateYield({
        crop_name: simForm.crop_name,
        area_acres: Number(simForm.area_acres),
        rainfall_deviation_pct: Number(simForm.rainfall_deviation_pct),
        input_cost_inflation_pct: Number(simForm.input_cost_inflation_pct),
        market_price_shift_pct: Number(simForm.market_price_shift_pct),
      });
      setSimResult(res);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to run yield sensitivity simulation.'));
    } finally {
      setBusy(false);
    }
  };

  const handleGenerateYieldForecast = async (e) => {
    e.preventDefault();
    if (!selectedPlotId) return;
    setBusy(true);
    setError('');
    try {
      const res = await apiClient.post('/ai/yield-forecasts', {
        plot_id: Number(selectedPlotId),
        crop_name: yieldForm.crop_name,
        irrigated: yieldForm.irrigated,
      });
      const forecast = res.data.data;
      setLatestForecast(forecast);
      setYieldForecasts((prev) => [forecast, ...prev.filter((f) => f.id !== forecast.id)]);
      setSuccess(
        `Quantile yield forecast ready for ${forecast.crop_name}: P50 ${forecast.p50_kg_per_acre} kg/acre.`
      );
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to generate quantile yield forecast.'));
    } finally {
      setBusy(false);
    }
  };

  if (loading && plots.length === 0) {
    return <LoadingState message="Loading AI Multi-Season Rotation Planner..." />;
  }

  const activePlansCount = plans.filter((p) => p.status === 'active').length;
  const avgScore =
    plans.length > 0
      ? (plans.reduce((acc, p) => acc + Number(p.rotation_score || 0), 0) / plans.length).toFixed(1)
      : '—';
  const totalMargin = plans.reduce((acc, p) => acc + Number(p.projected_net_margin || 0), 0);

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>AI Crop Rotation & Yield Intelligence</h1>
          <p className="muted">
            Optimize botanical family breaks, legume nitrogen carryover credits, and multi-scenario yield margins.
          </p>
        </div>
        <div className="header-actions">
          <button type="button" className="btn btn-primary" onClick={handleSuggestSequence} disabled={busy || !selectedPlotId}>
            <Sparkles size={16} /> Suggest Optimal Sequence
          </button>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      <div className="stats-grid">
        <StatCard title="Saved Plans" value={plans.length} icon={Layers} />
        <StatCard title="Active Rotations" value={activePlansCount} icon={CheckCircle2} />
        <StatCard title="Mean Compatibility" value={`${avgScore}/100`} icon={Repeat} />
        <StatCard title="Projected Total Margin" value={`₹${totalMargin.toLocaleString()}`} icon={Sliders} />
      </div>

      <div className="tabs-bar">
        <button
          type="button"
          className={`tab-btn ${activeTab === 'planner' ? 'active' : ''}`}
          onClick={() => setActiveTab('planner')}
        >
          Rotation Sequence Builder
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'simulator' ? 'active' : ''}`}
          onClick={() => setActiveTab('simulator')}
        >
          Yield & Price Sensitivity Simulator
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'yield' ? 'active' : ''}`}
          onClick={() => setActiveTab('yield')}
        >
          Quantile Yield Forecast (P10/P50/P90)
        </button>
      </div>

      {activeTab === 'planner' && (
        <div className="split-grid">
          <form className="card" onSubmit={handleSavePlan}>
            <h3>Build 3-Season Plan from Soil Baseline</h3>
            <div className="form-grid">
              <label>
                Plot *
                <select
                  required
                  value={selectedPlotId}
                  onChange={(e) => setSelectedPlotId(e.target.value)}
                  aria-label="Target plot for rotation"
                >
                  <option value="">Select plot</option>
                  {plots.map((pl) => (
                    <option key={pl.id} value={pl.id}>
                      {pl.name} ({pl.area_acres} ac · {pl.soil_type})
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Plan Name *
                <input required value={planName} onChange={(e) => setPlanName(e.target.value)} />
              </label>
              {crops.map((crop, idx) => (
                <label key={idx}>
                  {seasonLabels[idx] || `Season ${idx + 1}`} Crop
                  <select
                    value={crop}
                    onChange={(e) => {
                      const next = [...crops];
                      next[idx] = e.target.value;
                      setCrops(next);
                    }}
                  >
                    {CROP_OPTIONS.map((opt) => (
                      <option key={opt} value={opt}>
                        {opt}
                      </option>
                    ))}
                  </select>
                </label>
              ))}
            </div>
            <div className="form-actions">
              <button type="submit" className="btn btn-primary" disabled={busy || !selectedPlotId}>
                Evaluate & Save Plan
              </button>
            </div>

            {recommendation && (
              <div className="list-item" style={{ marginTop: '1rem', background: '#f8fbf9' }}>
                <strong>
                  Recommended Score: {recommendation.rotation_score}/100 · Legume N Credit: +
                  {recommendation.nitrogen_credit_kg_ha} kg/ha
                </strong>
                <p className="muted-sm">{(recommendation.rationale || []).join(' ')}</p>
              </div>
            )}
          </form>

          <div className="card">
            <h3>Saved Rotation Plans</h3>
            {plans.length === 0 ? (
              <p className="muted">No saved rotation plans yet. Use Suggest or Save to evaluate your plot.</p>
            ) : (
              <div className="list-stack">
                {plans.map((p) => (
                  <div key={p.id} className="list-item">
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <strong>
                        {p.plan_name} — {p.plot_name}
                      </strong>
                      <StatusBadge status={p.status} label={`${p.status} (${p.rotation_score}/100)`} />
                    </div>
                    <p className="muted-sm">
                      Sequence: {(p.seasons || []).map((s) => `${s.season_label}: ${s.crop_name}`).join(' → ')}
                    </p>
                    <p className="muted-sm">
                      Net Margin: ₹{Number(p.projected_net_margin || 0).toLocaleString()} · N Credit: +
                      {p.nitrogen_credit_kg_ha} kg/ha
                    </p>
                    {p.status !== 'active' && (
                      <button
                        type="button"
                        className="btn btn-secondary"
                        style={{ marginTop: '0.4rem' }}
                        onClick={() => handleActivatePlan(p.id)}
                      >
                        Activate & Apply Season 1 to Plot
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {activeTab === 'simulator' && (
        <div className="split-grid">
          <form className="card" onSubmit={handleRunSimulation}>
            <h3>Stress-Test Crop Yield & Price Shocks</h3>
            <div className="form-grid">
              <label>
                Crop
                <select value={simForm.crop_name} onChange={(e) => setSimForm({ ...simForm, crop_name: e.target.value })}>
                  {CROP_OPTIONS.map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Area (Acres)
                <input
                  type="number"
                  step="0.5"
                  min="0.2"
                  value={simForm.area_acres}
                  onChange={(e) => setSimForm({ ...simForm, area_acres: e.target.value })}
                />
              </label>
              <label>
                Rainfall Anomaly (%)
                <input
                  type="number"
                  value={simForm.rainfall_deviation_pct}
                  onChange={(e) => setSimForm({ ...simForm, rainfall_deviation_pct: e.target.value })}
                />
              </label>
              <label>
                Input Cost Inflation (%)
                <input
                  type="number"
                  value={simForm.input_cost_inflation_pct}
                  onChange={(e) => setSimForm({ ...simForm, input_cost_inflation_pct: e.target.value })}
                />
              </label>
              <label>
                Market Price Shift (%)
                <input
                  type="number"
                  value={simForm.market_price_shift_pct}
                  onChange={(e) => setSimForm({ ...simForm, market_price_shift_pct: e.target.value })}
                />
              </label>
            </div>
            <div className="form-actions">
              <button type="submit" className="btn btn-primary" disabled={busy}>
                Run Sensitivity Simulation
              </button>
            </div>
          </form>

          <div className="card">
            <h3>Scenario Comparison</h3>
            {!simResult ? (
              <p className="muted">Configure shocks and run simulation to inspect Drought, Base, and Monsoon margins.</p>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Scenario</th>
                      <th>Yield (t/ha)</th>
                      <th>Output (t)</th>
                      <th>Revenue</th>
                      <th>Margin</th>
                    </tr>
                  </thead>
                  <tbody>
                    {simResult.scenarios.map((row) => (
                      <tr key={row.scenario}>
                        <td>
                          <strong>{row.scenario}</strong>
                        </td>
                        <td>{row.expected_yield_t_ha}</td>
                        <td>{row.total_tonnes}</td>
                        <td>₹{Number(row.projected_revenue).toLocaleString()}</td>
                        <td>₹{Number(row.projected_margin).toLocaleString()}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {activeTab === 'yield' && (
        <div className="split-grid">
          <form className="card" onSubmit={handleGenerateYieldForecast}>
            <h3>Multi-Factor Crop Yield Forecast (P10 / P50 / P90)</h3>
            <p className="muted">
              Combines latest plot soil nutrients, 30-day GDD &amp; rainfall window, and active disease outbreak penalties.
            </p>
            <div className="form-grid">
              <label>
                Plot *
                <select
                  required
                  value={selectedPlotId}
                  onChange={(e) => setSelectedPlotId(e.target.value)}
                >
                  <option value="">Select plot</option>
                  {plots.map((pl) => (
                    <option key={pl.id} value={pl.id}>
                      {pl.name} ({pl.area_acres} acres)
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Target Crop *
                <select
                  value={yieldForm.crop_name}
                  onChange={(e) => setYieldForm({ ...yieldForm, crop_name: e.target.value })}
                >
                  {CROP_OPTIONS.map((crop) => (
                    <option key={crop} value={crop}>
                      {crop}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Irrigation Mode
                <select
                  value={yieldForm.irrigated ? 'yes' : 'no'}
                  onChange={(e) => setYieldForm({ ...yieldForm, irrigated: e.target.value === 'yes' })}
                >
                  <option value="yes">Irrigated</option>
                  <option value="no">Rainfed</option>
                </select>
              </label>
            </div>
            <button type="submit" className="btn btn-primary" disabled={busy || !selectedPlotId}>
              {busy ? 'Forecasting...' : 'Generate P10/P50/P90 Forecast'}
            </button>
          </form>

          <div className="card">
            <h3>Yield Quantile Band &amp; Risk Drivers</h3>
            {!latestForecast ? (
              <p className="muted">Run a forecast to view P10 downside, P50 expected, and P90 upside yield.</p>
            ) : (
              <>
                <div className="stats-grid" style={{ marginBottom: '0.75rem' }}>
                  <div className="card" style={{ padding: '0.75rem' }}>
                    <div className="muted">P10 Conservative</div>
                    <strong>{latestForecast.p10_kg_per_acre} kg/ac</strong>
                  </div>
                  <div className="card" style={{ padding: '0.75rem' }}>
                    <div className="muted">P50 Expected</div>
                    <strong>{latestForecast.p50_kg_per_acre} kg/ac</strong>
                  </div>
                  <div className="card" style={{ padding: '0.75rem' }}>
                    <div className="muted">P90 Upside</div>
                    <strong>{latestForecast.p90_kg_per_acre} kg/ac</strong>
                  </div>
                </div>
                <p className="muted">
                  Expected harvest: <strong>{latestForecast.p50_total_kg} kg</strong> | Est. P50 value:{' '}
                  <strong>₹{Number(latestForecast.estimated_revenue_inr_p50).toLocaleString()}</strong> | Band ±
                  {latestForecast.uncertainty_band_pct}%
                </p>
                {latestForecast.factors?.yield_gap_advice?.length > 0 && (
                  <ul>
                    {latestForecast.factors.yield_gap_advice.map((tip, i) => (
                      <li key={i}>{tip}</li>
                    ))}
                  </ul>
                )}
              </>
            )}

            {yieldForecasts.length > 0 && (
              <div className="table-wrap" style={{ marginTop: '0.75rem' }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Plot</th>
                      <th>Crop</th>
                      <th>P10 / P50 / P90 (kg/ac)</th>
                      <th>Revenue (₹)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {yieldForecasts.slice(0, 6).map((f) => (
                      <tr key={f.id}>
                        <td>{f.plot_name || f.plot_id}</td>
                        <td>{f.crop_name}</td>
                        <td>
                          {f.p10_kg_per_acre} / <strong>{f.p50_kg_per_acre}</strong> / {f.p90_kg_per_acre}
                        </td>
                        <td>₹{Number(f.estimated_revenue_inr_p50).toLocaleString()}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
