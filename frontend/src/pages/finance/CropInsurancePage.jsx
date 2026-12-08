import { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, CloudLightning, FileWarning, Shield, Umbrella } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { financeForecastApi } from '../../api/financeForecast';
import {
  ErrorAlert,
  LoadingState,
  StatCard,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

export default function CropInsurancePage() {
  const { loading: authLoading, hasPermission } = useAuth();
  const canManage = hasPermission('finance:manage');

  const [activeTab, setActiveTab] = useState('policies');
  const [farms, setFarms] = useState([]);
  const [selectedFarmId, setSelectedFarmId] = useState('');
  const [policies, setPolicies] = useState([]);
  const [claims, setClaims] = useState([]);
  const [parametricReport, setParametricReport] = useState(null);
  const [farmAudit, setFarmAudit] = useState(null);

  const [policyForm, setPolicyForm] = useState({
    insurer_name: 'AIC India Ltd',
    scheme_name: 'PMFBY Weather Index Cover',
    crop_name: 'Soybean',
    coverage_type: 'weather_parametric',
    sum_insured: 120000,
    premium_amount: 6000,
    farmer_premium_share: 2400,
    threshold_rainfall_deficit_pct: 30,
    start_date: '2026-11-01',
    end_date: '2027-03-31',
  });

  const [claimForm, setClaimForm] = useState({
    policy_id: '',
    loss_cause: 'drought',
    incident_date: '2026-12-08',
    estimated_yield_loss_pct: 35,
    assessment_notes: '',
  });

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [farmsRes, polRes, clmRes] = await Promise.all([
        apiClient.get('/farms', { params: { per_page: 50 } }).then((r) => r.data.data.items || []),
        financeForecastApi.listPolicies(selectedFarmId ? { farm_id: selectedFarmId } : {}),
        financeForecastApi.listClaims(selectedFarmId ? { farm_id: selectedFarmId } : {}),
      ]);
      setFarms(farmsRes);
      setPolicies(polRes || []);
      setClaims(clmRes || []);
      if (farmsRes.length > 0 && !selectedFarmId) {
        setSelectedFarmId(String(farmsRes[0].id));
      }
      if (polRes?.length && !claimForm.policy_id) {
        setClaimForm((prev) => ({ ...prev, policy_id: String(polRes[0].id) }));
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load Crop Insurance Center.'));
    } finally {
      setLoading(false);
    }
  }, [selectedFarmId]);

  useEffect(() => {
    if (!authLoading) {
      loadWorkspace();
    }
  }, [authLoading, selectedFarmId]);

  const handleEnrollPolicy = async (e) => {
    e.preventDefault();
    if (!selectedFarmId) return;
    setBusy(true);
    setError('');
    setSuccess('');
    try {
      const created = await financeForecastApi.createPolicy({
        farm_id: Number(selectedFarmId),
        insurer_name: policyForm.insurer_name,
        scheme_name: policyForm.scheme_name,
        crop_name: policyForm.crop_name,
        coverage_type: policyForm.coverage_type,
        sum_insured: Number(policyForm.sum_insured),
        premium_amount: Number(policyForm.premium_amount),
        farmer_premium_share: Number(policyForm.farmer_premium_share),
        threshold_rainfall_deficit_pct: Number(policyForm.threshold_rainfall_deficit_pct),
        start_date: policyForm.start_date,
        end_date: policyForm.end_date,
      });
      setSuccess(`Policy ${created.policy_number} enrolled (Govt subsidy: ₹${created.subsidy_amount}).`);
      setClaimForm((prev) => ({ ...prev, policy_id: String(created.id) }));
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to enroll crop insurance policy.'));
    } finally {
      setBusy(false);
    }
  };

  const handleParametricCheck = async (policyId) => {
    setBusy(true);
    setError('');
    try {
      const res = await financeForecastApi.checkParametric(policyId);
      setParametricReport(res);
      setSuccess(
        res.parametric_trigger_met
          ? `Parametric trigger MET for ${res.policy_number} (Deficit: ${res.computed_rainfall_deficit_pct}%).`
          : `Weather within policy norms for ${res.policy_number} (Deficit: ${res.computed_rainfall_deficit_pct}%).`
      );
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to evaluate parametric weather trigger.'));
    } finally {
      setBusy(false);
    }
  };

  const handleFileClaim = async (e) => {
    e.preventDefault();
    if (!claimForm.policy_id) return;
    setBusy(true);
    setError('');
    try {
      const created = await financeForecastApi.fileClaim({
        policy_id: Number(claimForm.policy_id),
        loss_cause: claimForm.loss_cause,
        incident_date: claimForm.incident_date,
        estimated_yield_loss_pct: Number(claimForm.estimated_yield_loss_pct),
        assessment_notes: claimForm.assessment_notes || null,
      });
      setSuccess(`Claim ${created.claim_number} submitted for ₹${Number(created.claim_amount).toLocaleString()}.`);
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to file crop loss claim.'));
    } finally {
      setBusy(false);
    }
  };

  const handleTransitionClaim = async (claimId, nextStatus) => {
    setBusy(true);
    setError('');
    try {
      await financeForecastApi.transitionClaim(claimId, { status: nextStatus });
      setSuccess(`Claim transitioned to ${nextStatus}.`);
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to update claim settlement state.'));
    } finally {
      setBusy(false);
    }
  };

  const handleRunFarmAudit = async (autoFile = false) => {
    if (!selectedFarmId) return;
    setBusy(true);
    setError('');
    setSuccess('');
    try {
      const audit = await financeForecastApi.runFarmParametricAudit(selectedFarmId, { auto_file_claims: autoFile });
      setFarmAudit(audit);
      setSuccess(
        `Parametric audit scanned ${audit.policies_scanned} policies: ${audit.triggered_count} triggered${
          audit.auto_filed_claims?.length ? `, ${audit.auto_filed_claims.length} claims auto-filed` : ''
        }.`
      );
      if (autoFile && audit.auto_filed_claims?.length) {
        await loadWorkspace();
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to run farm parametric insurance audit.'));
    } finally {
      setBusy(false);
    }
  };

  if (loading && policies.length === 0 && farms.length === 0) {
    return <LoadingState message="Loading Crop Insurance & Parametric Claim Center..." />;
  }

  const totalSumInsured = policies.reduce((acc, p) => acc + Number(p.sum_insured || 0), 0);
  const settledPayout = claims
    .filter((c) => c.status === 'paid')
    .reduce((acc, c) => acc + Number(c.approved_payout || c.claim_amount || 0), 0);

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Crop Insurance & Weather Loss Claims</h1>
          <p className="muted">
            Enroll seasonal PMFBY / parametric weather policies, verify rainfall deficit triggers, and settle claims directly to the farm ledger.
          </p>
        </div>
        <div className="header-actions">
          <select
            className="select-inline"
            value={selectedFarmId}
            onChange={(e) => setSelectedFarmId(e.target.value)}
            aria-label="Filter insurance by farm"
          >
            {farms.map((f) => (
              <option key={f.id} value={f.id}>
                {f.name}
              </option>
            ))}
          </select>
          {canManage && selectedFarmId && (
            <button
              type="button"
              className="btn btn-secondary"
              disabled={busy}
              onClick={() => handleRunFarmAudit(true)}
            >
              <CloudLightning size={14} /> Run Farm Parametric Audit
            </button>
          )}
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      {parametricReport && (
        <div className="card" style={{ borderLeft: '4px solid #175cd3', marginBottom: '1rem' }}>
          <strong>Parametric Weather Check — {parametricReport.policy_number}</strong>
          <p className="muted-sm">
            Observed Days: {parametricReport.observed_weather_days} · Rainfall: {parametricReport.observed_rainfall_mm} mm
            · Computed Deficit: {parametricReport.computed_rainfall_deficit_pct}% (Threshold:{' '}
            {parametricReport.policy_trigger_threshold_pct}%) · Trigger Met:{' '}
            <strong>{parametricReport.parametric_trigger_met ? 'YES' : 'NO'}</strong>
          </p>
        </div>
      )}

      {farmAudit && (
        <div className="card" style={{ borderLeft: '4px solid #0f766e', marginBottom: '1rem' }}>
          <strong>Farm Parametric Insurance Audit — {farmAudit.farm_name}</strong>
          <p className="muted-sm">
            Policies Scanned: {farmAudit.policies_scanned} · Triggered Policies: {farmAudit.triggered_count} ·
            Extreme Microclimate Events: {farmAudit.microclimate_extreme_events_count} · Auto-Filed Claims:{' '}
            {farmAudit.auto_filed_claims?.length || 0}
          </p>
        </div>
      )}

      <div className="stats-grid">
        <StatCard title="Active Policies" value={policies.length} icon={Shield} />
        <StatCard title="Total Sum Insured" value={`₹${totalSumInsured.toLocaleString()}`} icon={Umbrella} />
        <StatCard title="Filed Claims" value={claims.length} icon={FileWarning} />
        <StatCard title="Settled Payouts" value={`₹${settledPayout.toLocaleString()}`} icon={CheckCircle2} />
      </div>

      <div className="tabs-bar">
        <button
          type="button"
          className={`tab-btn ${activeTab === 'policies' ? 'active' : ''}`}
          onClick={() => setActiveTab('policies')}
        >
          Policies ({policies.length})
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'claims' ? 'active' : ''}`}
          onClick={() => setActiveTab('claims')}
        >
          Claims & Settlement ({claims.length})
        </button>
      </div>

      {activeTab === 'policies' && (
        <div className="split-grid">
          {canManage && (
            <form className="card" onSubmit={handleEnrollPolicy}>
              <h3>Enroll Seasonal Crop Insurance</h3>
              <div className="form-grid">
                <label>
                  Insurer *
                  <input
                    required
                    value={policyForm.insurer_name}
                    onChange={(e) => setPolicyForm({ ...policyForm, insurer_name: e.target.value })}
                  />
                </label>
                <label>
                  Scheme *
                  <input
                    required
                    value={policyForm.scheme_name}
                    onChange={(e) => setPolicyForm({ ...policyForm, scheme_name: e.target.value })}
                  />
                </label>
                <label>
                  Crop *
                  <input
                    required
                    value={policyForm.crop_name}
                    onChange={(e) => setPolicyForm({ ...policyForm, crop_name: e.target.value })}
                  />
                </label>
                <label>
                  Sum Insured (₹) *
                  <input
                    type="number"
                    required
                    value={policyForm.sum_insured}
                    onChange={(e) => setPolicyForm({ ...policyForm, sum_insured: e.target.value })}
                  />
                </label>
                <label>
                  Total Premium (₹) *
                  <input
                    type="number"
                    required
                    value={policyForm.premium_amount}
                    onChange={(e) => setPolicyForm({ ...policyForm, premium_amount: e.target.value })}
                  />
                </label>
                <label>
                  Farmer Share (₹) *
                  <input
                    type="number"
                    required
                    value={policyForm.farmer_premium_share}
                    onChange={(e) => setPolicyForm({ ...policyForm, farmer_premium_share: e.target.value })}
                  />
                </label>
                <label>
                  Start Date *
                  <input
                    type="date"
                    required
                    value={policyForm.start_date}
                    onChange={(e) => setPolicyForm({ ...policyForm, start_date: e.target.value })}
                  />
                </label>
                <label>
                  End Date *
                  <input
                    type="date"
                    required
                    value={policyForm.end_date}
                    onChange={(e) => setPolicyForm({ ...policyForm, end_date: e.target.value })}
                  />
                </label>
              </div>
              <div className="form-actions">
                <button type="submit" className="btn btn-primary" disabled={busy || !selectedFarmId}>
                  Enroll Insurance Policy
                </button>
              </div>
            </form>
          )}

          <div className="card">
            <h3>Active Policies & Weather Triggers</h3>
            <div className="list-stack">
              {policies.map((p) => (
                <div
                  key={p.id}
                  className="list-item"
                  style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.6rem' }}
                >
                  <div>
                    <strong>
                      {p.policy_number} — {p.crop_name} ({p.scheme_name})
                    </strong>
                    <div className="muted-sm">
                      Cover: ₹{Number(p.sum_insured).toLocaleString()} · Farmer Paid: ₹
                      {Number(p.farmer_premium_share).toLocaleString()} (Subsidy: ₹
                      {Number(p.subsidy_amount).toLocaleString()})
                    </div>
                  </div>
                  <div style={{ display: 'flex', gap: '0.4rem', alignItems: 'center' }}>
                    <StatusBadge status={p.status} />
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={() => handleParametricCheck(p.id)}
                    >
                      <CloudLightning size={14} /> Check Trigger
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {activeTab === 'claims' && (
        <div className="split-grid">
          {canManage && (
            <form className="card" onSubmit={handleFileClaim}>
              <h3>Submit Crop Loss Claim</h3>
              <div className="form-grid">
                <label>
                  Policy *
                  <select
                    required
                    value={claimForm.policy_id}
                    onChange={(e) => setClaimForm({ ...claimForm, policy_id: e.target.value })}
                  >
                    <option value="">Select policy</option>
                    {policies.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.policy_number} ({p.crop_name})
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Loss Cause
                  <select
                    value={claimForm.loss_cause}
                    onChange={(e) => setClaimForm({ ...claimForm, loss_cause: e.target.value })}
                  >
                    <option value="drought">Drought</option>
                    <option value="excess_rain">Excess Rain / Flood</option>
                    <option value="hailstorm">Hailstorm</option>
                    <option value="frost">Frost</option>
                    <option value="pest_outbreak">Pest Outbreak</option>
                  </select>
                </label>
                <label>
                  Incident Date *
                  <input
                    type="date"
                    required
                    value={claimForm.incident_date}
                    onChange={(e) => setClaimForm({ ...claimForm, incident_date: e.target.value })}
                  />
                </label>
                <label>
                  Estimated Loss (%)
                  <input
                    type="number"
                    min="1"
                    max="100"
                    value={claimForm.estimated_yield_loss_pct}
                    onChange={(e) => setClaimForm({ ...claimForm, estimated_yield_loss_pct: e.target.value })}
                  />
                </label>
              </div>
              <div className="form-actions">
                <button type="submit" className="btn btn-primary" disabled={busy || !claimForm.policy_id}>
                  File Loss Claim
                </button>
              </div>
            </form>
          )}

          <div className="card">
            <h3>Claims Register</h3>
            <div className="list-stack">
              {claims.map((c) => (
                <div key={c.id} className="list-item">
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <strong>
                      {c.claim_number} ({c.loss_cause}) — ₹{Number(c.claim_amount).toLocaleString()}
                    </strong>
                    <StatusBadge status={c.status} />
                  </div>
                  <p className="muted-sm">
                    Policy: {c.policy_number} · Loss: {c.estimated_yield_loss_pct}% · Payout:{' '}
                    {c.approved_payout != null ? `₹${Number(c.approved_payout).toLocaleString()}` : 'Pending'}
                  </p>
                  {canManage && c.status !== 'paid' && c.status !== 'rejected' && (
                    <div style={{ display: 'flex', gap: '0.4rem', marginTop: '0.4rem' }}>
                      {c.status === 'submitted' && (
                        <button
                          type="button"
                          className="btn btn-secondary"
                          onClick={() => handleTransitionClaim(c.id, 'approved')}
                        >
                          Approve Claim
                        </button>
                      )}
                      <button
                        type="button"
                        className="btn btn-primary"
                        onClick={() => handleTransitionClaim(c.id, 'paid')}
                      >
                        Settle Payout to Ledger
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
