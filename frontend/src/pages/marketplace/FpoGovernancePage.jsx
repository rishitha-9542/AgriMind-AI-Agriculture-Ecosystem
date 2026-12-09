import { useCallback, useEffect, useMemo, useState } from 'react';
import { Award, Landmark, Users, Vote } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { fpoApi } from '../../api/fpoGovernance';
import DataTable from '../../components/common/DataTable';
import { ErrorAlert, LoadingState, StatCard, StatusBadge, SuccessAlert } from '../../components/common/UiComponents';
import { StackedBarChart } from '../../components/charts';
import { formatInr } from '../../utils/formatters';

export default function FpoGovernancePage() {
  const [farms, setFarms] = useState([]);
  const [fpos, setFpos] = useState([]);
  const [selectedFpoId, setSelectedFpoId] = useState('');
  const [members, setMembers] = useState([]);
  const [dividends, setDividends] = useState([]);
  const [resolutions, setResolutions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const [fpoForm, setFpoForm] = useState({ name: '', district: '', state: '', share_face_value_inr: 100 });
  const [shareForm, setShareForm] = useState({ farm_id: '', shares_held: 20, patronage_volume_quintals: 50 });
  const [divForm, setDivForm] = useState({ fiscal_year: 'FY2026-27', surplus_pool_inr: 25000 });
  const [resForm, setResForm] = useState({ title: '' });

  const loadSelected = useCallback(async (fpoId) => {
    if (!fpoId) return;
    const [mRes, dRes, rRes] = await Promise.all([
      fpoApi.listMembers(fpoId),
      fpoApi.listDividends(fpoId),
      fpoApi.listResolutions(fpoId),
    ]);
    setMembers(mRes.data?.data?.items || []);
    setDividends(dRes.data?.data?.items || []);
    setResolutions(rRes.data?.data?.items || []);
  }, []);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [farmRes, fpoRes] = await Promise.all([
        apiClient.get('/farms', { params: { per_page: 50 } }),
        fpoApi.listFpos(),
      ]);
      const farmRows = farmRes.data?.data?.items || [];
      const fpoRows = fpoRes.data?.data?.items || [];
      setFarms(farmRows);
      setFpos(fpoRows);
      if (farmRows.length && !shareForm.farm_id) setShareForm((p) => ({ ...p, farm_id: String(farmRows[0].id) }));
      const activeId = selectedFpoId || (fpoRows[0] ? String(fpoRows[0].id) : '');
      if (activeId) {
        setSelectedFpoId(activeId);
        await loadSelected(activeId);
      }
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [loadSelected, selectedFpoId, shareForm.farm_id]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleCreateFpo = async (e) => {
    e.preventDefault();
    try {
      const res = await fpoApi.createFpo({ ...fpoForm, share_face_value_inr: Number(fpoForm.share_face_value_inr) });
      setNotice('FPO Society registered.');
      setFpoForm({ name: '', district: '', state: '', share_face_value_inr: 100 });
      setSelectedFpoId(String(res.data.data.id));
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleAllotShares = async (e) => {
    e.preventDefault();
    if (!selectedFpoId) return;
    try {
      await fpoApi.allotShares(selectedFpoId, {
        farm_id: Number(shareForm.farm_id),
        shares_held: Number(shareForm.shares_held),
        patronage_volume_quintals: Number(shareForm.patronage_volume_quintals),
      });
      setNotice('Share certificate allotted.');
      await loadSelected(selectedFpoId);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleDeclareDividend = async (e) => {
    e.preventDefault();
    if (!selectedFpoId) return;
    try {
      await fpoApi.declareDividend(selectedFpoId, {
        fiscal_year: divForm.fiscal_year,
        surplus_pool_inr: Number(divForm.surplus_pool_inr),
      });
      setNotice('Patronage & equity dividend run calculated.');
      await loadSelected(selectedFpoId);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleCreateRes = async (e) => {
    e.preventDefault();
    if (!selectedFpoId) return;
    try {
      await fpoApi.createResolution(selectedFpoId, { title: resForm.title });
      setResForm({ title: '' });
      setNotice('AGM resolution opened for voting.');
      await loadSelected(selectedFpoId);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleVote = async (resId, choice) => {
    try {
      await fpoApi.castVote(resId, choice);
      setNotice(`Vote (${choice}) recorded.`);
      await loadSelected(selectedFpoId);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const totalEquity = useMemo(() => members.reduce((a, m) => a + m.paid_up_capital_inr, 0), [members]);

  if (loading) return <LoadingState message="Loading FPO governance workspace..." />;

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>FPO Cooperative Governance &amp; Equity</h1>
          <p className="muted">Member share capital ledger, patronage dividend runs, and AGM resolution voting.</p>
        </div>
        {fpos.length > 0 && (
          <select value={selectedFpoId} onChange={(e) => { setSelectedFpoId(e.target.value); loadSelected(e.target.value); }}>
            {fpos.map((f) => <option key={f.id} value={f.id}>{f.name} ({f.registration_number})</option>)}
          </select>
        )}
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={notice} onDismiss={() => setNotice('')} />

      <div className="stats-grid">
        <StatCard title="Registered FPOs" value={fpos.length} icon={Landmark} />
        <StatCard title="Shareholder Certificates" value={members.length} icon={Users} />
        <StatCard title="Paid-Up Share Capital" value={formatInr(totalEquity)} icon={Award} />
        <StatCard title="AGM Resolutions" value={resolutions.length} icon={Vote} />
      </div>

      {dividends[0]?.allocations?.length > 0 && (
        <StackedBarChart
          title={`Latest Dividend Split (${dividends[0].fiscal_year})`}
          items={dividends[0].allocations.map((a) => ({
            label: a.certificate_no,
            equity: a.equity_dividend_inr,
            patronage: a.patronage_bonus_inr,
          }))}
          keys={[
            { key: 'equity', label: 'Equity Dividend' },
            { key: 'patronage', label: 'Patronage Bonus' },
          ]}
          valuePrefix="₹"
        />
      )}

      <div className="grid-2">
        <form className="card form-grid" onSubmit={handleCreateFpo}>
          <h3>Register New FPO</h3>
          <label>Name <input value={fpoForm.name} onChange={(e) => setFpoForm({ ...fpoForm, name: e.target.value })} required /></label>
          <label>District <input value={fpoForm.district} onChange={(e) => setFpoForm({ ...fpoForm, district: e.target.value })} required /></label>
          <label>State <input value={fpoForm.state} onChange={(e) => setFpoForm({ ...fpoForm, state: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Create FPO</button>
        </form>

        <form className="card form-grid" onSubmit={handleAllotShares}>
          <h3>Allot Member Shares</h3>
          <label>Farm
            <select value={shareForm.farm_id} onChange={(e) => setShareForm({ ...shareForm, farm_id: e.target.value })}>
              {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
            </select>
          </label>
          <label>Shares Held <input type="number" value={shareForm.shares_held} onChange={(e) => setShareForm({ ...shareForm, shares_held: e.target.value })} required /></label>
          <label>Patronage (Quintals) <input type="number" value={shareForm.patronage_volume_quintals} onChange={(e) => setShareForm({ ...shareForm, patronage_volume_quintals: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Issue Share Certificate</button>
        </form>
      </div>

      <div className="grid-2">
        <div className="card">
          <h3>Shareholder Ledger</h3>
          <DataTable
            rows={members}
            exportFilename="fpo-shareholders.csv"
            columns={[
              { key: 'certificate_no', label: 'Certificate' },
              { key: 'farm_name', label: 'Farm' },
              { key: 'shares_held', label: 'Shares' },
              { key: 'paid_up_capital_inr', label: 'Capital', render: (r) => formatInr(r.paid_up_capital_inr) },
              { key: 'patronage_volume_quintals', label: 'Patronage (qtl)' },
            ]}
          />
        </div>

        <div className="card page-stack">
          <form className="form-grid" onSubmit={handleDeclareDividend}>
            <h3>Declare Surplus Dividend</h3>
            <label>Fiscal Year <input value={divForm.fiscal_year} onChange={(e) => setDivForm({ ...divForm, fiscal_year: e.target.value })} required /></label>
            <label>Surplus Pool (INR) <input type="number" value={divForm.surplus_pool_inr} onChange={(e) => setDivForm({ ...divForm, surplus_pool_inr: e.target.value })} required /></label>
            <button type="submit" className="btn btn-primary">Distribute Surplus</button>
          </form>

          <form className="form-grid" onSubmit={handleCreateRes}>
            <h3>Open AGM Resolution</h3>
            <label>Resolution Title <input value={resForm.title} onChange={(e) => setResForm({ ...resForm, title: e.target.value })} required /></label>
            <button type="submit" className="btn btn-secondary">Propose Resolution</button>
          </form>

          <DataTable
            rows={resolutions}
            columns={[
              { key: 'title', label: 'Resolution' },
              { key: 'votes_for', label: 'For' },
              { key: 'votes_against', label: 'Against' },
              { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
              {
                key: 'vote',
                label: 'Vote',
                sortable: false,
                render: (r) => (
                  <div className="inline-actions">
                    <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleVote(r.id, 'for')}>For</button>
                    <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleVote(r.id, 'against')}>Against</button>
                  </div>
                ),
              },
            ]}
          />
        </div>
      </div>
    </div>
  );
}
