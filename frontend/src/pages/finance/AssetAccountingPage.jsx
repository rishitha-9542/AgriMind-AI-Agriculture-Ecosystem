import { useCallback, useEffect, useMemo, useState } from 'react';
import { Wallet } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { assetAccountingApi } from '../../api/assetAccounting';
import DataTable from '../../components/common/DataTable';
import { ErrorAlert, LoadingState, StatCard, SuccessAlert } from '../../components/common/UiComponents';
import { formatInr } from '../../utils/formatters';

export default function AssetAccountingPage() {
  const [farms, setFarms] = useState([]);
  const [assets, setAssets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [form, setForm] = useState({ farm_id: '', asset_name: '', capex_cost_inr: 500000, depreciation_method: 'WDV' });

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [fRes, aRes] = await Promise.all([
        apiClient.get('/farms', { params: { per_page: 50 } }),
        assetAccountingApi.listAssets(),
      ]);
      const farmRows = fRes.data?.data?.items || [];
      setFarms(farmRows);
      setAssets(aRes.data?.data?.items || []);
      if (farmRows.length && !form.farm_id) setForm((p) => ({ ...p, farm_id: String(farmRows[0].id) }));
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [form.farm_id]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleAdd = async (e) => {
    e.preventDefault();
    try {
      await assetAccountingApi.createAsset({ ...form, farm_id: Number(form.farm_id), capex_cost_inr: Number(form.capex_cost_inr) });
      setForm((p) => ({ ...p, asset_name: '' }));
      setNotice('Fixed asset capitalized.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleDepreciate = async (id) => {
    try {
      await assetAccountingApi.depreciateAsset(id);
      setNotice('Annual depreciation posted.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const totalBook = useMemo(() => assets.reduce((a, x) => a + x.current_book_value_inr, 0), [assets]);

  if (loading) return <LoadingState message="Loading farm fixed asset register..." />;

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Fixed Assets &amp; Depreciation Register</h1>
          <p className="muted">Capitalized farm machinery &amp; infrastructure with WDV / SLM depreciation schedules.</p>
        </div>
      </div>
      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={notice} onDismiss={() => setNotice('')} />

      <div className="stats-grid">
        <StatCard title="Capitalized Assets" value={assets.length} icon={Wallet} />
        <StatCard title="Net Book Value" value={formatInr(totalBook)} />
      </div>

      <div className="grid-2">
        <form className="card form-grid" onSubmit={handleAdd}>
          <h3>Capitalize Farm Asset</h3>
          <label>Farm
            <select value={form.farm_id} onChange={(e) => setForm({ ...form, farm_id: e.target.value })}>
              {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
            </select>
          </label>
          <label>Asset Name <input value={form.asset_name} onChange={(e) => setForm({ ...form, asset_name: e.target.value })} required /></label>
          <label>Capex Cost (INR) <input type="number" value={form.capex_cost_inr} onChange={(e) => setForm({ ...form, capex_cost_inr: e.target.value })} required /></label>
          <label>Method
            <select value={form.depreciation_method} onChange={(e) => setForm({ ...form, depreciation_method: e.target.value })}>
              <option value="WDV">Written Down Value (WDV)</option>
              <option value="SLM">Straight Line (SLM)</option>
            </select>
          </label>
          <button type="submit" className="btn btn-primary">Add Fixed Asset</button>
        </form>

        <div className="card">
          <h3>Asset Register</h3>
          <DataTable
            rows={assets}
            exportFilename="farm-fixed-assets.csv"
            columns={[
              { key: 'asset_tag', label: 'Tag' },
              { key: 'asset_name', label: 'Asset' },
              { key: 'depreciation_method', label: 'Method' },
              { key: 'current_book_value_inr', label: 'Book Value', render: (r) => formatInr(r.current_book_value_inr) },
              {
                key: 'dep',
                label: 'Depreciate',
                sortable: false,
                render: (r) => (
                  <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleDepreciate(r.id)}>
                    Post Dep.
                  </button>
                ),
              },
            ]}
          />
        </div>
      </div>
    </div>
  );
}
