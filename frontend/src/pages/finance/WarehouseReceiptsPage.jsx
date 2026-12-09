import { useCallback, useEffect, useMemo, useState } from 'react';
import { Landmark, ShieldCheck, Wallet } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { fintechApi } from '../../api/fintech';
import DataTable from '../../components/common/DataTable';
import { ErrorAlert, LoadingState, StatCard, StatusBadge, SuccessAlert } from '../../components/common/UiComponents';
import { GaugeMeter } from '../../components/charts';
import { formatInr } from '../../utils/formatters';

export default function WarehouseReceiptsPage() {
  const [farms, setFarms] = useState([]);
  const [enwrs, setEnwrs] = useState([]);
  const [loans, setLoans] = useState([]);
  const [creditLines, setCreditLines] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const [enwrForm, setEnwrForm] = useState({ farm_id: '', commodity: 'Wheat', quantity_quintals: 80, benchmark_price_inr_qtl: 2450, warehouse_name: 'WDRA Central Silo' });
  const [pledgeForm, setPledgeForm] = useState({ enwr_id: '', principal_inr: 120000 });

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [fRes, eRes, lRes, cRes] = await Promise.all([
        apiClient.get('/farms', { params: { per_page: 50 } }),
        fintechApi.listEnwrs(),
        fintechApi.listLoans(),
        fintechApi.listCreditLines(),
      ]);
      const farmRows = fRes.data?.data?.items || [];
      const enwrRows = eRes.data?.data?.items || [];
      setFarms(farmRows);
      setEnwrs(enwrRows);
      setLoans(lRes.data?.data?.items || []);
      setCreditLines(cRes.data?.data?.items || []);
      if (farmRows.length && !enwrForm.farm_id) setEnwrForm((p) => ({ ...p, farm_id: String(farmRows[0].id) }));
      const freeEnwr = enwrRows.find((e) => e.pledge_status === 'unencumbered');
      if (freeEnwr && !pledgeForm.enwr_id) setPledgeForm((p) => ({ ...p, enwr_id: String(freeEnwr.id) }));
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [enwrForm.farm_id, pledgeForm.enwr_id]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleIssueEnwr = async (e) => {
    e.preventDefault();
    try {
      await fintechApi.issueEnwr({
        ...enwrForm,
        farm_id: Number(enwrForm.farm_id),
        quantity_quintals: Number(enwrForm.quantity_quintals),
        benchmark_price_inr_qtl: Number(enwrForm.benchmark_price_inr_qtl),
      });
      setNotice('e-NWR issued.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handlePledge = async (e) => {
    e.preventDefault();
    if (!pledgeForm.enwr_id) return;
    try {
      await fintechApi.pledgeLoan(pledgeForm.enwr_id, { principal_inr: Number(pledgeForm.principal_inr) });
      setNotice('Pledge loan disbursed and credited to Finance ledger.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleSettle = async (loan) => {
    try {
      await fintechApi.repayLoan(loan.id, loan.outstanding_inr);
      setNotice('Loan settled and e-NWR collateral released.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const totalCollateral = useMemo(() => enwrs.reduce((a, e) => a + e.market_valuation_inr, 0), [enwrs]);
  const totalDebt = useMemo(() => loans.reduce((a, l) => a + l.outstanding_inr, 0), [loans]);
  const avgLtv = totalCollateral > 0 ? (totalDebt / totalCollateral) * 100 : 0;

  if (loading) return <LoadingState message="Loading e-NWR collateral and pledge loans..." />;

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>e-NWR Warehouse Receipt Financing</h1>
          <p className="muted">Negotiable harvest collateral, 75% LTV pledge credit &amp; mark-to-market margin protection.</p>
        </div>
      </div>
      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={notice} onDismiss={() => setNotice('')} />

      <div className="stats-grid">
        <StatCard title="Issued e-NWRs" value={enwrs.length} icon={Landmark} />
        <StatCard title="Collateral Valuation" value={formatInr(totalCollateral)} icon={ShieldCheck} />
        <StatCard title="Outstanding Pledge Debt" value={formatInr(totalDebt)} icon={Wallet} />
        <StatCard title="Input Credit Lines" value={creditLines.length} />
      </div>

      <GaugeMeter title="Portfolio Pledge LTV%" value={avgLtv} subtitle="Regulatory cap: 75% | Margin call: 82%" />

      <div className="grid-2">
        <form className="card form-grid" onSubmit={handleIssueEnwr}>
          <h3>Issue Electronic Warehouse Receipt</h3>
          <label>Farm
            <select value={enwrForm.farm_id} onChange={(e) => setEnwrForm({ ...enwrForm, farm_id: e.target.value })}>
              {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
            </select>
          </label>
          <label>Commodity <input value={enwrForm.commodity} onChange={(e) => setEnwrForm({ ...enwrForm, commodity: e.target.value })} required /></label>
          <label>Quantity (Quintals) <input type="number" value={enwrForm.quantity_quintals} onChange={(e) => setEnwrForm({ ...enwrForm, quantity_quintals: e.target.value })} required /></label>
          <label>Benchmark Price (INR/qtl) <input type="number" value={enwrForm.benchmark_price_inr_qtl} onChange={(e) => setEnwrForm({ ...enwrForm, benchmark_price_inr_qtl: e.target.value })} required /></label>
          <label>Warehouse Name <input value={enwrForm.warehouse_name} onChange={(e) => setEnwrForm({ ...enwrForm, warehouse_name: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Issue e-NWR</button>
        </form>

        <form className="card form-grid" onSubmit={handlePledge}>
          <h3>Draw Collateral Pledge Loan</h3>
          <label>Unencumbered e-NWR
            <select value={pledgeForm.enwr_id} onChange={(e) => setPledgeForm({ ...pledgeForm, enwr_id: e.target.value })}>
              {enwrs.filter((e) => e.pledge_status !== 'pledged').map((e) => (
                <option key={e.id} value={e.id}>{e.enwr_number} ({e.commodity} - {formatInr(e.market_valuation_inr)})</option>
              ))}
            </select>
          </label>
          <label>Principal (INR) <input type="number" value={pledgeForm.principal_inr} onChange={(e) => setPledgeForm({ ...pledgeForm, principal_inr: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Disburse Pledge Loan</button>
        </form>
      </div>

      <div className="grid-2">
        <div className="card">
          <h3>e-NWR Collateral Registry</h3>
          <DataTable
            rows={enwrs}
            exportFilename="enwr-registry.csv"
            columns={[
              { key: 'enwr_number', label: 'e-NWR #' },
              { key: 'commodity', label: 'Commodity' },
              { key: 'quantity_quintals', label: 'Qty (qtl)' },
              { key: 'market_valuation_inr', label: 'Valuation', render: (r) => formatInr(r.market_valuation_inr) },
              { key: 'pledge_status', label: 'Status', render: (r) => <StatusBadge status={r.pledge_status} /> },
            ]}
          />
        </div>
        <div className="card">
          <h3>Pledge Loans</h3>
          <DataTable
            rows={loans}
            columns={[
              { key: 'loan_account_no', label: 'Account' },
              { key: 'outstanding_inr', label: 'Outstanding', render: (r) => formatInr(r.outstanding_inr) },
              { key: 'current_ltv_pct', label: 'LTV %' },
              { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
              {
                key: 'settle',
                label: 'Action',
                sortable: false,
                render: (r) =>
                  r.status === 'active' ? (
                    <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleSettle(r)}>
                      Settle &amp; Release
                    </button>
                  ) : null,
              },
            ]}
          />
        </div>
      </div>
    </div>
  );
}
