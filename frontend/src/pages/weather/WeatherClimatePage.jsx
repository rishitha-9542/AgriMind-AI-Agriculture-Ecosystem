import { useCallback, useEffect, useMemo, useState } from 'react';
import { CloudRain, CloudSun, Droplets, RefreshCw, ShieldAlert, Sun, Wind } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { weatherApi } from '../../api/weather';
import {
  ErrorAlert,
  LoadingState,
  PaginationBar,
  StatCard,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

const INITIAL_OBS = {
  farm_id: '',
  observed_date: '2026-12-08',
  record_kind: 'observed',
  source: 'farm_station',
  temp_min_c: 19.5,
  temp_max_c: 31.2,
  humidity_pct: 62.0,
  rainfall_mm: 0.0,
  wind_speed_kmh: 8.5,
  notes: '',
};

function Et0VsRainfallChart({ series }) {
  const bars = useMemo(() => {
    if (!series || series.length === 0) return [];
    const maxVal = Math.max(
      10,
      ...series.map((s) => Math.max(Number(s.et0_mm_day || 0), Number(s.rainfall_mm || 0)))
    );
    return series.map((item) => ({
      date: item.observed_date?.slice(5) || '',
      et0Pct: Math.round((Number(item.et0_mm_day || 0) / maxVal) * 100),
      rainPct: Math.round((Number(item.rainfall_mm || 0) / maxVal) * 100),
      et0: item.et0_mm_day,
      rain: item.rainfall_mm,
    }));
  }, [series]);

  if (bars.length === 0) {
    return <p className="muted-sm">Log daily weather observations or forecasts to render ET₀ vs Rainfall.</p>;
  }

  return (
    <div style={{ display: 'flex', gap: '0.6rem', alignItems: 'flex-end', height: 150, paddingTop: '0.5rem' }}>
      {bars.map((b, i) => (
        <div
          key={i}
          style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '0.25rem' }}
        >
          <div style={{ display: 'flex', gap: '3px', alignItems: 'flex-end', height: 110, width: '100%', justifyContent: 'center' }}>
            <div
              title={`ET0: ${b.et0} mm`}
              style={{
                width: 12,
                height: `${Math.max(4, b.et0Pct)}%`,
                background: '#d97706',
                borderRadius: '3px 3px 0 0',
              }}
            />
            <div
              title={`Rainfall: ${b.rain} mm`}
              style={{
                width: 12,
                height: `${Math.max(2, b.rainPct)}%`,
                background: '#175cd3',
                borderRadius: '3px 3px 0 0',
              }}
            />
          </div>
          <span className="muted-sm" style={{ fontSize: '0.72rem' }}>
            {b.date}
          </span>
        </div>
      ))}
    </div>
  );
}

