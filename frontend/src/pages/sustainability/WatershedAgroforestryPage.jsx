import { useCallback, useEffect, useState } from 'react';
import { Droplets, Leaf } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { watershedApi } from '../../api/watershed';
import DataTable from '../../components/common/DataTable';
import { ErrorAlert, LoadingState, StatCard, SuccessAlert } from '../../components/common/UiComponents';

export default function WatershedAgroforestryPage() {
  const [farms, setFarms] = useState([]);
  const [structures, setStructures] = useState([]);
  const [stands, setStands] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const [stForm, setStForm] = useState({ farm_id: '', structure_type: 'farm_pond', capacity_m3: 2000, catchment_area_ha: 3.0 });
  const [afForm, setAfForm] = useState({ farm_id: '', species_name: 'Melia dubia', tree_count: 150, survival_pct: 92 });

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [fRes, sRes, tRes] = await Promise.all([
        apiClient.get('/farms', { params: { per_page: 50 } }),
        watershedApi.listStructures(),
        watershedApi.listAgroforestry(),
      ]);
      const farmRows = fRes.data?.data?.items || [];
      setFarms(farmRows);
      setStructures(sRes.data?.data?.items || []);
      setStands(tRes.data?.data?.items || []);
      if (farmRows.length && !stForm.farm_id) {
        const fid = String(farmRows[0].id);
        setStForm((p) => ({ ...p, farm_id: fid }));
        setAfForm((p) => ({ ...p, farm_id: fid }));
      }
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [stForm.farm_id]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleCreateStructure = async (e) => {
    e.preventDefault();
    try {
      await watershedApi.createStructure({
        ...stForm,
        farm_id: Number(stForm.farm_id),
        capacity_m3: Number(stForm.capacity_m3),
        catchment_area_ha: Number(stForm.catchment_area_ha),
      });
      setNotice('Watershed structure registered.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleCreateStand = async (e) => {
    e.preventDefault();
    try {
      await watershedApi.createTreeStand({
        ...afForm,
        farm_id: Number(afForm.farm_id),
        tree_count: Number(afForm.tree_count),
        survival_pct: Number(afForm.survival_pct),
      });
      setNotice('Agroforestry stand recorded.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  if (loading) return <LoadingState message="Loading watershed and agroforestry assets..." />;

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Watershed Conservation &amp; Agroforestry</h1>
          <p className="muted">Rainwater harvesting farm ponds, runoff capture &amp; perennial tree carbon sequestration.</p>
        </div>
      </div>
      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={notice} onDismiss={() => setNotice('')} />

      <div className="stats-grid">
        <StatCard title="Watershed Structures" value={structures.length} icon={Droplets} />
        <StatCard title="Agroforestry Stands" value={stands.length} icon={Leaf} />
      </div>

      <div className="grid-2">
        <form className="card form-grid" onSubmit={handleCreateStructure}>
          <h3>Add Watershed Structure</h3>
          <label>Farm
            <select value={stForm.farm_id} onChange={(e) => setStForm({ ...stForm, farm_id: e.target.value })}>
              {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
            </select>
          </label>
          <label>Capacity (m³) <input type="number" value={stForm.capacity_m3} onChange={(e) => setStForm({ ...stForm, capacity_m3: e.target.value })} required /></label>
          <label>Catchment (ha) <input type="number" step="0.5" value={stForm.catchment_area_ha} onChange={(e) => setStForm({ ...stForm, catchment_area_ha: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Register Structure</button>
        </form>

        <form className="card form-grid" onSubmit={handleCreateStand}>
          <h3>Register Agroforestry Tree Stand</h3>
          <label>Farm
            <select value={afForm.farm_id} onChange={(e) => setAfForm({ ...afForm, farm_id: e.target.value })}>
              {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
            </select>
          </label>
          <label>Species <input value={afForm.species_name} onChange={(e) => setAfForm({ ...afForm, species_name: e.target.value })} required /></label>
          <label>Tree Count <input type="number" value={afForm.tree_count} onChange={(e) => setAfForm({ ...afForm, tree_count: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Add Tree Stand</button>
        </form>
      </div>

      <div className="card">
        <h3>Watershed Storage &amp; Tree Stands</h3>
        <DataTable
          rows={structures}
          columns={[
            { key: 'structure_code', label: 'Code' },
            { key: 'structure_type', label: 'Type' },
            { key: 'capacity_m3', label: 'Capacity (m³)' },
            { key: 'current_storage_m3', label: 'Stored (m³)' },
            { key: 'fill_pct', label: 'Fill %' },
          ]}
        />
      </div>
    </div>
  );
}
