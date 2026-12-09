import { useCallback, useEffect, useMemo, useState } from 'react';
import { Users, Wallet } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { workforceApi } from '../../api/workforce';
import DataTable from '../../components/common/DataTable';
import { ErrorAlert, LoadingState, StatCard, StatusBadge, SuccessAlert } from '../../components/common/UiComponents';
import { formatInr } from '../../utils/formatters';

export default function WorkforcePayrollPage() {
  const [farms, setFarms] = useState([]);
  const [workers, setWorkers] = useState([]);
  const [attendance, setAttendance] = useState([]);
  const [payrolls, setPayrolls] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const [wForm, setWForm] = useState({ farm_id: '', full_name: '', skill_category: 'harvesting', daily_wage_inr: 450, piece_rate_per_kg_inr: 2.0 });
  const [aForm, setAForm] = useState({ worker_id: '', hours_worked: 8, harvest_kg: 35, task_label: 'cotton_picking' });

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [fRes, wRes, aRes, pRes] = await Promise.all([
        apiClient.get('/farms', { params: { per_page: 50 } }),
        workforceApi.listWorkers(),
        workforceApi.listAttendance(),
        workforceApi.listPayrolls(),
      ]);
      const farmRows = fRes.data?.data?.items || [];
      const workerRows = wRes.data?.data?.items || [];
      setFarms(farmRows);
      setWorkers(workerRows);
      setAttendance(aRes.data?.data?.items || []);
      setPayrolls(pRes.data?.data?.items || []);
      if (farmRows.length && !wForm.farm_id) setWForm((p) => ({ ...p, farm_id: String(farmRows[0].id) }));
      if (workerRows.length && !aForm.worker_id) setAForm((p) => ({ ...p, worker_id: String(workerRows[0].id) }));
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [aForm.worker_id, wForm.farm_id]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleCreateWorker = async (e) => {
    e.preventDefault();
    try {
      await workforceApi.createWorker({
        ...wForm,
        farm_id: Number(wForm.farm_id),
        daily_wage_inr: Number(wForm.daily_wage_inr),
        piece_rate_per_kg_inr: Number(wForm.piece_rate_per_kg_inr),
      });
      setWForm((p) => ({ ...p, full_name: '' }));
      setNotice('Worker added to muster roster.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleLogAttendance = async (e) => {
    e.preventDefault();
    try {
      await workforceApi.logAttendance({
        worker_id: Number(aForm.worker_id),
        hours_worked: Number(aForm.hours_worked),
        harvest_kg: Number(aForm.harvest_kg),
        task_label: aForm.task_label,
      });
      setNotice('Attendance & piece-rate wage logged.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const totalWages = useMemo(() => attendance.reduce((a, l) => a + l.earned_wage_inr, 0), [attendance]);

  if (loading) return <LoadingState message="Loading farm workforce muster..." />;

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Workforce Muster &amp; Payroll</h1>
          <p className="muted">Worker registry, piece-rate harvest wages &amp; Finance-linked payroll disbursements.</p>
        </div>
      </div>
      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={notice} onDismiss={() => setNotice('')} />

      <div className="stats-grid">
        <StatCard title="Registered Workers" value={workers.length} icon={Users} />
        <StatCard title="Accrued Attendance Wages" value={formatInr(totalWages)} icon={Wallet} />
        <StatCard title="Payroll Runs" value={payrolls.length} />
      </div>

      <div className="grid-2">
        <form className="card form-grid" onSubmit={handleCreateWorker}>
          <h3>Register Worker</h3>
          <label>Farm
            <select value={wForm.farm_id} onChange={(e) => setWForm({ ...wForm, farm_id: e.target.value })}>
              {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
            </select>
          </label>
          <label>Full Name <input value={wForm.full_name} onChange={(e) => setWForm({ ...wForm, full_name: e.target.value })} required /></label>
          <label>Daily Wage (INR) <input type="number" value={wForm.daily_wage_inr} onChange={(e) => setWForm({ ...wForm, daily_wage_inr: e.target.value })} required /></label>
          <label>Piece Rate (INR/kg) <input type="number" step="0.5" value={wForm.piece_rate_per_kg_inr} onChange={(e) => setWForm({ ...wForm, piece_rate_per_kg_inr: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Add Worker</button>
        </form>

        <form className="card form-grid" onSubmit={handleLogAttendance}>
          <h3>Log Attendance &amp; Harvest Output</h3>
          <label>Worker
            <select value={aForm.worker_id} onChange={(e) => setAForm({ ...aForm, worker_id: e.target.value })}>
              {workers.map((w) => <option key={w.id} value={w.id}>{w.full_name} ({w.worker_code})</option>)}
            </select>
          </label>
          <label>Hours Worked <input type="number" step="0.5" value={aForm.hours_worked} onChange={(e) => setAForm({ ...aForm, hours_worked: e.target.value })} required /></label>
          <label>Harvest Output (kg) <input type="number" value={aForm.harvest_kg} onChange={(e) => setAForm({ ...aForm, harvest_kg: e.target.value })} required /></label>
          <label>Task <input value={aForm.task_label} onChange={(e) => setAForm({ ...aForm, task_label: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Record Muster Entry</button>
        </form>
      </div>

      <div className="card">
        <h3>Muster &amp; Wage Ledger</h3>
        <DataTable
          rows={attendance}
          exportFilename="workforce-muster.csv"
          columns={[
            { key: 'work_date', label: 'Date' },
            { key: 'worker_name', label: 'Worker' },
            { key: 'task_label', label: 'Task' },
            { key: 'hours_worked', label: 'Hours' },
            { key: 'harvest_kg', label: 'Harvest (kg)' },
            { key: 'earned_wage_inr', label: 'Wage', render: (r) => formatInr(r.earned_wage_inr) },
          ]}
        />
      </div>
    </div>
  );
}
