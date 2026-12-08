import { useCallback, useEffect, useState } from 'react';
import { Award, CheckCircle2, Coins, Leaf, ShieldCheck } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import {
  ErrorAlert,
  LoadingState,
  StatCard,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

const PRACTICE_OPTIONS = [
  { value: 'no_till', label: 'Conservation / Zero Tillage' },
  { value: 'cover_cropping', label: 'Multi-Species Cover Cropping' },
  { value: 'biochar_application', label: 'Pyrolyzed Biochar Application' },
  { value: 'compost_mulching', label: 'Enriched Compost Mulching' },
  { value: 'agroforestry', label: 'Bund Agroforestry' },
  { value: 'drip_fertigation', label: 'Drip & Split N-Fertigation' },
];

export default function CarbonLedgerPage() {
  const { hasPermission } = useAuth();
  const canManage = hasPermission('carbon:manage');

  const [tab, setTab] = useState('practices');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [statusMessage, setStatusMessage] = useState('');

  const [farms, setFarms] = useState([]);
  const [selectedFarmId, setSelectedFarmId] = useState('');
  const [practices, setPractices] = useState([]);
  const [batches, setBatches] = useState([]);
  const [transfers, setTransfers] = useState([]);
  const [trancheTonnes, setTrancheTonnes] = useState('1.0');
  const [scorecard, setScorecard] = useState(null);

  const [form, setForm] = useState({
    practice_type: 'no_till',
    duration_months: '12',
    area_acres: '5',
    start_date: '2026-12-08',
    soil_type: 'Black Cotton',
    evidence_notes: '',
  });
  const [buyerName, setBuyerName] = useState('Deccan Green Foods Ltd');

  const loadWorkspace = useCallback(async (farmIdParam) => {
    setLoading(true);
    setError('');
    try {
      const farmRes = await apiClient.get('/farms');
      const farmList = farmRes.data?.data?.items || [];
      setFarms(farmList);
      const activeId = farmIdParam || (farmList[0] ? String(farmList[0].id) : '');
      if (activeId && !farmIdParam) setSelectedFarmId(activeId);

      const qs = activeId ? `?farm_id=${activeId}` : '';
      const [pracRes, batchRes, scoreRes, xferRes] = await Promise.all([
        apiClient.get(`/sustainability/carbon/practices${qs}`),
        apiClient.get(`/sustainability/carbon/batches${qs}`),
        activeId ? apiClient.get(`/sustainability/carbon/scorecard/${activeId}`) : Promise.resolve({ data: { data: null } }),
        Promise.resolve(apiClient.get(`/sustainability/carbon/transfers${qs}`)).catch(() => null),
      ]);
      setPractices(pracRes.data?.data?.items || []);
      setBatches(batchRes.data?.data?.items || []);
      setScorecard(scoreRes.data?.data || null);
      setTransfers(xferRes?.data?.data?.items || []);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load soil carbon & regenerative ledger.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadWorkspace(selectedFarmId);
  }, [loadWorkspace, selectedFarmId]);

  const handleLogPractice = async (e) => {
    e.preventDefault();
    if (!selectedFarmId) return;
    setError('');
    setStatusMessage('');
    try {
      await apiClient.post('/sustainability/carbon/practices', {
        farm_id: Number(selectedFarmId),
        practice_type: form.practice_type,
        duration_months: Number(form.duration_months),
        area_acres: Number(form.area_acres),
        start_date: form.start_date,
        soil_type: form.soil_type,
        evidence_notes: form.evidence_notes,
      });
      setForm((prev) => ({ ...prev, evidence_notes: '' }));
      setStatusMessage('Regenerative practice logged with IPCC Tier-1 sequestration estimate.');
      await loadWorkspace(selectedFarmId);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to log regenerative practice.'));
    }
  };

  const handleVerifyPractice = async (logId) => {
    setError('');
    try {
      await apiClient.patch(`/sustainability/carbon/practices/${logId}/verify`, { notes: 'Field verified' });
      setStatusMessage('Practice verified for carbon credit minting.');
      await loadWorkspace(selectedFarmId);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to verify practice.'));
    }
  };

  const handleMintBatch = async () => {
    if (!selectedFarmId) return;
    setError('');
    setStatusMessage('');
    try {
      const res = await apiClient.post('/sustainability/carbon/batches/mint', {
        farm_id: Number(selectedFarmId),
        registry_standard: 'Verra-VM0042',
      });
      const b = res.data?.data;
      setStatusMessage(`Minted carbon batch ${b?.serial_number} (${b?.net_credits_tco2e} tCO2e).`);
      await loadWorkspace(selectedFarmId);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to mint carbon credit batch.'));
    }
  };

  const handleRetireBatch = async (batchId) => {
    setError('');
    try {
      await apiClient.post(`/sustainability/carbon/batches/${batchId}/retire`, {
        buyer_entity: buyerName,
        record_revenue: true,
      });
      setStatusMessage(`Retired batch #${batchId} for ${buyerName} & credited farm finance.`);
      await loadWorkspace(selectedFarmId);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to retire carbon batch.'));
    }
  };

  const handleAllocateTranche = async (batchId) => {
    setError('');
    setStatusMessage('');
    try {
      const res = await apiClient.post(`/sustainability/carbon/batches/${batchId}/allocate`, {
        buyer_entity: buyerName,
        tonnes_transferred: Number(trancheTonnes),
        record_revenue: true,
      });
      const tr = res.data?.data;
      setStatusMessage(
        `Allocated ${tr?.tonnes_transferred} tCO2e (${tr?.transfer_code}) to ${buyerName} — ₹${Number(
          tr?.total_consideration_inr || 0
        ).toLocaleString()}.`
      );
      await loadWorkspace(selectedFarmId);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to allocate buyer carbon credit tranche.'));
    }
  };

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Regenerative Carbon & Soil Sequestration Ledger</h1>
          <p className="muted">
            Estimate CO2e abatement via IPCC Tier-1 factors, verify regenerative practices, and mint SHA-256 carbon credit batches.
          </p>
        </div>
        <div className="header-actions">
          <select
            className="select-inline"
            aria-label="Select farm for carbon ledger"
            value={selectedFarmId}
            onChange={(e) => setSelectedFarmId(e.target.value)}
          >
            {farms.map((f) => (
              <option key={f.id} value={f.id}>
                {f.name}
              </option>
            ))}
          </select>
          {canManage && (
            <button type="button" className="btn btn-primary" onClick={handleMintBatch}>
              <Coins size={16} /> Mint Verified Batch
            </button>
          )}
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={statusMessage} onDismiss={() => setStatusMessage('')} />

      <div className="stats-grid">
        <StatCard
          title="Regen Scorecard"
          value={scorecard ? `${scorecard.regenerative_score} / 100` : '-'}
          subtitle={scorecard?.grade || 'Baseline'}
          icon={Award}
        />
        <StatCard
          title="Net Verified tCO2e"
          value={scorecard?.net_verified_tonnes ?? 0}
          subtitle="After 15% permanence buffer"
          icon={Leaf}
        />
        <StatCard
          title="Minted Credit Batches"
          value={batches.length}
          subtitle={`${batches.filter((b) => b.status === 'retired').length} retired`}
          icon={ShieldCheck}
        />
        <StatCard
          title="Active Practices"
          value={practices.length}
          subtitle={`${scorecard?.practice_diversity_count || 0} practice types`}
          icon={CheckCircle2}
        />
      </div>

      <div className="tabs-bar">
        <button type="button" className={`tab-btn ${tab === 'practices' ? 'active' : ''}`} onClick={() => setTab('practices')}>
          Regenerative Practices ({practices.length})
        </button>
        <button type="button" className={`tab-btn ${tab === 'batches' ? 'active' : ''}`} onClick={() => setTab('batches')}>
          Carbon Credit Registry ({batches.length})
        </button>
      </div>

      {loading ? (
        <LoadingState message="Calculating soil carbon balances..." />
      ) : tab === 'practices' ? (
        <div className="two-col-grid">
          <div className="card">
            <h3>Logged Field Practices ({practices.length})</h3>
            {practices.length === 0 ? (
              <div className="empty-state">
                <strong>No Carbon Practices Logged</strong>
                <p className="muted">Record zero-till, cover crops, or biochar runs to build verified credits.</p>
              </div>
            ) : (
              <div className="list-stack">
                {practices.map((p) => (
                  <div key={p.id} className="list-row-card">
                    <div className="list-row-main">
                      <div className="btn-row">
                        <StatusBadge
                          status={p.verification_status === 'credited' ? 'completed' : p.verification_status === 'field_verified' ? 'optimal' : 'pending'}
                          label={p.verification_status}
                        />
                        <span className="muted">{p.area_acres} ac | {p.duration_months} mo</span>
                      </div>
                      <strong>{p.practice_type}</strong>
                      <p className="muted">
                        Net {p.net_verified_tonnes} tCO2e | +SOC {p.projected_soc_delta_pct}% | Est ₹{p.estimated_value_inr}
                      </p>
                    </div>
                    {canManage && p.verification_status === 'logged' && (
                      <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleVerifyPractice(p.id)}>
                        Verify
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          {canManage && (
            <div className="card">
              <h3>Log Regenerative Practice</h3>
              <form className="form-stack" onSubmit={handleLogPractice}>
                <label>
                  Practice Type
                  <select
                    value={form.practice_type}
                    onChange={(e) => setForm({ ...form, practice_type: e.target.value })}
                  >
                    {PRACTICE_OPTIONS.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                </label>
                <div className="two-col-grid">
                  <label>
                    Area (Acres)
                    <input
                      type="number"
                      step="0.1"
                      value={form.area_acres}
                      onChange={(e) => setForm({ ...form, area_acres: e.target.value })}
                    />
                  </label>
                  <label>
                    Duration (Months)
                    <input
                      type="number"
                      min="1"
                      value={form.duration_months}
                      onChange={(e) => setForm({ ...form, duration_months: e.target.value })}
                    />
                  </label>
                </div>
                <div className="two-col-grid">
                  <label>
                    Start Date
                    <input
                      type="date"
                      value={form.start_date}
                      onChange={(e) => setForm({ ...form, start_date: e.target.value })}
                    />
                  </label>
                  <label>
                    Soil Type
                    <select value={form.soil_type} onChange={(e) => setForm({ ...form, soil_type: e.target.value })}>
                      <option value="Black Cotton">Black Cotton</option>
                      <option value="Alluvial">Alluvial</option>
                      <option value="Clay">Clay</option>
                      <option value="Loamy">Loamy</option>
                      <option value="Red">Red</option>
                      <option value="Sandy">Sandy</option>
                    </select>
                  </label>
                </div>
                <label>
                  Verification Evidence Notes
                  <textarea
                    rows={3}
                    value={form.evidence_notes}
                    onChange={(e) => setForm({ ...form, evidence_notes: e.target.value })}
                    placeholder="Residue cover percentage, biochar batch weight, or photo reference..."
                  />
                </label>
                <button type="submit" className="btn btn-primary">
                  Compute & Log Carbon Practice
                </button>
              </form>
            </div>
          )}
        </div>
      ) : (
        <div className="card">
          <div className="card-header">
            <h3>Minted Carbon Credit Batches</h3>
            {canManage && (
              <input
                aria-label="Retire buyer entity"
                value={buyerName}
                onChange={(e) => setBuyerName(e.target.value)}
                placeholder="Buyer organization name"
              />
            )}
          </div>
          {batches.length === 0 ? (
            <div className="empty-state">
              <strong>No Minted Batches Yet</strong>
              <p className="muted">Log regenerative practices and click Mint Verified Batch to issue registry credits.</p>
            </div>
          ) : (
            <div className="list-stack">
              {batches.map((b) => (
                <div key={b.id} className="list-row-card">
                  <div className="list-row-main">
                    <div className="btn-row">
                      <StatusBadge status={b.status === 'retired' ? 'completed' : 'optimal'} label={b.status} />
                      <strong>{b.serial_number}</strong>
                    </div>
                    <p className="muted">
                      {b.registry_standard} | Net {b.net_credits_tco2e} tCO2e | Valuation ₹{b.total_valuation_inr}
                      {b.buyer_entity ? ` | Retired for ${b.buyer_entity}` : ''}
                    </p>
                  </div>
                  {canManage && b.status !== 'retired' && (
                    <div className="btn-row" style={{ alignItems: 'center' }}>
                      <input
                        type="number"
                        step="0.1"
                        min="0.1"
                        aria-label={`Tranche tonnes for ${b.serial_number}`}
                        value={trancheTonnes}
                        onChange={(e) => setTrancheTonnes(e.target.value)}
                        style={{ maxWidth: '90px' }}
                      />
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        onClick={() => handleAllocateTranche(b.id)}
                      >
                        Allocate Buyer Tranche
                      </button>
                      <button type="button" className="btn btn-primary btn-sm" onClick={() => handleRetireBatch(b.id)}>
                        Retire Credits
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}

          {transfers.length > 0 && (
            <div style={{ marginTop: '1rem', paddingTop: '0.75rem', borderTop: '1px solid #e2e8f0' }}>
              <h4>Buyer Registry Tranche Transfers ({transfers.length})</h4>
              <div className="list-stack" style={{ marginTop: '0.5rem' }}>
                {transfers.map((tx) => (
                  <div key={tx.id} className="list-row-card">
                    <div className="list-row-main">
                      <strong>
                        {tx.transfer_code} — {tx.buyer_entity}
                      </strong>
                      <p className="muted">
                        Batch {tx.batch_serial_number} · {tx.tonnes_transferred} tCO2e · ₹
                        {Number(tx.total_consideration_inr).toLocaleString()} · Cert:{' '}
                        <code>{String(tx.registry_certificate_hash || '').slice(0, 12)}…</code>
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
