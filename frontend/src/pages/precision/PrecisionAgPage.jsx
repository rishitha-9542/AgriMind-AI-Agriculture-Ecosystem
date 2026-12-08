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
  const [selectedZone, setSelectedZone] = useState(null);
  const [vraResult, setVraResult] = useState(null);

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

      const [zRes, rxRes] = await Promise.all([
        precisionApi.listZones(activePlotId ? { plot_id: activePlotId } : {}),
        precisionApi.listPrescriptions(activePlotId ? { plot_id: activePlotId } : {}),
      ]);
      setZones(zRes || []);
      setPrescriptions(rxRes || []);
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
        </div>
      )}
    </div>
  );
}
