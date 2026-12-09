import { useCallback, useEffect, useState } from 'react';
import { FlaskConical, ShieldCheck, Sprout } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { agronomyRxApi } from '../../api/agronomyRx';
import DataTable from '../../components/common/DataTable';
import { ErrorAlert, LoadingState, StatCard, StatusBadge, SuccessAlert } from '../../components/common/UiComponents';
import { RadarSuitabilityChart } from '../../components/charts';
import { formatInr } from '../../utils/formatters';

export default function AgronomyPrescriptionsPage() {
  const [farms, setFarms] = useState([]);
  const [plots, setPlots] = useState([]);
  const [blends, setBlends] = useState([]);
  const [pestAlerts, setPestAlerts] = useState([]);
  const [seedCerts, setSeedCerts] = useState([]);
  const [activeTab, setActiveTab] = useState('nutrients');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const [nutForm, setNutForm] = useState({ plot_id: '', crop_name: 'wheat', target_yield_t_ha: 5.2 });
  const [pestForm, setPestForm] = useState({ plot_id: '', pest_key: 'fall_armyworm', starting_gdd: 25 });
  const [seedForm, setSeedForm] = useState({ farm_id: '', crop: 'wheat', initial_germination_pct: 92, moisture_pct: 10.5, storage_temp_c: 20, storage_days: 120 });

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [fRes, pRes, bRes, ipmRes, sRes] = await Promise.all([
        apiClient.get('/farms', { params: { per_page: 50 } }),
        apiClient.get('/plots', { params: { per_page: 100 } }),
        agronomyRxApi.listNutrients(),
        agronomyRxApi.listPestIpm(),
        agronomyRxApi.listSeedCerts(),
      ]);
      const farmRows = fRes.data?.data?.items || [];
      const plotRows = pRes.data?.data?.items || [];
      setFarms(farmRows);
      setPlots(plotRows);
      setBlends(bRes.data?.data?.items || []);
      setPestAlerts(ipmRes.data?.data?.items || []);
      setSeedCerts(sRes.data?.data?.items || []);
      if (farmRows.length && !seedForm.farm_id) setSeedForm((p) => ({ ...p, farm_id: String(farmRows[0].id) }));
      if (plotRows.length && !nutForm.plot_id) {
        const pid = String(plotRows[0].id);
        setNutForm((p) => ({ ...p, plot_id: pid }));
        setPestForm((p) => ({ ...p, plot_id: pid }));
      }
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [nutForm.plot_id, seedForm.farm_id]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleGenBlend = async (e) => {
    e.preventDefault();
    try {
      await agronomyRxApi.generateNutrientBlend({
        plot_id: Number(nutForm.plot_id),
        crop_name: nutForm.crop_name,
        target_yield_t_ha: Number(nutForm.target_yield_t_ha),
      });
      setNotice('pH-calibrated fertilizer blend prescription generated.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleEvalPest = async (e) => {
    e.preventDefault();
    try {
      await agronomyRxApi.evaluatePestIpm({
        plot_id: Number(pestForm.plot_id),
        pest_key: pestForm.pest_key,
        starting_gdd: Number(pestForm.starting_gdd),
      });
      setNotice('GDD pest lifecycle alert simulated.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleCertSeed = async (e) => {
    e.preventDefault();
    try {
      await agronomyRxApi.certifySeedLot({
        ...seedForm,
        farm_id: Number(seedForm.farm_id),
        initial_germination_pct: Number(seedForm.initial_germination_pct),
        moisture_pct: Number(seedForm.moisture_pct),
        storage_temp_c: Number(seedForm.storage_temp_c),
        storage_days: Number(seedForm.storage_days),
      });
      setNotice('Seed lot Ellis-Roberts viability assay saved.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  if (loading) return <LoadingState message="Loading agronomy prescription engine..." />;

  const latestDef = blends[0]?.deficit || {};

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Agronomy Prescriptions, Pest IPM &amp; Seed Viability</h1>
          <p className="muted">Least-cost NPK+Zn fertilizer blends, degree-day pest windows &amp; seed germination assays.</p>
        </div>
      </div>
      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={notice} onDismiss={() => setNotice('')} />

      <div className="stats-grid">
        <StatCard title="Nutrient Blends" value={blends.length} icon={FlaskConical} />
        <StatCard title="Pest IPM Alerts" value={pestAlerts.length} icon={ShieldCheck} />
        <StatCard title="Seed Certifications" value={seedCerts.length} icon={Sprout} />
        <StatCard title="Viable Seed Lots" value={seedCerts.filter((s) => s.certified_viable).length} />
      </div>

      {blends.length > 0 && (
        <RadarSuitabilityChart
          title={`Latest Nutrient Deficit Profile (${blends[0].crop_name})`}
          axes={[
            { label: 'N (kg)', value: Math.min(250, latestDef.N || 0), max: 250 },
            { label: 'P2O5 (kg)', value: Math.min(120, latestDef.P2O5 || 0), max: 120 },
            { label: 'K2O (kg)', value: Math.min(180, latestDef.K2O || 0), max: 180 },
            { label: 'S (kg)', value: Math.min(40, latestDef.S || 0), max: 40 },
          ]}
        />
      )}

      <div className="tabs-row">
        <button type="button" className={`tab-btn ${activeTab === 'nutrients' ? 'active' : ''}`} onClick={() => setActiveTab('nutrients')}>Nutrient Blends</button>
        <button type="button" className={`tab-btn ${activeTab === 'pest' ? 'active' : ''}`} onClick={() => setActiveTab('pest')}>Pest GDD IPM</button>
        <button type="button" className={`tab-btn ${activeTab === 'seed' ? 'active' : ''}`} onClick={() => setActiveTab('seed')}>Seed Viability</button>
      </div>

      {activeTab === 'nutrients' && (
        <div className="grid-2">
          <form className="card form-grid" onSubmit={handleGenBlend}>
            <h3>Generate Nutrient Blend</h3>
            <label>Plot
              <select value={nutForm.plot_id} onChange={(e) => setNutForm({ ...nutForm, plot_id: e.target.value })}>
                {plots.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
              </select>
            </label>
            <label>Crop <input value={nutForm.crop_name} onChange={(e) => setNutForm({ ...nutForm, crop_name: e.target.value })} required /></label>
            <label>Target Yield (t/ha) <input type="number" step="0.2" value={nutForm.target_yield_t_ha} onChange={(e) => setNutForm({ ...nutForm, target_yield_t_ha: e.target.value })} required /></label>
            <button type="submit" className="btn btn-primary">Solve Fertilizer Blend</button>
          </form>
          <div className="card">
            <h3>Prescribed Blends</h3>
            <DataTable
              rows={blends}
              exportFilename="nutrient-prescriptions.csv"
              columns={[
                { key: 'plot_name', label: 'Plot' },
                { key: 'crop_name', label: 'Crop' },
                { key: 'target_yield_t_ha', label: 'Target (t/ha)' },
                { key: 'total_product_kg', label: 'Total (kg)' },
                { key: 'estimated_cost_inr', label: 'Est. Cost', render: (r) => formatInr(r.estimated_cost_inr) },
              ]}
            />
          </div>
        </div>
      )}

      {activeTab === 'pest' && (
        <div className="grid-2">
          <form className="card form-grid" onSubmit={handleEvalPest}>
            <h3>Simulate Pest GDD Lifecycle</h3>
            <label>Plot
              <select value={pestForm.plot_id} onChange={(e) => setPestForm({ ...pestForm, plot_id: e.target.value })}>
                {plots.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
              </select>
            </label>
            <label>Pest Species
              <select value={pestForm.pest_key} onChange={(e) => setPestForm({ ...pestForm, pest_key: e.target.value })}>
                <option value="fall_armyworm">Fall Armyworm</option>
                <option value="pink_bollworm">Pink Bollworm</option>
                <option value="rice_stem_borer">Rice Stem Borer</option>
                <option value="mustard_aphid">Mustard Aphid</option>
              </select>
            </label>
            <label>Starting Biofix GDD <input type="number" value={pestForm.starting_gdd} onChange={(e) => setPestForm({ ...pestForm, starting_gdd: e.target.value })} /></label>
            <button type="submit" className="btn btn-primary">Run GDD Lifecycle</button>
          </form>
          <div className="card">
            <h3>IPM Action Queue</h3>
            <DataTable
              rows={pestAlerts}
              columns={[
                { key: 'pest_key', label: 'Pest' },
                { key: 'cumulative_gdd', label: 'Cum. GDD' },
                { key: 'current_stage', label: 'Stage' },
                { key: 'action_urgency', label: 'Urgency', render: (r) => <StatusBadge status={r.action_urgency} /> },
              ]}
            />
          </div>
        </div>
      )}

      {activeTab === 'seed' && (
        <div className="grid-2">
          <form className="card form-grid" onSubmit={handleCertSeed}>
            <h3>Assay Seed Lot Viability</h3>
            <label>Farm
              <select value={seedForm.farm_id} onChange={(e) => setSeedForm({ ...seedForm, farm_id: e.target.value })}>
                {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
              </select>
            </label>
            <label>Crop <input value={seedForm.crop} onChange={(e) => setSeedForm({ ...seedForm, crop: e.target.value })} required /></label>
            <label>Initial Germ % <input type="number" value={seedForm.initial_germination_pct} onChange={(e) => setSeedForm({ ...seedForm, initial_germination_pct: e.target.value })} required /></label>
            <label>Moisture % <input type="number" step="0.5" value={seedForm.moisture_pct} onChange={(e) => setSeedForm({ ...seedForm, moisture_pct: e.target.value })} required /></label>
            <label>Storage Temp (°C) <input type="number" value={seedForm.storage_temp_c} onChange={(e) => setSeedForm({ ...seedForm, storage_temp_c: e.target.value })} required /></label>
            <label>Storage Days <input type="number" value={seedForm.storage_days} onChange={(e) => setSeedForm({ ...seedForm, storage_days: e.target.value })} required /></label>
            <button type="submit" className="btn btn-primary">Certify Seed Lot</button>
          </form>
          <div className="card">
            <h3>Seed Certification Ledger</h3>
            <DataTable
              rows={seedCerts}
              columns={[
                { key: 'lot_code', label: 'Lot' },
                { key: 'crop', label: 'Crop' },
                { key: 'predicted_germination_pct', label: 'Pred Germ %' },
                { key: 'remaining_certified_days', label: 'Safe Days' },
                { key: 'certified_viable', label: 'Viable', render: (r) => <StatusBadge status={String(r.certified_viable)} /> },
              ]}
            />
          </div>
        </div>
      )}
    </div>
  );
}
