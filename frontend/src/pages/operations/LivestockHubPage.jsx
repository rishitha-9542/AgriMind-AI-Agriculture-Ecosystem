import { useCallback, useEffect, useMemo, useState } from 'react';
import { Award, Droplets, HeartPulse, ShieldCheck } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { livestockApi } from '../../api/livestock';
import DataTable from '../../components/common/DataTable';
import { ErrorAlert, LoadingState, StatCard, StatusBadge, SuccessAlert } from '../../components/common/UiComponents';
import { StackedBarChart, TrendLineChart } from '../../components/charts';
import { formatInr } from '../../utils/formatters';

export default function LivestockHubPage() {
  const [farms, setFarms] = useState([]);
  const [herds, setHerds] = useState([]);
  const [milkLogs, setMilkLogs] = useState([]);
  const [vetEvents, setVetEvents] = useState([]);
  const [rations, setRations] = useState([]);
  const [activeTab, setActiveTab] = useState('milk');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const [herdForm, setHerdForm] = useState({ farm_id: '', species: 'cattle', breed: 'Gir', head_count: 10, lactating_count: 6 });
  const [milkForm, setMilkForm] = useState({ herd_id: '', log_date: new Date().toISOString().slice(0, 10), liters_produced: 95, fat_pct: 4.5, snf_pct: 8.6 });
  const [rationForm, setRationForm] = useState({ herd_id: '', green_fodder_kg_head: 22, dry_fodder_kg_head: 5, concentrate_kg_head: 3.5 });
  const [vetForm, setVetForm] = useState({ herd_id: '', event_type: 'vaccination', protocol_name: 'FMD Annual', event_date: new Date().toISOString().slice(0, 10), animals_treated: 10 });

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [fRes, hRes, mRes, vRes, rRes] = await Promise.all([
        apiClient.get('/farms', { params: { per_page: 50 } }),
        livestockApi.listHerds(),
        livestockApi.listMilkLogs(),
        livestockApi.listVetEvents(),
        livestockApi.listRations(),
      ]);
      const farmRows = fRes.data?.data?.items || [];
      const herdRows = hRes.data?.data?.items || [];
      setFarms(farmRows);
      setHerds(herdRows);
      setMilkLogs(mRes.data?.data?.items || []);
      setVetEvents(vRes.data?.data?.items || []);
      setRations(rRes.data?.data?.items || []);
      if (farmRows.length && !herdForm.farm_id) setHerdForm((p) => ({ ...p, farm_id: String(farmRows[0].id) }));
      if (herdRows.length && !milkForm.herd_id) {
        const hid = String(herdRows[0].id);
        setMilkForm((p) => ({ ...p, herd_id: hid }));
        setRationForm((p) => ({ ...p, herd_id: hid }));
        setVetForm((p) => ({ ...p, herd_id: hid }));
      }
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [herdForm.farm_id, milkForm.herd_id]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleCreateHerd = async (e) => {
    e.preventDefault();
    try {
      await livestockApi.createHerd({
        ...herdForm,
        farm_id: Number(herdForm.farm_id),
        head_count: Number(herdForm.head_count),
        lactating_count: Number(herdForm.lactating_count),
      });
      setNotice('Livestock herd registered.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleLogMilk = async (e) => {
    e.preventDefault();
    try {
      await livestockApi.logMilk({
        ...milkForm,
        herd_id: Number(milkForm.herd_id),
        liters_produced: Number(milkForm.liters_produced),
        fat_pct: Number(milkForm.fat_pct),
        snf_pct: Number(milkForm.snf_pct),
      });
      setNotice('Daily milk log recorded and income posted to Farm Finance.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleComputeRation = async (e) => {
    e.preventDefault();
    try {
      await livestockApi.computeRation({
        ...rationForm,
        herd_id: Number(rationForm.herd_id),
        green_fodder_kg_head: Number(rationForm.green_fodder_kg_head),
        dry_fodder_kg_head: Number(rationForm.dry_fodder_kg_head),
        concentrate_kg_head: Number(rationForm.concentrate_kg_head),
      });
      setNotice('Balanced feed ration saved.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleVetEvent = async (e) => {
    e.preventDefault();
    try {
      await livestockApi.logVetEvent({
        ...vetForm,
        herd_id: Number(vetForm.herd_id),
        animals_treated: Number(vetForm.animals_treated),
      });
      setNotice('Veterinary event recorded.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const totalHeads = useMemo(() => herds.reduce((acc, h) => acc + h.head_count, 0), [herds]);
  const totalMilkRev = useMemo(() => milkLogs.reduce((acc, m) => acc + m.gross_revenue_inr, 0), [milkLogs]);
  const totalCompost = useMemo(() => milkLogs.reduce((acc, m) => acc + m.manure_compost_kg, 0), [milkLogs]);

  if (loading) return <LoadingState message="Loading livestock and dairy ledger..." />;

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Dairy, Livestock &amp; Mixed Farming</h1>
          <p className="muted">Herd management, fat/SNF milk pricing, dry-matter ration balancer &amp; vet compliance.</p>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={notice} onDismiss={() => setNotice('')} />

      <div className="stats-grid">
        <StatCard title="Registered Herds" value={herds.length} subtitle={`${totalHeads} total animals`} icon={Award} />
        <StatCard title="Dairy Revenue" value={formatInr(totalMilkRev)} icon={Droplets} />
        <StatCard title="Compost Byproduct" value={`${totalCompost.toFixed(0)} kg`} icon={ShieldCheck} />
        <StatCard title="Vet Protocols" value={vetEvents.length} icon={HeartPulse} />
      </div>

      <div className="grid-2">
        <TrendLineChart
          title="Daily Milk Production Trend (L)"
          series={[{
            name: 'Liters',
            data: [...milkLogs].reverse().map((m) => ({ x: m.log_date, y: m.liters_produced })),
          }]}
        />
        <StackedBarChart
          title="Ration Dry-Matter Composition (kg/head)"
          items={rations.slice(0, 6).map((r) => ({
            label: r.herd_code || `H#${r.herd_id}`,
            green: r.green_fodder_kg_head,
            dry: r.dry_fodder_kg_head,
            conc: r.concentrate_kg_head,
          }))}
          keys={[
            { key: 'green', label: 'Green Fodder' },
            { key: 'dry', label: 'Dry Fodder' },
            { key: 'conc', label: 'Concentrate' },
          ]}
        />
      </div>

      <div className="tabs-row">
        <button type="button" className={`tab-btn ${activeTab === 'milk' ? 'active' : ''}`} onClick={() => setActiveTab('milk')}>Milk Ledger</button>
        <button type="button" className={`tab-btn ${activeTab === 'herds' ? 'active' : ''}`} onClick={() => setActiveTab('herds')}>Herds</button>
        <button type="button" className={`tab-btn ${activeTab === 'rations' ? 'active' : ''}`} onClick={() => setActiveTab('rations')}>Feed Rations</button>
        <button type="button" className={`tab-btn ${activeTab === 'vet' ? 'active' : ''}`} onClick={() => setActiveTab('vet')}>Veterinary Logs</button>
      </div>

      {activeTab === 'milk' && (
        <div className="grid-2">
          <form className="card form-grid" onSubmit={handleLogMilk}>
            <h3>Log Daily Milk Collection</h3>
            <label>Herd
              <select value={milkForm.herd_id} onChange={(e) => setMilkForm({ ...milkForm, herd_id: e.target.value })}>
                {herds.map((h) => <option key={h.id} value={h.id}>{h.herd_code} ({h.breed})</option>)}
              </select>
            </label>
            <label>Date <input type="date" value={milkForm.log_date} onChange={(e) => setMilkForm({ ...milkForm, log_date: e.target.value })} required /></label>
            <label>Liters Produced <input type="number" step="0.5" value={milkForm.liters_produced} onChange={(e) => setMilkForm({ ...milkForm, liters_produced: e.target.value })} required /></label>
            <label>Fat % <input type="number" step="0.1" value={milkForm.fat_pct} onChange={(e) => setMilkForm({ ...milkForm, fat_pct: e.target.value })} required /></label>
            <label>SNF % <input type="number" step="0.1" value={milkForm.snf_pct} onChange={(e) => setMilkForm({ ...milkForm, snf_pct: e.target.value })} required /></label>
            <button type="submit" className="btn btn-primary">Record Milk Yield</button>
          </form>
          <div className="card">
            <h3>Milk Collection Ledger</h3>
            <DataTable
              rows={milkLogs}
              exportFilename="milk-yield-ledger.csv"
              columns={[
                { key: 'log_date', label: 'Date' },
                { key: 'herd_code', label: 'Herd' },
                { key: 'liters_produced', label: 'Liters' },
                { key: 'fat_pct', label: 'Fat %' },
                { key: 'gross_revenue_inr', label: 'Revenue', render: (r) => formatInr(r.gross_revenue_inr) },
              ]}
            />
          </div>
        </div>
      )}

      {activeTab === 'herds' && (
        <div className="grid-2">
          <form className="card form-grid" onSubmit={handleCreateHerd}>
            <h3>Register Herd</h3>
            <label>Farm
              <select value={herdForm.farm_id} onChange={(e) => setHerdForm({ ...herdForm, farm_id: e.target.value })}>
                {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
              </select>
            </label>
            <label>Species
              <select value={herdForm.species} onChange={(e) => setHerdForm({ ...herdForm, species: e.target.value })}>
                <option value="cattle">Cattle</option>
                <option value="buffalo">Buffalo</option>
                <option value="goat">Goat</option>
                <option value="poultry">Poultry</option>
              </select>
            </label>
            <label>Breed <input value={herdForm.breed} onChange={(e) => setHerdForm({ ...herdForm, breed: e.target.value })} required /></label>
            <label>Head Count <input type="number" value={herdForm.head_count} onChange={(e) => setHerdForm({ ...herdForm, head_count: e.target.value })} required /></label>
            <label>Lactating Count <input type="number" value={herdForm.lactating_count} onChange={(e) => setHerdForm({ ...herdForm, lactating_count: e.target.value })} required /></label>
            <button type="submit" className="btn btn-primary">Add Herd</button>
          </form>
          <div className="card">
            <h3>Active Herds</h3>
            <DataTable
              rows={herds}
              columns={[
                { key: 'herd_code', label: 'Code' },
                { key: 'species', label: 'Species' },
                { key: 'breed', label: 'Breed' },
                { key: 'head_count', label: 'Heads' },
                { key: 'lactating_count', label: 'Lactating' },
                { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
              ]}
            />
          </div>
        </div>
      )}

      {activeTab === 'rations' && (
        <div className="grid-2">
          <form className="card form-grid" onSubmit={handleComputeRation}>
            <h3>Balance Feed Ration</h3>
            <label>Herd
              <select value={rationForm.herd_id} onChange={(e) => setRationForm({ ...rationForm, herd_id: e.target.value })}>
                {herds.map((h) => <option key={h.id} value={h.id}>{h.herd_code} ({h.breed})</option>)}
              </select>
            </label>
            <label>Green Fodder (kg/head) <input type="number" step="0.5" value={rationForm.green_fodder_kg_head} onChange={(e) => setRationForm({ ...rationForm, green_fodder_kg_head: e.target.value })} required /></label>
            <label>Dry Fodder (kg/head) <input type="number" step="0.5" value={rationForm.dry_fodder_kg_head} onChange={(e) => setRationForm({ ...rationForm, dry_fodder_kg_head: e.target.value })} required /></label>
            <label>Concentrate (kg/head) <input type="number" step="0.2" value={rationForm.concentrate_kg_head} onChange={(e) => setRationForm({ ...rationForm, concentrate_kg_head: e.target.value })} required /></label>
            <button type="submit" className="btn btn-primary">Calculate Ration</button>
          </form>
          <div className="card">
            <h3>Saved Ration Plans</h3>
            <DataTable
              rows={rations}
              columns={[
                { key: 'herd_code', label: 'Herd' },
                { key: 'dry_matter_intake_kg', label: 'DMI (kg)' },
                { key: 'crude_protein_g', label: 'CP (g)' },
                { key: 'daily_herd_feed_cost_inr', label: 'Daily Cost', render: (r) => formatInr(r.daily_herd_feed_cost_inr) },
                { key: 'ration_status', label: 'Status', render: (r) => <StatusBadge status={r.ration_status} /> },
              ]}
            />
          </div>
        </div>
      )}

      {activeTab === 'vet' && (
        <div className="grid-2">
          <form className="card form-grid" onSubmit={handleVetEvent}>
            <h3>Log Veterinary Event</h3>
            <label>Herd
              <select value={vetForm.herd_id} onChange={(e) => setVetForm({ ...vetForm, herd_id: e.target.value })}>
                {herds.map((h) => <option key={h.id} value={h.id}>{h.herd_code} ({h.breed})</option>)}
              </select>
            </label>
            <label>Protocol <input value={vetForm.protocol_name} onChange={(e) => setVetForm({ ...vetForm, protocol_name: e.target.value })} required /></label>
            <label>Date <input type="date" value={vetForm.event_date} onChange={(e) => setVetForm({ ...vetForm, event_date: e.target.value })} required /></label>
            <label>Animals Treated <input type="number" value={vetForm.animals_treated} onChange={(e) => setVetForm({ ...vetForm, animals_treated: e.target.value })} required /></label>
            <button type="submit" className="btn btn-primary">Record Vet Event</button>
          </form>
          <div className="card">
            <h3>Veterinary History</h3>
            <DataTable
              rows={vetEvents}
              columns={[
                { key: 'event_date', label: 'Date' },
                { key: 'herd_code', label: 'Herd' },
                { key: 'event_type', label: 'Type' },
                { key: 'protocol_name', label: 'Protocol' },
                { key: 'animals_treated', label: 'Treated' },
              ]}
            />
          </div>
        </div>
      )}
    </div>
  );
}
