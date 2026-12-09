import { useCallback, useEffect, useMemo, useState } from 'react';
import { Droplets, Leaf, TrendingUp } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { energyAquiferApi } from '../../api/energyAquifer';
import DataTable from '../../components/common/DataTable';
import { ErrorAlert, LoadingState, StatCard, StatusBadge, SuccessAlert } from '../../components/common/UiComponents';
import { GaugeMeter, TrendLineChart } from '../../components/charts';
import { formatInr } from '../../utils/formatters';

export default function SolarAquiferPage() {
  const [farms, setFarms] = useState([]);
  const [arrays, setArrays] = useState([]);
  const [aquiferLogs, setAquiferLogs] = useState([]);
  const [feedIns, setFeedIns] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const [arrForm, setArrForm] = useState({ farm_id: '', rated_kwp: 7.5, pump_hp: 5.0, borewell_depth_m: 75 });
  const [aqForm, setAqForm] = useState({ array_id: '', static_water_level_m: 26, pumping_water_level_m: 34, extraction_m3: 110, estimated_recharge_m3: 90 });

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [fRes, aRes, aqRes, nmRes] = await Promise.all([
        apiClient.get('/farms', { params: { per_page: 50 } }),
        energyAquiferApi.listArrays(),
        energyAquiferApi.listAquiferLogs(),
        energyAquiferApi.listNetMetering(),
      ]);
      const farmRows = fRes.data?.data?.items || [];
      const arrRows = aRes.data?.data?.items || [];
      setFarms(farmRows);
      setArrays(arrRows);
      setAquiferLogs(aqRes.data?.data?.items || []);
      setFeedIns(nmRes.data?.data?.items || []);
      if (farmRows.length && !arrForm.farm_id) setArrForm((p) => ({ ...p, farm_id: String(farmRows[0].id) }));
      if (arrRows.length && !aqForm.array_id) setAqForm((p) => ({ ...p, array_id: String(arrRows[0].id) }));
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [aqForm.array_id, arrForm.farm_id]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleCreateArray = async (e) => {
    e.preventDefault();
    try {
      await energyAquiferApi.createArray({
        farm_id: Number(arrForm.farm_id),
        rated_kwp: Number(arrForm.rated_kwp),
        pump_hp: Number(arrForm.pump_hp),
        borewell_depth_m: Number(arrForm.borewell_depth_m),
      });
      setNotice('Solar pump array registered.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleLogAquifer = async (e) => {
    e.preventDefault();
    try {
      await energyAquiferApi.logAquifer({
        array_id: Number(aqForm.array_id),
        static_water_level_m: Number(aqForm.static_water_level_m),
        pumping_water_level_m: Number(aqForm.pumping_water_level_m),
        extraction_m3: Number(aqForm.extraction_m3),
        estimated_recharge_m3: Number(aqForm.estimated_recharge_m3),
      });
      setNotice('Aquifer drawdown & sustainability index logged.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const totalFeedIn = useMemo(() => feedIns.reduce((a, f) => a + f.feed_in_revenue_inr, 0), [feedIns]);
  const totalCo2 = useMemo(() => feedIns.reduce((a, f) => a + f.co2_avoided_kg, 0), [feedIns]);
  const latestSust = aquiferLogs[0]?.sustainability_index ?? 100;

  if (loading) return <LoadingState message="Loading solar microgrid and aquifer telemetry..." />;

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Solar Microgrid &amp; Aquifer Sustainability</h1>
          <p className="muted">VFD solar pump efficiency, borewell drawdown monitoring &amp; grid net-metering revenue.</p>
        </div>
      </div>
      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={notice} onDismiss={() => setNotice('')} />

      <div className="stats-grid">
        <StatCard title="Solar Pump Arrays" value={arrays.length} icon={Droplets} />
        <StatCard title="Grid Feed-In Revenue" value={formatInr(totalFeedIn)} icon={TrendingUp} />
        <StatCard title="CO₂ Displaced" value={`${totalCo2.toFixed(0)} kg`} icon={Leaf} />
      </div>

      <div className="grid-2">
        <GaugeMeter title="Aquifer Sustainability Index" value={latestSust} subtitle="Recharge vs drawdown health" />
        <TrendLineChart
          title="Borewell Drawdown Depth (m)"
          series={[{
            name: 'Drawdown (m)',
            data: [...aquiferLogs].reverse().map((l) => ({ x: l.log_date, y: l.drawdown_m })),
          }]}
        />
      </div>

      <div className="grid-2">
        <form className="card form-grid" onSubmit={handleCreateArray}>
          <h3>Register Solar Pump Array</h3>
          <label>Farm
            <select value={arrForm.farm_id} onChange={(e) => setArrForm({ ...arrForm, farm_id: e.target.value })}>
              {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
            </select>
          </label>
          <label>Rated kWp <input type="number" step="0.5" value={arrForm.rated_kwp} onChange={(e) => setArrForm({ ...arrForm, rated_kwp: e.target.value })} required /></label>
          <label>Pump HP <input type="number" step="0.5" value={arrForm.pump_hp} onChange={(e) => setArrForm({ ...arrForm, pump_hp: e.target.value })} required /></label>
          <label>Borewell Depth (m) <input type="number" value={arrForm.borewell_depth_m} onChange={(e) => setArrForm({ ...arrForm, borewell_depth_m: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Add Solar Pump</button>
        </form>

        <form className="card form-grid" onSubmit={handleLogAquifer}>
          <h3>Log Aquifer Drawdown</h3>
          <label>Solar Array
            <select value={aqForm.array_id} onChange={(e) => setAqForm({ ...aqForm, array_id: e.target.value })}>
              {arrays.map((a) => <option key={a.id} value={a.id}>{a.array_code} ({a.pump_hp} HP)</option>)}
            </select>
          </label>
          <label>Static Level (m) <input type="number" step="0.5" value={aqForm.static_water_level_m} onChange={(e) => setAqForm({ ...aqForm, static_water_level_m: e.target.value })} required /></label>
          <label>Pumping Level (m) <input type="number" step="0.5" value={aqForm.pumping_water_level_m} onChange={(e) => setAqForm({ ...aqForm, pumping_water_level_m: e.target.value })} required /></label>
          <label>Extraction (m³) <input type="number" value={aqForm.extraction_m3} onChange={(e) => setAqForm({ ...aqForm, extraction_m3: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Record Aquifer Log</button>
        </form>
      </div>

      <div className="card">
        <h3>Aquifer Sustainability Ledger</h3>
        <DataTable
          rows={aquiferLogs}
          exportFilename="aquifer-drawdown.csv"
          columns={[
            { key: 'log_date', label: 'Date' },
            { key: 'array_code', label: 'Array' },
            { key: 'drawdown_m', label: 'Drawdown (m)' },
            { key: 'extraction_m3', label: 'Extraction (m³)' },
            { key: 'sustainability_index', label: 'Index' },
            { key: 'stress_flag', label: 'Status', render: (r) => <StatusBadge status={r.stress_flag === 'safe' ? 'optimal' : 'warning'} label={r.stress_flag} /> },
          ]}
        />
      </div>
    </div>
  );
}
