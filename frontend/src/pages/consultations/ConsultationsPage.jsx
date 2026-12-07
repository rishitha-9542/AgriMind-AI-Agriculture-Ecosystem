import { useCallback, useEffect, useState } from 'react';
import { Calendar, CheckCircle2, MessageSquare, Plus, Send, Stethoscope } from 'lucide-react';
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

const INITIAL_BOOK = {
  expert_id: '',
  topic: 'crop_disease',
  mode: 'chat',
  subject: '',
  description: '',
  preferred_date: new Date().toISOString().slice(0, 10),
  preferred_time: '10:00',
};

const INITIAL_SLOT = {
  day_of_week: '0',
  start_time: '09:00',
  end_time: '12:00',
  consultation_mode: 'video',
  max_sessions_per_day: '4',
};

export default function ConsultationsPage() {
  const { user, loading: authLoading, hasPermission } = useAuth();
  const canRequest = hasPermission('consultation:request');
  const canAdvise = hasPermission('consultation:advise');

  const [activeTab, setActiveTab] = useState('consultations');
  const [experts, setExperts] = useState([]);
  const [expertSlots, setExpertSlots] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [consultationsData, setConsultationsData] = useState({ items: [], pagination: null });
  const [page, setPage] = useState(1);

  const [selectedCon, setSelectedCon] = useState(null);
  const [messageText, setMessageText] = useState('');
  const [diagSummary, setDiagSummary] = useState('');
  const [prescriptionNotes, setPrescriptionNotes] = useState('');

  const [bookForm, setBookForm] = useState(INITIAL_BOOK);
  const [showBookForm, setShowBookForm] = useState(false);
  const [slotForm, setSlotForm] = useState(INITIAL_SLOT);
  const [followups, setFollowups] = useState([]);
  const [followupForm, setFollowupForm] = useState({
    task_title: '',
    dosage_instruction: '',
    due_date: new Date().toISOString().slice(0, 10),
  });

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadAll = useCallback(async (targetPage) => {
    try {
      const [expRes, conRes, anaRes] = await Promise.all([
        apiClient.get('/consultations/experts'),
        apiClient.get('/consultations', { params: { page: targetPage, per_page: 10 } }),
        apiClient.get('/consultations/analytics'),
      ]);
      const expItems = expRes.data.data.items || [];
      setExperts(expItems);
      setConsultationsData(conRes.data.data);
      setAnalytics(anaRes.data.data);
      if (expItems.length > 0) {
        setBookForm((prev) => ({ ...prev, expert_id: prev.expert_id || String(expItems[0].id) }));
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load expert consultations.'));
    }
  }, []);

  const loadSelectedThread = useCallback(async (cid) => {
    try {
      const [res, fuRes] = await Promise.all([
        apiClient.get(`/consultations/${cid}`),
        apiClient.get(`/consultations/${cid}/followups`).catch(() => ({ data: { data: [] } })),
      ]);
      setSelectedCon(res.data.data);
      setFollowups(fuRes.data.data || []);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to open consultation thread.'));
    }
  }, []);

  useEffect(() => {
    if (!authLoading) {
      setLoading(true);
      loadAll(page).finally(() => setLoading(false));
    }
  }, [authLoading, page, loadAll]);

  useEffect(() => {
    if (!authLoading && canAdvise && user?.id) {
      apiClient
        .get(`/consultations/experts/${user.id}/slots`)
        .then((res) => setExpertSlots(res.data.data.items || []))
        .catch(() => {});
    }
  }, [authLoading, canAdvise, user?.id]);

  const handleBookConsultation = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    setSuccess('');
    try {
      await apiClient.post('/consultations', {
        ...bookForm,
        expert_id: Number(bookForm.expert_id),
      });
      setSuccess('Consultation request sent to agronomist.');
      setShowBookForm(false);
      setBookForm((prev) => ({ ...INITIAL_BOOK, expert_id: prev.expert_id }));
      await loadAll(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to book consultation.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!selectedCon || !messageText.trim()) return;
    setError('');
    try {
      await apiClient.post(`/consultations/${selectedCon.id}/messages`, {
        message_text: messageText,
        is_prescription: canAdvise,
      });
      setMessageText('');
      await Promise.all([loadSelectedThread(selectedCon.id), loadAll(page)]);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to send advisory message.'));
    }
  };

  const handleResolve = async (e) => {
    e.preventDefault();
    if (!selectedCon) return;
    setError('');
    try {
      const res = await apiClient.post(`/consultations/${selectedCon.id}/resolve`, {
        diagnosis_summary: diagSummary,
        prescription_notes: prescriptionNotes,
      });
      setSelectedCon(res.data.data);
      setSuccess('Consultation resolved with prescription.');
      await loadAll(page);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to resolve consultation.'));
    }
  };

  const handleAddSlot = async (e) => {
    e.preventDefault();
    setError('');
    try {
      await apiClient.post('/consultations/slots', {
        ...slotForm,
        day_of_week: Number(slotForm.day_of_week),
        max_sessions_per_day: Number(slotForm.max_sessions_per_day),
      });
      setSuccess('Weekly consultation slot added.');
      const res = await apiClient.get(`/consultations/experts/${user.id}/slots`);
      setExpertSlots(res.data.data.items || []);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to add availability slot.'));
    }
  };

  const handleAddFollowup = async (e) => {
    e.preventDefault();
    if (!selectedCon) return;
    try {
      await apiClient.post(`/consultations/${selectedCon.id}/followups`, followupForm);
      setFollowupForm({ task_title: '', dosage_instruction: '', due_date: new Date().toISOString().slice(0, 10) });
      setSuccess('Follow-up treatment task assigned.');
      await loadSelectedThread(selectedCon.id);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to add follow-up task.'));
    }
  };

  const handleCompleteFollowup = async (taskId) => {
    try {
      await apiClient.post(`/consultations/followups/${taskId}/complete`);
      setSuccess('Follow-up task marked completed.');
      if (selectedCon) await loadSelectedThread(selectedCon.id);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to complete follow-up task.'));
    }
  };

  if (authLoading || loading) {
    return <LoadingState message="Loading expert consultation console..." />;
  }

  const consultations = consultationsData.items || [];

  return (
    <div className="page-stack">
      <header className="page-header">
        <div>
          <h1>Expert Agronomist Consultation</h1>
          <p className="muted">
            Book consultations with verified agronomists, share field diagnostics, and receive prescriptions.
          </p>
        </div>
        <div className="header-actions">
          <button
            type="button"
            className={`btn ${activeTab === 'consultations' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('consultations')}
          >
            Consultations
          </button>
          {canAdvise && (
            <button
              type="button"
              className={`btn ${activeTab === 'slots' ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => setActiveTab('slots')}
            >
              Availability Slots
            </button>
          )}
        </div>
      </header>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      {analytics && (
        <section className="stats-grid">
          <StatCard title="Total Consultations" value={analytics.total_consultations} subtitle={`${analytics.open_count} active`} icon={Stethoscope} />
          <StatCard title="Resolved Cases" value={analytics.resolved_count} subtitle="With prescription summary" icon={CheckCircle2} />
          <StatCard title="Verified Agronomists" value={experts.length} subtitle="Available across regions" icon={Calendar} />
          <StatCard title="Average Rating" value={analytics.avg_farmer_rating != null ? `${analytics.avg_farmer_rating} / 5` : 'N/A'} subtitle="Farmer satisfaction" icon={MessageSquare} />
        </section>
      )}

      {activeTab === 'consultations' && (
        <div className="page-stack">
          <section className="card">
            <div className="card-header">
              <h2>Consultation Requests</h2>
              {canRequest && (
                <button type="button" className="btn btn-primary btn-sm" onClick={() => setShowBookForm((v) => !v)}>
                  <Plus size={16} /> Request Expert Advice
                </button>
              )}
            </div>

            {showBookForm && canRequest && (
              <form className="form-stack card-inset" onSubmit={handleBookConsultation}>
                <div className="form-grid-3">
                  <label className="field">
                    <span>Agronomist *</span>
                    <select required value={bookForm.expert_id} onChange={(e) => setBookForm({ ...bookForm, expert_id: e.target.value })}>
                      <option value="">Choose agronomist...</option>
                      {experts.map((ex) => <option key={ex.id} value={ex.id}>{ex.full_name}</option>)}
                    </select>
                  </label>
                  <label className="field">
                    <span>Topic</span>
                    <select value={bookForm.topic} onChange={(e) => setBookForm({ ...bookForm, topic: e.target.value })}>
                      <option value="crop_disease">Crop Disease</option>
                      <option value="soil_nutrition">Soil & Nutrition</option>
                      <option value="irrigation_plan">Irrigation Plan</option>
                      <option value="pest_control">Pest Control</option>
                    </select>
                  </label>
                  <label className="field">
                    <span>Preferred Date *</span>
                    <input type="date" required value={bookForm.preferred_date} onChange={(e) => setBookForm({ ...bookForm, preferred_date: e.target.value })} />
                  </label>
                  <label className="field">
                    <span>Subject *</span>
                    <input type="text" required value={bookForm.subject} onChange={(e) => setBookForm({ ...bookForm, subject: e.target.value })} placeholder="Yellow leaf curling in cotton" />
                  </label>
                </div>
                <label className="field">
                  <span>Issue Description *</span>
                  <textarea rows={2} required value={bookForm.description} onChange={(e) => setBookForm({ ...bookForm, description: e.target.value })} />
                </label>
                <button type="submit" className="btn btn-primary" disabled={submitting}>Submit Request</button>
              </form>
            )}

            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Case</th>
                    <th>Subject / Topic</th>
                    <th>Expert / Farmer</th>
                    <th>Schedule</th>
                    <th>Status</th>
                    <th>Open</th>
                  </tr>
                </thead>
                <tbody>
                  {consultations.map((c) => (
                    <tr key={c.id}>
                      <td>{c.consultation_code}</td>
                      <td><strong>{c.subject}</strong><div className="muted-sm">{c.topic.replace('_', ' ')}</div></td>
                      <td>Expert: {c.expert_name}<div className="muted-sm">Farmer: {c.farmer_name}</div></td>
                      <td>{c.preferred_date} {c.preferred_time}</td>
                      <td><StatusBadge status={c.status} /></td>
                      <td>
                        <button type="button" className="btn btn-secondary btn-sm" onClick={() => loadSelectedThread(c.id)}>
                          View Thread ({c.message_count})
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <PaginationBar pagination={consultationsData.pagination} onPageChange={setPage} />
          </section>

          {selectedCon && (
            <section className="card">
              <div className="card-header">
                <h2>{selectedCon.subject} ({selectedCon.consultation_code})</h2>
                <StatusBadge status={selectedCon.status} />
              </div>
              <p className="muted-sm">{selectedCon.description}</p>
              {selectedCon.prescription_notes && (
                <div className="card-inset">
                  <strong>Official Diagnosis & Prescription:</strong>
                  <p>{selectedCon.diagnosis_summary}</p>
                  <p className="muted-sm">{selectedCon.prescription_notes}</p>
                </div>
              )}

              <div className="list-stack">
                {(selectedCon.messages || []).map((m) => (
                  <div key={m.id} className="list-row">
                    <div>
                      <strong>{m.sender_name} ({m.sender_role})</strong>
                      <p>{m.message_text}</p>
                    </div>
                    {m.is_prescription && <StatusBadge status="optimal" label="Prescription" />}
                  </div>
                ))}
              </div>

              <form className="action-row" onSubmit={handleSendMessage}>
                <input
                  type="text"
                  value={messageText}
                  onChange={(e) => setMessageText(e.target.value)}
                  placeholder="Write advisory note or follow-up question..."
                />
                <button type="submit" className="btn btn-primary btn-sm">
                  <Send size={14} /> Send
                </button>
              </form>

              {canAdvise && selectedCon.status !== 'resolved' && (
                <form className="form-stack card-inset" onSubmit={handleResolve}>
                  <strong>Resolve Case & Issue Prescription</strong>
                  <input
                    type="text"
                    required
                    value={diagSummary}
                    onChange={(e) => setDiagSummary(e.target.value)}
                    placeholder="Diagnosis summary..."
                  />
                  <textarea
                    rows={2}
                    required
                    value={prescriptionNotes}
                    onChange={(e) => setPrescriptionNotes(e.target.value)}
                    placeholder="Dosage, spray interval, and preventive steps..."
                  />
                  <button type="submit" className="btn btn-primary btn-sm">Mark Resolved</button>
                </form>
              )}

              <div className="card-inset" style={{ marginTop: '0.75rem' }}>
                <strong>Follow-Up Action Checklist ({followups.length})</strong>
                <div className="list-stack" style={{ marginTop: '0.5rem' }}>
                  {followups.map((t) => (
                    <div key={t.id} className="list-row">
                      <div>
                        <strong>{t.task_title}</strong>
                        <div className="muted-sm">Due: {t.due_date}{t.dosage_instruction ? ` • ${t.dosage_instruction}` : ''}</div>
                      </div>
                      <div className="action-row">
                        <StatusBadge status={t.status} />
                        {t.status !== 'completed' && (
                          <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleCompleteFollowup(t.id)}>
                            Done
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
                {canAdvise && (
                  <form className="action-row" style={{ marginTop: '0.5rem' }} onSubmit={handleAddFollowup}>
                    <input
                      type="text"
                      required
                      placeholder="Follow-up spray / field check..."
                      value={followupForm.task_title}
                      onChange={(e) => setFollowupForm({ ...followupForm, task_title: e.target.value })}
                    />
                    <input
                      type="text"
                      placeholder="Dosage note"
                      value={followupForm.dosage_instruction}
                      onChange={(e) => setFollowupForm({ ...followupForm, dosage_instruction: e.target.value })}
                    />
                    <button type="submit" className="btn btn-secondary btn-sm">Assign Task</button>
                  </form>
                )}
              </div>
            </section>
          )}
        </div>
      )}

      {activeTab === 'slots' && canAdvise && (
        <section className="card">
          <h2>Weekly Consultation Availability</h2>
          <form className="form-grid-3" onSubmit={handleAddSlot}>
            <label className="field">
              <span>Day of Week</span>
              <select value={slotForm.day_of_week} onChange={(e) => setSlotForm({ ...slotForm, day_of_week: e.target.value })}>
                <option value="0">Monday</option>
                <option value="1">Tuesday</option>
                <option value="2">Wednesday</option>
                <option value="3">Thursday</option>
                <option value="4">Friday</option>
                <option value="5">Saturday</option>
              </select>
            </label>
            <label className="field">
              <span>Start Time</span>
              <input type="text" required value={slotForm.start_time} onChange={(e) => setSlotForm({ ...slotForm, start_time: e.target.value })} />
            </label>
            <label className="field">
              <span>End Time</span>
              <input type="text" required value={slotForm.end_time} onChange={(e) => setSlotForm({ ...slotForm, end_time: e.target.value })} />
            </label>
            <button type="submit" className="btn btn-primary">Add Availability Slot</button>
          </form>
          <div className="list-stack">
            {expertSlots.map((sl) => (
              <div key={sl.id} className="list-row">
                <strong>{sl.day_name}: {sl.start_time} - {sl.end_time}</strong>
                <span>{sl.consultation_mode} • max {sl.max_sessions_per_day}/day</span>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
