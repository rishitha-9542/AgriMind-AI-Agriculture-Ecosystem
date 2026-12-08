import { useCallback, useEffect, useState } from 'react';
import { Calculator, CalendarClock, Droplets, Pause, Play, Plus, Check } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import {
  ErrorAlert,
  LoadingState,
  PaginationBar,
  StatCard,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

const INITIAL_CALC = {
  plot_id: '',
  crop_name: 'wheat',
  growth_stage: 'mid_season',
  area_acres: '2.5',
  irrigation_method: 'Drip',
  temp_min_c: '19',
  temp_max_c: '33',
  humidity_pct: '55',
  rainfall_mm_day: '0',
};

const INITIAL_SCHEDULE = {
  plot_id: '',
  title: '',
  crop_name: '',
  irrigation_method: 'Drip',
  frequency: 'every_3_days',
  start_date: new Date().toISOString().slice(0, 10),
  preferred_time: '06:00',
  duration_minutes: '45',
  planned_liters: '3500',
};

const INITIAL_LOG = {
  plot_id: '',
  irrigated_date: new Date().toISOString().slice(0, 10),
  water_source: 'borewell',
  irrigation_method: 'Drip',
  volume_liters: '2500',
  duration_minutes: '60',
  moisture_before_pct: '24',
  moisture_after_pct: '39',
};

const INITIAL_BUDGET = {
  farm_id: '',
  water_source: 'borewell',
  period_type: 'monthly',
  period_start: new Date().toISOString().slice(0, 8) + '01',
  period_end: new Date().toISOString().slice(0, 8) + '28',
  allocated_liters: '50000',
  alert_threshold_pct: '80',
};

export default function IrrigationManagementPage() {
  const { loading: authLoading, hasPermission } = useAuth();
  const canManage = hasPermission('irrigation:manage');

  const [activeTab, setActiveTab] = useState('calculator');
  const [farms, setFarms] = useState([]);
  const [plots, setPlots] = useState([]);
  const [summary, setSummary] = useState(null);

  const [calcForm, setCalcForm] = useState(INITIAL_CALC);
  const [calcResult, setCalcResult] = useState(null);
  const [smartSyncResult, setSmartSyncResult] = useState(null);

  const [schedulesData, setSchedulesData] = useState({ items: [], pagination: null });
  const [schedPage, setSchedPage] = useState(1);
  const [schedForm, setSchedForm] = useState(INITIAL_SCHEDULE);
  const [showSchedForm, setShowSchedForm] = useState(false);

  const [logsData, setLogsData] = useState({ items: [], pagination: null });
  const [logsPage, setLogsPage] = useState(1);
  const [logForm, setLogForm] = useState(INITIAL_LOG);

  const [budgetsData, setBudgetsData] = useState({ items: [], pagination: null });
  const [budgetForm, setBudgetForm] = useState(INITIAL_BUDGET);
  const [pumpRuns, setPumpRuns] = useState([]);
  const [pumpSummary, setPumpSummary] = useState(null);
  const [fertRuns, setFertRuns] = useState([]);
  const [fertForm, setFertForm] = useState({
    plot_id: '',
    recipe_name: 'NPK 19-19-19 + Micronutrients',
    crop_stage: 'vegetative',
    target_ec_ds_m: '1.8',
    target_ph: '6.2',
    tank_volume_liters: '1000',
  });
  const [pumpForm, setPumpForm] = useState({
    farm_id: '',
    pump_name: 'Solar Borewell Pump #1',
    energy_source: 'solar',
    runtime_minutes: '45',
    power_kw: '3.5',
    water_pumped_liters: '6200',
  });

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadBase = useCallback(async () => {
    setLoading(true);
    try {
      const [sumRes, farmsRes, plotsRes] = await Promise.all([
        apiClient.get('/irrigation/summary'),
        apiClient.get('/farms', { params: { page: 1, per_page: 50 } }),
        apiClient.get('/plots', { params: { page: 1, per_page: 100 } }),
      ]);
      setSummary(sumRes.data.data);
      const farmItems = farmsRes.data.data.items || [];
      const plotItems = plotsRes.data.data.items || [];
      setFarms(farmItems);
      setPlots(plotItems);

      if (plotItems.length > 0) {
        const pId = String(plotItems[0].id);
        setCalcForm((prev) => ({ ...prev, plot_id: prev.plot_id || pId }));
        setSchedForm((prev) => ({ ...prev, plot_id: prev.plot_id || pId }));
        setLogForm((prev) => ({ ...prev, plot_id: prev.plot_id || pId }));
        setFertForm((prev) => ({ ...prev, plot_id: prev.plot_id || pId }));
      }
      if (farmItems.length > 0) {
        const fId = String(farmItems[0].id);
        setBudgetForm((prev) => ({ ...prev, farm_id: prev.farm_id || fId }));
        setPumpForm((prev) => ({ ...prev, farm_id: prev.farm_id || fId }));
      }
      const [pRunsRes, pSumRes, fRunsRes] = await Promise.all([
        Promise.resolve(apiClient.get('/irrigation/pump-telemetry')).catch(() => null),
        Promise.resolve(apiClient.get('/irrigation/pump-efficiency')).catch(() => null),
        Promise.resolve(apiClient.get('/irrigation/fertigation-runs')).catch(() => null),
      ]);
      setPumpRuns(pRunsRes?.data?.data?.items || []);
      setPumpSummary(pSumRes?.data?.data || null);
      setFertRuns(fRunsRes?.data?.data?.items || []);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load irrigation overview.'));
    } finally {
      setLoading(false);
    }
  }, []);

  const loadSchedules = useCallback(async (page) => {
    try {
      const res = await apiClient.get('/irrigation/schedules', { params: { page, per_page: 10 } });
      setSchedulesData(res.data.data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load irrigation schedules.'));
    }
  }, []);

  const loadWaterData = useCallback(async (page) => {
    try {
      const [logsRes, budgetsRes] = await Promise.all([
        apiClient.get('/irrigation/logs', { params: { page, per_page: 10 } }),
        apiClient.get('/irrigation/budgets', { params: { page: 1, per_page: 20 } }),
      ]);
      setLogsData(logsRes.data.data);
      setBudgetsData(budgetsRes.data.data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load water logs & budgets.'));
    }
  }, []);

  useEffect(() => {
    if (!authLoading) {
      loadBase();
    }
  }, [authLoading, loadBase]);

  useEffect(() => {
    if (!authLoading) {
      loadSchedules(schedPage);
      loadWaterData(logsPage);
    }
  }, [authLoading, schedPage, logsPage, loadSchedules, loadWaterData]);

  const handleCalculateRequirement = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    try {
      const res = await apiClient.post('/irrigation/water-requirement', {
        plot_id: calcForm.plot_id ? Number(calcForm.plot_id) : null,
        crop_name: calcForm.crop_name,
        growth_stage: calcForm.growth_stage,
        area_acres: Number(calcForm.area_acres),
        irrigation_method: calcForm.irrigation_method,
        temp_min_c: Number(calcForm.temp_min_c),
        temp_max_c: Number(calcForm.temp_max_c),
        humidity_pct: Number(calcForm.humidity_pct),
        rainfall_mm_day: Number(calcForm.rainfall_mm_day),
      });
      setCalcResult(res.data.data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to compute crop water requirement.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleSmartSensorSync = async () => {
    if (!calcForm.plot_id) {
      setError('Select a plot first to run Smart IoT + Weather Sync.');
      return;
    }
    setSubmitting(true);
    setError('');
    try {
      const res = await apiClient.post('/irrigation/smart-adjust', { plot_id: Number(calcForm.plot_id) });
      const data = res.data.data;
      setSmartSyncResult(data);
      if (data.water_requirement) {
        setCalcResult(data.water_requirement);
      }
      setSuccess(`Smart Sensor & ET0 Sync ready: decision '${data.decision.replaceAll('_', ' ')}'.`);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to run Smart IoT + Weather irrigation sync.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleCreateSchedule = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    setSuccess('');
    try {
      await apiClient.post('/irrigation/schedules', {
        plot_id: Number(schedForm.plot_id),
        title: schedForm.title,
        crop_name: schedForm.crop_name || null,
        irrigation_method: schedForm.irrigation_method,
        frequency: schedForm.frequency,
        start_date: schedForm.start_date,
        preferred_time: schedForm.preferred_time,
        duration_minutes: Number(schedForm.duration_minutes),
        planned_liters: Number(schedForm.planned_liters),
      });
      setSuccess('Irrigation schedule created.');
      setShowSchedForm(false);
      setSchedForm((prev) => ({ ...INITIAL_SCHEDULE, plot_id: prev.plot_id }));
      await Promise.all([loadBase(), loadSchedules(1)]);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to create irrigation schedule.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleScheduleAction = async (scheduleId, action) => {
    setError('');
    try {
      await apiClient.post(`/irrigation/schedules/${scheduleId}/${action}`);
      setSuccess(`Schedule ${action.replace('-', ' ')} completed.`);
      await Promise.all([loadBase(), loadSchedules(schedPage)]);
    } catch (err) {
      setError(extractErrorMessage(err, `Failed to ${action} schedule.`));
    }
  };

  const handleCreateWaterLog = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    setSuccess('');
    try {
      await apiClient.post('/irrigation/logs', {
        plot_id: Number(logForm.plot_id),
        irrigated_date: logForm.irrigated_date,
        water_source: logForm.water_source,
        irrigation_method: logForm.irrigation_method,
        volume_liters: Number(logForm.volume_liters),
        duration_minutes: Number(logForm.duration_minutes),
        moisture_before_pct: logForm.moisture_before_pct !== '' ? Number(logForm.moisture_before_pct) : null,
        moisture_after_pct: logForm.moisture_after_pct !== '' ? Number(logForm.moisture_after_pct) : null,
      });
      setSuccess('Water consumption event logged.');
      await Promise.all([loadBase(), loadWaterData(1)]);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to log water usage.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleCreateBudget = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    setSuccess('');
    try {
      await apiClient.post('/irrigation/budgets', {
        farm_id: Number(budgetForm.farm_id),
        water_source: budgetForm.water_source,
        period_type: budgetForm.period_type,
        period_start: budgetForm.period_start,
        period_end: budgetForm.period_end,
        allocated_liters: Number(budgetForm.allocated_liters),
        alert_threshold_pct: Number(budgetForm.alert_threshold_pct),
      });
      setSuccess('Water source budget saved.');
      await Promise.all([loadBase(), loadWaterData(logsPage)]);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to save water budget.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleRecordPump = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    try {
      const res = await apiClient.post('/irrigation/pump-telemetry', {
        farm_id: Number(pumpForm.farm_id),
        pump_name: pumpForm.pump_name,
        energy_source: pumpForm.energy_source,
        runtime_minutes: Number(pumpForm.runtime_minutes),
        power_kw: Number(pumpForm.power_kw),
        water_pumped_liters: Number(pumpForm.water_pumped_liters),
      });
      const rec = res.data.data;
      setSuccess(
        `Pump telemetry saved: ${rec.energy_kwh} kWh (${rec.specific_energy_kwh_per_1000l} kWh/1kL).${rec.cavitation_alert ? ' CAVITATION ALERT!' : ''}`
      );
      await loadBase();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to record pump energy telemetry.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleRunFertigation = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    try {
      const res = await apiClient.post('/irrigation/fertigation-runs', {
        plot_id: Number(fertForm.plot_id),
        recipe_name: fertForm.recipe_name,
        crop_stage: fertForm.crop_stage,
        target_ec_ds_m: Number(fertForm.target_ec_ds_m),
        target_ph: Number(fertForm.target_ph),
        tank_volume_liters: Number(fertForm.tank_volume_liters),
      });
      const rec = res.data.data;
      setSuccess(
        `Fertigation batch queued: ${rec.concentrate_kg} kg concentrate (${rec.ec_deviation_status.replaceAll('_', ' ')}).`
      );
      await loadBase();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to inject fertigation recipe.'));
    } finally {
      setSubmitting(false);
    }
  };

  if (authLoading || loading) {
    return <LoadingState message="Loading irrigation & water management workspace..." />;
  }

  return (
    <div className="page-stack">
      <header className="page-header">
        <div>
          <h1>Irrigation & Water Management</h1>
          <p className="muted">
            Calculate evapotranspiration crop water demand, automate irrigation schedules, and monitor source budgets.
          </p>
        </div>
        <div className="header-actions">
          <button
            type="button"
            className={`btn ${activeTab === 'calculator' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('calculator')}
          >
            Crop Water Engine
          </button>
          <button
            type="button"
            className={`btn ${activeTab === 'schedules' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('schedules')}
          >
            Schedules
          </button>
          <button
            type="button"
            className={`btn ${activeTab === 'water' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('water')}
          >
            Water Logs & Budgets
          </button>
          <button
            type="button"
            className={`btn ${activeTab === 'pump' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('pump')}
          >
            Pump & Energy
          </button>
          <button
            type="button"
            className={`btn ${activeTab === 'fertigation' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('fertigation')}
          >
            Fertigation Injector
          </button>
        </div>
      </header>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      {summary && (
        <section className="stats-grid">
          <StatCard
            title="Active Schedules"
            value={summary.active_schedules}
            subtitle={`${summary.total_schedules} total schedules`}
            icon={CalendarClock}
          />
          <StatCard
            title="Water Applied"
            value={`${Number(summary.total_volume_liters).toLocaleString()} L`}
            subtitle={`${summary.total_logs} recorded applications`}
            icon={Droplets}
          />
          <StatCard
            title="Avg Moisture Gain"
            value={summary.avg_moisture_gain_pct != null ? `+${summary.avg_moisture_gain_pct}%` : 'N/A'}
            subtitle="Soil moisture lift per run"
          />
          <StatCard
            title="Budget Alerts"
            value={summary.budget_alerts_triggered}
            subtitle="Sources above threshold"
          />
        </section>
      )}

      {activeTab === 'calculator' && (
        <section className="card">
          <div className="card-header">
            <h2>Local Crop Water Requirement Engine</h2>
            <Calculator size={20} />
          </div>
          <form className="form-stack" onSubmit={handleCalculateRequirement}>
            <div className="form-grid-3">
              <label className="field">
                <span>Plot (Optional)</span>
                <select value={calcForm.plot_id} onChange={(e) => setCalcForm({ ...calcForm, plot_id: e.target.value })}>
                  <option value="">Manual Parameters</option>
                  {plots.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name} ({p.area_acres} ac)
                    </option>
                  ))}
                </select>
              </label>
              <label className="field">
                <span>Crop</span>
                <select value={calcForm.crop_name} onChange={(e) => setCalcForm({ ...calcForm, crop_name: e.target.value })}>
                  <option value="wheat">Wheat</option>
                  <option value="rice">Rice</option>
                  <option value="maize">Maize</option>
                  <option value="cotton">Cotton</option>
                  <option value="sugarcane">Sugarcane</option>
                  <option value="soybean">Soybean</option>
                  <option value="tomato">Tomato</option>
                  <option value="potato">Potato</option>
                </select>
              </label>
              <label className="field">
                <span>Growth Stage</span>
                <select
                  value={calcForm.growth_stage}
                  onChange={(e) => setCalcForm({ ...calcForm, growth_stage: e.target.value })}
                >
                  <option value="initial">Initial</option>
                  <option value="development">Crop Development</option>
                  <option value="mid_season">Mid-Season Peak</option>
                  <option value="late_season">Late Season</option>
                </select>
              </label>
              <label className="field">
                <span>Area (acres)</span>
                <input
                  type="number"
                  step="0.1"
                  required
                  value={calcForm.area_acres}
                  onChange={(e) => setCalcForm({ ...calcForm, area_acres: e.target.value })}
                />
              </label>
              <label className="field">
                <span>Irrigation Method</span>
                <select
                  value={calcForm.irrigation_method}
                  onChange={(e) => setCalcForm({ ...calcForm, irrigation_method: e.target.value })}
                >
                  <option value="Drip">Drip (90%)</option>
                  <option value="Sprinkler">Sprinkler (78%)</option>
                  <option value="Furrow">Furrow (65%)</option>
                  <option value="Canal">Canal (60%)</option>
                  <option value="Flood">Flood (55%)</option>
                </select>
              </label>
              <label className="field">
                <span>Rainfall Today (mm)</span>
                <input
                  type="number"
                  step="0.1"
                  value={calcForm.rainfall_mm_day}
                  onChange={(e) => setCalcForm({ ...calcForm, rainfall_mm_day: e.target.value })}
                />
              </label>
              <label className="field">
                <span>Min Temp (°C)</span>
                <input
                  type="number"
                  step="0.5"
                  value={calcForm.temp_min_c}
                  onChange={(e) => setCalcForm({ ...calcForm, temp_min_c: e.target.value })}
                />
              </label>
              <label className="field">
                <span>Max Temp (°C)</span>
                <input
                  type="number"
                  step="0.5"
                  value={calcForm.temp_max_c}
                  onChange={(e) => setCalcForm({ ...calcForm, temp_max_c: e.target.value })}
                />
              </label>
              <label className="field">
                <span>Humidity (%)</span>
                <input
                  type="number"
                  step="1"
                  value={calcForm.humidity_pct}
                  onChange={(e) => setCalcForm({ ...calcForm, humidity_pct: e.target.value })}
                />
              </label>
            </div>
            <div className="header-actions">
              <button type="submit" className="btn btn-primary" disabled={submitting}>
                {submitting ? 'Computing...' : 'Calculate Water Requirement'}
              </button>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={handleSmartSensorSync}
                disabled={submitting || !calcForm.plot_id}
              >
                Run Live IoT + Weather Sync
              </button>
            </div>
          </form>

          {smartSyncResult && (
            <div className="card-inset" style={{ marginTop: '0.75rem' }}>
              <strong>Smart Sensor &amp; ET0 Bridge Decision:</strong>{' '}
              <StatusBadge
                status={smartSyncResult.decision === 'boost_deficit' ? 'warning' : smartSyncResult.decision === 'defer_wet_or_rain' ? 'active' : 'optimal'}
                label={smartSyncResult.decision.replaceAll('_', ' ')}
              />
              <p className="muted-sm" style={{ marginTop: '0.35rem' }}>
                Soil Moisture: {smartSyncResult.telemetry_used?.soil_moisture_pct ?? 'N/A'}% · Observed Rainfall:{' '}
                {smartSyncResult.telemetry_used?.rainfall_mm_day ?? 0} mm/day
              </p>
            </div>
          )}

          {calcResult && (
            <div className="page-stack card-inset">
              <div className="stats-grid">
                <StatCard title="Reference ET0" value={`${calcResult.et0_mm_day} mm/day`} subtitle={`Kc ${calcResult.crop_coefficient_kc}`} />
                <StatCard title="Crop Demand ETc" value={`${calcResult.etc_mm_day} mm/day`} subtitle={`Net ${calcResult.net_irrigation_mm_day} mm/day`} />
                <StatCard
                  title="Volume / Event"
                  value={`${Number(calcResult.recommended_liters_per_event).toLocaleString()} L`}
                  subtitle={`Every ${calcResult.recommended_interval_days} day(s)`}
                />
                <StatCard
                  title="Weekly Estimate"
                  value={`${Number(calcResult.weekly_liters_estimate).toLocaleString()} L`}
                  subtitle={`${calcResult.application_efficiency_pct}% efficiency`}
                />
              </div>
              <ul className="list-clean">
                {calcResult.advisory_notes.map((note, idx) => (
                  <li key={idx}>{note}</li>
                ))}
              </ul>
            </div>
          )}
        </section>
      )}

      {activeTab === 'schedules' && (
        <section className="card">
          <div className="card-header">
            <h2>Irrigation Schedules</h2>
            {canManage && (
              <button type="button" className="btn btn-primary btn-sm" onClick={() => setShowSchedForm((v) => !v)}>
                <Plus size={16} /> {showSchedForm ? 'Cancel' : 'New Schedule'}
              </button>
            )}
          </div>

          {showSchedForm && canManage && (
            <form className="form-stack card-inset" onSubmit={handleCreateSchedule}>
              <div className="form-grid-3">
                <label className="field">
                  <span>Plot *</span>
                  <select required value={schedForm.plot_id} onChange={(e) => setSchedForm({ ...schedForm, plot_id: e.target.value })}>
                    <option value="">Select plot</option>
                    {plots.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="field">
                  <span>Schedule Title *</span>
                  <input
                    type="text"
                    required
                    value={schedForm.title}
                    onChange={(e) => setSchedForm({ ...schedForm, title: e.target.value })}
                    placeholder="e.g. Dawn Drip Cycle"
                  />
                </label>
                <label className="field">
                  <span>Frequency</span>
                  <select value={schedForm.frequency} onChange={(e) => setSchedForm({ ...schedForm, frequency: e.target.value })}>
                    <option value="daily">Daily</option>
                    <option value="alternate_days">Alternate Days</option>
                    <option value="every_3_days">Every 3 Days</option>
                    <option value="weekly">Weekly</option>
                  </select>
                </label>
                <label className="field">
                  <span>Start Date *</span>
                  <input type="date" required value={schedForm.start_date} onChange={(e) => setSchedForm({ ...schedForm, start_date: e.target.value })} />
                </label>
                <label className="field">
                  <span>Method</span>
                  <select value={schedForm.irrigation_method} onChange={(e) => setSchedForm({ ...schedForm, irrigation_method: e.target.value })}>
                    <option value="Drip">Drip</option>
                    <option value="Sprinkler">Sprinkler</option>
                    <option value="Flood">Flood</option>
                    <option value="Furrow">Furrow</option>
                  </select>
                </label>
                <label className="field">
                  <span>Planned Volume (L) *</span>
                  <input type="number" required value={schedForm.planned_liters} onChange={(e) => setSchedForm({ ...schedForm, planned_liters: e.target.value })} />
                </label>
              </div>
              <button type="submit" className="btn btn-primary" disabled={submitting}>
                Create Schedule
              </button>
            </form>
          )}

          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Title</th>
                  <th>Plot</th>
                  <th>Method</th>
                  <th>Volume</th>
                  <th>Next Run</th>
                  <th>Status</th>
                  {canManage && <th>Actions</th>}
                </tr>
              </thead>
              <tbody>
                {(schedulesData.items || []).map((s) => (
                  <tr key={s.id}>
                    <td>
                      <strong>{s.title}</strong>
                      <div className="muted-sm">{s.schedule_code}</div>
                    </td>
                    <td>{s.plot_name}</td>
                    <td>{s.irrigation_method}</td>
                    <td>{Number(s.planned_liters).toLocaleString()} L</td>
                    <td>{s.next_run_date || '—'}</td>
                    <td>
                      <StatusBadge status={s.status} />
                    </td>
                    {canManage && (
                      <td className="action-row">
                        {s.status === 'active' && (
                          <>
                            <button type="button" className="btn btn-primary btn-sm" onClick={() => handleScheduleAction(s.id, 'mark-executed')}>
                              <Check size={14} /> Run
                            </button>
                            <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleScheduleAction(s.id, 'pause')}>
                              <Pause size={14} /> Pause
                            </button>
                          </>
                        )}
                        {s.status === 'paused' && (
                          <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleScheduleAction(s.id, 'resume')}>
                            <Play size={14} /> Resume
                          </button>
                        )}
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <PaginationBar pagination={schedulesData.pagination} onPageChange={setSchedPage} />
        </section>
      )}

      {activeTab === 'water' && (
        <div className="page-stack">
          {canManage && (
            <div className="grid-2">
              <section className="card">
                <h2>Log Water Application</h2>
                <form className="form-stack" onSubmit={handleCreateWaterLog}>
                  <label className="field">
                    <span>Plot *</span>
                    <select required value={logForm.plot_id} onChange={(e) => setLogForm({ ...logForm, plot_id: e.target.value })}>
                      <option value="">Select plot</option>
                      {plots.map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.name}
                        </option>
                      ))}
                    </select>
                  </label>
                  <div className="form-grid-2">
                    <label className="field">
                      <span>Water Source</span>
                      <select value={logForm.water_source} onChange={(e) => setLogForm({ ...logForm, water_source: e.target.value })}>
                        <option value="borewell">Borewell</option>
                        <option value="canal">Canal</option>
                        <option value="rain_harvest">Rain Harvest</option>
                        <option value="drip_tank">Drip Tank</option>
                      </select>
                    </label>
                    <label className="field">
                      <span>Volume (L) *</span>
                      <input type="number" required value={logForm.volume_liters} onChange={(e) => setLogForm({ ...logForm, volume_liters: e.target.value })} />
                    </label>
                  </div>
                  <button type="submit" className="btn btn-primary" disabled={submitting}>
                    Log Water Usage
                  </button>
                </form>
              </section>

              <section className="card">
                <h2>Define Water Budget</h2>
                <form className="form-stack" onSubmit={handleCreateBudget}>
                  <label className="field">
                    <span>Farm *</span>
                    <select required value={budgetForm.farm_id} onChange={(e) => setBudgetForm({ ...budgetForm, farm_id: e.target.value })}>
                      <option value="">Select farm</option>
                      {farms.map((f) => (
                        <option key={f.id} value={f.id}>
                          {f.name}
                        </option>
                      ))}
                    </select>
                  </label>
                  <div className="form-grid-2">
                    <label className="field">
                      <span>Source</span>
                      <select value={budgetForm.water_source} onChange={(e) => setBudgetForm({ ...budgetForm, water_source: e.target.value })}>
                        <option value="borewell">Borewell</option>
                        <option value="canal">Canal</option>
                        <option value="rain_harvest">Rain Harvest</option>
                      </select>
                    </label>
                    <label className="field">
                      <span>Quota (L) *</span>
                      <input type="number" required value={budgetForm.allocated_liters} onChange={(e) => setBudgetForm({ ...budgetForm, allocated_liters: e.target.value })} />
                    </label>
                  </div>
                  <button type="submit" className="btn btn-secondary" disabled={submitting}>
                    Save Budget Quota
                  </button>
                </form>
              </section>
            </div>
          )}

          <section className="card">
            <h2>Active Source Budgets</h2>
            <div className="list-stack">
              {(budgetsData.items || []).map((b) => (
                <div key={b.id} className="list-row">
                  <div>
                    <strong>
                      {b.farm_name} — {b.water_source} ({b.period_start} to {b.period_end})
                    </strong>
                    <p className="muted-sm">
                      Used {Number(b.consumed_liters).toLocaleString()} L of {Number(b.allocated_liters).toLocaleString()} L ({b.utilization_pct}%)
                    </p>
                  </div>
                  <StatusBadge status={b.is_alert_triggered ? 'critical' : 'optimal'} label={b.is_alert_triggered ? 'Alert' : 'Within Quota'} />
                </div>
              ))}
            </div>
          </section>

          <section className="card">
            <h2>Water Consumption Logs</h2>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Code</th>
                    <th>Plot</th>
                    <th>Date</th>
                    <th>Source</th>
                    <th>Volume (L)</th>
                    <th>Flow (LPM)</th>
                    <th>Moisture Gain</th>
                  </tr>
                </thead>
                <tbody>
                  {(logsData.items || []).map((log) => (
                    <tr key={log.id}>
                      <td>{log.log_code}</td>
                      <td>{log.plot_name}</td>
                      <td>{log.irrigated_date}</td>
                      <td>{log.water_source}</td>
                      <td>{Number(log.volume_liters).toLocaleString()}</td>
                      <td>{log.flow_rate_lpm ?? '—'}</td>
                      <td>{log.moisture_gain_pct != null ? `+${log.moisture_gain_pct}%` : '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <PaginationBar pagination={logsData.pagination} onPageChange={setLogsPage} />
          </section>
        </div>
      )}

      {activeTab === 'pump' && (
        <div className="page-stack">
          {pumpSummary && (
            <div className="stats-grid">
              <StatCard title="Pump Runs" value={pumpSummary.total_runs} />
              <StatCard title="Total Energy" value={`${pumpSummary.total_energy_kwh} kWh`} />
              <StatCard title="Solar Share" value={`${pumpSummary.solar_energy_share_pct}%`} />
              <StatCard title="Cavitation Alerts" value={pumpSummary.cavitation_alerts} />
            </div>
          )}
          <div className="two-col-grid">
            {canManage && (
              <form className="card form-stack" onSubmit={handleRecordPump}>
                <h2>Log Pump Energy Run</h2>
                <label className="field">
                  <span>Farm *</span>
                  <select required value={pumpForm.farm_id} onChange={(e) => setPumpForm({ ...pumpForm, farm_id: e.target.value })}>
                    <option value="">Select farm</option>
                    {farms.map((f) => (
                      <option key={f.id} value={f.id}>
                        {f.name}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="field">
                  <span>Pump Name *</span>
                  <input required value={pumpForm.pump_name} onChange={(e) => setPumpForm({ ...pumpForm, pump_name: e.target.value })} />
                </label>
                <div className="form-grid-3">
                  <label className="field">
                    <span>Energy Source</span>
                    <select value={pumpForm.energy_source} onChange={(e) => setPumpForm({ ...pumpForm, energy_source: e.target.value })}>
                      <option value="solar">Solar</option>
                      <option value="grid">Grid</option>
                      <option value="diesel">Diesel</option>
                    </select>
                  </label>
                  <label className="field">
                    <span>Runtime (min)</span>
                    <input type="number" min="1" required value={pumpForm.runtime_minutes} onChange={(e) => setPumpForm({ ...pumpForm, runtime_minutes: e.target.value })} />
                  </label>
                  <label className="field">
                    <span>Power (kW)</span>
                    <input type="number" step="0.1" required value={pumpForm.power_kw} onChange={(e) => setPumpForm({ ...pumpForm, power_kw: e.target.value })} />
                  </label>
                </div>
                <label className="field">
                  <span>Water Pumped (Liters) *</span>
                  <input type="number" min="0" required value={pumpForm.water_pumped_liters} onChange={(e) => setPumpForm({ ...pumpForm, water_pumped_liters: e.target.value })} />
                </label>
                <button type="submit" className="btn btn-primary" disabled={submitting}>
                  Save Pump Telemetry
                </button>
              </form>
            )}
            <section className="card">
              <h2>Pump Efficiency History</h2>
              {pumpRuns.length === 0 ? (
                <p className="muted">No pump energy runs logged yet.</p>
              ) : (
                <div className="table-wrap">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Pump</th>
                        <th>Source</th>
                        <th>kWh</th>
                        <th>Liters</th>
                        <th>kWh/1kL</th>
                        <th>Health</th>
                      </tr>
                    </thead>
                    <tbody>
                      {pumpRuns.map((p) => (
                        <tr key={p.id}>
                          <td>{p.pump_name}</td>
                          <td className="capitalize">{p.energy_source}</td>
                          <td>{p.energy_kwh}</td>
                          <td>{Number(p.water_pumped_liters).toLocaleString()}</td>
                          <td>{p.specific_energy_kwh_per_1000l}</td>
                          <td>
                            <StatusBadge status={p.cavitation_alert ? 'failed' : 'active'} label={p.cavitation_alert ? 'Cavitation' : 'Normal'} />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </div>
        </div>
      )}

      {activeTab === 'fertigation' && (
        <div className="two-col-grid">
          {canManage && (
            <form className="card form-stack" onSubmit={handleRunFertigation}>
              <h2>EC / pH Fertigation Recipe Dosing</h2>
              <label className="field">
                <span>Plot *</span>
                <select required value={fertForm.plot_id} onChange={(e) => setFertForm({ ...fertForm, plot_id: e.target.value })}>
                  <option value="">Select plot</option>
                  {plots.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="field">
                <span>Recipe Name *</span>
                <input required value={fertForm.recipe_name} onChange={(e) => setFertForm({ ...fertForm, recipe_name: e.target.value })} />
              </label>
              <div className="form-grid-3">
                <label className="field">
                  <span>Target EC (dS/m)</span>
                  <input type="number" step="0.1" required value={fertForm.target_ec_ds_m} onChange={(e) => setFertForm({ ...fertForm, target_ec_ds_m: e.target.value })} />
                </label>
                <label className="field">
                  <span>Target pH</span>
                  <input type="number" step="0.1" required value={fertForm.target_ph} onChange={(e) => setFertForm({ ...fertForm, target_ph: e.target.value })} />
                </label>
                <label className="field">
                  <span>Tank Volume (L)</span>
                  <input type="number" min="10" required value={fertForm.tank_volume_liters} onChange={(e) => setFertForm({ ...fertForm, tank_volume_liters: e.target.value })} />
                </label>
              </div>
              <button type="submit" className="btn btn-primary" disabled={submitting || !fertForm.plot_id}>
                Inject Fertigation Batch
              </button>
            </form>
          )}
          <section className="card">
            <h2>Recent Fertigation Batches</h2>
            {fertRuns.length === 0 ? (
              <p className="muted">No fertigation injection batches logged yet.</p>
            ) : (
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Plot</th>
                      <th>Recipe</th>
                      <th>EC Target / Obs</th>
                      <th>Concentrate</th>
                      <th>EC Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {fertRuns.map((f) => (
                      <tr key={f.id}>
                        <td>{f.plot_name || f.plot_id}</td>
                        <td>{f.recipe_name}</td>
                        <td>
                          {f.target_ec_ds_m} / {f.observed_ec_ds_m ?? '—'}
                        </td>
                        <td>{f.concentrate_kg} kg</td>
                        <td>
                          <StatusBadge
                            status={f.ec_deviation_status === 'optimal' ? 'active' : 'warning'}
                            label={f.ec_deviation_status.replaceAll('_', ' ')}
                          />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
