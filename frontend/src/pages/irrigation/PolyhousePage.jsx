import { useCallback, useEffect, useState } from 'react';
import { CloudSun, Droplets } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { polyhouseApi } from '../../api/polyhouse';
import DataTable from '../../components/common/DataTable';
import { ErrorAlert, LoadingState, StatCard, SuccessAlert } from '../../components/common/UiComponents';

export default function PolyhousePage() {
  const [farms, setFarms] = useState([]);
  const [bays, setBays] = useState([]);
  const [doses, setDoses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const [bForm, setBForm] = useState({ farm_id: '', area_sqm: 1500, active_crop: 'Bell Pepper', target_ec_ds_m: 2.2, target_ph: 5.9 });
  const [dForm, setDForm] = useState({ bay_id: '', measured_ec_ds_m: 1.7, measured_ph: 6.4, inside_temp_c: 29, inside_rh_pct: 58 });

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [fRes, bRes, dRes] = await Promise.all([
        apiClient.get('/farms', { params: { per_page: 50 } }),
        polyhouseApi.listBays(),
        polyhouseApi.listDoses(),
      ]);
      const farmRows = fRes.data?.data?.items || [];
      const bayRows = bRes.data?.data?.items || [];
      setFarms(farmRows);
      setBays(bayRows);
      setDoses(dRes.data?.data?.items || []);
      if (farmRows.length && !bForm.farm_id) setBForm((p) => ({ ...p, farm_id: String(farmRows[0].id) }));
      if (bayRows.length && !dForm.bay_id) setDForm((p) => ({ ...p, bay_id: String(bayRows[0].id) }));
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [bForm.farm_id, dForm.bay_id]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleCreateBay = async (e) => {
    e.preventDefault();
    try {
      await polyhouseApi.createBay({
        ...bForm,
        farm_id: Number(bForm.farm_id),
        area_sqm: Number(bForm.area_sqm),
        target_ec_ds_m: Number(bForm.target_ec_ds_m),
        target_ph: Number(bForm.target_ph),
      });
      setNotice('Polyhouse bay registered.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleLogDose = async (e) => {
    e.preventDefault();
    try {
      await polyhouseApi.logDose({
        bay_id: Number(dForm.bay_id),
        measured_ec_ds_m: Number(dForm.measured_ec_ds_m),
        measured_ph: Number(dForm.measured_ph),
        inside_temp_c: Number(dForm.inside_temp_c),
        inside_rh_pct: Number(dForm.inside_rh_pct),
      });
      setNotice('Hydroponic EC/pH dose & VPD actuators computed.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  if (loading) return <LoadingState message="Loading polyhouse and hydroponic bays..." />;

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Polyhouse &amp; Hydroponics Control</h1>
          <p className="muted">Reservoir EC/pH stock dosing, psychrometric VPD &amp; fan-pad climate actuators.</p>
        </div>
      </div>
      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={notice} onDismiss={() => setNotice('')} />

      <div className="stats-grid">
        <StatCard title="Polyhouse Bays" value={bays.length} icon={CloudSun} />
        <StatCard title="Dosing Logs" value={doses.length} icon={Droplets} />
      </div>

      <div className="grid-2">
        <form className="card form-grid" onSubmit={handleCreateBay}>
          <h3>Register Polyhouse Bay</h3>
          <label>Farm
            <select value={bForm.farm_id} onChange={(e) => setBForm({ ...bForm, farm_id: e.target.value })}>
              {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
            </select>
          </label>
          <label>Area (sq.m) <input type="number" value={bForm.area_sqm} onChange={(e) => setBForm({ ...bForm, area_sqm: e.target.value })} required /></label>
          <label>Active Crop <input value={bForm.active_crop} onChange={(e) => setBForm({ ...bForm, active_crop: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Add Polyhouse Bay</button>
        </form>

        <form className="card form-grid" onSubmit={handleLogDose}>
          <h3>Compute Hydroponic Dose &amp; VPD</h3>
          <label>Bay
            <select value={dForm.bay_id} onChange={(e) => setDForm({ ...dForm, bay_id: e.target.value })}>
              {bays.map((b) => <option key={b.id} value={b.id}>{b.bay_code} ({b.active_crop})</option>)}
            </select>
          </label>
          <label>Measured EC (dS/m) <input type="number" step="0.1" value={dForm.measured_ec_ds_m} onChange={(e) => setDForm({ ...dForm, measured_ec_ds_m: e.target.value })} required /></label>
          <label>Measured pH <input type="number" step="0.1" value={dForm.measured_ph} onChange={(e) => setDForm({ ...dForm, measured_ph: e.target.value })} required /></label>
          <label>Temp (°C) <input type="number" step="0.5" value={dForm.inside_temp_c} onChange={(e) => setDForm({ ...dForm, inside_temp_c: e.target.value })} required /></label>
          <label>RH % <input type="number" value={dForm.inside_rh_pct} onChange={(e) => setDForm({ ...dForm, inside_rh_pct: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Compute Dose &amp; Actuators</button>
        </form>
      </div>

      <div className="card">
        <h3>Reservoir &amp; Climate Dosing History</h3>
        <DataTable
          rows={doses}
          columns={[
            { key: 'bay_code', label: 'Bay' },
            { key: 'measured_ec_ds_m', label: 'EC' },
            { key: 'measured_ph', label: 'pH' },
            { key: 'vpd_kpa', label: 'VPD (kPa)' },
            { key: 'stock_a_b_dose_ml', label: 'A/B Stock (mL)' },
            { key: 'acid_base_adjust_ml', label: 'pH Adjust (mL)' },
          ]}
        />
      </div>
    </div>
  );
}
