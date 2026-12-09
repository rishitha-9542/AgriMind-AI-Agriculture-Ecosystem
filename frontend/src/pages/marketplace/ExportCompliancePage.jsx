import { useCallback, useEffect, useState } from 'react';
import { Award, ShieldCheck } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { exportComplianceApi } from '../../api/exportCompliance';
import DataTable from '../../components/common/DataTable';
import { ErrorAlert, LoadingState, StatCard, StatusBadge, SuccessAlert } from '../../components/common/UiComponents';

export default function ExportCompliancePage() {
  const [plots, setPlots] = useState([]);
  const [phiRules, setPhiRules] = useState([]);
  const [mrlTests, setMrlTests] = useState([]);
  const [certs, setCerts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const [mrlForm, setMrlForm] = useState({ plot_id: '', ingredient: 'Azoxystrobin', detected_ppm: 0.04, mrl_limit_ppm: 2.0, target_market: 'EU_EFSA' });
  const [certForm, setCertForm] = useState({ mrl_test_id: '', commodity: 'Table Grapes', consignment_tonnes: 10, importing_country: 'Germany' });

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [pRes, phiRes, mRes, cRes] = await Promise.all([
        apiClient.get('/plots', { params: { per_page: 100 } }),
        exportComplianceApi.listPhiRules(),
        exportComplianceApi.listMrlTests(),
        exportComplianceApi.listCertificates(),
      ]);
      const plotRows = pRes.data?.data?.items || [];
      const mrlRows = mRes.data?.data?.items || [];
      setPlots(plotRows);
      setPhiRules(phiRes.data?.data?.items || []);
      setMrlTests(mrlRows);
      setCerts(cRes.data?.data?.items || []);
      if (plotRows.length && !mrlForm.plot_id) setMrlForm((p) => ({ ...p, plot_id: String(plotRows[0].id) }));
      const passRow = mrlRows.find((r) => r.compliance_result === 'pass');
      if (passRow && !certForm.mrl_test_id) setCertForm((p) => ({ ...p, mrl_test_id: String(passRow.id) }));
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [certForm.mrl_test_id, mrlForm.plot_id]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleSubmitMrl = async (e) => {
    e.preventDefault();
    try {
      await exportComplianceApi.submitMrlTest({
        plot_id: Number(mrlForm.plot_id),
        target_market: mrlForm.target_market,
        analytes: [{
          ingredient: mrlForm.ingredient,
          detected_ppm: Number(mrlForm.detected_ppm),
          mrl_limit_ppm: Number(mrlForm.mrl_limit_ppm),
        }],
      });
      setNotice('MRL residue assay evaluated.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleIssueCert = async (e) => {
    e.preventDefault();
    if (!certForm.mrl_test_id) return;
    try {
      await exportComplianceApi.issueCertificate({
        mrl_test_id: Number(certForm.mrl_test_id),
        commodity: certForm.commodity,
        consignment_tonnes: Number(certForm.consignment_tonnes),
        importing_country: certForm.importing_country,
      });
      setNotice('Phytosanitary certificate issued with SHA-256 dossier seal.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  if (loading) return <LoadingState message="Loading export biosecurity and MRL registry..." />;

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Export Biosecurity &amp; MRL Phytosanitary</h1>
          <p className="muted">Pre-harvest interval (PHI) locks, EU/Codex pesticide MRL checks &amp; export certificates.</p>
        </div>
      </div>
      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={notice} onDismiss={() => setNotice('')} />

      <div className="stats-grid">
        <StatCard title="PHI Lock Rules" value={phiRules.length} icon={ShieldCheck} />
        <StatCard title="Passing MRL Assays" value={mrlTests.filter((m) => m.compliance_result === 'pass').length} />
        <StatCard title="Phyto Certificates" value={certs.length} icon={Award} />
      </div>

      <div className="grid-2">
        <form className="card form-grid" onSubmit={handleSubmitMrl}>
          <h3>Submit MRL Residue Lab Assay</h3>
          <label>Plot
            <select value={mrlForm.plot_id} onChange={(e) => setMrlForm({ ...mrlForm, plot_id: e.target.value })}>
              {plots.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
          </label>
          <label>Active Ingredient <input value={mrlForm.ingredient} onChange={(e) => setMrlForm({ ...mrlForm, ingredient: e.target.value })} required /></label>
          <label>Detected (ppm) <input type="number" step="0.001" value={mrlForm.detected_ppm} onChange={(e) => setMrlForm({ ...mrlForm, detected_ppm: e.target.value })} required /></label>
          <label>MRL Limit (ppm) <input type="number" step="0.001" value={mrlForm.mrl_limit_ppm} onChange={(e) => setMrlForm({ ...mrlForm, mrl_limit_ppm: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Evaluate MRL Compliance</button>
        </form>

        <form className="card form-grid" onSubmit={handleIssueCert}>
          <h3>Issue Phytosanitary Certificate</h3>
          <label>Passing MRL Sample
            <select value={certForm.mrl_test_id} onChange={(e) => setCertForm({ ...certForm, mrl_test_id: e.target.value })}>
              {mrlTests.filter((m) => m.compliance_result === 'pass').map((m) => (
                <option key={m.id} value={m.id}>{m.sample_code} ({m.target_market})</option>
              ))}
            </select>
          </label>
          <label>Commodity <input value={certForm.commodity} onChange={(e) => setCertForm({ ...certForm, commodity: e.target.value })} required /></label>
          <label>Consignment (Tonnes) <input type="number" step="0.5" value={certForm.consignment_tonnes} onChange={(e) => setCertForm({ ...certForm, consignment_tonnes: e.target.value })} required /></label>
          <label>Destination Country <input value={certForm.importing_country} onChange={(e) => setCertForm({ ...certForm, importing_country: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Issue Export Certificate</button>
        </form>
      </div>

      <div className="grid-2">
        <div className="card">
          <h3>MRL Assay Results</h3>
          <DataTable
            rows={mrlTests}
            exportFilename="mrl-assays.csv"
            columns={[
              { key: 'sample_code', label: 'Sample' },
              { key: 'plot_name', label: 'Plot' },
              { key: 'target_market', label: 'Market' },
              { key: 'max_ratio_to_limit', label: 'Max Ratio' },
              { key: 'compliance_result', label: 'Result', render: (r) => <StatusBadge status={r.compliance_result === 'pass' ? 'verified' : 'failed'} label={r.compliance_result} /> },
            ]}
          />
        </div>
        <div className="card">
          <h3>Issued Phytosanitary Dossiers</h3>
          <DataTable
            rows={certs}
            exportFilename="phytosanitary-certificates.csv"
            columns={[
              { key: 'certificate_no', label: 'Cert #' },
              { key: 'commodity', label: 'Commodity' },
              { key: 'importing_country', label: 'Country' },
              { key: 'consignment_tonnes', label: 'Tonnes' },
              { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
            ]}
          />
        </div>
      </div>
    </div>
  );
}
