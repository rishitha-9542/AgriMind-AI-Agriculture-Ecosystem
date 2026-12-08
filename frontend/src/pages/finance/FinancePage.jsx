import { useCallback, useEffect, useState } from 'react';
import { Download, Plus, Trash2, TrendingUp, Wallet } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import {
  ErrorAlert,
  LoadingState,
  PaginationBar,
  StatCard,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

const INITIAL_TX = {
  farm_id: '',
  entry_type: 'expense',
  category: 'seeds',
  crop_name: '',
  season: 'Rabi-2026',
  transaction_date: new Date().toISOString().slice(0, 10),
  amount: '',
  counterparty: '',
  description: '',
};

const INITIAL_BUDGET = {
  farm_id: '',
  season: 'Rabi-2026',
  category: 'fertilizer',
  allocated_amount: '25000',
};

export default function FinancePage() {
  const { loading: authLoading, hasPermission } = useAuth();
  const canManage = hasPermission('finance:manage');

  const [activeTab, setActiveTab] = useState('profitability');
  const [farms, setFarms] = useState([]);
  const [report, setReport] = useState(null);
  const [txData, setTxData] = useState({ items: [], pagination: null });
  const [txPage, setTxPage] = useState(1);
  const [budgetsData, setBudgetsData] = useState({ items: [], pagination: null });

  const [txForm, setTxForm] = useState(INITIAL_TX);
  const [showTxForm, setShowTxForm] = useState(false);
  const [budgetForm, setBudgetForm] = useState(INITIAL_BUDGET);

  const [loansData, setLoansData] = useState({ items: [], pagination: null });
  const [loanForm, setLoanForm] = useState({
    farm_id: '',
    lender_name: '',
    loan_type: 'crop_kcc',
    principal_amount: '50000',
    interest_rate_pct: '7',
    tenure_months: '12',
    disbursement_date: new Date().toISOString().slice(0, 10),
  });
  const [beForm, setBeForm] = useState({
    farm_id: '',
    crop_name: '',
    expected_yield_units: '1000',
    expected_price_per_unit: '45',
    additional_projected_cost: '0',
  });
  const [beResult, setBeResult] = useState(null);
  const [creditScores, setCreditScores] = useState([]);

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadAll = useCallback(async (page) => {
    try {
      const [repRes, txRes, bgtRes, farmsRes] = await Promise.all([
        apiClient.get('/finance/profitability'),
        apiClient.get('/finance/transactions', { params: { page, per_page: 12 } }),
        apiClient.get('/finance/budgets', { params: { page: 1, per_page: 25 } }),
        apiClient.get('/farms', { params: { page: 1, per_page: 50 } }),
      ]);
      setReport(repRes.data.data);
      setTxData(txRes.data.data);
      setBudgetsData(bgtRes.data.data);
      const farmItems = farmsRes.data.data.items || [];
      setFarms(farmItems);
      if (farmItems.length > 0) {
        const fId = String(farmItems[0].id);
        setTxForm((prev) => ({ ...prev, farm_id: prev.farm_id || fId }));
        setBudgetForm((prev) => ({ ...prev, farm_id: prev.farm_id || fId }));
        setLoanForm((prev) => ({ ...prev, farm_id: prev.farm_id || fId }));
        setBeForm((prev) => ({ ...prev, farm_id: prev.farm_id || fId }));
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load farm finance data.'));
    }
  }, []);

  const loadLoans = useCallback(async () => {
    try {
      const [res, csRes] = await Promise.all([
        apiClient.get('/finance/loans', { params: { page: 1, per_page: 20 } }),
        Promise.resolve(apiClient.get('/finance/credit-scores')).catch(() => null),
      ]);
      setLoansData(res.data.data);
      setCreditScores(csRes?.data?.data?.items || []);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load farm credit loans.'));
    }
  }, []);

  const handleEvaluateCreditScore = async () => {
    const farmId = loanForm.farm_id || farms[0]?.id;
    if (!farmId) return;
    setSubmitting(true);
    setError('');
    setSuccess('');
    try {
      const res = await apiClient.post('/finance/credit-scores', { farm_id: Number(farmId) });
      const scored = res?.data?.data;
      setSuccess(
        `Credit Score ${scored?.credit_score || 0}/1000 (${scored?.risk_grade || 'N/A'}) evaluated — Limit ₹${scored?.recommended_credit_limit || 0}.`
      );
      await loadLoans();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to compute farm creditworthiness score.'));
    } finally {
      setSubmitting(false);
    }
  };

  useEffect(() => {
    if (!authLoading && activeTab === 'loans') {
      loadLoans();
    }
  }, [authLoading, activeTab, loadLoans]);

  useEffect(() => {
    if (!authLoading) {
      setLoading(true);
      loadAll(txPage).finally(() => setLoading(false));
    }
  }, [authLoading, txPage, loadAll]);

  const handleCreateTx = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    setSuccess('');
    try {
      await apiClient.post('/finance/transactions', {
        ...txForm,
        farm_id: Number(txForm.farm_id),
        amount: Number(txForm.amount),
        crop_name: txForm.crop_name || null,
        counterparty: txForm.counterparty || null,
        description: txForm.description || null,
      });
      setSuccess('Financial transaction logged.');
      setShowTxForm(false);
      setTxForm((prev) => ({ ...INITIAL_TX, farm_id: prev.farm_id }));
      await loadAll(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to record transaction.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteTx = async (txId) => {
    setError('');
    try {
      await apiClient.delete(`/finance/transactions/${txId}`);
      setSuccess('Transaction removed.');
      await loadAll(txPage);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to delete transaction.'));
    }
  };

  const handleCreateBudget = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    setSuccess('');
    try {
      await apiClient.post('/finance/budgets', {
        ...budgetForm,
        farm_id: Number(budgetForm.farm_id),
        allocated_amount: Number(budgetForm.allocated_amount),
      });
      setSuccess('Seasonal expense budget saved.');
      await loadAll(txPage);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to create budget.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleExportCsv = async () => {
    try {
      const res = await apiClient.get('/finance/export.csv', { responseType: 'blob' });
      const url = window.URL.createObjectURL(res.data);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'agrimind_finance_ledger.csv';
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to export finance ledger CSV.'));
    }
  };

  const handleCreateLoan = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await apiClient.post('/finance/loans', {
        ...loanForm,
        farm_id: Number(loanForm.farm_id),
        principal_amount: Number(loanForm.principal_amount),
        interest_rate_pct: Number(loanForm.interest_rate_pct),
        tenure_months: Number(loanForm.tenure_months),
      });
      setLoanForm((prev) => ({ ...prev, lender_name: '' }));
      setSuccess('Farm loan account added cleanly.');
      await loadLoans();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to record farm loan.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleRecordRepayment = async (loan) => {
    try {
      await apiClient.post(`/finance/loans/${loan.id}/repayments`, {
        payment_date: new Date().toISOString().slice(0, 10),
        amount_paid: loan.monthly_emi,
      });
      setSuccess(`Recorded EMI payment for ${loan.loan_code}.`);
      await loadLoans();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to record loan EMI payment.'));
    }
  };

  const handleRunBreakeven = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const res = await apiClient.post('/finance/breakeven', {
        farm_id: beForm.farm_id ? Number(beForm.farm_id) : null,
        crop_name: beForm.crop_name || null,
        expected_yield_units: Number(beForm.expected_yield_units),
        expected_price_per_unit: Number(beForm.expected_price_per_unit),
        additional_projected_cost: Number(beForm.additional_projected_cost || 0),
      });
      setBeResult(res.data.data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Break-even calculation failed.'));
    } finally {
      setSubmitting(false);
    }
  };

  if (authLoading || loading) {
    return <LoadingState message="Loading farm finance & profitability dashboard..." />;
  }

  const s = report?.summary || {};
  const txs = txData.items || [];
  const budgets = budgetsData.items || [];

  return (
    <div className="page-stack">
      <header className="page-header">
        <div>
          <h1>Farm Finance & Profitability</h1>
          <p className="muted">
            Track farm expenses and harvest revenues, evaluate crop-wise ROI, and monitor seasonal budgets.
          </p>
        </div>
        <div className="header-actions">
          <button type="button" className="btn btn-secondary" onClick={handleExportCsv}>
            <Download size={16} /> Export CSV
          </button>
          <button
            type="button"
            className={`btn ${activeTab === 'profitability' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('profitability')}
          >
            Crop Profitability
          </button>
          <button
            type="button"
            className={`btn ${activeTab === 'ledger' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('ledger')}
          >
            Ledger ({txs.length})
          </button>
          <button
            type="button"
            className={`btn ${activeTab === 'budgets' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('budgets')}
          >
            Budgets
          </button>
          <button
            type="button"
            className={`btn ${activeTab === 'loans' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('loans')}
          >
            Loans &amp; Break-Even
          </button>
        </div>
      </header>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      <section className="stats-grid">
        <StatCard title="Total Revenue" value={`₹${Number(s.total_income || 0).toLocaleString()}`} subtitle={`₹${s.revenue_per_acre || 0} / acre`} icon={TrendingUp} />
        <StatCard title="Total Expenses" value={`₹${Number(s.total_expense || 0).toLocaleString()}`} subtitle={`₹${s.cost_per_acre || 0} / acre`} />
        <StatCard title="Net Profit" value={`₹${Number(s.net_profit || 0).toLocaleString()}`} subtitle={`Margin: ${s.profit_margin_pct || 0}%`} icon={Wallet} />
        <StatCard title="Overall Farm ROI" value={`${s.roi_pct || 0}%`} subtitle={`Across ${s.total_acres || 0} acres`} />
      </section>

      {activeTab === 'profitability' && report && (
        <div className="page-stack">
          <section className="card">
            <h2>Crop-Wise Profitability & ROI</h2>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Crop</th>
                    <th>Revenue</th>
                    <th>Expense</th>
                    <th>Net Profit</th>
                    <th>ROI</th>
                  </tr>
                </thead>
                <tbody>
                  {(report.by_crop || []).map((row) => (
                    <tr key={row.crop_name}>
                      <td><strong>{row.crop_name}</strong></td>
                      <td>₹{Number(row.income).toLocaleString()}</td>
                      <td>₹{Number(row.expense).toLocaleString()}</td>
                      <td>₹{Number(row.net_profit).toLocaleString()}</td>
                      <td><StatusBadge status={row.net_profit >= 0 ? 'optimal' : 'critical'} label={`${row.roi_pct}%`} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <div className="two-col-grid">
            <section className="card">
              <h2>Expense Breakdown by Category</h2>
              <div className="list-stack">
                {(report.by_expense_category || []).map((cat) => (
                  <div key={cat.category} className="list-row">
                    <strong>{cat.category.replace('_', ' ')}</strong>
                    <span>₹{Number(cat.total_amount).toLocaleString()} ({cat.share_pct}%)</span>
                  </div>
                ))}
              </div>
            </section>
            <section className="card">
              <h2>Monthly Cashflow</h2>
              <div className="list-stack">
                {(report.monthly_cashflow || []).map((m) => (
                  <div key={m.month} className="list-row">
                    <strong>{m.month}</strong>
                    <span>In ₹{m.income} / Out ₹{m.expense} • Net ₹{m.net_cashflow}</span>
                  </div>
                ))}
              </div>
            </section>
          </div>
        </div>
      )}

      {activeTab === 'ledger' && (
        <section className="card">
          <div className="card-header">
            <h2>Income & Expense Ledger</h2>
            {canManage && (
              <button type="button" className="btn btn-primary btn-sm" onClick={() => setShowTxForm((v) => !v)}>
                <Plus size={16} /> Record Entry
              </button>
            )}
          </div>
          {showTxForm && canManage && (
            <form className="form-stack card-inset" onSubmit={handleCreateTx}>
              <div className="form-grid-3">
                <label className="field">
                  <span>Farm *</span>
                  <select required value={txForm.farm_id} onChange={(e) => setTxForm({ ...txForm, farm_id: e.target.value })}>
                    {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
                  </select>
                </label>
                <label className="field">
                  <span>Entry Type</span>
                  <select value={txForm.entry_type} onChange={(e) => setTxForm({ ...txForm, entry_type: e.target.value })}>
                    <option value="expense">Expense</option>
                    <option value="income">Income</option>
                  </select>
                </label>
                <label className="field">
                  <span>Category</span>
                  <select value={txForm.category} onChange={(e) => setTxForm({ ...txForm, category: e.target.value })}>
                    <option value="seeds">Seeds</option>
                    <option value="fertilizer">Fertilizer</option>
                    <option value="labor">Labor</option>
                    <option value="irrigation">Irrigation</option>
                    <option value="equipment_rental">Equipment Rental</option>
                    <option value="harvest_sale">Harvest Sale</option>
                    <option value="subsidy">Subsidy</option>
                  </select>
                </label>
                <label className="field">
                  <span>Crop Name</span>
                  <input type="text" value={txForm.crop_name} onChange={(e) => setTxForm({ ...txForm, crop_name: e.target.value })} placeholder="Wheat" />
                </label>
                <label className="field">
                  <span>Amount (₹) *</span>
                  <input type="number" step="0.01" required value={txForm.amount} onChange={(e) => setTxForm({ ...txForm, amount: e.target.value })} />
                </label>
                <label className="field">
                  <span>Date *</span>
                  <input type="date" required value={txForm.transaction_date} onChange={(e) => setTxForm({ ...txForm, transaction_date: e.target.value })} />
                </label>
              </div>
              <button type="submit" className="btn btn-primary" disabled={submitting}>Save Ledger Entry</button>
            </form>
          )}
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Code / Date</th>
                  <th>Type</th>
                  <th>Category / Crop</th>
                  <th>Amount</th>
                  {canManage && <th>Action</th>}
                </tr>
              </thead>
              <tbody>
                {txs.map((t) => (
                  <tr key={t.id}>
                    <td>{t.ledger_code}<div className="muted-sm">{t.transaction_date}</div></td>
                    <td><StatusBadge status={t.entry_type === 'income' ? 'optimal' : 'warning'} label={t.entry_type} /></td>
                    <td>{t.category} {t.crop_name ? `(${t.crop_name})` : ''}</td>
                    <td>₹{Number(t.amount).toLocaleString()}</td>
                    {canManage && (
                      <td>
                        <button type="button" className="btn btn-danger btn-sm" onClick={() => handleDeleteTx(t.id)} aria-label={`Delete ${t.ledger_code}`}>
                          <Trash2 size={14} />
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <PaginationBar pagination={txData.pagination} onPageChange={setTxPage} />
        </section>
      )}

      {activeTab === 'budgets' && (
        <div className="page-stack">
          {canManage && (
            <section className="card">
              <h2>Set Seasonal Cost Budget</h2>
              <form className="form-grid-3" onSubmit={handleCreateBudget}>
                <label className="field">
                  <span>Farm</span>
                  <select required value={budgetForm.farm_id} onChange={(e) => setBudgetForm({ ...budgetForm, farm_id: e.target.value })}>
                    {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
                  </select>
                </label>
                <label className="field">
                  <span>Season</span>
                  <input type="text" required value={budgetForm.season} onChange={(e) => setBudgetForm({ ...budgetForm, season: e.target.value })} />
                </label>
                <label className="field">
                  <span>Allocated Amount (₹)</span>
                  <input type="number" required value={budgetForm.allocated_amount} onChange={(e) => setBudgetForm({ ...budgetForm, allocated_amount: e.target.value })} />
                </label>
                <button type="submit" className="btn btn-primary" disabled={submitting}>Save Budget</button>
              </form>
            </section>
          )}
          <section className="card">
            <h2>Budget Utilization</h2>
            <div className="list-stack">
              {budgets.map((b) => (
                <div key={b.id} className="list-row">
                  <div>
                    <strong>{b.season} — {b.category} ({b.farm_name})</strong>
                    <div className="muted-sm">Spent ₹{b.spent_amount} of ₹{b.allocated_amount} ({b.utilization_pct}%)</div>
                  </div>
                  <StatusBadge status={b.is_over_budget ? 'critical' : 'optimal'} label={b.is_over_budget ? 'Over Budget' : 'On Track'} />
                </div>
              ))}
            </div>
          </section>
        </div>
      )}

      {activeTab === 'loans' && (
        <div className="page-stack">
          <section className="card">
            <h2>Seasonal Break-Even Yield &amp; Price Simulator</h2>
            <form className="form-grid-3" onSubmit={handleRunBreakeven}>
              <label className="field">
                <span>Crop Name (Optional)</span>
                <input type="text" value={beForm.crop_name} onChange={(e) => setBeForm({ ...beForm, crop_name: e.target.value })} placeholder="e.g. Wheat" />
              </label>
              <label className="field">
                <span>Expected Yield (Units)</span>
                <input type="number" required value={beForm.expected_yield_units} onChange={(e) => setBeForm({ ...beForm, expected_yield_units: e.target.value })} />
              </label>
              <label className="field">
                <span>Expected Price / Unit (₹)</span>
                <input type="number" required value={beForm.expected_price_per_unit} onChange={(e) => setBeForm({ ...beForm, expected_price_per_unit: e.target.value })} />
              </label>
              <div className="form-actions">
                <button type="submit" className="btn btn-primary" disabled={submitting}>Run Break-Even Model</button>
              </div>
            </form>
            {beResult && (
              <div className="stats-grid" style={{ marginTop: '1rem' }}>
                <StatCard title="Total Seasonal Cost" value={`₹${beResult.total_cost}`} />
                <StatCard title="Break-Even Price" value={`₹${beResult.breakeven_price_per_unit}/unit`} />
                <StatCard title="Break-Even Yield" value={`${beResult.breakeven_yield_units} units`} />
                <StatCard title="Projected Net Profit" value={`₹${beResult.projected_net_profit}`} />
              </div>
            )}
          </section>

          {canManage && (
            <section className="card">
              <h2>Add Agricultural Credit / KCC Loan</h2>
              <form className="form-grid-3" onSubmit={handleCreateLoan}>
                <label className="field">
                  <span>Farm</span>
                  <select value={loanForm.farm_id} onChange={(e) => setLoanForm({ ...loanForm, farm_id: e.target.value })} required>
                    {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
                  </select>
                </label>
                <label className="field">
                  <span>Lender Bank / Society</span>
                  <input type="text" required value={loanForm.lender_name} onChange={(e) => setLoanForm({ ...loanForm, lender_name: e.target.value })} />
                </label>
                <label className="field">
                  <span>Principal (₹)</span>
                  <input type="number" required value={loanForm.principal_amount} onChange={(e) => setLoanForm({ ...loanForm, principal_amount: e.target.value })} />
                </label>
                <label className="field">
                  <span>Annual Interest (%)</span>
                  <input type="number" step="0.1" value={loanForm.interest_rate_pct} onChange={(e) => setLoanForm({ ...loanForm, interest_rate_pct: e.target.value })} />
                </label>
                <label className="field">
                  <span>Tenure (Months)</span>
                  <input type="number" value={loanForm.tenure_months} onChange={(e) => setLoanForm({ ...loanForm, tenure_months: e.target.value })} />
                </label>
                <div className="form-actions">
                  <button type="submit" className="btn btn-primary" disabled={submitting}>Save Loan</button>
                </div>
              </form>
            </section>
          )}

          <section className="card">
            <h2>Active Credit &amp; EMI Accounts</h2>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Code / Lender</th>
                    <th>Principal</th>
                    <th>EMI</th>
                    <th>Outstanding</th>
                    <th>Status</th>
                    {canManage && <th>Payment</th>}
                  </tr>
                </thead>
                <tbody>
                  {(loansData.items || []).map((ln) => (
                    <tr key={ln.id}>
                      <td><strong>{ln.loan_code}</strong><div className="muted-sm">{ln.lender_name}</div></td>
                      <td>₹{ln.principal_amount} ({ln.interest_rate_pct}%)</td>
                      <td>₹{ln.monthly_emi}</td>
                      <td>₹{ln.outstanding_principal}</td>
                      <td><StatusBadge status={ln.status} /></td>
                      {canManage && (
                        <td>
                          {ln.status === 'active' && (
                            <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleRecordRepayment(ln)}>
                              Pay EMI
                            </button>
                          )}
                        </td>
                      )}
                    </tr>
                  ))}
                  {(loansData.items || []).length === 0 && (
                    <tr>
                      <td colSpan={6} className="muted">No farm credit loans registered.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </section>

          <section className="card">
            <div className="card-header">
              <h2>Bankability &amp; Farm Credit Score (0–1000)</h2>
              {canManage && (
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  disabled={submitting || (!loanForm.farm_id && farms.length === 0)}
                  onClick={handleEvaluateCreditScore}
                >
                  Evaluate Farm Credit Score
                </button>
              )}
            </div>
            {creditScores.length === 0 ? (
              <p className="muted-sm">No farm creditworthiness evaluations recorded yet.</p>
            ) : (
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Report</th>
                      <th>Score / Grade</th>
                      <th>Recommended Limit</th>
                      <th>DSCR</th>
                      <th>Sub-Scores</th>
                    </tr>
                  </thead>
                  <tbody>
                    {creditScores.map((cs) => (
                      <tr key={cs.id}>
                        <td><strong>{cs.report_code}</strong><div className="muted-sm">{cs.farm_name}</div></td>
                        <td><strong>{cs.credit_score}/1000</strong> ({cs.risk_grade})</td>
                        <td>₹{Number(cs.recommended_credit_limit).toLocaleString()}</td>
                        <td>{cs.debt_service_coverage_ratio}x</td>
                        <td className="muted-sm">
                          Inc {cs.income_stability_score} · Repay {cs.repayment_history_score} · Contr{' '}
                          {cs.contract_coverage_score} · Ins {cs.insurance_protection_score}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
