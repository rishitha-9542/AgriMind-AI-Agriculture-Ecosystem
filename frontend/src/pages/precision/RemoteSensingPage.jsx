import { useCallback, useEffect, useMemo, useState } from 'react';
import { Plane, Radar, Satellite } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { remoteSensingApi } from '../../api/remoteSensing';
import DataTable from '../../components/common/DataTable';
import { ErrorAlert, LoadingState, StatCard, StatusBadge, SuccessAlert } from '../../components/common/UiComponents';
import { GaugeMeter, HeatMatrixGrid, TrendLineChart } from '../../components/charts';

export default function RemoteSensingPage() {
  const [farms, setFarms] = useState([]);
  const [plots, setPlots] = useState([]);
  const [passes, setPasses] = useState([]);
  const [indices, setIndices] = useState([]);
  const [flights, setFlights] = useState([]);
  const [phenology, setPhenology] = useState(null);
  const [selectedPlotId, setSelectedPlotId] = useState('');
  const [activeTab, setActiveTab] = useState('indices');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const [passForm, setPassForm] = useState({
    farm_id: '',
    provider: 'Sentinel-2-L2A',
    tile_id: 'T43QFA',
    cloud_cover_pct: 6,
  });

  const [ingestForm, setIngestForm] = useState({
    days_after_sowing: 45,
    red: 0.05,
    green: 0.08,
    blue: 0.03,
    nir: 0.46,
  });

  const [flightForm, setFlightForm] = useState({
    mission_type: 'multispectral_survey',
    altitude_m: 45,
    swath_width_m: 18,
    overlap_pct: 75,
    scheduled_date: new Date().toISOString().slice(0, 10),
  });

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [fRes, pRes, passRes, idxRes, uavRes] = await Promise.all([
        apiClient.get('/farms', { params: { per_page: 50 } }),
        apiClient.get('/plots', { params: { per_page: 100 } }),
        remoteSensingApi.listPasses({ per_page: 30 }),
        remoteSensingApi.listIndices(),
        remoteSensingApi.listDroneFlights(),
      ]);
      const farmRows = fRes.data?.data?.items || [];
      const plotRows = pRes.data?.data?.items || [];
      setFarms(farmRows);
      setPlots(plotRows);
      setPasses(passRes.data?.data?.items || []);
      setIndices(idxRes.data?.data?.items || []);
      setFlights(uavRes.data?.data?.items || []);
      if (farmRows.length && !passForm.farm_id) {
        setPassForm((prev) => ({ ...prev, farm_id: String(farmRows[0].id) }));
      }
      if (plotRows.length && !selectedPlotId) {
        setSelectedPlotId(String(plotRows[0].id));
      }
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [passForm.farm_id, selectedPlotId]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const loadPhenology = async (pid) => {
    if (!pid) return;
    try {
      const res = await remoteSensingApi.getPhenology(pid);
      setPhenology(res.data?.data || null);
    } catch {
      setPhenology(null);
    }
  };

  useEffect(() => {
    if (selectedPlotId) {
      loadPhenology(selectedPlotId);
    }
  }, [selectedPlotId, indices.length]);

  const handleLogPass = async (e) => {
    e.preventDefault();
    setError('');
    setNotice('');
    try {
      await remoteSensingApi.createPass({
        farm_id: Number(passForm.farm_id),
        provider: passForm.provider,
        tile_id: passForm.tile_id,
        cloud_cover_pct: Number(passForm.cloud_cover_pct),
      });
      setNotice('Satellite overpass logged.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleIngest = async (e) => {
    e.preventDefault();
    if (!selectedPlotId) return;
    setError('');
    setNotice('');
    try {
      await remoteSensingApi.ingestSpectral({
        plot_id: Number(selectedPlotId),
        days_after_sowing: Number(ingestForm.days_after_sowing),
        pixels: [
          {
            cell_id: 'Z1',
            red: Number(ingestForm.red),
            green: Number(ingestForm.green),
            blue: Number(ingestForm.blue),
            nir: Number(ingestForm.nir),
          },
          {
            cell_id: 'Z2',
            red: Math.min(0.95, Number(ingestForm.red) + 0.02),
            green: Number(ingestForm.green),
            blue: Number(ingestForm.blue),
            nir: Math.max(0.05, Number(ingestForm.nir) - 0.04),
          },
        ],
      });
      setNotice('Spectral indices calculated and persisted.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleCreateFlight = async (e) => {
    e.preventDefault();
    if (!selectedPlotId) return;
    setError('');
    setNotice('');
    try {
      await remoteSensingApi.createDroneFlight({
        plot_id: Number(selectedPlotId),
        mission_type: flightForm.mission_type,
        altitude_m: Number(flightForm.altitude_m),
        swath_width_m: Number(flightForm.swath_width_m),
        overlap_pct: Number(flightForm.overlap_pct),
        scheduled_date: flightForm.scheduled_date,
      });
      setNotice('Drone flight mission planned.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleFlightTransition = async (flightId, status) => {
    try {
      await remoteSensingApi.transitionDroneFlight(flightId, status);
      setNotice(`Drone flight marked ${status}.`);
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const plotIndices = useMemo(
    () => indices.filter((i) => !selectedPlotId || String(i.plot_id) === String(selectedPlotId)),
    [indices, selectedPlotId]
  );

  const ndviChartSeries = useMemo(
    () => [
      {
        name: 'Mean NDVI',
        color: '#2f6f3e',
        data: plotIndices.map((i) => ({ x: `DAS ${i.days_after_sowing}`, y: i.ndvi_mean })),
      },
      {
        name: 'Mean NDRE',
        color: '#0284c7',
        data: plotIndices.map((i) => ({ x: `DAS ${i.days_after_sowing}`, y: i.ndre_mean })),
      },
    ],
    [plotIndices]
  );

  const latestNdviPct = plotIndices.length ? plotIndices[plotIndices.length - 1].ndvi_mean * 100 : 0;

  if (loading) return <LoadingState message="Loading satellite and UAV telemetry..." />;

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Satellite &amp; Drone Remote Sensing</h1>
          <p className="muted">Multispectral NDVI/NDRE canopy vigor tracking, phenology curves &amp; UAV mission planner.</p>
        </div>
        <div className="inline-actions">
          <label className="inline-label">
            <span>Active Plot:</span>
            <select value={selectedPlotId} onChange={(e) => setSelectedPlotId(e.target.value)}>
              {plots.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} ({p.current_crop || 'Fallow'})
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={notice} onDismiss={() => setNotice('')} />

      <div className="stats-grid">
        <StatCard title="Satellite Passes" value={passes.length} icon={Satellite} />
        <StatCard title="Spectral Captures" value={plotIndices.length} icon={Radar} />
        <StatCard title="UAV Missions" value={flights.length} icon={Plane} />
        <StatCard
          title="Phenology Phase"
          value={phenology ? phenology.phenology_phase.replace(/_/g, ' ') : 'Need 2+ passes'}
        />
      </div>

      <div className="grid-2">
        <TrendLineChart title="Canopy NDVI & NDRE Progression" series={ndviChartSeries} />
        <div className="grid-2">
          <GaugeMeter title="Latest Canopy Vigor" value={latestNdviPct} subtitle="Scaled NDVI (0-100)" />
          <HeatMatrixGrid
            title="Recent Plot NDVI Grid"
            columns={3}
            cells={plotIndices.slice(-6).map((i) => ({
              id: i.id,
              label: `DAS ${i.days_after_sowing}`,
              value: i.ndvi_mean,
            }))}
          />
        </div>
      </div>

      <div className="tabs-row">
        <button type="button" className={`tab-btn ${activeTab === 'indices' ? 'active' : ''}`} onClick={() => setActiveTab('indices')}>
          Spectral Indices
        </button>
        <button type="button" className={`tab-btn ${activeTab === 'passes' ? 'active' : ''}`} onClick={() => setActiveTab('passes')}>
          Satellite Overpasses
        </button>
        <button type="button" className={`tab-btn ${activeTab === 'uav' ? 'active' : ''}`} onClick={() => setActiveTab('uav')}>
          Drone Flight Missions
        </button>
      </div>

      {activeTab === 'indices' && (
        <div className="grid-2">
          <form className="card form-grid" onSubmit={handleIngest}>
            <h3>Ingest Plot Spectral Reflectance</h3>
            <label>
              Days After Sowing
              <input
                type="number"
                value={ingestForm.days_after_sowing}
                onChange={(e) => setIngestForm({ ...ingestForm, days_after_sowing: e.target.value })}
                required
              />
            </label>
            <label>
              Red Reflectance (0..1)
              <input
                type="number"
                step="0.01"
                value={ingestForm.red}
                onChange={(e) => setIngestForm({ ...ingestForm, red: e.target.value })}
                required
              />
            </label>
            <label>
              NIR Reflectance (0..1)
              <input
                type="number"
                step="0.01"
                value={ingestForm.nir}
                onChange={(e) => setIngestForm({ ...ingestForm, nir: e.target.value })}
                required
              />
            </label>
            <button type="submit" className="btn btn-primary">Compute &amp; Store Indices</button>
          </form>

          <div className="card">
            <h3>Vegetation Index History</h3>
            <DataTable
              rows={plotIndices}
              exportFilename="plot-spectral-indices.csv"
              columns={[
                { key: 'days_after_sowing', label: 'DAS' },
                { key: 'ndvi_mean', label: 'NDVI' },
                { key: 'ndre_mean', label: 'NDRE' },
                { key: 'ndwi_mean', label: 'NDWI' },
                { key: 'dominant_vigor_class', label: 'Vigor', render: (r) => <StatusBadge status={r.dominant_vigor_class} /> },
              ]}
            />
          </div>
        </div>
      )}

      {activeTab === 'passes' && (
        <div className="grid-2">
          <form className="card form-grid" onSubmit={handleLogPass}>
            <h3>Register Satellite Pass</h3>
            <label>
              Farm
              <select value={passForm.farm_id} onChange={(e) => setPassForm({ ...passForm, farm_id: e.target.value })}>
                {farms.map((f) => (
                  <option key={f.id} value={f.id}>{f.name}</option>
                ))}
              </select>
            </label>
            <label>
              Provider
              <input value={passForm.provider} onChange={(e) => setPassForm({ ...passForm, provider: e.target.value })} required />
            </label>
            <label>
              Tile ID
              <input value={passForm.tile_id} onChange={(e) => setPassForm({ ...passForm, tile_id: e.target.value })} required />
            </label>
            <label>
              Cloud Cover %
              <input
                type="number"
                step="0.5"
                value={passForm.cloud_cover_pct}
                onChange={(e) => setPassForm({ ...passForm, cloud_cover_pct: e.target.value })}
                required
              />
            </label>
            <button type="submit" className="btn btn-primary">Log Satellite Pass</button>
          </form>

          <div className="card">
            <h3>Logged Overpasses</h3>
            <DataTable
              rows={passes}
              columns={[
                { key: 'tile_id', label: 'Tile' },
                { key: 'provider', label: 'Provider' },
                { key: 'cloud_cover_pct', label: 'Cloud %' },
                { key: 'qa_status', label: 'QA', render: (r) => <StatusBadge status={r.qa_status} /> },
              ]}
            />
          </div>
        </div>
      )}

      {activeTab === 'uav' && (
        <div className="grid-2">
          <form className="card form-grid" onSubmit={handleCreateFlight}>
            <h3>Plan Autonomous UAV Mission</h3>
            <label>
              Mission Type
              <select value={flightForm.mission_type} onChange={(e) => setFlightForm({ ...flightForm, mission_type: e.target.value })}>
                <option value="multispectral_survey">Multispectral Survey</option>
                <option value="rgb_orthomosaic">RGB Orthomosaic</option>
                <option value="thermal_stress">Thermal Canopy Scan</option>
                <option value="spot_spray">Precision Spot Spray</option>
              </select>
            </label>
            <label>
              Altitude (m)
              <input type="number" value={flightForm.altitude_m} onChange={(e) => setFlightForm({ ...flightForm, altitude_m: e.target.value })} required />
            </label>
            <label>
              Scheduled Date
              <input type="date" value={flightForm.scheduled_date} onChange={(e) => setFlightForm({ ...flightForm, scheduled_date: e.target.value })} required />
            </label>
            <button type="submit" className="btn btn-primary">Generate Flight Plan</button>
          </form>

          <div className="card">
            <h3>UAV Mission Queue</h3>
            <DataTable
              rows={flights}
              columns={[
                { key: 'mission_code', label: 'Mission' },
                { key: 'mission_type', label: 'Type' },
                { key: 'estimated_flight_minutes', label: 'Est. Min' },
                { key: 'battery_packs_required', label: 'Batteries' },
                { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
                {
                  key: 'actions',
                  label: 'Action',
                  sortable: false,
                  render: (r) =>
                    r.status === 'planned' ? (
                      <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleFlightTransition(r.id, 'completed')}>
                        Complete
                      </button>
                    ) : null,
                },
              ]}
            />
          </div>
        </div>
      )}
    </div>
  );
}
