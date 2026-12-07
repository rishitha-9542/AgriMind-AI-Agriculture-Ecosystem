import { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, FileCheck, Landmark, Plus, Sparkles } from 'lucide-react';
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

const INITIAL_SCHEME = {
  title: '',
  category: 'income_support',
  ministry_or_agency: '',
  state_scope: 'All India',
  subsidy_pct: '50',
  max_benefit_amount: '50000',
  min_land_acres: '0.5',
  description: '',
};

export default function SchemesPage() {
  const { loading: authLoading, hasPermission } = useAuth();
  const canManage = hasPermission('schemes:manage');
  const canApply = hasPermission('schemes:apply');

  const [activeTab, setActiveTab] = useState('catalog');
  const [farms, setFarms] = useState([]);
  const [selectedFarmId, setSelectedFarmId] = useState('');
  const [schemesData, setSchemesData] = useState({ items: [], pagination: null });
  const [schemesPage, setSchemesPage] = useState(1);
  const [appsData, setAppsData] = useState({ items: [], pagination: null });

  const [eligibilityByScheme, setEligibilityByScheme] = useState({});
  const [schemeForm, setSchemeForm] = useState(INITIAL_SCHEME);
  const [showSchemeForm, setShowSchemeForm] = useState(false);
  const [deadlines, setDeadlines] = useState([]);
  const [bookmarks, setBookmarks] = useState([]);
  const [matrixRows, setMatrixRows] = useState([]);

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadAll = useCallback(async (page) => {
    try {
      const [schRes, appRes, farmsRes] = await Promise.all([
        apiClient.get('/schemes', { params: { page, per_page: 10 } }),
        apiClient.get('/schemes/applications', { params: { page: 1, per_page: 20 } }),
        apiClient.get('/farms', { params: { page: 1, per_page: 50 } }),
      ]);
      setSchemesData(schRes.data.data);
      setAppsData(appRes.data.data);
      const farmItems = farmsRes.data.data.items || [];
      setFarms(farmItems);
      if (farmItems.length > 0 && !selectedFarmId) {
        setSelectedFarmId(String(farmItems[0].id));
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load government schemes.'));
    }
  }, [selectedFarmId]);

  useEffect(() => {
    if (!authLoading) {
      setLoading(true);
      loadAll(schemesPage).finally(() => setLoading(false));
    }
  }, [authLoading, schemesPage, loadAll]);

  const loadMatrixAndDeadlines = useCallback(async () => {
    try {
      const reqs = [
        apiClient.get('/schemes/deadlines', { params: { within_days: 90 } }),
        apiClient.get('/schemes/bookmarks'),
      ];
      if (selectedFarmId) {
        reqs.push(apiClient.get('/schemes/eligibility-matrix', { params: { farm_id: Number(selectedFarmId) } }));
      }
      const [dlRes, bmRes, mxRes] = await Promise.all(reqs);
      setDeadlines(dlRes.data.data || []);
      setBookmarks(bmRes.data.data || []);
      setMatrixRows(mxRes ? mxRes.data.data || [] : []);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load deadlines and eligibility matrix.'));
    }
  }, [selectedFarmId]);

  useEffect(() => {
    if (!authLoading && activeTab === 'insights') {
      loadMatrixAndDeadlines();
    }
  }, [authLoading, activeTab, loadMatrixAndDeadlines]);

  const handleSeedDefaults = async () => {
    setError('');
    try {
      const res = await apiClient.post('/schemes/seed-defaults');
      setSuccess(`Seeded ${res.data.data.seeded_count} standard agricultural scheme(s).`);
      await loadAll(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to seed default schemes.'));
    }
  };

  const handleCreateScheme = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    try {
      await apiClient.post('/schemes', {
        ...schemeForm,
        subsidy_pct: schemeForm.subsidy_pct ? Number(schemeForm.subsidy_pct) : null,
        max_benefit_amount: schemeForm.max_benefit_amount ? Number(schemeForm.max_benefit_amount) : null,
        min_land_acres: Number(schemeForm.min_land_acres || 0),
      });
      setSuccess('Government scheme published.');
      setShowSchemeForm(false);
      setSchemeForm(INITIAL_SCHEME);
      await loadAll(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to publish scheme.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleCheckEligibility = async (schemeId) => {
    if (!selectedFarmId) {
      setError('Select a farm first to evaluate eligibility.');
      return;
    }
    setError('');
    try {
      const res = await apiClient.get(`/schemes/${schemeId}/eligibility`, {
        params: { farm_id: Number(selectedFarmId) },
      });
      setEligibilityByScheme((prev) => ({ ...prev, [schemeId]: res.data.data }));
    } catch (err) {
      setError(extractErrorMessage(err, 'Eligibility check failed.'));
    }
  };

  const handleApplyScheme = async (schemeId) => {
    if (!selectedFarmId) {
      setError('Select a farm first to submit application.');
      return;
    }
    setError('');
    setSuccess('');
    try {
      await apiClient.post('/schemes/applications', {
        scheme_id: schemeId,
        farm_id: Number(selectedFarmId),
      });
      setSuccess('Subsidy application submitted successfully.');
      setActiveTab('applications');
      await loadAll(schemesPage);
    } catch (err) {
      setError(extractErrorMessage(err, 'Application submission rejected.'));
    }
  };

  const handleReviewApp = async (appId, status) => {
    setError('');
    try {
      await apiClient.post(`/schemes/applications/${appId}/review`, {
        status,
        reviewer_notes: `Marked ${status} from Schemes Console.`,
      });
      setSuccess(`Application marked ${status}.`);
      await loadAll(schemesPage);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to update application review status.'));
    }
  };

  const handleToggleBookmark = async (schemeId) => {
    try {
      const res = await apiClient.post(`/schemes/${schemeId}/bookmark`, {});
      setSuccess(res.data.data.bookmarked ? 'Scheme saved to bookmarks.' : 'Bookmark removed.');
      if (activeTab === 'insights') {
        await loadMatrixAndDeadlines();
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to update bookmark.'));
    }
  };

  if (authLoading || loading) {
    return <LoadingState message="Loading government schemes & subsidy eligibility engine..." />;
  }

  const schemes = schemesData.items || [];
  const apps = appsData.items || [];

  return (
    <div className="page-stack">
      <header className="page-header">
        <div>
          <h1>Government Schemes & Subsidies</h1>
          <p className="muted">
            Check real-time farm eligibility for national & state agricultural programs and track applications.
          </p>
        </div>
        <div className="header-actions">
          {canManage && (
            <button type="button" className="btn btn-secondary" onClick={handleSeedDefaults}>
              <Sparkles size={16} /> Seed Standard Schemes
            </button>
          )}
          <button
            type="button"
            className={`btn ${activeTab === 'catalog' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('catalog')}
          >
            Schemes Catalog
          </button>
          <button
            type="button"
            className={`btn ${activeTab === 'applications' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('applications')}
          >
            Applications ({apps.length})
          </button>
          <button
            type="button"
            className={`btn ${activeTab === 'insights' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('insights')}
          >
            Deadlines &amp; Matrix
          </button>
        </div>
      </header>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      <section className="stats-grid">
        <StatCard title="Active Schemes" value={schemesData.pagination?.total ?? schemes.length} subtitle="Open agricultural programs" icon={Landmark} />
        <StatCard title="My / Tracked Applications" value={apps.length} subtitle="Submitted & under review" icon={FileCheck} />
        <StatCard
          title="Approved / Disbursed"
          value={apps.filter((a) => ['approved', 'disbursed'].includes(a.status)).length}
          subtitle="Verified benefits"
          icon={CheckCircle2}
        />
      </section>

      {activeTab === 'catalog' && (
        <section className="card">
          <div className="card-header">
            <div className="action-row">
              <label className="field">
                <span>Evaluate Against Farm</span>
                <select value={selectedFarmId} onChange={(e) => setSelectedFarmId(e.target.value)}>
                  <option value="">Select farm...</option>
                  {farms.map((f) => (
                    <option key={f.id} value={f.id}>{f.name} ({f.total_area_acres} ac • {f.state})</option>
                  ))}
                </select>
              </label>
            </div>
            {canManage && (
              <button type="button" className="btn btn-primary btn-sm" onClick={() => setShowSchemeForm((v) => !v)}>
                <Plus size={16} /> Publish Scheme
              </button>
            )}
          </div>

          {showSchemeForm && canManage && (
            <form className="form-stack card-inset" onSubmit={handleCreateScheme}>
              <div className="form-grid-3">
                <label className="field">
                  <span>Scheme Title *</span>
                  <input type="text" required value={schemeForm.title} onChange={(e) => setSchemeForm({ ...schemeForm, title: e.target.value })} />
                </label>
                <label className="field">
                  <span>Ministry / Agency *</span>
                  <input type="text" required value={schemeForm.ministry_or_agency} onChange={(e) => setSchemeForm({ ...schemeForm, ministry_or_agency: e.target.value })} />
                </label>
                <label className="field">
                  <span>Category</span>
                  <select value={schemeForm.category} onChange={(e) => setSchemeForm({ ...schemeForm, category: e.target.value })}>
                    <option value="income_support">Income Support</option>
                    <option value="micro_irrigation">Micro Irrigation</option>
                    <option value="crop_insurance">Crop Insurance</option>
                    <option value="mechanization">Mechanization</option>
                    <option value="organic_farming">Organic Farming</option>
                  </select>
                </label>
                <label className="field">
                  <span>State Scope</span>
                  <input type="text" value={schemeForm.state_scope} onChange={(e) => setSchemeForm({ ...schemeForm, state_scope: e.target.value })} />
                </label>
                <label className="field">
                  <span>Subsidy %</span>
                  <input type="number" value={schemeForm.subsidy_pct} onChange={(e) => setSchemeForm({ ...schemeForm, subsidy_pct: e.target.value })} />
                </label>
                <label className="field">
                  <span>Max Benefit (₹)</span>
                  <input type="number" value={schemeForm.max_benefit_amount} onChange={(e) => setSchemeForm({ ...schemeForm, max_benefit_amount: e.target.value })} />
                </label>
              </div>
              <label className="field">
                <span>Description *</span>
                <textarea rows={2} required value={schemeForm.description} onChange={(e) => setSchemeForm({ ...schemeForm, description: e.target.value })} />
              </label>
              <button type="submit" className="btn btn-primary" disabled={submitting}>Save Scheme</button>
            </form>
          )}

          <div className="list-stack">
            {schemes.map((s) => {
              const evalInfo = eligibilityByScheme[s.id];
              return (
                <div key={s.id} className="card-inset">
                  <div className="card-header">
                    <div>
                      <strong>{s.title} ({s.scheme_code})</strong>
                      <div className="muted-sm">{s.ministry_or_agency} • {s.state_scope} • {s.benefits_summary || (s.max_benefit_amount ? `Up to ₹${s.max_benefit_amount}` : '')}</div>
                    </div>
                    <div className="action-row">
                      <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleCheckEligibility(s.id)}>
                        Check Eligibility
                      </button>
                      <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleToggleBookmark(s.id)}>
                        Save
                      </button>
                      {canApply && (
                        <button type="button" className="btn btn-primary btn-sm" onClick={() => handleApplyScheme(s.id)}>
                          Apply
                        </button>
                      )}
                    </div>
                  </div>
                  <p className="muted-sm">{s.description}</p>
                  {evalInfo && (
                    <div className="action-row">
                      <StatusBadge
                        status={evalInfo.eligible ? 'optimal' : 'critical'}
                        label={evalInfo.eligible ? `Eligible (${evalInfo.eligibility_score}%)` : `Not Eligible (${evalInfo.eligibility_score}%)`}
                      />
                      {evalInfo.unmatched_reasons?.length > 0 && (
                        <span className="muted-sm">{evalInfo.unmatched_reasons.join(' ')}</span>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
          <PaginationBar pagination={schemesData.pagination} onPageChange={setSchemesPage} />
        </section>
      )}

      {activeTab === 'applications' && (
        <section className="card">
          <h2>Subsidy Applications</h2>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Application</th>
                  <th>Scheme</th>
                  <th>Farm</th>
                  <th>Score</th>
                  <th>Status</th>
                  {canManage && <th>Review</th>}
                </tr>
              </thead>
              <tbody>
                {apps.map((a) => (
                  <tr key={a.id}>
                    <td><strong>{a.application_code}</strong><div className="muted-sm">{a.applied_date}</div></td>
                    <td>{a.scheme_title} ({a.scheme_code})</td>
                    <td>{a.farm_name}</td>
                    <td>{a.eligibility_score}%</td>
                    <td><StatusBadge status={a.status} /></td>
                    {canManage && (
                      <td className="action-row">
                        <button type="button" className="btn btn-primary btn-sm" onClick={() => handleReviewApp(a.id, 'approved')}>Approve</button>
                        <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleReviewApp(a.id, 'disbursed')}>Disburse</button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
      {activeTab === 'insights' && (
        <div className="page-stack">
          <section className="card">
            <h2>Upcoming Application Deadlines (Next 90 Days)</h2>
            <div className="list-stack">
              {deadlines.map((d) => (
                <div key={d.scheme_id} className="list-row">
                  <div>
                    <strong>{d.title} ({d.scheme_code})</strong>
                    <div className="muted-sm">Deadline: {d.application_deadline}</div>
                  </div>
                  <StatusBadge status={d.days_remaining <= 15 ? 'warning' : 'optimal'} label={`${d.days_remaining}d left`} />
                </div>
              ))}
              {deadlines.length === 0 && <p className="muted">No schemes closing within the next 90 days.</p>}
            </div>
          </section>

          <section className="card">
            <h2>Multi-Scheme Eligibility Matrix ({bookmarks.length} Saved)</h2>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Scheme</th>
                    <th>Max Benefit</th>
                    <th>Match Score</th>
                    <th>Eligibility</th>
                  </tr>
                </thead>
                <tbody>
                  {matrixRows.map((row) => (
                    <tr key={row.scheme_id}>
                      <td><strong>{row.title}</strong><div className="muted-sm">{row.scheme_code}</div></td>
                      <td>{row.max_benefit_amount ? `₹${row.max_benefit_amount}` : '-'}</td>
                      <td>{row.eligibility_score}%</td>
                      <td><StatusBadge status={row.eligible ? 'optimal' : 'critical'} label={row.eligible ? 'Eligible' : 'Not Eligible'} /></td>
                    </tr>
                  ))}
                  {matrixRows.length === 0 && (
                    <tr>
                      <td colSpan={4} className="muted">Select a farm in catalog to evaluate full eligibility matrix.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
