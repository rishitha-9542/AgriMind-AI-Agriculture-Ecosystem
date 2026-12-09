import { useCallback, useEffect, useState } from 'react';
import { BarChart3, Sprout } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { trialsApi } from '../../api/fieldTrials';
import DataTable from '../../components/common/DataTable';
import { ErrorAlert, LoadingState, StatCard, StatusBadge, SuccessAlert } from '../../components/common/UiComponents';
import { StackedBarChart } from '../../components/charts';

export default function AgronomicTrialsPage() {
  const [farms, setFarms] = useState([]);
  const [trials, setTrials] = useState([]);
  const [anovaResult, setAnovaResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [form, setForm] = useState({ farm_id: '', title: '', crop_name: 'Wheat', design_type: 'RCBD' });

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [fRes, tRes] = await Promise.all([
        apiClient.get('/farms', { params: { per_page: 50 } }),
        trialsApi.listTrials(),
      ]);
      const farmRows = fRes.data?.data?.items || [];
      setFarms(farmRows);
      setTrials(tRes.data?.data?.items || []);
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

  const handleCreateTrial = async (e) => {
    e.preventDefault();
    try {
      await trialsApi.createTrial({ ...form, farm_id: Number(form.farm_id) });
      setForm((p) => ({ ...p, title: '' }));
      setNotice('Field trial protocol created.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleRunAnova = async (trialId) => {
    try {
      const res = await trialsApi.runAnova(trialId);
      setAnovaResult(res.data?.data || null);
      setNotice('RCBD ANOVA statistical summary computed.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  if (loading) return <LoadingState message="Loading agronomic field trials..." />;

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Agronomic Field Trials &amp; RCBD ANOVA</h1>
          <p className="muted">Replicated variety &amp; fertilizer strip trials with LSD &amp; F-statistic analysis.</p>
        </div>
      </div>
      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={notice} onDismiss={() => setNotice('')} />

      <div className="stats-grid">
        <StatCard title="Trial Protocols" value={trials.length} icon={Sprout} />
        <StatCard title="Analyzed Trials" value={trials.filter((t) => t.status === 'analyzed').length} icon={BarChart3} />
        {anovaResult && <StatCard title="Winning Variety" value={anovaResult.winning_treatment} subtitle={`F=${anovaResult.f_statistic} | CV=${anovaResult.cv_pct}%`} />}
      </div>

      {anovaResult?.treatment_rankings?.length > 0 && (
        <StackedBarChart
          title={`Treatment Mean Yield Comparison (LSD 0.05 = ${anovaResult.lsd_05})`}
          items={anovaResult.treatment_rankings.map((r) => ({ label: r.treatment, yield: r.mean_yield }))}
          keys={[{ key: 'yield', label: 'Mean Yield' }]}
        />
      )}

      <div className="grid-2">
        <form className="card form-grid" onSubmit={handleCreateTrial}>
          <h3>Create Replicated Field Trial</h3>
          <label>Farm
            <select value={form.farm_id} onChange={(e) => setForm({ ...form, farm_id: e.target.value })}>
              {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
            </select>
          </label>
          <label>Title <input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} required /></label>
          <label>Crop <input value={form.crop_name} onChange={(e) => setForm({ ...form, crop_name: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Create Trial Protocol</button>
        </form>

        <div className="card">
          <h3>Active Trial Protocols</h3>
          <DataTable
            rows={trials}
            columns={[
              { key: 'trial_code', label: 'Code' },
              { key: 'title', label: 'Title' },
              { key: 'crop_name', label: 'Crop' },
              { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
              {
                key: 'anova',
                label: 'Analyze',
                sortable: false,
                render: (r) => (
                  <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleRunAnova(r.id)}>
                    Run ANOVA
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