export default function WeatherClimatePage() {
  const { loading: authLoading, hasPermission } = useAuth();
  const canManage = hasPermission('weather:manage');

  const [activeTab, setActiveTab] = useState('overview');
  const [farms, setFarms] = useState([]);
  const [selectedFarmId, setSelectedFarmId] = useState('');
  const [summary, setSummary] = useState(null);
  const [observationsData, setObservationsData] = useState({ items: [], pagination: null });
  const [advisories, setAdvisories] = useState([]);
  const [assessments, setAssessments] = useState([]);
  const [plans, setPlans] = useState([]);
  const [playbooks, setPlaybooks] = useState([]);
  const [extremes, setExtremes] = useState([]);
  const [obsForm, setObsForm] = useState(INITIAL_OBS);
  const [assessForm, setAssessForm] = useState({ season: 'kharif', assessment_year: 2026, drainage_readiness_score: 70 });

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadWeather = useCallback(
    async (page = 1) => {
      setLoading(true);
      setError('');
      try {
        const farmsList = await apiClient
          .get('/farms', { params: { per_page: 50 } })
          .then((r) => r.data.data.items || []);
        setFarms(farmsList);

        const activeFarmId = selectedFarmId || (farmsList[0]?.id ? String(farmsList[0].id) : '');
        if (activeFarmId && !selectedFarmId) {
          setSelectedFarmId(activeFarmId);
          setObsForm((prev) => ({ ...prev, farm_id: prev.farm_id || activeFarmId }));
        }

        const params = { page, per_page: 12 };
        if (activeFarmId) params.farm_id = activeFarmId;

        const [obsRes, advRes, sumRes, assessRes, plansRes, playRes, extRes] = await Promise.all([
          weatherApi.listObservations(params),
          weatherApi.listAdvisories(activeFarmId ? { farm_id: activeFarmId } : {}),
          activeFarmId ? weatherApi.getFarmSummary(activeFarmId, 14) : Promise.resolve(null),
          weatherApi.listAssessments(activeFarmId ? { farm_id: activeFarmId } : {}),
          weatherApi.listPlans(activeFarmId ? { farm_id: activeFarmId } : {}),
          weatherApi.listPlaybooks(),
          activeFarmId ? Promise.resolve(weatherApi.listExtremes?.(activeFarmId)).catch(() => []) : Promise.resolve([]),
        ]);

        setObservationsData(obsRes);
        setAdvisories(advRes || []);
        setSummary(sumRes);
        setAssessments(assessRes || []);
        setPlans(plansRes || []);
        setPlaybooks(playRes || []);
        setExtremes(extRes || []);
      } catch (err) {
        setError(extractErrorMessage(err, 'Failed to load Weather & Climate Risk module.'));
      } finally {
        setLoading(false);
      }
    },
    [selectedFarmId]
  );

  useEffect(() => {
    if (!authLoading) {
      loadWeather(1);
    }
  }, [authLoading, selectedFarmId]);

  const handleLogObservation = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    setSuccess('');
    try {
      const payload = {
        farm_id: Number(obsForm.farm_id || selectedFarmId),
        observed_date: obsForm.observed_date,
        record_kind: obsForm.record_kind,
        source: obsForm.source,
        temp_min_c: Number(obsForm.temp_min_c),
        temp_max_c: Number(obsForm.temp_max_c),
        humidity_pct: Number(obsForm.humidity_pct),
        rainfall_mm: Number(obsForm.rainfall_mm),
        wind_speed_kmh: Number(obsForm.wind_speed_kmh),
        notes: obsForm.notes || null,
      };
      const saved = await weatherApi.logObservation(payload);
      const count = saved.generated_advisories?.length || 0;
      setSuccess(
        `Weather logged (ET0=${saved.et0_mm_day} mm/day, spray=${saved.spray_window_status}).` +
          (count ? ` ${count} advisory alert(s) triggered.` : '')
      );
      await loadWeather(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to record weather observation.'));
    } finally {
      setBusy(false);
    }
  };

  const handleSyncIot = async () => {
    const fid = selectedFarmId || obsForm.farm_id;
    if (!fid) return;
    setBusy(true);
    setError('');
    setSuccess('');
    try {
      const synced = await weatherApi.syncFromIot(fid);
      setSuccess(`Synced latest IoT weather node readings into ${synced.observed_date} observation.`);
      await loadWeather(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'No IoT weather telemetry found to sync for this farm.'));
    } finally {
      setBusy(false);
    }
  };

  const handleScanExtremes = async () => {
    if (!selectedFarmId) return;
    setBusy(true);
    setError('');
    try {
      const res = await weatherApi.scanExtremes(selectedFarmId);
      setSuccess(`Microclimate scan complete: ${res.new_events_count} new extreme hazard(s) detected.`);
      await loadWeather(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to scan frost/heatwave thresholds.'));
    } finally {
      setBusy(false);
    }
  };

  const handleResolveExtreme = async (eventId) => {
    setBusy(true);
    setError('');
    try {
      await weatherApi.resolveExtreme(eventId);
      setSuccess('Extreme weather alert marked resolved.');
      await loadWeather(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to resolve extreme weather alert.'));
    } finally {
      setBusy(false);
    }
  };

  const handleTransitionAdvisory = async (id, action) => {
    setBusy(true);
    setError('');
    try {
      if (action === 'acknowledge') {
        await weatherApi.acknowledgeAdvisory(id);
      } else {
        await weatherApi.resolveAdvisory(id);
      }
      await loadWeather(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to update advisory status.'));
    } finally {
      setBusy(false);
    }
  };

  const handleEvaluateResilience = async (e) => {
    e.preventDefault();
    const fid = Number(selectedFarmId || obsForm.farm_id);
    if (!fid) return;
    setBusy(true);
    setError('');
    setSuccess('');
    try {
      const created = await weatherApi.evaluateResilience({
        farm_id: fid,
        season: assessForm.season,
        assessment_year: Number(assessForm.assessment_year),
        drainage_readiness_score: Number(assessForm.drainage_readiness_score),
      });
      setSuccess(`Climate Resilience Score: ${created.resilience_score}/100 (${created.risk_tier} risk).`);
      await loadWeather(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to evaluate seasonal climate resilience.'));
    } finally {
      setBusy(false);
    }
  };

  const handleAdoptPlaybook = async (pb) => {
    const fid = Number(selectedFarmId || obsForm.farm_id);
    if (!fid) return;
    setBusy(true);
    setError('');
    try {
      await weatherApi.createPlan({
        farm_id: fid,
        assessment_id: assessments[0]?.id || null,
        hazard_type: pb.hazard_type,
        title: pb.title,
        trigger_condition: pb.trigger_condition,
        action_checklist: pb.action_checklist,
        estimated_cost: pb.estimated_cost,
      });
      setSuccess(`Adopted contingency playbook '${pb.title}'.`);
      await loadWeather(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to create contingency plan.'));
    } finally {
      setBusy(false);
    }
  };

  const handleTransitionPlan = async (planId, nextStatus) => {
    setBusy(true);
    setError('');
    try {
      await weatherApi.transitionPlan(planId, { status: nextStatus });
      await loadWeather(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to update contingency status.'));
    } finally {
      setBusy(false);
    }
  };

  if (loading && observationsData.items.length === 0 && farms.length === 0) {
    return <LoadingState message="Loading Micro-Climate Weather & Risk Console..." />;
  }

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Weather & Climate Risk Center</h1>
          <p className="muted">
            Monitor ET₀ evapotranspiration demand, growing degree days, spray windows, and automated extreme weather advisories.
          </p>
        </div>
        <div className="header-actions">
          <select
            className="select-inline"
            value={selectedFarmId}
            onChange={(e) => {
              setSelectedFarmId(e.target.value);
              setObsForm((prev) => ({ ...prev, farm_id: e.target.value }));
            }}
            aria-label="Select farm for weather"
          >
            {farms.map((f) => (
              <option key={f.id} value={f.id}>
                {f.name} ({f.district})
              </option>
            ))}
          </select>
          {canManage && selectedFarmId && (
            <>
              <button type="button" className="btn btn-secondary" onClick={handleSyncIot} disabled={busy}>
                <RefreshCw size={15} /> Sync IoT Weather Node
              </button>
              <button type="button" className="btn btn-secondary" onClick={handleScanExtremes} disabled={busy}>
                Scan Frost &amp; Heatwave
              </button>
            </>
          )}
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      <div className="stats-grid">
        <StatCard
          title="14-Day Rainfall"
          value={`${summary?.total_rainfall_mm ?? 0} mm`}
          icon={CloudRain}
        />
        <StatCard
          title="Mean ET0 Demand"
          value={`${summary?.mean_et0_mm_day ?? 0} mm/d`}
          icon={Sun}
        />
        <StatCard
          title="Net Water Balance"
          value={`${summary?.net_water_balance_mm ?? 0} mm`}
          icon={Droplets}
        />
        <StatCard
          title="Active Advisories"
          value={summary?.active_advisories ?? advisories.filter((a) => a.status === 'active').length}
          icon={ShieldAlert}
        />
      </div>

      <div className="tabs-bar">
        <button
          type="button"
          className={`tab-btn ${activeTab === 'overview' ? 'active' : ''}`}
          onClick={() => setActiveTab('overview')}
        >
          Forecast & ET₀ Water Balance
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'advisories' ? 'active' : ''}`}
          onClick={() => setActiveTab('advisories')}
        >
          Advisories ({advisories.length})
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'resilience' ? 'active' : ''}`}
          onClick={() => setActiveTab('resilience')}
        >
          Climate Resilience & Playbooks ({plans.length})
        </button>
      </div>

      {activeTab === 'overview' && (
        <div className="split-grid">
          <div className="card">
            <h3>ET₀ vs Rainfall Window (14 Days)</h3>
            <p className="muted-sm">
              Amber = Crop ET₀ Water Loss · Blue = Rainfall · Cum. GDD (Base 10°C):{' '}
              <strong>{summary?.cumulative_gdd_base10 ?? 0}</strong> · Spray Window:{' '}
              <StatusBadge status={summary?.latest_spray_window || 'optimal'} />
            </p>
            <Et0VsRainfallChart series={summary?.series || []} />

            <div className="table-wrap" style={{ marginTop: '1rem' }}>
              <table>
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Kind</th>
                    <th>Min/Max °C</th>
                    <th>Rain (mm)</th>
                    <th>Wind</th>
                    <th>ET₀</th>
                    <th>Spray</th>
                  </tr>
                </thead>
                <tbody>
                  {observationsData.items.map((o) => (
                    <tr key={o.id}>
                      <td>{o.observed_date}</td>
                      <td className="capitalize">{o.record_kind}</td>
                      <td>
                        {o.temp_min_c}° / {o.temp_max_c}°
                      </td>
                      <td>{o.rainfall_mm}</td>
                      <td>{o.wind_speed_kmh} km/h</td>
                      <td>{o.et0_mm_day}</td>
                      <td>
                        <StatusBadge status={o.spray_window_status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <PaginationBar pagination={observationsData.pagination} onPageChange={(p) => loadWeather(p)} />
          </div>

          {canManage && (
            <form className="card" onSubmit={handleLogObservation}>
              <h3>
                <CloudSun size={18} /> Log Weather / Forecast Entry
              </h3>
              <div className="form-grid">
                <label>
                  Date *
                  <input
                    type="date"
                    required
                    value={obsForm.observed_date}
                    onChange={(e) => setObsForm({ ...obsForm, observed_date: e.target.value })}
                  />
                </label>
                <label>
                  Record Type
                  <select
                    value={obsForm.record_kind}
                    onChange={(e) => setObsForm({ ...obsForm, record_kind: e.target.value })}
                  >
                    <option value="observed">Observed</option>
                    <option value="forecast">Forecast</option>
                  </select>
                </label>
                <label>
                  Min Temp (°C) *
                  <input
                    type="number"
                    step="0.1"
                    required
                    value={obsForm.temp_min_c}
                    onChange={(e) => setObsForm({ ...obsForm, temp_min_c: e.target.value })}
                  />
                </label>
                <label>
                  Max Temp (°C) *
                  <input
                    type="number"
                    step="0.1"
                    required
                    value={obsForm.temp_max_c}
                    onChange={(e) => setObsForm({ ...obsForm, temp_max_c: e.target.value })}
                  />
                </label>
                <label>
                  Humidity (%) *
                  <input
                    type="number"
                    step="1"
                    required
                    value={obsForm.humidity_pct}
                    onChange={(e) => setObsForm({ ...obsForm, humidity_pct: e.target.value })}
                  />
                </label>
                <label>
                  Rainfall (mm)
                  <input
                    type="number"
                    step="0.5"
                    min="0"
                    value={obsForm.rainfall_mm}
                    onChange={(e) => setObsForm({ ...obsForm, rainfall_mm: e.target.value })}
                  />
                </label>
                <label>
                  Wind Speed (km/h)
                  <input
                    type="number"
                    step="0.5"
                    min="0"
                    value={obsForm.wind_speed_kmh}
                    onChange={(e) => setObsForm({ ...obsForm, wind_speed_kmh: e.target.value })}
                  />
                </label>
                <label>
                  Notes
                  <input
                    placeholder="Clear sky / squall forecast..."
                    value={obsForm.notes}
                    onChange={(e) => setObsForm({ ...obsForm, notes: e.target.value })}
                  />
                </label>
              </div>
              <div className="form-actions">
                <button type="submit" className="btn btn-primary" disabled={busy}>
                  <Wind size={15} /> Compute Indices & Save
                </button>
              </div>
            </form>
          )}
        </div>
      )}

      {activeTab === 'advisories' && (
        <div className="card">
          <h3>Agrometeorological Field Advisories</h3>
          {advisories.length === 0 ? (
            <p className="muted">No active weather advisories for this farm.</p>
          ) : (
            <div className="list-stack">
              {advisories.map((adv) => (
                <div
                  key={adv.id}
                  className="list-item"
                  style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '1rem' }}
                >
                  <div>
                    <strong>{adv.headline}</strong> · <StatusBadge status={adv.severity} />{' '}
                    <StatusBadge status={adv.status} />
                    <p className="muted-sm">{adv.recommended_action}</p>
                    <span className="muted-sm">
                      Valid: {adv.valid_from} → {adv.valid_until} · Type: {adv.advisory_type}
                    </span>
                  </div>
                  {canManage && adv.status !== 'resolved' && (
                    <div style={{ display: 'flex', gap: '0.4rem' }}>
                      {adv.status === 'active' && (
                        <button
                          type="button"
                          className="btn btn-secondary"
                          onClick={() => handleTransitionAdvisory(adv.id, 'acknowledge')}
                        >
                          Acknowledge
                        </button>
                      )}
                      <button
                        type="button"
                        className="btn btn-primary"
                        onClick={() => handleTransitionAdvisory(adv.id, 'resolve')}
                      >
                        Resolve
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}

          {extremes.length > 0 && (
            <div style={{ marginTop: '1rem', borderTop: '1px solid #e2e8f0', paddingTop: '0.75rem' }}>
              <h4>Micro-Climate Extreme Events (Frost / Heatwave / Gale)</h4>
              <div className="list-stack" style={{ marginTop: '0.5rem' }}>
                {extremes.map((ev) => (
                  <div key={ev.id} className="list-item" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div>
                      <strong className="capitalize">{ev.hazard_kind.replaceAll('_', ' ')}</strong> — {ev.observed_value} (threshold {ev.threshold_value})
                      <div className="muted-sm">{ev.mitigation_advice}</div>
                    </div>
                    <div style={{ display: 'flex', gap: '0.4rem', alignItems: 'center' }}>
                      <StatusBadge status={ev.status === 'resolved' ? 'active' : ev.severity} label={ev.status} />
                      {canManage && ev.status === 'active' && (
                        <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleResolveExtreme(ev.id)}>
                          Resolve Extreme
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {activeTab === 'resilience' && (
        <div className="split-grid">
          <div className="card">
            <h3>Seasonal Vulnerability Scoring</h3>
            {canManage && (
              <form onSubmit={handleEvaluateResilience} style={{ marginBottom: '1rem' }}>
                <div className="form-grid">
                  <label>
                    Season
                    <select
                      value={assessForm.season}
                      onChange={(e) => setAssessForm({ ...assessForm, season: e.target.value })}
                    >
                      <option value="kharif">Kharif (Monsoon)</option>
                      <option value="rabi">Rabi (Winter)</option>
                      <option value="zaid">Zaid (Summer)</option>
                      <option value="perennial">Perennial</option>
                    </select>
                  </label>
                  <label>
                    Drainage Readiness (0-100)
                    <input
                      type="number"
                      min="0"
                      max="100"
                      value={assessForm.drainage_readiness_score}
                      onChange={(e) =>
                        setAssessForm({ ...assessForm, drainage_readiness_score: e.target.value })
                      }
                    />
                  </label>
                </div>
                <div className="form-actions">
                  <button type="submit" className="btn btn-primary" disabled={busy}>
                    Run Climate Resilience Assessment
                  </button>
                </div>
              </form>
            )}
            <div className="list-stack">
              {assessments.map((a) => (
                <div key={a.id} className="list-item">
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <strong className="capitalize">
                      {a.season} {a.assessment_year}
                    </strong>
                    <StatusBadge status={a.risk_tier} label={`Resilience ${a.resilience_score}/100`} />
                  </div>
                  <p className="muted-sm">
                    Drought: {a.drought_risk_score} · Flood: {a.flood_risk_score} · Heatwave: {a.heatwave_risk_score} · Frost:{' '}
                    {a.frost_risk_score} · Water Buffer: {a.water_buffer_days}d
                  </p>
                  <p className="muted-sm">{(a.recommendations || []).join(' ')}</p>
                </div>
              ))}
            </div>
          </div>

          <div className="card">
            <h3>Contingency Playbooks</h3>
            {canManage && playbooks.length > 0 && (
              <div className="list-stack" style={{ marginBottom: '1rem' }}>
                {playbooks.map((pb, idx) => (
                  <div
                    key={idx}
                    className="list-item"
                    style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.6rem' }}
                  >
                    <div>
                      <strong>{pb.title}</strong>
                      <div className="muted-sm">Trigger: {pb.trigger_condition}</div>
                    </div>
                    <button type="button" className="btn btn-secondary" onClick={() => handleAdoptPlaybook(pb)}>
                      Adopt
                    </button>
                  </div>
                ))}
              </div>
            )}
            <h4>Farm Plans</h4>
            <div className="list-stack">
              {plans.map((p) => (
                <div key={p.id} className="list-item">
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <strong>{p.title}</strong>
                    <StatusBadge status={p.mitigation_status} />
                  </div>
                  <p className="muted-sm">{p.trigger_condition}</p>
                  {canManage && p.mitigation_status !== 'completed' && (
                    <div style={{ display: 'flex', gap: '0.4rem', marginTop: '0.4rem' }}>
                      {p.mitigation_status === 'planned' && (
                        <button
                          type="button"
                          className="btn btn-secondary"
                          onClick={() => handleTransitionPlan(p.id, 'ready')}
                        >
                          Mark Ready
                        </button>
                      )}
                      {p.mitigation_status !== 'activated' && (
                        <button
                          type="button"
                          className="btn btn-secondary"
                          onClick={() => handleTransitionPlan(p.id, 'activated')}
                        >
                          Activate
                        </button>
                      )}
                      <button
                        type="button"
                        className="btn btn-primary"
                        onClick={() => handleTransitionPlan(p.id, 'completed')}
                      >
                        Complete
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
