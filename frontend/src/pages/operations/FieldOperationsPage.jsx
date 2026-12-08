import { useCallback, useEffect, useState } from 'react';
import { CalendarCheck2, CheckCircle2, Clock, Sprout, Wheat } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import {
  ErrorAlert,
  LoadingState,
  StatCard,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

export default function FieldOperationsPage() {
  const { hasPermission } = useAuth();
  const canManage = hasPermission('operations:manage');

  const [tab, setTab] = useState('tasks');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [statusMessage, setStatusMessage] = useState('');

  const [plots, setPlots] = useState([]);
  const [summary, setSummary] = useState({
    open_tasks_count: 0,
    overdue_tasks_count: 0,
    completed_tasks_count: 0,
    logged_crew_hours: 0,
  });
  const [tasks, setTasks] = useState([]);
  const [readinessChecks, setReadinessChecks] = useState([]);
  const [statusFilter, setStatusFilter] = useState('');

  const [calendarForm, setCalendarForm] = useState({
    plot_id: '',
    crop_name: 'wheat',
    sowing_date: '2026-10-01',
  });
  const [taskForm, setTaskForm] = useState({
    plot_id: '',
    title: '',
    task_type: 'scouting',
    priority: 'normal',
    due_date: '2026-12-10',
    estimated_labor_hours: '3',
  });
  const [evalForm, setEvalForm] = useState({
    plot_id: '',
    crop_name: 'wheat',
    sowing_date: '2026-08-05',
    forecast_rain_mm: '0',
  });

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const qs = statusFilter ? `?status=${statusFilter}` : '';
      const [sumRes, taskRes, readyRes, plotRes] = await Promise.all([
        apiClient.get('/operations/summary'),
        apiClient.get(`/operations/tasks${qs}`),
        apiClient.get('/operations/harvest-readiness'),
        apiClient.get('/plots'),
      ]);
      setSummary(sumRes.data?.data || {});
      setTasks(taskRes.data?.data?.items || []);
      setReadinessChecks(readyRes.data?.data?.items || []);
      const plotItems = plotRes.data?.data?.items || [];
      setPlots(plotItems);
      if (plotItems[0]) {
        const firstId = String(plotItems[0].id);
        setCalendarForm((p) => ({ ...p, plot_id: p.plot_id || firstId }));
        setTaskForm((p) => ({ ...p, plot_id: p.plot_id || firstId }));
        setEvalForm((p) => ({ ...p, plot_id: p.plot_id || firstId }));
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load agronomic operations workspace.'));
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    loadWorkspace();
  }, [loadWorkspace]);

  const handleGenerateCalendar = async (e) => {
    e.preventDefault();
    if (!calendarForm.plot_id) return;
    setError('');
    setStatusMessage('');
    try {
      const res = await apiClient.post('/operations/calendar/generate', {
        plot_id: Number(calendarForm.plot_id),
        crop_name: calendarForm.crop_name,
        sowing_date: calendarForm.sowing_date,
      });
      setStatusMessage(`Generated ${res.data?.data?.tasks_created || 0} seasonal milestone work orders.`);
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to generate crop activity calendar.'));
    }
  };

  const handleCreateTask = async (e) => {
    e.preventDefault();
    if (!taskForm.plot_id) return;
    setError('');
    try {
      await apiClient.post('/operations/tasks', {
        plot_id: Number(taskForm.plot_id),
        title: taskForm.title,
        task_type: taskForm.task_type,
        priority: taskForm.priority,
        due_date: taskForm.due_date,
        estimated_labor_hours: Number(taskForm.estimated_labor_hours),
      });
      setTaskForm((p) => ({ ...p, title: '' }));
      setStatusMessage('Field work order scheduled.');
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to schedule field task.'));
    }
  };

  const handleStatusChange = async (taskId, newStatus) => {
    setError('');
    try {
      await apiClient.patch(`/operations/tasks/${taskId}/status`, {
        status: newStatus,
        actual_labor_hours: newStatus === 'completed' ? 4.0 : undefined,
        record_labor_expense: newStatus === 'completed',
      });
      setStatusMessage(`Work order #${taskId} updated to ${newStatus}.`);
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to update task status.'));
    }
  };

  const handleEvaluateHarvest = async (e) => {
    e.preventDefault();
    if (!evalForm.plot_id) return;
    setError('');
    try {
      const res = await apiClient.post('/operations/harvest-readiness/evaluate', {
        plot_id: Number(evalForm.plot_id),
        crop_name: evalForm.crop_name,
        sowing_date: evalForm.sowing_date,
        forecast_rain_mm: Number(evalForm.forecast_rain_mm),
      });
      const rec = res.data?.data || {};
      setStatusMessage(`Readiness status: ${rec.readiness_status} (${rec.readiness_score}%).`);
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to evaluate harvest readiness.'));
    }
  };

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Agronomic Activity Calendar & Harvest Readiness</h1>
          <p className="muted">
            Auto-schedule growth-stage work orders from sowing dates, track field crew labor hours, and score harvest maturity windows.
          </p>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={statusMessage} onDismiss={() => setStatusMessage('')} />

      <div className="stats-grid">
        <StatCard title="Open Work Orders" value={summary.open_tasks_count || 0} subtitle="Scheduled or active" icon={CalendarCheck2} />
        <StatCard title="Overdue Tasks" value={summary.overdue_tasks_count || 0} subtitle="Past due date" icon={Clock} />
        <StatCard title="Completed Jobs" value={summary.completed_tasks_count || 0} subtitle="Field verified" icon={CheckCircle2} />
        <StatCard title="Crew Hours Logged" value={summary.logged_crew_hours || 0} subtitle="Actual effort" icon={Wheat} />
      </div>

      <div className="tabs-bar">
        <button type="button" className={`tab-btn ${tab === 'tasks' ? 'active' : ''}`} onClick={() => setTab('tasks')}>
          Work Orders ({tasks.length})
        </button>
        <button
          type="button"
          className={`tab-btn ${tab === 'calendar' ? 'active' : ''}`}
          onClick={() => setTab('calendar')}
        >
          Crop Cycle Generator
        </button>
        <button
          type="button"
          className={`tab-btn ${tab === 'harvest' ? 'active' : ''}`}
          onClick={() => setTab('harvest')}
        >
          Harvest Readiness ({readinessChecks.length})
        </button>
      </div>

      {loading ? (
        <LoadingState message="Loading agronomic work calendar..." />
      ) : tab === 'tasks' ? (
        <div className="two-col-grid">
          <div className="card">
            <div className="card-header">
              <h3>Field Crew Work Orders</h3>
              <select
                aria-label="Filter task status"
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
              >
                <option value="">All Statuses</option>
                <option value="scheduled">Scheduled</option>
                <option value="in_progress">In Progress</option>
                <option value="completed">Completed</option>
              </select>
            </div>
            {tasks.length === 0 ? (
              <div className="empty-state">
                <strong>No Field Tasks Found</strong>
                <p className="muted">Generate a crop cycle calendar or create an ad-hoc work order.</p>
              </div>
            ) : (
              <div className="list-stack">
                {tasks.map((t) => (
                  <div key={t.id} className="list-row-card">
                    <div className="list-row-main">
                      <div className="btn-row">
                        <StatusBadge status={t.status} label={t.status} />
                        <StatusBadge status={t.priority === 'urgent' ? 'critical' : 'info'} label={t.priority} />
                        <span className="muted">{t.due_date}</span>
                      </div>
                      <strong>{t.title}</strong>
                      <p className="muted">
                        {t.plot_name} ({t.crop_name}) | Est {t.estimated_labor_hours}h | Crew {t.crew_size}
                      </p>
                    </div>
                    {canManage && t.status !== 'completed' && (
                      <div className="btn-row">
                        {t.status === 'scheduled' && (
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm"
                            onClick={() => handleStatusChange(t.id, 'in_progress')}
                          >
                            Start
                          </button>
                        )}
                        <button
                          type="button"
                          className="btn btn-primary btn-sm"
                          onClick={() => handleStatusChange(t.id, 'completed')}
                        >
                          Complete
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          {canManage && (
            <div className="card">
              <h3>Create Custom Work Order</h3>
              <form className="form-stack" onSubmit={handleCreateTask}>
                <label>
                  Target Plot
                  <select value={taskForm.plot_id} onChange={(e) => setTaskForm({ ...taskForm, plot_id: e.target.value })}>
                    {plots.map((pl) => (
                      <option key={pl.id} value={pl.id}>
                        {pl.name} ({pl.farm_name})
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Task Title
                  <input
                    required
                    value={taskForm.title}
                    onChange={(e) => setTaskForm({ ...taskForm, title: e.target.value })}
                    placeholder="Flush Drip Lateral Lines"
                  />
                </label>
                <div className="two-col-grid">
                  <label>
                    Task Type
                    <select
                      value={taskForm.task_type}
                      onChange={(e) => setTaskForm({ ...taskForm, task_type: e.target.value })}
                    >
                      <option value="irrigation">irrigation</option>
                      <option value="fertilization">fertilization</option>
                      <option value="spraying">spraying</option>
                      <option value="scouting">scouting</option>
                      <option value="weeding">weeding</option>
                      <option value="harvest">harvest</option>
                    </select>
                  </label>
                  <label>
                    Due Date
                    <input
                      type="date"
                      value={taskForm.due_date}
                      onChange={(e) => setTaskForm({ ...taskForm, due_date: e.target.value })}
                    />
                  </label>
                </div>
                <button type="submit" className="btn btn-primary">
                  Schedule Task
                </button>
              </form>
            </div>
          )}
        </div>
      ) : tab === 'calendar' ? (
        <div className="card">
          <h3>
            <Sprout size={18} /> Generate Phenology Milestone Calendar
          </h3>
          <form className="form-stack" onSubmit={handleGenerateCalendar}>
            <div className="two-col-grid">
              <label>
                Target Plot
                <select
                  value={calendarForm.plot_id}
                  onChange={(e) => setCalendarForm({ ...calendarForm, plot_id: e.target.value })}
                >
                  {plots.map((pl) => (
                    <option key={pl.id} value={pl.id}>
                      {pl.name} ({pl.area_acres} ac)
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Crop Blueprint
                <select
                  value={calendarForm.crop_name}
                  onChange={(e) => setCalendarForm({ ...calendarForm, crop_name: e.target.value })}
                >
                  <option value="wheat">Wheat (125d)</option>
                  <option value="rice">Rice / Paddy (130d)</option>
                  <option value="soybean">Soybean (100d)</option>
                  <option value="tomato">Tomato (95d)</option>
                </select>
              </label>
              <label>
                Sowing / Transplant Date
                <input
                  type="date"
                  value={calendarForm.sowing_date}
                  onChange={(e) => setCalendarForm({ ...calendarForm, sowing_date: e.target.value })}
                />
              </label>
            </div>
            {canManage && (
              <button type="submit" className="btn btn-primary">
                Generate Full Season Work Orders
              </button>
            )}
          </form>
        </div>
      ) : (
        <div className="two-col-grid">
          <div className="card">
            <h3>Recent Harvest Readiness Assessments</h3>
            {readinessChecks.length === 0 ? (
              <div className="empty-state">
                <strong>No Harvest Evaluations Yet</strong>
                <p className="muted">Evaluate a maturing plot against GDD targets and rainfall forecasts.</p>
              </div>
            ) : (
              <div className="list-stack">
                {readinessChecks.map((rc) => (
                  <div key={rc.id} className="list-row-card">
                    <div className="list-row-main">
                      <div className="btn-row">
                        <StatusBadge
                          status={rc.readiness_status === 'optimal_window' ? 'optimal' : 'warning'}
                          label={rc.readiness_status}
                        />
                        <strong>Score {rc.readiness_score}%</strong>
                      </div>
                      <strong>
                        {rc.plot_name} - {rc.crop_name}
                      </strong>
                      <p className="muted">
                        GDD {rc.accumulated_gdd} / {rc.target_gdd} | Est Yield {rc.estimated_yield_kg} kg
                      </p>
                      <p className="muted">{rc.recommended_action}</p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {canManage && (
            <div className="card">
              <h3>Evaluate Plot Harvest Readiness</h3>
              <form className="form-stack" onSubmit={handleEvaluateHarvest}>
                <label>
                  Plot
                  <select value={evalForm.plot_id} onChange={(e) => setEvalForm({ ...evalForm, plot_id: e.target.value })}>
                    {plots.map((pl) => (
                      <option key={pl.id} value={pl.id}>
                        {pl.name}
                      </option>
                    ))}
                  </select>
                </label>
                <div className="two-col-grid">
                  <label>
                    Crop
                    <input
                      value={evalForm.crop_name}
                      onChange={(e) => setEvalForm({ ...evalForm, crop_name: e.target.value })}
                    />
                  </label>
                  <label>
                    Sowing Date
                    <input
                      type="date"
                      value={evalForm.sowing_date}
                      onChange={(e) => setEvalForm({ ...evalForm, sowing_date: e.target.value })}
                    />
                  </label>
                </div>
                <label>
                  3-Day Forecast Rain (mm)
                  <input
                    type="number"
                    min="0"
                    value={evalForm.forecast_rain_mm}
                    onChange={(e) => setEvalForm({ ...evalForm, forecast_rain_mm: e.target.value })}
                  />
                </label>
                <button type="submit" className="btn btn-primary">
                  Compute Harvest Window Score
                </button>
              </form>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
