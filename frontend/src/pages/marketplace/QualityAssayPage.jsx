import { useCallback, useEffect, useState } from 'react';
import { Award, CheckCircle2, Factory, FlaskConical, Scale } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import {
  ErrorAlert,
  LoadingState,
  StatCard,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

export default function QualityAssayPage() {
  const { hasPermission } = useAuth();
  const canManage = hasPermission('quality:manage');

  const [tab, setTab] = useState('assays');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [statusMessage, setStatusMessage] = useState('');

  const [farms, setFarms] = useState([]);
  const [selectedFarmId, setSelectedFarmId] = useState('');
  const [assays, setAssays] = useState([]);
  const [runs, setRuns] = useState([]);

  const [assayForm, setAssayForm] = useState({
    crop_name: 'Soybean',
    standard_body: 'AGMARK',
    moisture_pct: '11.8',
    foreign_matter_pct: '0.4',
    broken_grains_pct: '1.2',
    weevil_damage_pct: '0.0',
    aflatoxin_ppb: '1.8',
    notes: '',
  });
  const [runForm, setRunForm] = useState({
    facility_name: 'Latur FPO Grading Mill',
    process_type: 'cleaned_graded',
    input_weight_kg: '2000',
    output_primary_kg: '1840',
    byproduct_bran_husk_kg: '120',
    processing_cost_inr: '3200',
  });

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
      const [assayRes, runRes] = await Promise.all([
        apiClient.get(`/quality/assays${qs}`),
        apiClient.get(`/quality/processing-runs${qs}`),
      ]);
      setAssays(assayRes.data?.data?.items || []);
      setRuns(runRes.data?.data?.items || []);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load post-harvest quality grading workspace.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadWorkspace(selectedFarmId);
  }, [loadWorkspace, selectedFarmId]);

  const handleRecordAssay = async (e) => {
    e.preventDefault();
    if (!selectedFarmId) return;
    setError('');
    setStatusMessage('');
    try {
      const res = await apiClient.post('/quality/assays', {
        farm_id: Number(selectedFarmId),
        crop_name: assayForm.crop_name,
        standard_body: assayForm.standard_body,
        moisture_pct: Number(assayForm.moisture_pct),
        foreign_matter_pct: Number(assayForm.foreign_matter_pct),
        broken_grains_pct: Number(assayForm.broken_grains_pct),
        weevil_damage_pct: Number(assayForm.weevil_damage_pct),
        aflatoxin_ppb: Number(assayForm.aflatoxin_ppb),
        notes: assayForm.notes,
      });
      const rec = res.data?.data;
      setStatusMessage(`Certified ${rec?.assay_code} -> ${rec?.computed_grade} (${rec?.quality_index_score}/100).`);
      await loadWorkspace(selectedFarmId);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to record quality assay.'));
    }
  };

  const handleRecordRun = async (e) => {
    e.preventDefault();
    if (!selectedFarmId) return;
    setError('');
    setStatusMessage('');
    try {
      const res = await apiClient.post('/quality/processing-runs', {
        farm_id: Number(selectedFarmId),
        facility_name: runForm.facility_name,
        process_type: runForm.process_type,
        input_weight_kg: Number(runForm.input_weight_kg),
        output_primary_kg: Number(runForm.output_primary_kg),
        byproduct_bran_husk_kg: Number(runForm.byproduct_bran_husk_kg),
        processing_cost_inr: Number(runForm.processing_cost_inr),
        record_expense: true,
      });
      const rec = res.data?.data;
      setStatusMessage(`Logged batch ${rec?.run_code} (${rec?.recovery_yield_pct}% primary recovery).`);
      await loadWorkspace(selectedFarmId);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to record processing run.'));
    }
  };

  const avgRecovery =
    runs.length > 0 ? (runs.reduce((acc, r) => acc + Number(r.recovery_yield_pct || 0), 0) / runs.length).toFixed(1) : '0';

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Post-Harvest Quality Assay & Milling Grading</h1>
          <p className="muted">
            Compute AGMARK/FSSAI grain quality scores, mint SHA-256 assay certificates, and reconcile cleaning/milling recovery weights.
          </p>
        </div>
        <div className="header-actions">
          <select
            className="select-inline"
            aria-label="Select farm for quality grading"
            value={selectedFarmId}
            onChange={(e) => setSelectedFarmId(e.target.value)}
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
      <SuccessAlert message={statusMessage} onDismiss={() => setStatusMessage('')} />

      <div className="stats-grid">
        <StatCard title="Assays Certified" value={assays.length} subtitle="SHA-256 verifiable" icon={Award} />
        <StatCard
          title="Export / Grade A"
          value={assays.filter((a) => ['Export Grade', 'Grade A'].includes(a.computed_grade)).length}
          subtitle="Premium lots"
          icon={CheckCircle2}
        />
        <StatCard title="Processing Batches" value={runs.length} subtitle="Cleaned & milled runs" icon={Factory} />
        <StatCard title="Avg Milling Recovery" value={`${avgRecovery}%`} subtitle="Primary output yield" icon={Scale} />
      </div>

      <div className="tabs-bar">
        <button type="button" className={`tab-btn ${tab === 'assays' ? 'active' : ''}`} onClick={() => setTab('assays')}>
          Quality Assays ({assays.length})
        </button>
        <button type="button" className={`tab-btn ${tab === 'processing' ? 'active' : ''}`} onClick={() => setTab('processing')}>
          Cleaning & Milling Runs ({runs.length})
        </button>
      </div>

      {loading ? (
        <LoadingState message="Loading post-harvest assay ledger..." />
      ) : tab === 'assays' ? (
        <div className="two-col-grid">
          <div className="card">
            <h3>Certified Assay Certificates ({assays.length})</h3>
            {assays.length === 0 ? (
              <div className="empty-state">
                <strong>No Quality Assays Recorded</strong>
                <p className="muted">Enter moisture, foreign matter, and aflatoxin lab tests to grade lots.</p>
              </div>
            ) : (
              <div className="list-stack">
                {assays.map((a) => (
                  <div key={a.id} className="list-row-card">
                    <div className="list-row-main">
                      <div className="btn-row">
                        <StatusBadge
                          status={a.passed_certification ? 'optimal' : 'critical'}
                          label={a.computed_grade}
                        />
                        <strong>{a.assay_code}</strong>
                        <span className="muted">{a.standard_body}</span>
                      </div>
                      <p className="muted">
                        {a.crop_name} | Score {a.quality_index_score}/100 | Moisture {a.moisture_pct}% | Aflatoxin {a.aflatoxin_ppb} ppb
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {canManage && (
            <div className="card">
              <h3>
                <FlaskConical size={18} /> Record Lab Quality Assay
              </h3>
              <form className="form-stack" onSubmit={handleRecordAssay}>
                <div className="two-col-grid">
                  <label>
                    Crop
                    <input
                      required
                      value={assayForm.crop_name}
                      onChange={(e) => setAssayForm({ ...assayForm, crop_name: e.target.value })}
                    />
                  </label>
                  <label>
                    Grading Standard
                    <select
                      value={assayForm.standard_body}
                      onChange={(e) => setAssayForm({ ...assayForm, standard_body: e.target.value })}
                    >
                      <option value="AGMARK">AGMARK</option>
                      <option value="FSSAI">FSSAI</option>
                      <option value="ISO-22000">ISO-22000</option>
                      <option value="Export-GlobalGAP">Export-GlobalGAP</option>
                    </select>
                  </label>
                </div>
                <div className="two-col-grid">
                  <label>
                    Moisture (%)
                    <input
                      type="number"
                      step="0.1"
                      value={assayForm.moisture_pct}
                      onChange={(e) => setAssayForm({ ...assayForm, moisture_pct: e.target.value })}
                    />
                  </label>
                  <label>
                    Foreign Matter (%)
                    <input
                      type="number"
                      step="0.1"
                      value={assayForm.foreign_matter_pct}
                      onChange={(e) => setAssayForm({ ...assayForm, foreign_matter_pct: e.target.value })}
                    />
                  </label>
                  <label>
                    Broken Grains (%)
                    <input
                      type="number"
                      step="0.1"
                      value={assayForm.broken_grains_pct}
                      onChange={(e) => setAssayForm({ ...assayForm, broken_grains_pct: e.target.value })}
                    />
                  </label>
                  <label>
                    Aflatoxin (ppb)
                    <input
                      type="number"
                      step="0.1"
                      value={assayForm.aflatoxin_ppb}
                      onChange={(e) => setAssayForm({ ...assayForm, aflatoxin_ppb: e.target.value })}
                    />
                  </label>
                </div>
                <button type="submit" className="btn btn-primary">
                  Compute Grade & Issue Certificate
                </button>
              </form>
            </div>
          )}
        </div>
      ) : (
        <div className="two-col-grid">
          <div className="card">
            <h3>Milling & Processing Batches ({runs.length})</h3>
            {runs.length === 0 ? (
              <div className="empty-state">
                <strong>No Processing Runs Yet</strong>
                <p className="muted">Track input-to-output grain cleaning and milling mass balance.</p>
              </div>
            ) : (
              <div className="list-stack">
                {runs.map((r) => (
                  <div key={r.id} className="list-row-card">
                    <div className="list-row-main">
                      <div className="btn-row">
                        <StatusBadge status="completed" label={`${r.recovery_yield_pct}% yield`} />
                        <strong>{r.run_code}</strong>
                      </div>
                      <p className="muted">
                        {r.facility_name} ({r.process_type}) | In {r.input_weight_kg} kg -&gt; Primary {r.output_primary_kg} kg | Byproduct {r.byproduct_bran_husk_kg} kg
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {canManage && (
            <div className="card">
              <h3>Log Processing & Milling Batch</h3>
              <form className="form-stack" onSubmit={handleRecordRun}>
                <label>
                  Facility Name
                  <input
                    required
                    value={runForm.facility_name}
                    onChange={(e) => setRunForm({ ...runForm, facility_name: e.target.value })}
                  />
                </label>
                <div className="two-col-grid">
                  <label>
                    Process Type
                    <select
                      value={runForm.process_type}
                      onChange={(e) => setRunForm({ ...runForm, process_type: e.target.value })}
                    >
                      <option value="cleaned_graded">Cleaned & Graded</option>
                      <option value="milled_polished">Milled / Polished</option>
                      <option value="cold_sorted">Cold Optical Sorted</option>
                    </select>
                  </label>
                  <label>
                    Cost (INR)
                    <input
                      type="number"
                      value={runForm.processing_cost_inr}
                      onChange={(e) => setRunForm({ ...runForm, processing_cost_inr: e.target.value })}
                    />
                  </label>
                  <label>
                    Input Weight (kg)
                    <input
                      type="number"
                      value={runForm.input_weight_kg}
                      onChange={(e) => setRunForm({ ...runForm, input_weight_kg: e.target.value })}
                    />
                  </label>
                  <label>
                    Primary Output (kg)
                    <input
                      type="number"
                      value={runForm.output_primary_kg}
                      onChange={(e) => setRunForm({ ...runForm, output_primary_kg: e.target.value })}
                    />
                  </label>
                </div>
                <label>
                  Byproduct Bran / Husk (kg)
                  <input
                    type="number"
                    value={runForm.byproduct_bran_husk_kg}
                    onChange={(e) => setRunForm({ ...runForm, byproduct_bran_husk_kg: e.target.value })}
                  />
                </label>
                <button type="submit" className="btn btn-primary">
                  Record Processing Recovery
                </button>
              </form>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
