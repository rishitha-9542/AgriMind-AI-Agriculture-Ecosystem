import { useCallback, useEffect, useMemo, useState } from 'react';
import { Award, Sprout } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { apicultureApi } from '../../api/apiculture';
import DataTable from '../../components/common/DataTable';
import { ErrorAlert, LoadingState, StatCard, StatusBadge, SuccessAlert } from '../../components/common/UiComponents';
import { formatInr } from '../../utils/formatters';

export default function ApiculturePage() {
  const [farms, setFarms] = useState([]);
  const [colonies, setColonies] = useState([]);
  const [contracts, setContracts] = useState([]);
  const [lots, setLots] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const [colForm, setColForm] = useState({ farm_id: '', box_count: 12, floral_forage_source: 'Mustard & Sunflower' });
  const [lotForm, setLotForm] = useState({ colony_id: '', quantity_kg: 60, moisture_pct: 18.5, hmf_mg_kg: 11 });

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [fRes, cRes, pRes, hRes] = await Promise.all([
        apiClient.get('/farms', { params: { per_page: 50 } }),
        apicultureApi.listColonies(),
        apicultureApi.listPollination(),
        apicultureApi.listHoneyLots(),
      ]);
      const farmRows = fRes.data?.data?.items || [];
      const colRows = cRes.data?.data?.items || [];
      setFarms(farmRows);
      setColonies(colRows);
      setContracts(pRes.data?.data?.items || []);
      setLots(hRes.data?.data?.items || []);
      if (farmRows.length && !colForm.farm_id) setColForm((p) => ({ ...p, farm_id: String(farmRows[0].id) }));
      if (colRows.length && !lotForm.colony_id) setLotForm((p) => ({ ...p, colony_id: String(colRows[0].id) }));
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [colForm.farm_id, lotForm.colony_id]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleAddColony = async (e) => {
    e.preventDefault();
    try {
      await apicultureApi.createColony({ ...colForm, farm_id: Number(colForm.farm_id), box_count: Number(colForm.box_count) });
      setNotice('Apiary colony registered.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleHarvest = async (e) => {
    e.preventDefault();
    try {
      await apicultureApi.createHoneyLot({
        colony_id: Number(lotForm.colony_id),
        quantity_kg: Number(lotForm.quantity_kg),
        moisture_pct: Number(lotForm.moisture_pct),
        hmf_mg_kg: Number(lotForm.hmf_mg_kg),
      });
      setNotice('Honey lot extracted and graded.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const honeyVal = useMemo(() => lots.reduce((a, l) => a + l.valuation_inr, 0), [lots]);

  if (loading) return <LoadingState message="Loading apiculture and pollination workspace..." />;

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Apiculture, Pollination &amp; Honey Traceability</h1>
          <p className="muted">Beehive health tracking, crop pollination yield boost &amp; AGMARK/NMR honey lots.</p>
        </div>
      </div>
      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={notice} onDismiss={() => setNotice('')} />

      <div className="stats-grid">
        <StatCard title="Apiary Colonies" value={colonies.length} icon={Sprout} />
        <StatCard title="Pollination Contracts" value={contracts.length} />
        <StatCard title="Honey Valuation" value={formatInr(honeyVal)} icon={Award} />
      </div>

      <div className="grid-2">
        <form className="card form-grid" onSubmit={handleAddColony}>
          <h3>Register Apiary Colony</h3>
          <label>Farm
            <select value={colForm.farm_id} onChange={(e) => setColForm({ ...colForm, farm_id: e.target.value })}>
              {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
            </select>
          </label>
          <label>Hive Boxes <input type="number" value={colForm.box_count} onChange={(e) => setColForm({ ...colForm, box_count: e.target.value })} required /></label>
          <label>Floral Forage <input value={colForm.floral_forage_source} onChange={(e) => setColForm({ ...colForm, floral_forage_source: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Add Colony</button>
        </form>

        <form className="card form-grid" onSubmit={handleHarvest}>
          <h3>Log Honey Extraction</h3>
          <label>Colony
            <select value={lotForm.colony_id} onChange={(e) => setLotForm({ ...lotForm, colony_id: e.target.value })}>
              {colonies.map((c) => <option key={c.id} value={c.id}>{c.colony_code} ({c.floral_forage_source})</option>)}
            </select>
          </label>
          <label>Quantity (kg) <input type="number" step="0.5" value={lotForm.quantity_kg} onChange={(e) => setLotForm({ ...lotForm, quantity_kg: e.target.value })} required /></label>
          <label>Moisture % <input type="number" step="0.2" value={lotForm.moisture_pct} onChange={(e) => setLotForm({ ...lotForm, moisture_pct: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Grade &amp; Log Honey Lot</button>
        </form>
      </div>

      <div className="card">
        <h3>Honey Harvest &amp; AGMARK Ledger</h3>
        <DataTable
          rows={lots}
          exportFilename="honey-harvest-lots.csv"
          columns={[
            { key: 'lot_code', label: 'Lot' },
            { key: 'floral_origin', label: 'Floral Origin' },
            { key: 'quantity_kg', label: 'Qty (kg)' },
            { key: 'moisture_pct', label: 'Moist %' },
            { key: 'agmark_grade', label: 'Grade', render: (r) => <StatusBadge status={r.agmark_grade} /> },
            { key: 'valuation_inr', label: 'Valuation', render: (r) => formatInr(r.valuation_inr) },
          ]}
        />
      </div>
    </div>
  );
}
