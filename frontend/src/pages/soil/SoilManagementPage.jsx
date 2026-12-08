import { useCallback, useEffect, useState } from 'react';
import { Download, FileText, FlaskConical, Plus, ShieldCheck, Trash2 } from 'lucide-react';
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

const INITIAL_TEST_FORM = {
  plot_id: '',
  sample_date: new Date().toISOString().slice(0, 10),
  sample_depth_cm: '15',
  testing_method: 'lab',
  nitrogen_kg_ha: '75',
  phosphorus_kg_ha: '40',
  potassium_kg_ha: '65',
  ph: '6.5',
  ec_ds_m: '0.8',
  organic_carbon_pct: '0.75',
  zinc_ppm: '1.1',
  notes: '',
};

const INITIAL_REPORT_FORM = {
  plot_id: '',
  soil_test_id: '',
  lab_name: '',
  lab_accreditation_no: '',
  technician_name: '',
  report_date: new Date().toISOString().slice(0, 10),
  summary_findings: '',
};

export default function SoilManagementPage() {
  const { loading: authLoading, hasPermission } = useAuth();
  const canManage = hasPermission('soil:manage');
  const canVerify = hasPermission('soil:verify');

  const [activeTab, setActiveTab] = useState('analysis');
  const [farms, setFarms] = useState([]);
  const [plots, setPlots] = useState([]);
  const [selectedFarmId, setSelectedFarmId] = useState('');
  const [selectedPlotId, setSelectedPlotId] = useState('');
  const [targetCrop, setTargetCrop] = useState('');

  const [overview, setOverview] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [trendIntel, setTrendIntel] = useState(null);
  const [testsData, setTestsData] = useState({ items: [], pagination: null });
  const [testsPage, setTestsPage] = useState(1);
  const [reportsData, setReportsData] = useState({ items: [], pagination: null });
  const [reportsPage, setReportsPage] = useState(1);

  const [testForm, setTestForm] = useState(INITIAL_TEST_FORM);
  const [reportForm, setReportForm] = useState(INITIAL_REPORT_FORM);
  const [reportFile, setReportFile] = useState(null);
  const [showTestForm, setShowTestForm] = useState(false);
  const [showReportForm, setShowReportForm] = useState(false);

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const filteredPlots = selectedFarmId
    ? plots.filter((p) => String(p.farm_id) === String(selectedFarmId))
    : plots;

  const loadBase = useCallback(async () => {
    setLoading(true);
    try {
      const [overviewRes, farmsRes, plotsRes] = await Promise.all([
        apiClient.get('/soil/overview'),
        apiClient.get('/farms', { params: { page: 1, per_page: 50 } }),
        apiClient.get('/plots', { params: { page: 1, per_page: 100 } }),
      ]);
      setOverview(overviewRes.data.data);
      setFarms(farmsRes.data.data.items || []);
      const plotItems = plotsRes.data.data.items || [];
      setPlots(plotItems);
      if (plotItems.length > 0 && !selectedPlotId) {
        const firstId = String(plotItems[0].id);
        setSelectedPlotId(firstId);
        setTestForm((prev) => ({ ...prev, plot_id: prev.plot_id || firstId }));
        setReportForm((prev) => ({ ...prev, plot_id: prev.plot_id || firstId }));
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load soil module data.'));
    } finally {
      setLoading(false);
    }
  }, [selectedPlotId]);

  const loadAnalysis = useCallback(async (plotId, crop) => {
    if (!plotId) {
      setAnalysis(null);
      setTrendIntel(null);
      return;
    }
    try {
      const [anRes, trendRes] = await Promise.all([
        apiClient.get(`/soil/plots/${plotId}/analysis`, {
          params: crop ? { target_crop: crop } : undefined,
        }),
        apiClient.get(`/soil/plots/${plotId}/trend-intelligence`).catch(() => ({ data: { data: null } })),
      ]);
      setAnalysis(anRes.data.data);
      setTrendIntel(trendRes.data?.data || null);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to analyze soil health for plot.'));
    }
  }, []);

  const loadTests = useCallback(async (page) => {
    try {
      const res = await apiClient.get('/soil/tests', {
        params: {
          page,
          per_page: 10,
          farm_id: selectedFarmId || undefined,
          plot_id: selectedPlotId || undefined,
        },
      });
      setTestsData(res.data.data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load soil tests.'));
    }
  }, [selectedFarmId, selectedPlotId]);

  const loadReports = useCallback(async (page) => {
    try {
      const res = await apiClient.get('/soil/lab-reports', {
        params: {
          page,
          per_page: 10,
          farm_id: selectedFarmId || undefined,
          plot_id: selectedPlotId || undefined,
        },
      });
      setReportsData(res.data.data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load laboratory reports.'));
    }
  }, [selectedFarmId, selectedPlotId]);

  useEffect(() => {
    if (!authLoading) {
      loadBase();
    }
  }, [authLoading, loadBase]);

  useEffect(() => {
    if (!authLoading && selectedPlotId) {
      loadAnalysis(selectedPlotId, targetCrop);
    }
  }, [authLoading, selectedPlotId, targetCrop, loadAnalysis]);

  useEffect(() => {
    if (!authLoading) {
      loadTests(testsPage);
      loadReports(reportsPage);
    }
  }, [authLoading, testsPage, reportsPage, loadTests, loadReports]);

  const handleCreateTest = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    setSuccess('');
    try {
      await apiClient.post('/soil/tests', {
        plot_id: Number(testForm.plot_id || selectedPlotId),
        sample_date: testForm.sample_date,
        sample_depth_cm: Number(testForm.sample_depth_cm),
        testing_method: testForm.testing_method,
        nitrogen_kg_ha: Number(testForm.nitrogen_kg_ha),
        phosphorus_kg_ha: Number(testForm.phosphorus_kg_ha),
        potassium_kg_ha: Number(testForm.potassium_kg_ha),
        ph: Number(testForm.ph),
        ec_ds_m: testForm.ec_ds_m !== '' ? Number(testForm.ec_ds_m) : null,
        organic_carbon_pct: testForm.organic_carbon_pct !== '' ? Number(testForm.organic_carbon_pct) : null,
        zinc_ppm: testForm.zinc_ppm !== '' ? Number(testForm.zinc_ppm) : null,
        notes: testForm.notes || null,
      });
      setSuccess('Soil test sample recorded successfully.');
      setShowTestForm(false);
      await Promise.all([loadBase(), loadTests(1), loadAnalysis(selectedPlotId, targetCrop)]);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to record soil test.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteTest = async (testId) => {
    setError('');
    try {
      await apiClient.delete(`/soil/tests/${testId}`);
      setSuccess('Soil test deleted.');
      await Promise.all([loadBase(), loadTests(testsPage), loadAnalysis(selectedPlotId, targetCrop)]);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to delete soil test.'));
    }
  };

  const handleCreateReport = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    setSuccess('');
    try {
      const formData = new FormData();
      formData.append('plot_id', String(reportForm.plot_id || selectedPlotId));
      if (reportForm.soil_test_id) formData.append('soil_test_id', String(reportForm.soil_test_id));
      formData.append('lab_name', reportForm.lab_name);
      if (reportForm.lab_accreditation_no) formData.append('lab_accreditation_no', reportForm.lab_accreditation_no);
      if (reportForm.technician_name) formData.append('technician_name', reportForm.technician_name);
      formData.append('report_date', reportForm.report_date);
      if (reportForm.summary_findings) formData.append('summary_findings', reportForm.summary_findings);
      if (reportFile) formData.append('attachment', reportFile);

      await apiClient.post('/soil/lab-reports', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setSuccess('Laboratory report uploaded and queued for verification.');
      setShowReportForm(false);
      setReportForm((prev) => ({ ...INITIAL_REPORT_FORM, plot_id: prev.plot_id }));
      setReportFile(null);
      await Promise.all([loadBase(), loadReports(1), loadAnalysis(selectedPlotId, targetCrop)]);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to upload lab report.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleVerifyReport = async (reportId, status) => {
    setError('');
    try {
      await apiClient.post(`/soil/lab-reports/${reportId}/verify`, {
        status,
        verification_notes: status === 'verified' ? 'Verified via AgriMind Soil Console.' : 'Marked for lab re-check.',
      });
      setSuccess(`Lab report marked as ${status}.`);
      await Promise.all([loadBase(), loadReports(reportsPage)]);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to verify lab report.'));
    }
  };

  const handleDownloadAttachment = async (report) => {
    try {
      const res = await apiClient.get(`/soil/lab-reports/${report.id}/attachment`, {
        responseType: 'blob',
      });
      const url = window.URL.createObjectURL(res.data);
      const link = document.createElement('a');
      link.href = url;
      link.download = report.original_filename || `${report.report_code}.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to download lab attachment.'));
    }
  };

  if (authLoading || loading) {
    return <LoadingState message="Loading soil testing & laboratory workspace..." />;
  }

  return (
    <div className="page-stack">
      <header className="page-header">
        <div>
          <h1>Soil Testing & Laboratory Health</h1>
          <p className="muted">
            Record field soil samples, verify accredited lab reports, and monitor nutrient amendment plans.
          </p>
        </div>
        <div className="header-actions">
          <button
            type="button"
            className={`btn ${activeTab === 'analysis' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('analysis')}
          >
            Soil Health & Trends
          </button>
          <button
            type="button"
            className={`btn ${activeTab === 'tests' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('tests')}
          >
            Soil Tests
          </button>
          <button
            type="button"
            className={`btn ${activeTab === 'reports' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('reports')}
          >
            Lab Reports
          </button>
        </div>
      </header>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      {overview && (
        <section className="stats-grid">
          <StatCard title="Soil Tests Recorded" value={overview.total_soil_tests} subtitle={`${overview.plots_tested} plots sampled`} icon={FlaskConical} />
          <StatCard title="Optimal Plots" value={overview.rating_distribution?.optimal ?? 0} subtitle="Within NPK & pH targets" />
          <StatCard
            title="Verified Lab Reports"
            value={overview.lab_reports?.verified ?? 0}
            subtitle={`${overview.lab_reports?.pending ?? 0} pending review`}
            icon={FileText}
          />
          <StatCard title="Plots Needing Action" value={overview.plots_needing_attention?.length ?? 0} subtitle="Deficient or critical rating" />
        </section>
      )}

      <section className="card filter-bar">
        <div className="form-grid-3">
          <label className="field">
            <span>Filter by Farm</span>
            <select
              value={selectedFarmId}
              onChange={(e) => {
                setSelectedFarmId(e.target.value);
                setTestsPage(1);
                setReportsPage(1);
              }}
            >
              <option value="">All Accessible Farms</option>
              {farms.map((farm) => (
                <option key={farm.id} value={farm.id}>
                  {farm.name}
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            <span>Selected Plot</span>
            <select
              value={selectedPlotId}
              onChange={(e) => {
                setSelectedPlotId(e.target.value);
                setTestForm((prev) => ({ ...prev, plot_id: e.target.value }));
                setReportForm((prev) => ({ ...prev, plot_id: e.target.value }));
              }}
            >
              <option value="">Select Plot...</option>
              {filteredPlots.map((plot) => (
                <option key={plot.id} value={plot.id}>
                  {plot.name} ({plot.plot_code})
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            <span>Target Crop Benchmark</span>
            <select value={targetCrop} onChange={(e) => setTargetCrop(e.target.value)}>
              <option value="">Default Balanced Soil</option>
              <option value="rice">Rice</option>
              <option value="wheat">Wheat</option>
              <option value="maize">Maize</option>
              <option value="cotton">Cotton</option>
              <option value="sugarcane">Sugarcane</option>
              <option value="soybean">Soybean</option>
              <option value="tomato">Tomato</option>
            </select>
          </label>
        </div>
      </section>

      {activeTab === 'analysis' && (
        <section className="card">
          <div className="card-header">
            <h2>Plot Soil Health Diagnostics</h2>
            {analysis?.has_tests && (
              <StatusBadge status={analysis.latest_test?.health_rating} label={`Index ${analysis.soil_health_index}/100`} />
            )}
          </div>
          {!analysis || !analysis.has_tests ? (
            <p className="muted">
              No soil tests recorded for the selected plot yet. Switch to Soil Tests to log an initial reading.
            </p>
          ) : (
            <div className="page-stack">
              <div className="stats-grid">
                <StatCard
                  title="Nitrogen (N)"
                  value={`${analysis.diagnostics.nitrogen.value} kg/ha`}
                  subtitle={`Status: ${analysis.diagnostics.nitrogen.status}`}
                />
                <StatCard
                  title="Phosphorus (P)"
                  value={`${analysis.diagnostics.phosphorus.value} kg/ha`}
                  subtitle={`Status: ${analysis.diagnostics.phosphorus.status}`}
                />
                <StatCard
                  title="Potassium (K)"
                  value={`${analysis.diagnostics.potassium.value} kg/ha`}
                  subtitle={`Status: ${analysis.diagnostics.potassium.status}`}
                />
                <StatCard
                  title="Soil pH"
                  value={analysis.diagnostics.ph.value}
                  subtitle={analysis.diagnostics.ph.classification.replace('_', ' ')}
                />
              </div>

              <div>
                <h3>Agronomic Amendment Recommendations</h3>
                <div className="list-stack">
                  {analysis.recommendations.map((rec, idx) => (
                    <div key={`${rec.category}-${idx}`} className="list-row">
                      <div>
                        <strong>{rec.title}</strong>
                        <p className="muted-sm">{rec.action}</p>
                      </div>
                      <StatusBadge status={rec.priority === 'high' ? 'critical' : rec.priority === 'medium' ? 'warning' : 'optimal'} label={rec.priority} />
                    </div>
                  ))}
                </div>
              </div>

              <div>
                <h3>Historical Trend ({analysis.sample_count} samples)</h3>
                <div className="table-wrap">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Date</th>
                        <th>Sample Code</th>
                        <th>N / P / K (kg/ha)</th>
                        <th>pH</th>
                        <th>EC (dS/m)</th>
                        <th>Rating</th>
                      </tr>
                    </thead>
                    <tbody>
                      {analysis.trend_points.map((pt) => (
                        <tr key={pt.test_id}>
                          <td>{pt.sample_date}</td>
                          <td>{pt.sample_code}</td>
                          <td>
                            {pt.nitrogen_kg_ha} / {pt.phosphorus_kg_ha} / {pt.potassium_kg_ha}
                          </td>
                          <td>{pt.ph}</td>
                          <td>{pt.ec_ds_m ?? '—'}</td>
                          <td>
                            <StatusBadge status={pt.health_rating} />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {trendIntel && (
                <div className="card-inset">
                  <div className="btn-row" style={{ justifyContent: 'space-between' }}>
                    <strong>Nutrient Velocity & Soil Degradation Radar</strong>
                    <StatusBadge
                      status={trendIntel.trajectory_score >= 80 ? 'optimal' : trendIntel.trajectory_score >= 60 ? 'warning' : 'critical'}
                      label={`Score ${trendIntel.trajectory_score} (${trendIntel.trajectory_status})`}
                    />
                  </div>
                  {(trendIntel.early_warnings || []).length > 0 && (
                    <ul className="advice-list" style={{ marginTop: 8 }}>
                      {trendIntel.early_warnings.map((w) => (
                        <li key={w}>{w}</li>
                      ))}
                    </ul>
                  )}
                  {(trendIntel.metric_trends || []).length > 0 && (
                    <div className="table-wrap" style={{ marginTop: 8 }}>
                      <table className="data-table">
                        <thead>
                          <tr>
                            <th>Metric</th>
                            <th>Baseline -&gt; Latest</th>
                            <th>30-Day Slope</th>
                            <th>Direction</th>
                          </tr>
                        </thead>
                        <tbody>
                          {trendIntel.metric_trends.map((m) => (
                            <tr key={m.metric}>
                              <td>{m.label}</td>
                              <td>
                                {m.first_value} -&gt; {m.latest_value} ({m.total_delta >= 0 ? '+' : ''}
                                {m.total_delta})
                              </td>
                              <td>
                                {m.slope_per_30d >= 0 ? '+' : ''}
                                {m.slope_per_30d} / 30d
                              </td>
                              <td>
                                <StatusBadge
                                  status={m.direction === 'improving' ? 'optimal' : m.direction === 'declining' ? 'critical' : 'info'}
                                  label={m.direction}
                                />
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </section>
      )}

      {activeTab === 'tests' && (
        <section className="card">
          <div className="card-header">
            <h2>Soil Sample Records</h2>
            {canManage && (
              <button type="button" className="btn btn-primary btn-sm" onClick={() => setShowTestForm((v) => !v)}>
                <Plus size={16} /> {showTestForm ? 'Cancel' : 'Record Soil Test'}
              </button>
            )}
          </div>

          {showTestForm && canManage && (
            <form className="form-stack card-inset" onSubmit={handleCreateTest}>
              <div className="form-grid-3">
                <label className="field">
                  <span>Plot *</span>
                  <select
                    required
                    value={testForm.plot_id}
                    onChange={(e) => setTestForm({ ...testForm, plot_id: e.target.value })}
                  >
                    <option value="">Select plot</option>
                    {plots.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name} ({p.plot_code})
                      </option>
                    ))}
                  </select>
                </label>
                <label className="field">
                  <span>Sample Date *</span>
                  <input
                    type="date"
                    required
                    value={testForm.sample_date}
                    onChange={(e) => setTestForm({ ...testForm, sample_date: e.target.value })}
                  />
                </label>
                <label className="field">
                  <span>Method</span>
                  <select
                    value={testForm.testing_method}
                    onChange={(e) => setTestForm({ ...testForm, testing_method: e.target.value })}
                  >
                    <option value="lab">Lab</option>
                    <option value="field_kit">Field Kit</option>
                    <option value="sensor">Sensor</option>
                  </select>
                </label>
                <label className="field">
                  <span>Nitrogen (kg/ha) *</span>
                  <input
                    type="number"
                    step="0.1"
                    required
                    value={testForm.nitrogen_kg_ha}
                    onChange={(e) => setTestForm({ ...testForm, nitrogen_kg_ha: e.target.value })}
                  />
                </label>
                <label className="field">
                  <span>Phosphorus (kg/ha) *</span>
                  <input
                    type="number"
                    step="0.1"
                    required
                    value={testForm.phosphorus_kg_ha}
                    onChange={(e) => setTestForm({ ...testForm, phosphorus_kg_ha: e.target.value })}
                  />
                </label>
                <label className="field">
                  <span>Potassium (kg/ha) *</span>
                  <input
                    type="number"
                    step="0.1"
                    required
                    value={testForm.potassium_kg_ha}
                    onChange={(e) => setTestForm({ ...testForm, potassium_kg_ha: e.target.value })}
                  />
                </label>
                <label className="field">
                  <span>Soil pH *</span>
                  <input
                    type="number"
                    step="0.1"
                    required
                    value={testForm.ph}
                    onChange={(e) => setTestForm({ ...testForm, ph: e.target.value })}
                  />
                </label>
                <label className="field">
                  <span>EC (dS/m)</span>
                  <input
                    type="number"
                    step="0.01"
                    value={testForm.ec_ds_m}
                    onChange={(e) => setTestForm({ ...testForm, ec_ds_m: e.target.value })}
                  />
                </label>
                <label className="field">
                  <span>Organic Carbon (%)</span>
                  <input
                    type="number"
                    step="0.01"
                    value={testForm.organic_carbon_pct}
                    onChange={(e) => setTestForm({ ...testForm, organic_carbon_pct: e.target.value })}
                  />
                </label>
              </div>
              <button type="submit" className="btn btn-primary" disabled={submitting}>
                {submitting ? 'Saving...' : 'Save Soil Test'}
              </button>
            </form>
          )}

          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Code</th>
                  <th>Plot</th>
                  <th>Sample Date</th>
                  <th>N / P / K</th>
                  <th>pH</th>
                  <th>Rating</th>
                  {canManage && <th>Actions</th>}
                </tr>
              </thead>
              <tbody>
                {(testsData.items || []).map((t) => (
                  <tr key={t.id}>
                    <td>{t.sample_code}</td>
                    <td>{t.plot_name}</td>
                    <td>{t.sample_date}</td>
                    <td>
                      {t.nitrogen_kg_ha} / {t.phosphorus_kg_ha} / {t.potassium_kg_ha}
                    </td>
                    <td>{t.ph}</td>
                    <td>
                      <StatusBadge status={t.health_rating} />
                    </td>
                    {canManage && (
                      <td>
                        <button
                          type="button"
                          className="btn btn-danger btn-sm"
                          onClick={() => handleDeleteTest(t.id)}
                          aria-label={`Delete ${t.sample_code}`}
                        >
                          <Trash2 size={14} />
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <PaginationBar pagination={testsData.pagination} onPageChange={setTestsPage} />
        </section>
      )}

      {activeTab === 'reports' && (
        <section className="card">
          <div className="card-header">
            <h2>Laboratory Reports</h2>
            {canManage && (
              <button type="button" className="btn btn-primary btn-sm" onClick={() => setShowReportForm((v) => !v)}>
                <Plus size={16} /> {showReportForm ? 'Cancel' : 'Upload Lab Report'}
              </button>
            )}
          </div>

          {showReportForm && canManage && (
            <form className="form-stack card-inset" onSubmit={handleCreateReport}>
              <div className="form-grid-3">
                <label className="field">
                  <span>Plot *</span>
                  <select
                    required
                    value={reportForm.plot_id}
                    onChange={(e) => setReportForm({ ...reportForm, plot_id: e.target.value })}
                  >
                    <option value="">Select plot</option>
                    {plots.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name} ({p.plot_code})
                      </option>
                    ))}
                  </select>
                </label>
                <label className="field">
                  <span>Laboratory Name *</span>
                  <input
                    type="text"
                    required
                    value={reportForm.lab_name}
                    onChange={(e) => setReportForm({ ...reportForm, lab_name: e.target.value })}
                    placeholder="e.g. Regional ICAR Soil Lab"
                  />
                </label>
                <label className="field">
                  <span>Report Date *</span>
                  <input
                    type="date"
                    required
                    value={reportForm.report_date}
                    onChange={(e) => setReportForm({ ...reportForm, report_date: e.target.value })}
                  />
                </label>
                <label className="field">
                  <span>Accreditation No</span>
                  <input
                    type="text"
                    value={reportForm.lab_accreditation_no}
                    onChange={(e) => setReportForm({ ...reportForm, lab_accreditation_no: e.target.value })}
                  />
                </label>
                <label className="field">
                  <span>Technician</span>
                  <input
                    type="text"
                    value={reportForm.technician_name}
                    onChange={(e) => setReportForm({ ...reportForm, technician_name: e.target.value })}
                  />
                </label>
                <label className="field">
                  <span>Report Attachment (PDF/CSV/Image)</span>
                  <input type="file" accept=".pdf,.png,.jpg,.jpeg,.csv" onChange={(e) => setReportFile(e.target.files?.[0] || null)} />
                </label>
              </div>
              <label className="field">
                <span>Summary Findings</span>
                <textarea
                  rows={2}
                  value={reportForm.summary_findings}
                  onChange={(e) => setReportForm({ ...reportForm, summary_findings: e.target.value })}
                />
              </label>
              <button type="submit" className="btn btn-primary" disabled={submitting}>
                {submitting ? 'Uploading...' : 'Submit Lab Report'}
              </button>
            </form>
          )}

          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Report Code</th>
                  <th>Laboratory</th>
                  <th>Plot</th>
                  <th>Date</th>
                  <th>Status</th>
                  <th>Attachment</th>
                  {canVerify && <th>Verification</th>}
                </tr>
              </thead>
              <tbody>
                {(reportsData.items || []).map((rep) => (
                  <tr key={rep.id}>
                    <td>{rep.report_code}</td>
                    <td>{rep.lab_name}</td>
                    <td>{rep.plot_name}</td>
                    <td>{rep.report_date}</td>
                    <td>
                      <StatusBadge status={rep.status} />
                    </td>
                    <td>
                      {rep.has_attachment ? (
                        <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleDownloadAttachment(rep)}>
                          <Download size={14} /> Download
                        </button>
                      ) : (
                        <span className="muted-sm">None</span>
                      )}
                    </td>
                    {canVerify && (
                      <td className="action-row">
                        <button
                          type="button"
                          className="btn btn-primary btn-sm"
                          onClick={() => handleVerifyReport(rep.id, 'verified')}
                        >
                          <ShieldCheck size={14} /> Verify
                        </button>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => handleVerifyReport(rep.id, 'rejected')}
                        >
                          Reject
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <PaginationBar pagination={reportsData.pagination} onPageChange={setReportsPage} />
        </section>
      )}
    </div>
  );
}
