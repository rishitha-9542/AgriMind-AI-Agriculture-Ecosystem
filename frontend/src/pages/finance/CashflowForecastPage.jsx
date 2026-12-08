import { useCallback, useEffect, useMemo, useState } from 'react';
import { AlertTriangle, BarChart2, ShieldCheck, Sliders, TrendingUp, Wallet } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { financeForecastApi } from '../../api/financeForecast';
import {
  ErrorAlert,
  LoadingState,
  StatCard,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

function CashBalanceSvgChart({ series }) {
  const layout = useMemo(() => {
    if (!series || series.length === 0) return null;
    const vals = series.map((s) => Number(s.closing_balance || 0));
    const minVal = Math.min(0, ...vals);
    const maxVal = Math.max(1000, ...vals);
    const range = Math.max(1, maxVal - minVal);
    const width = 500;
    const height = 160;
    const pad = 20;

    const coords = series.map((s, idx) => {
      const x = series.length === 1 ? width / 2 : pad + (idx / (series.length - 1)) * (width - pad * 2);
      const y = height - pad - ((Number(s.closing_balance) - minVal) / range) * (height - pad * 2);
      return { x, y, month: s.month, val: s.closing_balance };
    });
    const zeroY = height - pad - ((0 - minVal) / range) * (height - pad * 2);
    return {
      width,
      height,
      zeroY,
      polyline: coords.map((c) => `${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(' '),
      coords,
    };
  }, [series]);

  if (!layout) {
    return <p className="muted-sm">Generate a cashflow forecast to visualize closing balance trajectory.</p>;
  }

  return (
    <svg
      viewBox={`0 0 ${layout.width} ${layout.height}`}
      style={{ width: '100%', maxHeight: 180, background: '#f8fbf9', borderRadius: 8 }}
      role="img"
      aria-label="Monthly projected closing cash balance"
    >
      <line
        x1="15"
        y1={layout.zeroY}
        x2={layout.width - 15}
        y2={layout.zeroY}
        stroke="#b42318"
        strokeDasharray="4 4"
        strokeWidth="1.2"
      />
      <polyline fill="none" stroke="#2d6a4f" strokeWidth="2.5" points={layout.polyline} />
      {layout.coords.map((c, idx) => (
        <circle key={idx} cx={c.x} cy={c.y} r="4" fill={c.val < 0 ? '#b42318' : '#2d6a4f'}>
          <title>{`${c.month}: ₹${Number(c.val).toLocaleString()}`}</title>
        </circle>
      ))}
    </svg>
  );
}

export default function CashflowForecastPage() {
  const { loading: authLoading, hasPermission } = useAuth();
  const canManage = hasPermission('finance:manage');

  const [farms, setFarms] = useState([]);
  const [selectedFarmId, setSelectedFarmId] = useState('');
  const [forecasts, setForecasts] = useState([]);
  const [activeForecast, setActiveForecast] = useState(null);

  const [genForm, setGenForm] = useState({
    forecast_name: 'Rabi Working Capital Forecast',
    start_month: '2026-12',
    horizon_months: 6,
    opening_cash_balance: 75000,
    include_active_loans: true,
    include_rotation_plans: true,
  });

  const [scenForm, setScenForm] = useState({
    scenario_name: 'Monsoon Deficit & Input Surge',
    yield_shock_pct: -18,
    price_shock_pct: -8,
    input_cost_shock_pct: 12,
  });
  const [hedgePlans, setHedgePlans] = useState([]);
  const [hedgeForm, setHedgeForm] = useState({
    crop_name: 'Soybean',
    hedge_ratio_pct: 60,
    forward_lock_price_per_kg: 52,
    expected_spot_price_per_kg: 54,
    spot_volatility_pct: 18,
  });

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [farmsRes, fcRes] = await Promise.all([
        apiClient.get('/farms', { params: { per_page: 50 } }).then((r) => r.data.data.items || []),
        financeForecastApi.listForecasts(selectedFarmId ? { farm_id: selectedFarmId } : {}),
      ]);
      setFarms(farmsRes);
      setForecasts(fcRes || []);
      if (farmsRes.length > 0 && !selectedFarmId) {
        setSelectedFarmId(String(farmsRes[0].id));
      }
      if (fcRes?.length) {
        setActiveForecast((prev) => fcRes.find((f) => f.id === prev?.id) || fcRes[0]);
      } else {
        setActiveForecast(null);
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load Cashflow Forecast Planner.'));
    } finally {
      setLoading(false);
    }
  }, [selectedFarmId]);

  useEffect(() => {
    if (!authLoading) {
      loadWorkspace();
    }
  }, [authLoading, selectedFarmId]);

  useEffect(() => {
    if (!activeForecast?.id) {
      setHedgePlans([]);
      return;
    }
    Promise.resolve(financeForecastApi.listHedgePlans?.(activeForecast.id))
      .then((rows) => setHedgePlans(Array.isArray(rows) ? rows : []))
      .catch(() => setHedgePlans([]));
  }, [activeForecast?.id]);

  const handleRunHedgePlan = async (e) => {
    e.preventDefault();
    if (!activeForecast) return;
    setBusy(true);
    setError('');
    setSuccess('');
    try {
      const plan = await financeForecastApi.createHedgePlan(activeForecast.id, {
        crop_name: hedgeForm.crop_name,
        hedge_ratio_pct: Number(hedgeForm.hedge_ratio_pct),
        forward_lock_price_per_kg: Number(hedgeForm.forward_lock_price_per_kg),
        expected_spot_price_per_kg: Number(hedgeForm.expected_spot_price_per_kg),
        spot_volatility_pct: Number(hedgeForm.spot_volatility_pct),
      });
      setHedgePlans((prev) => [plan, ...prev]);
      setSuccess(
        `VaR-95% Hedge Plan ${plan.plan_code}: Downside protection gain ₹${Number(plan.downside_protection_gain).toLocaleString()}.`
      );
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to simulate VaR-95% hedge plan.'));
    } finally {
      setBusy(false);
    }
  };

  const handleGenerate = async (e) => {
    e.preventDefault();
    if (!selectedFarmId) return;
    setBusy(true);
    setError('');
    setSuccess('');
    try {
      const created = await financeForecastApi.generateForecast({
        farm_id: Number(selectedFarmId),
        forecast_name: genForm.forecast_name,
        start_month: genForm.start_month,
        horizon_months: Number(genForm.horizon_months),
        opening_cash_balance: Number(genForm.opening_cash_balance),
        include_active_loans: genForm.include_active_loans,
        include_rotation_plans: genForm.include_rotation_plans,
      });
      setActiveForecast(created);
      setSuccess(`Cashflow forecast '${created.forecast_name}' generated (Risk: ${created.risk_grade}).`);
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to generate cashflow forecast.'));
    } finally {
      setBusy(false);
    }
  };

  const handleRunScenario = async (e) => {
    e.preventDefault();
    if (!activeForecast) return;
    setBusy(true);
    setError('');
    setSuccess('');
    try {
      const scen = await financeForecastApi.runScenario(activeForecast.id, {
        scenario_name: scenForm.scenario_name,
        yield_shock_pct: Number(scenForm.yield_shock_pct),
        price_shock_pct: Number(scenForm.price_shock_pct),
        input_cost_shock_pct: Number(scenForm.input_cost_shock_pct),
      });
      setSuccess(
        `Stress scenario '${scen.scenario_name}' evaluated (DSCR=${scen.debt_service_coverage_ratio}x, Min Cash=₹${Number(scen.min_cash_balance).toLocaleString()}).`
      );
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to run liquidity stress scenario.'));
    } finally {
      setBusy(false);
    }
  };

  if (loading && forecasts.length === 0 && farms.length === 0) {
    return <LoadingState message="Loading Cashflow Forecasting & Liquidity Stress Console..." />;
  }

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Farm Cashflow Forecasting & Stress Planner</h1>
          <p className="muted">
            Project multi-month working capital using live loan EMIs, crop rotation budgets, and market shock scenarios.
          </p>
        </div>
        <div className="header-actions">
          <select
            className="select-inline"
            value={selectedFarmId}
            onChange={(e) => setSelectedFarmId(e.target.value)}
            aria-label="Filter forecasts by farm"
          >
            {farms.map((f) => (
              <option key={f.id} value={f.id}>
                {f.name}
              </option>
            ))}
          </select>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      <div className="stats-grid">
        <StatCard title="Saved Forecasts" value={forecasts.length} icon={BarChart2} />
        <StatCard
          title="Baseline Net Cashflow"
          value={`₹${Number(activeForecast?.baseline_net_cashflow ?? 0).toLocaleString()}`}
          icon={TrendingUp}
        />
        <StatCard
          title="Lowest Projected Cash"
          value={`₹${Number(activeForecast?.lowest_projected_balance ?? 0).toLocaleString()}`}
          icon={Wallet}
        />
        <StatCard
          title="Liquidity Gap Months"
          value={activeForecast?.liquidity_gap_months ?? 0}
          icon={activeForecast?.risk_grade === 'healthy' ? ShieldCheck : AlertTriangle}
        />
      </div>

      <div className="split-grid">
        {canManage && (
          <form className="card" onSubmit={handleGenerate}>
            <h3>Build Working Capital Forecast</h3>
            <div className="form-grid">
              <label>
                Forecast Name *
                <input
                  required
                  value={genForm.forecast_name}
                  onChange={(e) => setGenForm({ ...genForm, forecast_name: e.target.value })}
                />
              </label>
              <label>
                Start Month (YYYY-MM)
                <input
                  required
                  value={genForm.start_month}
                  onChange={(e) => setGenForm({ ...genForm, start_month: e.target.value })}
                />
              </label>
              <label>
                Horizon (Months)
                <select
                  value={genForm.horizon_months}
                  onChange={(e) => setGenForm({ ...genForm, horizon_months: e.target.value })}
                >
                  <option value="3">3 Months</option>
                  <option value="6">6 Months</option>
                  <option value="9">9 Months</option>
                  <option value="12">12 Months</option>
                </select>
              </label>
              <label>
                Opening Cash Balance (₹)
                <input
                  type="number"
                  value={genForm.opening_cash_balance}
                  onChange={(e) => setGenForm({ ...genForm, opening_cash_balance: e.target.value })}
                />
              </label>
            </div>
            <div className="form-actions">
              <button type="submit" className="btn btn-primary" disabled={busy || !selectedFarmId}>
                Generate Cashflow Forecast
              </button>
            </div>
          </form>
        )}

        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h3>{activeForecast ? activeForecast.forecast_name : 'Forecast Projection'}</h3>
            {activeForecast && <StatusBadge status={activeForecast.risk_grade} />}
          </div>
          <CashBalanceSvgChart series={activeForecast?.monthly_projections || []} />

          {activeForecast && (
            <div className="table-wrap" style={{ marginTop: '0.8rem' }}>
              <table>
                <thead>
                  <tr>
                    <th>Month</th>
                    <th>Inflow</th>
                    <th>Opex</th>
                    <th>Loan EMI</th>
                    <th>Closing Cash</th>
                  </tr>
                </thead>
                <tbody>
                  {(activeForecast.monthly_projections || []).map((row) => (
                    <tr key={row.month}>
                      <td>{row.month}</td>
                      <td>₹{Number(row.projected_inflow).toLocaleString()}</td>
                      <td>₹{Number(row.operating_outflow).toLocaleString()}</td>
                      <td>₹{Number(row.loan_emi_outflow).toLocaleString()}</td>
                      <td>
                        <strong>₹{Number(row.closing_balance).toLocaleString()}</strong>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>

      {activeForecast && (
        <div className="split-grid" style={{ marginTop: '1rem' }}>
          {canManage && (
            <form className="card" onSubmit={handleRunScenario}>
              <h3>
                <Sliders size={17} /> Run Liquidity Stress Scenario
              </h3>
              <div className="form-grid">
                <label>
                  Scenario Name *
                  <input
                    required
                    value={scenForm.scenario_name}
                    onChange={(e) => setScenForm({ ...scenForm, scenario_name: e.target.value })}
                  />
                </label>
                <label>
                  Yield Shock (%)
                  <input
                    type="number"
                    value={scenForm.yield_shock_pct}
                    onChange={(e) => setScenForm({ ...scenForm, yield_shock_pct: e.target.value })}
                  />
                </label>
                <label>
                  Market Price Shock (%)
                  <input
                    type="number"
                    value={scenForm.price_shock_pct}
                    onChange={(e) => setScenForm({ ...scenForm, price_shock_pct: e.target.value })}
                  />
                </label>
                <label>
                  Input Cost Inflation (%)
                  <input
                    type="number"
                    value={scenForm.input_cost_shock_pct}
                    onChange={(e) => setScenForm({ ...scenForm, input_cost_shock_pct: e.target.value })}
                  />
                </label>
              </div>
              <div className="form-actions">
                <button type="submit" className="btn btn-secondary" disabled={busy}>
                  Evaluate Shock Scenario
                </button>
              </div>
            </form>
          )}

          <div className="card">
            <h3>Stress Test Scenarios</h3>
            {(activeForecast.scenarios || []).length === 0 ? (
              <p className="muted">No stress tests run yet for this forecast.</p>
            ) : (
              <div className="list-stack">
                {activeForecast.scenarios.map((s) => (
                  <div key={s.id} className="list-item">
                    <strong>{s.scenario_name}</strong> · DSCR: <code>{s.debt_service_coverage_ratio}x</code>
                    <div className="muted-sm">
                      Yield {s.yield_shock_pct}% · Price {s.price_shock_pct}% · Cost {s.input_cost_shock_pct}% → Ending: ₹
                      {Number(s.projected_ending_balance).toLocaleString()} (Min Cash: ₹
                      {Number(s.min_cash_balance).toLocaleString()})
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {activeForecast && (
        <div className="split-grid" style={{ marginTop: '1rem' }}>
          {canManage && (
            <form className="card" onSubmit={handleRunHedgePlan}>
              <h3>Spot vs Forward VaR-95% Hedge Simulator</h3>
              <div className="form-grid">
                <label>
                  Crop *
                  <input
                    required
                    value={hedgeForm.crop_name}
                    onChange={(e) => setHedgeForm({ ...hedgeForm, crop_name: e.target.value })}
                  />
                </label>
                <label>
                  Hedge Ratio (%)
                  <input
                    type="number"
                    min="0"
                    max="100"
                    value={hedgeForm.hedge_ratio_pct}
                    onChange={(e) => setHedgeForm({ ...hedgeForm, hedge_ratio_pct: e.target.value })}
                  />
                </label>
                <label>
                  Forward Lock Price (₹/kg)
                  <input
                    type="number"
                    step="0.5"
                    value={hedgeForm.forward_lock_price_per_kg}
                    onChange={(e) => setHedgeForm({ ...hedgeForm, forward_lock_price_per_kg: e.target.value })}
                  />
                </label>
                <label>
                  Expected Spot Price (₹/kg)
                  <input
                    type="number"
                    step="0.5"
                    value={hedgeForm.expected_spot_price_per_kg}
                    onChange={(e) => setHedgeForm({ ...hedgeForm, expected_spot_price_per_kg: e.target.value })}
                  />
                </label>
                <label>
                  Spot Volatility (%)
                  <input
                    type="number"
                    step="0.5"
                    value={hedgeForm.spot_volatility_pct}
                    onChange={(e) => setHedgeForm({ ...hedgeForm, spot_volatility_pct: e.target.value })}
                  />
                </label>
              </div>
              <div className="form-actions">
                <button type="submit" className="btn btn-primary" disabled={busy}>
                  Simulate VaR-95% Hedge
                </button>
              </div>
            </form>
          )}

          <div className="card">
            <h3>Saved Hedge Protection Plans ({hedgePlans.length})</h3>
            {hedgePlans.length === 0 ? (
              <p className="muted">No VaR-95% forward hedge plans simulated yet.</p>
            ) : (
              <div className="list-stack">
                {hedgePlans.map((hp) => (
                  <div key={hp.id} className="list-item">
                    <strong>
                      <code>{hp.plan_code}</code> · {hp.crop_name} ({hp.hedge_ratio_pct}% Hedged)
                    </strong>
                    <div className="muted-sm">
                      Unhedged VaR-95: ₹{Number(hp.unhedged_var95_floor).toLocaleString()} → Hedged Floor: ₹
                      {Number(hp.hedged_var95_floor).toLocaleString()} · Protection Gain: +₹
                      {Number(hp.downside_protection_gain).toLocaleString()} ({hp.recommended_action})
                    </div>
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
