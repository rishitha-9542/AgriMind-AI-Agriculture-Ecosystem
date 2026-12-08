import { useCallback, useEffect, useState } from 'react';
import { BarChart3, CheckCircle2, Handshake, Scale, Users } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { supplyChainApi } from '../../api/supplyChain';
import {
  ErrorAlert,
  LoadingState,
  StatCard,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

export default function ForwardContractsPage() {
  const { loading: authLoading, hasPermission } = useAuth();
  const canBuy = hasPermission('marketplace:buy');
  const canSell = hasPermission('marketplace:sell');

  const [activeTab, setActiveTab] = useState('contracts');
  const [farms, setFarms] = useState([]);
  const [selectedFarmId, setSelectedFarmId] = useState('');
  const [contracts, setContracts] = useState([]);
  const [pools, setPools] = useState([]);
  const [benchmarks, setBenchmarks] = useState([]);
  const [volatility, setVolatility] = useState(null);

  const [contractForm, setContractForm] = useState({
    crop_name: 'Soybean',
    quality_grade: 'Grade A',
    contracted_quantity_kg: 2500,
    guaranteed_price_per_kg: 52,
    advance_deposit_amount: 15000,
    delivery_window_start: '2026-12-15',
    delivery_window_end: '2027-01-31',
    delivery_district: 'Latur',
  });

  const [poolForm, setPoolForm] = useState({
    title: 'Latur Farmer Cooperative Soybean Pool',
    crop_name: 'Soybean',
    district: 'Latur',
    target_quantity_kg: 10000,
    floor_price_per_kg: 50,
    closing_date: '2026-12-30',
  });

  const [pledgeQty, setPledgeQty] = useState(2500);
  const [mandiForm, setMandiForm] = useState({
    market_name: 'Latur APMC Mandi',
    district: 'Latur',
    state: 'Maharashtra',
    crop_name: 'Soybean',
    price_date: '2026-12-08',
    min_price_quintal: 4600,
    modal_price_quintal: 4950,
    max_price_quintal: 5200,
  });

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [farmsRes, ctrRes, poolRes, mandiRes] = await Promise.all([
        apiClient.get('/farms', { params: { per_page: 50 } }).then((r) => r.data.data.items || []),
        supplyChainApi.listContracts(),
        supplyChainApi.listPools(),
        supplyChainApi.listBenchmarks(),
      ]);
      setFarms(farmsRes);
      setContracts(ctrRes || []);
      setPools(poolRes || []);
      setBenchmarks(mandiRes || []);
      if (farmsRes.length > 0 && !selectedFarmId) {
        setSelectedFarmId(String(farmsRes[0].id));
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load Forward Contracts & Mandi Ticker.'));
    } finally {
      setLoading(false);
    }
  }, [selectedFarmId]);

  useEffect(() => {
    if (!authLoading) {
      loadWorkspace();
    }
  }, [authLoading]);

  const handleCreateContract = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    setSuccess('');
    try {
      const created = await supplyChainApi.createContract({
        crop_name: contractForm.crop_name,
        quality_grade: contractForm.quality_grade,
        contracted_quantity_kg: Number(contractForm.contracted_quantity_kg),
        guaranteed_price_per_kg: Number(contractForm.guaranteed_price_per_kg),
        advance_deposit_amount: Number(contractForm.advance_deposit_amount),
        delivery_window_start: contractForm.delivery_window_start,
        delivery_window_end: contractForm.delivery_window_end,
        delivery_district: contractForm.delivery_district,
      });
      setSuccess(`Forward contract ${created.contract_code} published (₹${created.guaranteed_price_per_kg}/kg).`);
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to publish forward contract.'));
    } finally {
      setBusy(false);
    }
  };

  const handleAcceptContract = async (contractId) => {
    if (!selectedFarmId) return;
    setBusy(true);
    setError('');
    try {
      await supplyChainApi.acceptContract(contractId, selectedFarmId);
      setSuccess('Forward off-take contract locked with your farm.');
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to accept contract.'));
    } finally {
      setBusy(false);
    }
  };

  const handleCreatePool = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      const created = await supplyChainApi.createPool({
        ...poolForm,
        target_quantity_kg: Number(poolForm.target_quantity_kg),
        floor_price_per_kg: Number(poolForm.floor_price_per_kg),
      });
      setSuccess(`FPO bulk pool ${created.pool_code} opened.`);
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to open FPO cooperative pool.'));
    } finally {
      setBusy(false);
    }
  };

  const handlePledgePool = async (poolId) => {
    if (!selectedFarmId) return;
    setBusy(true);
    setError('');
    try {
      await supplyChainApi.pledgePool(poolId, selectedFarmId, pledgeQty);
      setSuccess(`Pledged ${pledgeQty} kg cleanly into cooperative pool.`);
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to pledge quantity into FPO pool.'));
    } finally {
      setBusy(false);
    }
  };

  const [settlements, setSettlements] = useState([]);
  const [settleForm, setSettleForm] = useState({
    buyer_name: 'National Agro Processing Ltd',
    final_price_per_kg: 52,
    commission_pct: 2.5,
  });

  const loadSettlements = async () => {
    try {
      const rows = await Promise.resolve(supplyChainApi.listPoolSettlements?.()).catch(() => []);
      setSettlements(Array.isArray(rows) ? rows : []);
    } catch {
      setSettlements([]);
    }
  };

  useEffect(() => {
    if (!authLoading) {
      loadSettlements();
    }
  }, [authLoading]);

  const handleSettlePool = async (poolId) => {
    setBusy(true);
    setError('');
    setSuccess('');
    try {
      const settled = await supplyChainApi.settlePool(poolId, {
        buyer_name: settleForm.buyer_name,
        final_price_per_kg: Number(settleForm.final_price_per_kg),
        commission_pct: Number(settleForm.commission_pct),
      });
      setSuccess(
        `Pool settled (${settled.settlement_code}): ₹${settled.net_distributable_amount} net distributed to ${settled.member_payouts?.length || 0} member farms.`
      );
      await Promise.all([loadWorkspace(), loadSettlements()]);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to settle cooperative pool payouts.'));
    } finally {
      setBusy(false);
    }
  };

  const handleAddMandi = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      await supplyChainApi.addBenchmark({
        ...mandiForm,
        min_price_quintal: Number(mandiForm.min_price_quintal),
        modal_price_quintal: Number(mandiForm.modal_price_quintal),
        max_price_quintal: Number(mandiForm.max_price_quintal),
      });
      setSuccess(`APMC Mandi price ticker updated for ${mandiForm.crop_name}.`);
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to record Mandi price benchmark.'));
    } finally {
      setBusy(false);
    }
  };

  if (loading && contracts.length === 0 && farms.length === 0) {
    return <LoadingState message="Loading Forward Contracts & Mandi Price Hub..." />;
  }

  const totalContractValue = contracts.reduce((acc, c) => acc + Number(c.total_contract_value || 0), 0);

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Forward Contracts, FPO Pools & Mandi Benchmarks</h1>
          <p className="muted">
            Lock guaranteed pre-harvest buyer contracts, aggregate smallholders into cooperative bulk pools, and track daily APMC Mandi parity.
          </p>
        </div>
        <div className="header-actions">
          <select
            className="select-inline"
            value={selectedFarmId}
            onChange={(e) => setSelectedFarmId(e.target.value)}
            aria-label="Select farm for supply contracts"
          >
            {farms.map((f) => (
              <option key={f.id} value={f.id}>
                {f.name}
              </option>
            ))}
          </select>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      <div className="stats-grid">
        <StatCard title="Forward Contracts" value={contracts.length} icon={Handshake} />
        <StatCard title="Contracted Value" value={`₹${totalContractValue.toLocaleString()}`} icon={Scale} />
        <StatCard title="Active FPO Pools" value={pools.length} icon={Users} />
        <StatCard title="Mandi Price Feeds" value={benchmarks.length} icon={BarChart3} />
      </div>

      <div className="tabs-bar">
        <button
          type="button"
          className={`tab-btn ${activeTab === 'contracts' ? 'active' : ''}`}
          onClick={() => setActiveTab('contracts')}
        >
          Forward Contracts ({contracts.length})
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'pools' ? 'active' : ''}`}
          onClick={() => setActiveTab('pools')}
        >
          Cooperative FPO Pools ({pools.length})
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'mandi' ? 'active' : ''}`}
          onClick={() => setActiveTab('mandi')}
        >
          APMC Mandi Ticker ({benchmarks.length})
        </button>
      </div>

      {activeTab === 'contracts' && (
        <div className="split-grid">
          {canBuy && (
            <form className="card" onSubmit={handleCreateContract}>
              <h3>Publish Forward Off-Take Contract</h3>
              <div className="form-grid">
                <label>
                  Crop *
                  <input
                    required
                    value={contractForm.crop_name}
                    onChange={(e) => setContractForm({ ...contractForm, crop_name: e.target.value })}
                  />
                </label>
                <label>
                  Grade
                  <input
                    value={contractForm.quality_grade}
                    onChange={(e) => setContractForm({ ...contractForm, quality_grade: e.target.value })}
                  />
                </label>
                <label>
                  Quantity (kg) *
                  <input
                    type="number"
                    required
                    min="10"
                    value={contractForm.contracted_quantity_kg}
                    onChange={(e) => setContractForm({ ...contractForm, contracted_quantity_kg: e.target.value })}
                  />
                </label>
                <label>
                  Guaranteed Price (₹/kg) *
                  <input
                    type="number"
                    required
                    step="0.5"
                    value={contractForm.guaranteed_price_per_kg}
                    onChange={(e) => setContractForm({ ...contractForm, guaranteed_price_per_kg: e.target.value })}
                  />
                </label>
                <label>
                  Delivery District *
                  <input
                    required
                    value={contractForm.delivery_district}
                    onChange={(e) => setContractForm({ ...contractForm, delivery_district: e.target.value })}
                  />
                </label>
                <label>
                  Window End *
                  <input
                    type="date"
                    required
                    value={contractForm.delivery_window_end}
                    onChange={(e) => setContractForm({ ...contractForm, delivery_window_end: e.target.value })}
                  />
                </label>
              </div>
              <div className="form-actions">
                <button type="submit" className="btn btn-primary" disabled={busy}>
                  Post Off-Take Contract
                </button>
              </div>
            </form>
          )}

          <div className="card">
            <h3>Contract Board</h3>
            <div className="list-stack">
              {contracts.map((c) => (
                <div key={c.id} className="list-item">
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <strong>
                      <code>{c.contract_code}</code> — {c.crop_name} ({c.contracted_quantity_kg} kg @ ₹
                      {c.guaranteed_price_per_kg}/kg)
                    </strong>
                    <StatusBadge status={c.status} />
                  </div>
                  <p className="muted-sm">
                    Delivery: {c.delivery_district} ({c.delivery_window_start} → {c.delivery_window_end}) · Fulfilled:{' '}
                    {c.fulfilled_quantity_kg} kg
                  </p>
                  {canSell && c.status === 'open' && selectedFarmId && (
                    <button
                      type="button"
                      className="btn btn-secondary"
                      style={{ marginTop: '0.4rem' }}
                      onClick={() => handleAcceptContract(c.id)}
                    >
                      <CheckCircle2 size={14} /> Accept & Lock Farm Supply
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {activeTab === 'pools' && (
        <div className="split-grid">
          {canSell && (
            <form className="card" onSubmit={handleCreatePool}>
              <h3>Launch FPO Bulk Aggregation Pool</h3>
              <div className="form-grid">
                <label>
                  Pool Title *
                  <input
                    required
                    value={poolForm.title}
                    onChange={(e) => setPoolForm({ ...poolForm, title: e.target.value })}
                  />
                </label>
                <label>
                  Crop *
                  <input
                    required
                    value={poolForm.crop_name}
                    onChange={(e) => setPoolForm({ ...poolForm, crop_name: e.target.value })}
                  />
                </label>
                <label>
                  Target Qty (kg)
                  <input
                    type="number"
                    min="100"
                    value={poolForm.target_quantity_kg}
                    onChange={(e) => setPoolForm({ ...poolForm, target_quantity_kg: e.target.value })}
                  />
                </label>
                <label>
                  Floor Price (₹/kg)
                  <input
                    type="number"
                    step="0.5"
                    value={poolForm.floor_price_per_kg}
                    onChange={(e) => setPoolForm({ ...poolForm, floor_price_per_kg: e.target.value })}
                  />
                </label>
              </div>
              <div className="form-actions">
                <button type="submit" className="btn btn-primary" disabled={busy}>
                  Open FPO Pool
                </button>
              </div>
            </form>
          )}

          <div className="card">
            <h3>Active FPO Pools</h3>
            <div style={{ marginBottom: '0.75rem' }}>
              <label>
                Pledge Quantity (kg):{' '}
                <input
                  type="number"
                  min="50"
                  style={{ width: 120, marginLeft: '0.4rem' }}
                  value={pledgeQty}
                  onChange={(e) => setPledgeQty(e.target.value)}
                />
              </label>
            </div>
            <div className="list-stack">
              {pools.map((p) => (
                <div key={p.id} className="list-item">
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <strong>
                      {p.title} (<code>{p.pool_code}</code>)
                    </strong>
                    <StatusBadge status={p.status} label={`${p.fill_pct}% Filled`} />
                  </div>
                  <p className="muted-sm">
                    {p.crop_name} · Floor: ₹{p.floor_price_per_kg}/kg · {p.committed_quantity_kg} /{' '}
                    {p.target_quantity_kg} kg
                  </p>
                  {canSell && (p.status === 'collecting' || p.status === 'locked_buyer') && (p.committed_quantity_kg || 0) > 0 && (
                    <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginTop: '0.45rem', alignItems: 'center' }}>
                      <input
                        type="text"
                        aria-label={`Buyer for pool ${p.pool_code}`}
                        value={settleForm.buyer_name}
                        onChange={(e) => setSettleForm({ ...settleForm, buyer_name: e.target.value })}
                        style={{ maxWidth: '180px' }}
                      />
                      <input
                        type="number"
                        step="0.5"
                        aria-label={`Final settlement price for pool ${p.pool_code}`}
                        value={settleForm.final_price_per_kg}
                        onChange={(e) => setSettleForm({ ...settleForm, final_price_per_kg: e.target.value })}
                        style={{ maxWidth: '90px' }}
                      />
                      <button
                        type="button"
                        className="btn btn-primary"
                        disabled={busy}
                        onClick={() => handleSettlePool(p.id)}
                      >
                        Settle & Distribute Payout
                      </button>
                    </div>
                  )}
                  {settlements
                    .filter((s) => Number(s.pool_id) === Number(p.id))
                    .map((s) => (
                      <div key={s.id} className="muted-sm" style={{ marginTop: '0.45rem', paddingTop: '0.35rem', borderTop: '1px solid var(--border-color, #e5e7eb)' }}>
                        <strong>Settlement {s.settlement_code}</strong> · Buyer: {s.buyer_name} · Net Distributed: ₹
                        {s.net_distributable_amount} ({s.member_payouts?.length || 0} farms)
                      </div>
                    ))}
                  {canSell && p.status === 'collecting' && selectedFarmId && (
                    <button
                      type="button"
                      className="btn btn-secondary"
                      style={{ marginTop: '0.4rem' }}
                      onClick={() => handlePledgePool(p.id)}
                    >
                      Pledge {pledgeQty} kg
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {activeTab === 'mandi' && (
        <div className="split-grid">
          {canSell && (
            <form className="card" onSubmit={handleAddMandi}>
              <h3>Record APMC Mandi Price</h3>
              <div className="form-grid">
                <label>
                  Mandi Name *
                  <input
                    required
                    value={mandiForm.market_name}
                    onChange={(e) => setMandiForm({ ...mandiForm, market_name: e.target.value })}
                  />
                </label>
                <label>
                  Crop *
                  <input
                    required
                    value={mandiForm.crop_name}
                    onChange={(e) => setMandiForm({ ...mandiForm, crop_name: e.target.value })}
                  />
                </label>
                <label>
                  Min ₹/qtl
                  <input
                    type="number"
                    value={mandiForm.min_price_quintal}
                    onChange={(e) => setMandiForm({ ...mandiForm, min_price_quintal: e.target.value })}
                  />
                </label>
                <label>
                  Modal ₹/qtl
                  <input
                    type="number"
                    value={mandiForm.modal_price_quintal}
                    onChange={(e) => setMandiForm({ ...mandiForm, modal_price_quintal: e.target.value })}
                  />
                </label>
                <label>
                  Max ₹/qtl
                  <input
                    type="number"
                    value={mandiForm.max_price_quintal}
                    onChange={(e) => setMandiForm({ ...mandiForm, max_price_quintal: e.target.value })}
                  />
                </label>
              </div>
              <div className="form-actions">
                <button type="submit" className="btn btn-primary" disabled={busy}>
                  Publish Benchmark
                </button>
              </div>
            </form>
          )}

          <div className="card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.6rem' }}>
              <h3>Mandi Spot Price Ticker</h3>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={async () => {
                  try {
                    const res = await supplyChainApi.getMandiVolatility(mandiForm.crop_name || 'Soybean');
                    setVolatility(res);
                  } catch (err) {
                    setError(extractErrorMessage(err, 'Failed to compute mandi price volatility.'));
                  }
                }}
              >
                Analyze Price Volatility
              </button>
            </div>
            {volatility && volatility.sample_count > 0 && (
              <div className="card-inset" style={{ marginBottom: '0.75rem' }}>
                <strong>
                  {volatility.crop_name} Volatility ({volatility.sample_count} samples):
                </strong>{' '}
                CV {volatility.cv_volatility_pct}% · Spread {volatility.spread_pct}% · Trend:{' '}
                <StatusBadge status={volatility.trend_direction === 'falling' ? 'warning' : 'optimal'} label={volatility.trend_direction} /> ·{' '}
                Signal: <strong>{volatility.hedging_signal.replaceAll('_', ' ')}</strong>
              </div>
            )}
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Market</th>
                    <th>Crop</th>
                    <th>Date</th>
                    <th>Modal (₹/qtl)</th>
                    <th>₹/kg Parity</th>
                  </tr>
                </thead>
                <tbody>
                  {benchmarks.map((b) => (
                    <tr key={b.id}>
                      <td>{b.market_name}</td>
                      <td>{b.crop_name}</td>
                      <td>{b.price_date}</td>
                      <td>₹{Number(b.modal_price_quintal).toLocaleString()}</td>
                      <td>
                        <strong>₹{b.modal_price_per_kg}/kg</strong>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
