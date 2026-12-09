import { useCallback, useEffect, useState } from 'react';
import { FlaskConical, Leaf } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { microbiomeApi } from '../../api/soilMicrobiome';
import DataTable from '../../components/common/DataTable';
import { ErrorAlert, LoadingState, StatCard, StatusBadge, SuccessAlert } from '../../components/common/UiComponents';
import { GaugeMeter } from '../../components/charts';

export default function SoilMicrobiomePage() {
  const [farms, setFarms] = useState([]);
  const [plots, setPlots] = useState([]);
  const [assays, setAssays] = useState([]);
  const [inoculations, setInoculations] = useState([]);
  const [compost, setCompost] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const [aForm, setAForm] = useState({ plot_id: '', microbial_biomass_c_mg_kg: 380, soil_respiration_co2_ppm: 145, fungal_bacterial_ratio: 0.95, mycorrhiza_colonization_pct: 44 });
  const [cForm, setCForm] = useState({ farm_id: '', feedstock_blend: 'FYM + Crop Residue', tonnes_input: 5, current_cn_ratio: 16, peak_core_temp_c: 59, thermophilic_days: 5 });

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [fRes, pRes, aRes, iRes, cRes] = await Promise.all([
        apiClient.get('/farms', { params: { per_page: 50 } }),
        apiClient.get('/plots', { params: { per_page: 100 } }),
        microbiomeApi.listAssays(),
        microbiomeApi.listInoculations(),
        microbiomeApi.listCompost(),
      ]);
      const farmRows = fRes.data?.data?.items || [];
      const plotRows = pRes.data?.data?.items || [];
      setFarms(farmRows);
      setPlots(plotRows);
      setAssays(aRes.data?.data?.items || []);
      setInoculations(iRes.data?.data?.items || []);
      setCompost(cRes.data?.data?.items || []);
      if (farmRows.length && !cForm.farm_id) setCForm((p) => ({ ...p, farm_id: String(farmRows[0].id) }));
      if (plotRows.length && !aForm.plot_id) setAForm((p) => ({ ...p, plot_id: String(plotRows[0].id) }));
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [aForm.plot_id, cForm.farm_id]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleAssay = async (e) => {
    e.preventDefault();
    try {
      await microbiomeApi.createAssay({
        plot_id: Number(aForm.plot_id),
        microbial_biomass_c_mg_kg: Number(aForm.microbial_biomass_c_mg_kg),
        soil_respiration_co2_ppm: Number(aForm.soil_respiration_co2_ppm),
        fungal_bacterial_ratio: Number(aForm.fungal_bacterial_ratio),
        mycorrhiza_colonization_pct: Number(aForm.mycorrhiza_colonization_pct),
      });
      setNotice('Soil microbiome biological score recorded.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleCompost = async (e) => {
    e.preventDefault();
    try {
      await microbiomeApi.createCompost({
        ...cForm,
        farm_id: Number(cForm.farm_id),
        tonnes_input: Number(cForm.tonnes_input),
        current_cn_ratio: Number(cForm.current_cn_ratio),
        peak_core_temp_c: Number(cForm.peak_core_temp_c),
        thermophilic_days: Number(cForm.thermophilic_days),
      });
      setNotice('Compost curing batch logged.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  if (loading) return <LoadingState message="Loading soil microbiome & compost lab..." />;

  const latestScore = assays[0]?.biological_health_score ?? 0;

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Soil Microbiome &amp; Biofertilizer Lab</h1>
          <p className="muted">Microbial biomass carbon, fungal:bacterial ratio, bio-inoculation &amp; thermophilic compost curing.</p>
        </div>
      </div>
      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={notice} onDismiss={() => setNotice('')} />

      <div className="stats-grid">
        <StatCard title="Microbiome Assays" value={assays.length} icon={FlaskConical} />
        <StatCard title="Biofertilizer Runs" value={inoculations.length} icon={Leaf} />
        <StatCard title="Compost Batches" value={compost.length} />
      </div>

      <GaugeMeter title="Latest Biological Soil Health Score" value={latestScore} subtitle="Microbial Biomass + Respiration + F:B + VAM" />

      <div className="grid-2">
        <form className="card form-grid" onSubmit={handleAssay}>
          <h3>Log Microbiome Assay</h3>
          <label>Plot
            <select value={aForm.plot_id} onChange={(e) => setAForm({ ...aForm, plot_id: e.target.value })}>
              {plots.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
          </label>
          <label>Microbial Biomass C (mg/kg) <input type="number" value={aForm.microbial_biomass_c_mg_kg} onChange={(e) => setAForm({ ...aForm, microbial_biomass_c_mg_kg: e.target.value })} required /></label>
          <label>CO₂ Respiration (ppm) <input type="number" value={aForm.soil_respiration_co2_ppm} onChange={(e) => setAForm({ ...aForm, soil_respiration_co2_ppm: e.target.value })} required /></label>
          <label>Fungal:Bacterial Ratio <input type="number" step="0.05" value={aForm.fungal_bacterial_ratio} onChange={(e) => setAForm({ ...aForm, fungal_bacterial_ratio: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Record Assay</button>
        </form>

        <form className="card form-grid" onSubmit={handleCompost}>
          <h3>Register Compost Curing Batch</h3>
          <label>Farm
            <select value={cForm.farm_id} onChange={(e) => setCForm({ ...cForm, farm_id: e.target.value })}>
              {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
            </select>
          </label>
          <label>Feedstock Blend <input value={cForm.feedstock_blend} onChange={(e) => setCForm({ ...cForm, feedstock_blend: e.target.value })} required /></label>
          <label>Tonnes Input <input type="number" step="0.5" value={cForm.tonnes_input} onChange={(e) => setCForm({ ...cForm, tonnes_input: e.target.value })} required /></label>
          <label>Current C:N Ratio <input type="number" step="0.5" value={cForm.current_cn_ratio} onChange={(e) => setCForm({ ...cForm, current_cn_ratio: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Log Compost Batch</button>
        </form>
      </div>

      <div className="card">
        <h3>Biological Soil Assays</h3>
        <DataTable
          rows={assays}
          exportFilename="soil-microbiome-assays.csv"
          columns={[
            { key: 'assay_code', label: 'Code' },
            { key: 'plot_name', label: 'Plot' },
            { key: 'microbial_biomass_c_mg_kg', label: 'MBC (mg/kg)' },
            { key: 'fungal_bacterial_ratio', label: 'F:B Ratio' },
            { key: 'biological_health_score', label: 'Bio Score' },
            { key: 'health_tier', label: 'Tier', render: (r) => <StatusBadge status={r.health_tier} /> },
          ]}
        />
      </div>
    </div>
  );
}
