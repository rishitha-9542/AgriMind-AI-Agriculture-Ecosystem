import { useCallback, useEffect, useMemo, useState } from 'react';
import { Compass, Download, Layers, MapPin, Sparkles, Trash2 } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { precisionApi } from '../../api/precision';
import {
  ErrorAlert,
  LoadingState,
  StatCard,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

const ZONE_COLORS = {
  high_vigor: '#2d6a4f',
  moderate_vigor: '#52b788',
  stress_dry: '#d97706',
  saline_patch: '#b42318',
  waterlogged: '#175cd3',
};

function SpatialZoneMap({ zones, selectedZoneId, onSelectZone }) {
  const rendered = useMemo(() => {
    const allPts = [];
    for (const z of zones) {
      const ring = z.geojson_polygon?.coordinates?.[0] || [];
      for (const p of ring) {
        allPts.push([Number(p[0]), Number(p[1])]);
      }
    }
    if (allPts.length === 0) return [];
    const minX = Math.min(...allPts.map((p) => p[0]));
    const maxX = Math.max(...allPts.map((p) => p[0]));
    const minY = Math.min(...allPts.map((p) => p[1]));
    const maxY = Math.max(...allPts.map((p) => p[1]));
    const spanX = Math.max(0.0001, maxX - minX);
    const spanY = Math.max(0.0001, maxY - minY);

    return zones.map((z) => {
      const ring = z.geojson_polygon?.coordinates?.[0] || [];
      const points = ring
        .map((p) => {
          const x = 20 + ((Number(p[0]) - minX) / spanX) * 440;
          const y = 200 - ((Number(p[1]) - minY) / spanY) * 180;
          return `${x.toFixed(1)},${y.toFixed(1)}`;
        })
        .join(' ');
      return { zone: z, points, color: ZONE_COLORS[z.zone_class] || '#52b788' };
    });
  }, [zones]);

  if (rendered.length === 0) {
    return <p className="muted-sm">No GeoJSON management zones mapped for this plot yet.</p>;
  }

  return (
    <svg
      viewBox="0 0 480 220"
      style={{ width: '100%', maxHeight: 240, background: '#f5f8f6', borderRadius: 8 }}
      role="img"
      aria-label="Precision Agriculture GeoJSON Zone Map"
    >
      {rendered.map(({ zone, points, color }) => (
        <polygon
          key={zone.id}
          points={points}
          fill={color}
          fillOpacity={selectedZoneId === zone.id ? 0.85 : 0.45}
          stroke={selectedZoneId === zone.id ? '#17271d' : color}
          strokeWidth={selectedZoneId === zone.id ? 2.5 : 1.5}
          style={{ cursor: 'pointer' }}
          onClick={() => onSelectZone(zone)}
        >
          <title>{`${zone.zone_name} (NDVI ${zone.ndvi_score})`}</title>
        </polygon>
      ))}
    </svg>
  );
}

export default function PrecisionAgPage() {
  const { loading: authLoading, hasPermission } = useAuth();
  const canManage = hasPermission('precision:manage');

  const [activeTab, setActiveTab] = useState('zones');
  const [plots, setPlots] = useState([]);
  const [selectedPlotId, setSelectedPlotId] = useState('');
  const [zones, setZones] = useState([]);
  const [prescriptions, setPrescriptions] = useState([]);
  const [missions, setMissions] = useState([]);
  const [applications, setApplications] = useState([]);
  const [appForm, setAppForm] = useState({ prescription_id: '', actual_quantity: '', applicator_speed_kmh: 6.5, swath_accuracy_m: 0.4 });
  const [scoutingAnalytics, setScoutingAnalytics] = useState(null);
  const [selectedZone, setSelectedZone] = useState(null);
  const [vraResult, setVraResult] = useState(null);

  const [missionForm, setMissionForm] = useState({
    title: 'Weekly Aphid & Canopy Uniformity Walk',
    target_focus: 'pest_infestation',
    scheduled_date: '2026-12-08',
    priority: 'normal',
  });
  const [obsForm, setObsForm] = useState({
    mission_id: '',
    zone_id: '',
    category: 'pest',
    severity_score: 3,
    affected_area_pct: 15,
    recommended_intervention: 'Spot spray neem 1500 ppm on southern row edge.',
  });

  const [zoneForm, setZoneForm] = useState({
    zone_code: 'Z-NORTH',
    zone_name: 'North Canopy Management Zone',
    ndvi_score: 0.42,
    ndwi_score: 0.12,
    moisture_index: 32,
    slope_pct: 1.8,
    lat_base: 19.997,
    lng_base: 73.789,
  });

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const plotsList = await apiClient
        .get('/plots', { params: { per_page: 50 } })
        .then((r) => r.data.data.items || []);
      setPlots(plotsList);

      const activePlotId = selectedPlotId || (plotsList[0]?.id ? String(plotsList[0].id) : '');
      if (activePlotId && !selectedPlotId) {
        setSelectedPlotId(activePlotId);
      }

      const [zRes, rxRes, missRes, scoutStats, appsRes] = await Promise.all([
        precisionApi.listZones(activePlotId ? { plot_id: activePlotId } : {}),
        precisionApi.listPrescriptions(activePlotId ? { plot_id: activePlotId } : {}),
        precisionApi.listMissions(activePlotId ? { plot_id: activePlotId } : {}),
        precisionApi.getScoutingAnalytics(),
        Promise.resolve(precisionApi.listApplications?.(activePlotId ? { plot_id: activePlotId } : {})).catch(() => []),
      ]);
      setZones(zRes || []);
      setPrescriptions(rxRes || []);
      setMissions(missRes || []);
      setScoutingAnalytics(scoutStats || null);
      setApplications(appsRes || []);
      if (rxRes?.length && !appForm.prescription_id) {
        const firstRx = rxRes[0];
        setAppForm((prev) => ({
          ...prev,
          prescription_id: String(firstRx.id),
          actual_quantity: String(firstRx.total_quantity_required),
        }));
      }
      if (missRes?.length && !obsForm.mission_id) {
        setObsForm((prev) => ({ ...prev, mission_id: String(missRes[0].id) }));
      }
      if (zRes?.length && !selectedZone) {
        setSelectedZone(zRes[0]);
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load Precision Agriculture console.'));
    } finally {
      setLoading(false);
    }
  }, [selectedPlotId]);

  useEffect(() => {
    if (!authLoading) {
      loadWorkspace();
    }
  }, [authLoading, selectedPlotId]);

  const handleCreateZone = async (e) => {
    e.preventDefault();
    if (!selectedPlotId) return;
    setBusy(true);
    setError('');
    setSuccess('');
    try {
      const lat = Number(zoneForm.lat_base);
      const lng = Number(zoneForm.lng_base);
      const delta = 0.0012;
      const offset = zones.length * 0.0014;
      const created = await precisionApi.createZone({
        plot_id: Number(selectedPlotId),
        zone_code: zoneForm.zone_code,
        zone_name: zoneForm.zone_name,
        ndvi_score: Number(zoneForm.ndvi_score),
        ndwi_score: Number(zoneForm.ndwi_score),
        moisture_index: Number(zoneForm.moisture_index),
        slope_pct: Number(zoneForm.slope_pct),
        geojson_polygon: {
          type: 'Polygon',
          coordinates: [
            [
              [lng + offset, lat],
              [lng + offset + delta, lat],
              [lng + offset + delta, lat + delta],
              [lng + offset, lat + delta],
              [lng + offset, lat],
            ],
          ],
        },
      });
      setSuccess(`GeoZone '${created.zone_name}' mapped (${created.area_acres} ac, class: ${created.zone_class}).`);
      setSelectedZone(created);
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to map management GeoZone.'));
    } finally {
      setBusy(false);
    }
  };

  const handleGenerateVra = async () => {
    if (!selectedPlotId) return;
    setBusy(true);
    setError('');
    setSuccess('');
    try {
      const res = await precisionApi.generateVra(selectedPlotId);
      setVraResult(res);
      setSuccess(
        `Generated ${res.prescriptions_created} VRA prescription(s) (${res.total_nitrogen_urea_kg} kg N required).`
      );
      setActiveTab('prescriptions');
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to generate Variable-Rate prescriptions.'));
    } finally {
      setBusy(false);
    }
  };

  const handleTransitionRx = async (rxId, status) => {
    setBusy(true);
    setError('');
    try {
      await precisionApi.transitionPrescription(rxId, status);
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to update prescription status.'));
    } finally {
      setBusy(false);
    }
  };

  const handleLogApplication = async (e) => {
    e.preventDefault();
    if (!appForm.prescription_id) return;
    setBusy(true);
    setError('');
    try {
      const rec = await precisionApi.logApplication(Number(appForm.prescription_id), {
        actual_quantity: Number(appForm.actual_quantity),
        applicator_speed_kmh: Number(appForm.applicator_speed_kmh),
        swath_accuracy_m: Number(appForm.swath_accuracy_m),
      });
      setSuccess(`As-applied telemetry logged (Variance: ${rec.variance_pct}%, Track: ${rec.gps_track_status}).`);
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to log closed-loop VRA telemetry.'));
    } finally {
      setBusy(false);
    }
  };

  const handleDeleteZone = async (zoneId) => {
    setBusy(true);
    setError('');
    try {
      await precisionApi.deleteZone(zoneId);
      setSuccess('Management GeoZone removed.');
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to delete GeoZone.'));
    } finally {
      setBusy(false);
    }
  };

  const handleDownloadGeojson = async () => {
    if (!selectedPlotId) return;
    try {
      const fc = await precisionApi.getPlotGeojson(selectedPlotId);
      const url = URL.createObjectURL(new Blob([JSON.stringify(fc, null, 2)], { type: 'application/geo+json' }));
      const link = document.createElement('a');
      link.href = url;
      link.download = `plot_${selectedPlotId}_zones.geojson`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to export GeoJSON.'));
    }
  };

  const handleCreateMission = async (e) => {
    e.preventDefault();
    if (!selectedPlotId) return;
    setBusy(true);
    setError('');
    try {
      const m = await precisionApi.createMission({
        plot_id: Number(selectedPlotId),
        ...missionForm,
      });
      setSuccess(`Scouting mission ${m.mission_code} scheduled.`);
      setObsForm((prev) => ({ ...prev, mission_id: String(m.id) }));
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to schedule scouting mission.'));
    } finally {
      setBusy(false);
    }
  };

  const handleAddObservation = async (e) => {
    e.preventDefault();
    if (!obsForm.mission_id) return;
    setBusy(true);
    setError('');
    try {
      await precisionApi.addObservation(obsForm.mission_id, {
        zone_id: obsForm.zone_id ? Number(obsForm.zone_id) : null,
        category: obsForm.category,
        severity_score: Number(obsForm.severity_score),
        affected_area_pct: Number(obsForm.affected_area_pct),
        recommended_intervention: obsForm.recommended_intervention,
      });
      setSuccess('Geotagged field observation logged.');
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to log scouting observation.'));
    } finally {
      setBusy(false);
    }
  };

  const handleMissionAction = async (missionId, action) => {
    setBusy(true);
    setError('');
    try {
      if (action === 'submit') {
        await precisionApi.submitMission(missionId, 'Field walk completed; recommendations attached.');
      } else {
        await precisionApi.signoffMission(missionId, 'Verified by agronomist.');
      }
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to update mission status.'));
    } finally {
      setBusy(false);
    }
  };

  if (loading && plots.length === 0) {
    return <LoadingState message="Loading Precision Agriculture Spatial Hub..." />;
  }

  const totalMappedAcres = zones.reduce((acc, z) => acc + Number(z.area_acres || 0), 0).toFixed(2);
  const meanNdvi =
    zones.length > 0
      ? (zones.reduce((acc, z) => acc + Number(z.ndvi_score || 0), 0) / zones.length).toFixed(2)
      : '—';

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Precision Agriculture & Geospatial Zones</h1>
          <p className="muted">
            Map plot GeoJSON sub-zones, analyze NDVI/NDWI stress variability, and generate variable-rate fertilizer maps.
          </p>
        </div>
        <div className="header-actions">
          <select
            className="select-inline"
            value={selectedPlotId}
            onChange={(e) => setSelectedPlotId(e.target.value)}
            aria-label="Select plot for precision mapping"
          >
            {plots.map((pl) => (
              <option key={pl.id} value={pl.id}>
                {pl.name} ({pl.area_acres} ac)
              </option>
            ))}
          </select>
          <button type="button" className="btn btn-secondary" onClick={handleDownloadGeojson} disabled={!selectedPlotId}>
            <Download size={15} /> GeoJSON
          </button>
          {canManage && selectedPlotId && (
            <button type="button" className="btn btn-primary" onClick={handleGenerateVra} disabled={busy}>
              <Sparkles size={15} /> Generate VRA Map
            </button>
          )}
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      <div className="stats-grid">
        <StatCard title="Mapped Sub-Zones" value={zones.length} icon={Layers} />
        <StatCard title="Mapped Acres" value={`${totalMappedAcres} ac`} icon={MapPin} />
        <StatCard title="Mean Zone NDVI" value={meanNdvi} icon={Compass} />
        <StatCard title="VRA Prescriptions" value={prescriptions.length} icon={Sparkles} />
      </div>

      <div className="tabs-bar">
        <button
          type="button"
          className={`tab-btn ${activeTab === 'zones' ? 'active' : ''}`}
          onClick={() => setActiveTab('zones')}
        >
          Spatial Zones Map ({zones.length})
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'prescriptions' ? 'active' : ''}`}
          onClick={() => setActiveTab('prescriptions')}
        >
          Variable-Rate Prescriptions ({prescriptions.length})
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'scouting' ? 'active' : ''}`}
          onClick={() => setActiveTab('scouting')}
        >
          Field Scouting Missions ({missions.length})
        </button>
      </div>

      {activeTab === 'zones' && (
        <div className="split-grid">
          <div className="card">
            <h3>Plot GeoJSON Variability Map</h3>
            <SpatialZoneMap zones={zones} selectedZoneId={selectedZone?.id} onSelectZone={setSelectedZone} />
            <div className="list-stack" style={{ marginTop: '1rem' }}>
              {zones.map((z) => (
                <div
                  key={z.id}
                  className="list-item"
                  style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}
                >
                  <div>
                    <strong>
                      {z.zone_name} (<code>{z.zone_code}</code>)
                    </strong>
                    <div className="muted-sm">
                      {z.area_acres} ac · NDVI: {z.ndvi_score} · NDWI: {z.ndwi_score} · Moisture: {z.moisture_index}%
                    </div>
                  </div>
                  <div style={{ display: 'flex', gap: '0.4rem', alignItems: 'center' }}>
                    <StatusBadge status={z.zone_class} />
                    {canManage && (
                      <button
                        type="button"
                        className="btn btn-secondary"
                        onClick={() => handleDeleteZone(z.id)}
                        aria-label={`Delete zone ${z.zone_code}`}
                      >
                        <Trash2 size={14} />
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {canManage && (
            <form className="card" onSubmit={handleCreateZone}>
              <h3>Map New GeoJSON Management Zone</h3>
              <div className="form-grid">
                <label>
                  Zone Code *
                  <input
                    required
                    value={zoneForm.zone_code}
                    onChange={(e) => setZoneForm({ ...zoneForm, zone_code: e.target.value })}
                  />
                </label>
                <label>
                  Zone Name *
                  <input
                    required
                    value={zoneForm.zone_name}
                    onChange={(e) => setZoneForm({ ...zoneForm, zone_name: e.target.value })}
                  />
                </label>
                <label>
                  NDVI (-1 to 1)
                  <input
                    type="number"
                    step="0.01"
                    min="-1"
                    max="1"
                    value={zoneForm.ndvi_score}
                    onChange={(e) => setZoneForm({ ...zoneForm, ndvi_score: e.target.value })}
                  />
                </label>
                <label>
                  NDWI (-1 to 1)
                  <input
                    type="number"
                    step="0.01"
                    min="-1"
                    max="1"
                    value={zoneForm.ndwi_score}
                    onChange={(e) => setZoneForm({ ...zoneForm, ndwi_score: e.target.value })}
                  />
                </label>
                <label>
                  Moisture Index (%)
                  <input
                    type="number"
                    min="0"
                    max="100"
                    value={zoneForm.moisture_index}
                    onChange={(e) => setZoneForm({ ...zoneForm, moisture_index: e.target.value })}
                  />
                </label>
                <label>
                  Slope (%)
                  <input
                    type="number"
                    step="0.1"
                    value={zoneForm.slope_pct}
                    onChange={(e) => setZoneForm({ ...zoneForm, slope_pct: e.target.value })}
                  />
                </label>
              </div>
              <div className="form-actions">
                <button type="submit" className="btn btn-primary" disabled={busy || !selectedPlotId}>
                  Add Spatial Zone
                </button>
              </div>
            </form>
          )}
        </div>
      )}

      {activeTab === 'prescriptions' && (
        <div className="card">
          <h3>Variable-Rate Prescriptions</h3>
          {vraResult && (
            <p className="muted-sm" style={{ marginBottom: '0.75rem' }}>
              Total N Required: <strong>{vraResult.total_nitrogen_urea_kg} kg</strong> · Inventory On Hand:{' '}
              <strong>{vraResult.inventory_stock_kg} kg</strong> · Shortfall:{' '}
              <strong>{vraResult.inventory_shortfall_kg} kg</strong>
            </p>
          )}
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Zone</th>
                  <th>Input</th>
                  <th>Rate / Acre</th>
                  <th>Total Qty</th>
                  <th>Rationale</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {prescriptions.map((rx) => (
                  <tr key={rx.id}>
                    <td>{rx.zone_name || rx.zone_code}</td>
                    <td>{rx.input_category}</td>
                    <td>
                      {rx.target_rate_per_acre} {rx.unit}
                    </td>
                    <td>
                      {rx.total_quantity_required} {rx.unit}
                    </td>
                    <td className="muted-sm">{rx.rationale}</td>
                    <td>
                      <StatusBadge status={rx.status} />
                    </td>
                    <td>
                      {canManage && rx.status === 'draft' && (
                        <button
                          type="button"
                          className="btn btn-secondary"
                          onClick={() => handleTransitionRx(rx.id, 'approved')}
                        >
                          Approve
                        </button>
                      )}
                      {canManage && rx.status === 'approved' && (
                        <button
                          type="button"
                          className="btn btn-primary"
                          onClick={() => handleTransitionRx(rx.id, 'applied')}
                        >
                          Mark Applied
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {canManage && prescriptions.length > 0 && (
            <form onSubmit={handleLogApplication} style={{ marginTop: '1rem', borderTop: '1px solid #e2e8f0', paddingTop: '0.85rem' }}>
              <h4>Record Closed-Loop As-Applied VRA Telemetry</h4>
              <div className="form-grid">
                <label>
                  Prescription *
                  <select
                    required
                    value={appForm.prescription_id}
                    onChange={(e) => setAppForm({ ...appForm, prescription_id: e.target.value })}
                  >
                    {prescriptions.map((rx) => (
                      <option key={rx.id} value={rx.id}>
                        {rx.zone_code || rx.zone_name} — {rx.input_category} ({rx.total_quantity_required} {rx.unit})
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Actual Applied Qty *
                  <input
                    type="number"
                    step="0.1"
                    required
                    value={appForm.actual_quantity}
                    onChange={(e) => setAppForm({ ...appForm, actual_quantity: e.target.value })}
                  />
                </label>
                <label>
                  Speed (km/h)
                  <input
                    type="number"
                    step="0.1"
                    value={appForm.applicator_speed_kmh}
                    onChange={(e) => setAppForm({ ...appForm, applicator_speed_kmh: e.target.value })}
                  />
                </label>
                <label>
                  Swath Error (m)
                  <input
                    type="number"
                    step="0.1"
                    value={appForm.swath_accuracy_m}
                    onChange={(e) => setAppForm({ ...appForm, swath_accuracy_m: e.target.value })}
                  />
                </label>
              </div>
              <div className="form-actions">
                <button type="submit" className="btn btn-primary btn-sm" disabled={busy}>
                  Log As-Applied Telemetry
                </button>
              </div>
            </form>
          )}

          {applications.length > 0 && (
            <div className="table-wrap" style={{ marginTop: '0.85rem' }}>
              <table>
                <thead>
                  <tr>
                    <th>Zone</th>
                    <th>Planned vs Actual</th>
                    <th>Variance</th>
                    <th>Speed / Swath</th>
                    <th>Track Status</th>
                  </tr>
                </thead>
                <tbody>
                  {applications.map((a) => (
                    <tr key={a.id}>
                      <td>{a.zone_code}</td>
                      <td>
                        {a.planned_quantity} vs <strong>{a.actual_quantity}</strong>
                      </td>
                      <td>{a.variance_pct}%</td>
                      <td>
                        {a.applicator_speed_kmh} km/h · {a.swath_accuracy_m} m
                      </td>
                      <td>
                        <StatusBadge status={a.gps_track_status === 'verified' ? 'active' : 'warning'} label={a.gps_track_status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {activeTab === 'scouting' && (
        <div className="split-grid">
          <div className="card">
            <h3>Scouting Missions & Signoff</h3>
            {scoutingAnalytics && (
              <p className="muted-sm" style={{ marginBottom: '0.6rem' }}>
                Total Missions: <strong>{scoutingAnalytics.total_missions}</strong> · Signed Off:{' '}
                <strong>{scoutingAnalytics.signed_off_missions}</strong> · Mean Severity:{' '}
                <strong>{scoutingAnalytics.mean_severity_score}/5</strong>
              </p>
            )}
            <div className="list-stack">
              {missions.map((m) => (
                <div key={m.id} className="list-item">
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <strong>
                      {m.title} (<code>{m.mission_code}</code>)
                    </strong>
                    <StatusBadge status={m.status} />
                  </div>
                  <p className="muted-sm">
                    Date: {m.scheduled_date} · Priority: {m.priority} · Findings: {m.observations_count} (Max Sev{' '}
                    {m.max_severity_score}/5)
                  </p>
                  {canManage && m.status !== 'signed_off' && (
                    <div style={{ display: 'flex', gap: '0.4rem', marginTop: '0.4rem' }}>
                      {m.status !== 'submitted' && (
                        <button
                          type="button"
                          className="btn btn-secondary"
                          onClick={() => handleMissionAction(m.id, 'submit')}
                        >
                          Submit Findings
                        </button>
                      )}
                      <button
                        type="button"
                        className="btn btn-primary"
                        onClick={() => handleMissionAction(m.id, 'signoff')}
                      >
                        Sign Off
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>

          {canManage && (
            <div className="card">
              <form onSubmit={handleCreateMission} style={{ marginBottom: '1.25rem' }}>
                <h3>Schedule Scouting Walk</h3>
                <div className="form-grid">
                  <label>
                    Mission Title *
                    <input
                      required
                      value={missionForm.title}
                      onChange={(e) => setMissionForm({ ...missionForm, title: e.target.value })}
                    />
                  </label>
                  <label>
                    Focus Area
                    <select
                      value={missionForm.target_focus}
                      onChange={(e) => setMissionForm({ ...missionForm, target_focus: e.target.value })}
                    >
                      <option value="pest_infestation">Pest Infestation</option>
                      <option value="weed_pressure">Weed Pressure</option>
                      <option value="emergence_count">Emergence Count</option>
                      <option value="irrigation_uniformity">Irrigation Uniformity</option>
                      <option value="nutrient_deficiency">Nutrient Deficiency</option>
                    </select>
                  </label>
                  <label>
                    Scheduled Date
                    <input
                      type="date"
                      value={missionForm.scheduled_date}
                      onChange={(e) => setMissionForm({ ...missionForm, scheduled_date: e.target.value })}
                    />
                  </label>
                  <label>
                    Priority
                    <select
                      value={missionForm.priority}
                      onChange={(e) => setMissionForm({ ...missionForm, priority: e.target.value })}
                    >
                      <option value="low">Low</option>
                      <option value="normal">Normal</option>
                      <option value="high">High</option>
                      <option value="urgent">Urgent</option>
                    </select>
                  </label>
                </div>
                <div className="form-actions">
                  <button type="submit" className="btn btn-primary" disabled={busy || !selectedPlotId}>
                    Create Mission
                  </button>
                </div>
              </form>

              {missions.length > 0 && (
                <form onSubmit={handleAddObservation}>
                  <h3>Log Zone Observation Point</h3>
                  <div className="form-grid">
                    <label>
                      Mission
                      <select
                        value={obsForm.mission_id}
                        onChange={(e) => setObsForm({ ...obsForm, mission_id: e.target.value })}
                      >
                        {missions.map((m) => (
                          <option key={m.id} value={m.id}>
                            {m.mission_code} — {m.title}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label>
                      Sub-Zone
                      <select
                        value={obsForm.zone_id}
                        onChange={(e) => setObsForm({ ...obsForm, zone_id: e.target.value })}
                      >
                        <option value="">Entire Plot</option>
                        {zones.map((z) => (
                          <option key={z.id} value={z.id}>
                            {z.zone_code} — {z.zone_name}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label>
                      Category
                      <select
                        value={obsForm.category}
                        onChange={(e) => setObsForm({ ...obsForm, category: e.target.value })}
                      >
                        <option value="pest">Pest</option>
                        <option value="weed">Weed</option>
                        <option value="disease">Disease</option>
                        <option value="moisture">Moisture</option>
                        <option value="crop_stand">Crop Stand</option>
                      </select>
                    </label>
                    <label>
                      Severity (1-5)
                      <input
                        type="number"
                        min="1"
                        max="5"
                        value={obsForm.severity_score}
                        onChange={(e) => setObsForm({ ...obsForm, severity_score: e.target.value })}
                      />
                    </label>
                  </div>
                  <div className="form-actions">
                    <button type="submit" className="btn btn-secondary" disabled={busy}>
                      Add Observation Point
                    </button>
                  </div>
                </form>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
