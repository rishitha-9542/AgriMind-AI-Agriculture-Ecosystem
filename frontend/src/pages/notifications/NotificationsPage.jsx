import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  Archive,
  Bell,
  Bot,
  CheckCheck,
  Clock,
  Play,
  RefreshCw,
  Send,
  SlidersHorizontal,
} from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import {
  ErrorAlert,
  LoadingState,
  StatCard,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';

const CATEGORY_OPTIONS = ['weather', 'iot', 'disease', 'inventory', 'cold_chain', 'finance', 'automation', 'system'];

export default function NotificationsPage() {
  const { hasPermission } = useAuth();
  const canManage = hasPermission('notifications:manage');

  const [tab, setTab] = useState('inbox');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [statusMessage, setStatusMessage] = useState('');

  const [notifications, setNotifications] = useState([]);
  const [summary, setSummary] = useState({ unread_count: 0, critical_unread: 0, warning_unread: 0, by_category: {} });
  const [digest, setDigest] = useState(null);
  const [farms, setFarms] = useState([]);
  const [rules, setRules] = useState([]);
  const [executions, setExecutions] = useState([]);
  const [webhooks, setWebhooks] = useState([]);
  const [webhookUrl, setWebhookUrl] = useState('https://hooks.agrimind.example/alerts');
  const [newRule, setNewRule] = useState({
    name: '',
    farm_id: '',
    trigger_type: 'weather_advisory',
    action_type: 'create_notification',
    cooldown_minutes: 60,
    min_severity: 'warning',
  });

  const [categoryFilter, setCategoryFilter] = useState('');
  const [severityFilter, setSeverityFilter] = useState('');
  const [unreadOnly, setUnreadOnly] = useState(false);

  const [prefs, setPrefs] = useState({
    in_app_enabled: true,
    email_digest_enabled: true,
    sms_critical_enabled: false,
    min_severity: 'info',
    digest_frequency: 'daily',
    quiet_hours_start: '',
    quiet_hours_end: '',
    muted_categories: [],
    currently_in_quiet_hours: false,
  });

  const [newAlert, setNewAlert] = useState({
    farm_id: '',
    category: 'system',
    severity: 'warning',
    title: '',
    message: '',
    action_url: '',
  });

  const loadInbox = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const params = new URLSearchParams();
      if (categoryFilter) params.set('category', categoryFilter);
      if (severityFilter) params.set('severity', severityFilter);
      if (unreadOnly) params.set('unread_only', 'true');
      const qs = params.toString() ? `?${params.toString()}` : '';

      const [inboxRes, digestRes, prefRes, farmRes, rulesRes, execRes, webhookRes] = await Promise.all([
        apiClient.get(`/notifications${qs}`),
        apiClient.get('/notifications/digest'),
        apiClient.get('/notifications/preferences'),
        apiClient.get('/farms'),
        apiClient.get('/notifications/automation-rules'),
        apiClient.get('/notifications/automation-rules/executions'),
        Promise.resolve(apiClient.get('/notifications/automation-webhooks')).catch(() => null),
      ]);

      const inboxData = inboxRes.data?.data || {};
      setNotifications(inboxData.items || []);
      if (inboxData.unread_summary) {
        setSummary(inboxData.unread_summary);
      }
      setDigest(digestRes.data?.data || null);
      const loadedPref = prefRes.data?.data;
      if (loadedPref) {
        setPrefs({
          ...loadedPref,
          quiet_hours_start: loadedPref.quiet_hours_start || '',
          quiet_hours_end: loadedPref.quiet_hours_end || '',
          muted_categories: loadedPref.muted_categories || [],
        });
      }
      setFarms(farmRes.data?.data?.items || []);
      setRules(rulesRes.data?.data?.items || []);
      setExecutions(execRes.data?.data?.items || []);
      setWebhooks(webhookRes?.data?.data?.items || []);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load notification center.'));
    } finally {
      setLoading(false);
    }
  }, [categoryFilter, severityFilter, unreadOnly]);

  useEffect(() => {
    loadInbox();
  }, [loadInbox]);

  const handleSyncAlerts = async () => {
    setError('');
    setStatusMessage('');
    try {
      const res = await apiClient.post('/notifications/sync-alerts', {});
      const data = res.data?.data || {};
      setStatusMessage(`Synced ${data.created_total || 0} new cross-module alerts.`);
      await loadInbox();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to sync cross-module alerts.'));
    }
  };

  const handleMarkRead = async (id) => {
    setError('');
    try {
      await apiClient.patch(`/notifications/${id}/read`, {});
      await loadInbox();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to mark alert read.'));
    }
  };

  const handleMarkAllRead = async () => {
    setError('');
    setStatusMessage('');
    try {
      const res = await apiClient.post('/notifications/mark-all-read', {
        category: categoryFilter || undefined,
      });
      setStatusMessage(`Marked ${res.data?.data?.marked_read_count || 0} alerts as read.`);
      await loadInbox();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to mark all alerts read.'));
    }
  };

  const handleArchive = async (id) => {
    setError('');
    try {
      await apiClient.delete(`/notifications/${id}`);
      await loadInbox();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to archive alert.'));
    }
  };

  const handleSavePreferences = async (event) => {
    event.preventDefault();
    setError('');
    setStatusMessage('');
    try {
      const res = await apiClient.put('/notifications/preferences', {
        in_app_enabled: prefs.in_app_enabled,
        email_digest_enabled: prefs.email_digest_enabled,
        sms_critical_enabled: prefs.sms_critical_enabled,
        min_severity: prefs.min_severity,
        digest_frequency: prefs.digest_frequency,
        quiet_hours_start: prefs.quiet_hours_start || null,
        quiet_hours_end: prefs.quiet_hours_end || null,
        muted_categories: prefs.muted_categories,
      });
      if (res.data?.data) {
        setPrefs({
          ...res.data.data,
          quiet_hours_start: res.data.data.quiet_hours_start || '',
          quiet_hours_end: res.data.data.quiet_hours_end || '',
        });
      }
      setStatusMessage('Notification delivery preferences updated.');
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to update notification preferences.'));
    }
  };

  const toggleMutedCategory = (cat) => {
    setPrefs((prev) => {
      const exists = prev.muted_categories.includes(cat);
      return {
        ...prev,
        muted_categories: exists
          ? prev.muted_categories.filter((c) => c !== cat)
          : [...prev.muted_categories, cat],
      };
    });
  };

  const handleCreateAlert = async (event) => {
    event.preventDefault();
    setError('');
    setStatusMessage('');
    try {
      await apiClient.post('/notifications', {
        ...newAlert,
        farm_id: newAlert.farm_id ? Number(newAlert.farm_id) : undefined,
      });
      setNewAlert({ farm_id: '', category: 'system', severity: 'warning', title: '', message: '', action_url: '' });
      setStatusMessage('Custom operational alert queued.');
      await loadInbox();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to create alert.'));
    }
  };

  const handleCreateRule = async (event) => {
    event.preventDefault();
    setError('');
    setStatusMessage('');
    try {
      await apiClient.post('/notifications/automation-rules', {
        name: newRule.name,
        farm_id: newRule.farm_id ? Number(newRule.farm_id) : null,
        trigger_type: newRule.trigger_type,
        action_type: newRule.action_type,
        cooldown_minutes: Number(newRule.cooldown_minutes),
        condition: { min_severity: newRule.min_severity },
        action_params: { severity: newRule.min_severity },
      });
      setNewRule({
        name: '',
        farm_id: '',
        trigger_type: 'weather_advisory',
        action_type: 'create_notification',
        cooldown_minutes: 60,
        min_severity: 'warning',
      });
      setStatusMessage('Automation workflow rule created.');
      await loadInbox();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to create automation rule.'));
    }
  };

  const handleDispatchWebhook = async (ruleId) => {
    setError('');
    setStatusMessage('');
    try {
      const res = await apiClient.post(`/notifications/automation-rules/${ruleId}/dispatch-webhook`, {
        target_url: webhookUrl,
        event_context: { source: 'dashboard_manual_dispatch' },
      });
      const rec = res.data?.data;
      if (rec) {
        setWebhooks((prev) => [rec, ...prev]);
        setStatusMessage(`Signed webhook ${rec.delivery_uid} queued (SHA-256 ${rec.payload_sha256.slice(0, 10)}...).`);
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to sign & queue automation webhook.'));
    }
  };

  const handleEvaluateRule = async (ruleId, dryRun = false) => {
    setError('');
    setStatusMessage('');
    try {
      const res = await apiClient.post(`/notifications/automation-rules/${ruleId}/evaluate`, { dry_run: dryRun });
      const log = res.data?.data;
      setStatusMessage(log?.result_summary || 'Rule evaluation completed.');
      await loadInbox();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to evaluate automation rule.'));
    }
  };

  const handleEvaluateAllRules = async () => {
    setError('');
    setStatusMessage('');
    try {
      const res = await apiClient.post('/notifications/automation-rules/evaluate-all', { dry_run: false });
      const summaryData = res.data?.data || {};
      setStatusMessage(
        `Evaluated ${summaryData.evaluated_rules || 0} active rule(s); ${summaryData.executed_count || 0} executed.`
      );
      await loadInbox();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to run active rules.'));
    }
  };

  const handleToggleRule = async (rule) => {
    setError('');
    try {
      await apiClient.patch(`/notifications/automation-rules/${rule.id}`, { is_active: !rule.is_active });
      await loadInbox();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to update rule state.'));
    }
  };

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Unified Notification Center</h1>
          <p className="muted">
            Real-time alerts synced from Weather, IoT Sensors, Outbreak Radar, Cold Chain, and Low Inventory.
          </p>
        </div>
        <div className="header-actions">
          {canManage && (
            <button type="button" className="btn btn-primary" onClick={handleSyncAlerts}>
              <RefreshCw size={16} /> Sync Live Alerts
            </button>
          )}
          <button type="button" className="btn btn-secondary" onClick={handleMarkAllRead}>
            <CheckCheck size={16} /> Mark All Read
          </button>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={statusMessage} onDismiss={() => setStatusMessage('')} />

      <div className="stats-grid">
        <StatCard title="Unread Alerts" value={summary.unread_count || 0} subtitle="Inbox total" icon={Bell} />
        <StatCard
          title="Critical Escalations"
          value={summary.critical_unread || 0}
          subtitle="Immediate attention"
          icon={AlertTriangle}
        />
        <StatCard
          title="Warning Signals"
          value={summary.warning_unread || 0}
          subtitle="Operational watch"
          icon={Clock}
        />
        <StatCard
          title="Quiet Hours"
          value={prefs.quiet_hours_start && prefs.quiet_hours_end ? `${prefs.quiet_hours_start}-${prefs.quiet_hours_end}` : 'Off'}
          subtitle={prefs.currently_in_quiet_hours ? 'Currently deferred' : `Digest: ${prefs.digest_frequency}`}
          icon={SlidersHorizontal}
        />
      </div>

      <div className="tabs-bar">
        <button type="button" className={`tab-btn ${tab === 'inbox' ? 'active' : ''}`} onClick={() => setTab('inbox')}>
          Alert Inbox ({notifications.length})
        </button>
        <button type="button" className={`tab-btn ${tab === 'digest' ? 'active' : ''}`} onClick={() => setTab('digest')}>
          Priority Digest
        </button>
        <button
          type="button"
          className={`tab-btn ${tab === 'preferences' ? 'active' : ''}`}
          onClick={() => setTab('preferences')}
        >
          Delivery Preferences
        </button>
        <button
          type="button"
          className={`tab-btn ${tab === 'automation' ? 'active' : ''}`}
          onClick={() => setTab('automation')}
        >
          Automation Studio ({rules.length})
        </button>
      </div>

      {loading ? (
        <LoadingState message="Loading notification feed..." />
      ) : tab === 'inbox' ? (
        <div className="two-col-grid">
          <div className="card">
            <div className="card-header">
              <h3>Operational Feed</h3>
              <div className="btn-row">
                <select
                  aria-label="Filter by category"
                  value={categoryFilter}
                  onChange={(e) => setCategoryFilter(e.target.value)}
                >
                  <option value="">All Categories</option>
                  {CATEGORY_OPTIONS.map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
                <select
                  aria-label="Filter by severity"
                  value={severityFilter}
                  onChange={(e) => setSeverityFilter(e.target.value)}
                >
                  <option value="">All Severities</option>
                  <option value="critical">Critical</option>
                  <option value="warning">Warning</option>
                  <option value="info">Info</option>
                </select>
                <label className="checkbox-inline">
                  <input type="checkbox" checked={unreadOnly} onChange={(e) => setUnreadOnly(e.target.checked)} /> Unread
                </label>
              </div>
            </div>

            {notifications.length === 0 ? (
              <div className="empty-state">
                <strong>Inbox Clear</strong>
                <p className="muted">No alerts match the current filter. Sync live modules to pull recent field signals.</p>
              </div>
            ) : (
              <div className="list-stack">
                {notifications.map((item) => (
                  <div key={item.id} className={`list-row-card ${item.is_read ? '' : 'unread-highlight'}`}>
                    <div className="list-row-main">
                      <div className="btn-row">
                        <StatusBadge status={item.severity} label={item.severity} />
                        <StatusBadge status="info" label={item.category} />
                        {item.channel === 'digest' && <StatusBadge status="pending" label="Quiet Digest" />}
                        {item.farm_name && <span className="muted">{item.farm_name}</span>}
                      </div>
                      <strong>{item.title}</strong>
                      <p className="muted">{item.message}</p>
                    </div>
                    <div className="btn-row">
                      {item.action_url && (
                        <Link to={item.action_url} className="btn btn-secondary btn-sm">
                          Open
                        </Link>
                      )}
                      {!item.is_read && (
                        <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleMarkRead(item.id)}>
                          Mark Read
                        </button>
                      )}
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        onClick={() => handleArchive(item.id)}
                        title="Archive alert"
                      >
                        <Archive size={14} />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {canManage && (
            <div className="card">
              <h3>Broadcast Operational Alert</h3>
              <form className="form-stack" onSubmit={handleCreateAlert}>
                <label>
                  Farm (Optional)
                  <select value={newAlert.farm_id} onChange={(e) => setNewAlert({ ...newAlert, farm_id: e.target.value })}>
                    <option value="">All Accessible Farms</option>
                    {farms.map((f) => (
                      <option key={f.id} value={f.id}>
                        {f.name}
                      </option>
                    ))}
                  </select>
                </label>
                <div className="two-col-grid">
                  <label>
                    Category
                    <select
                      value={newAlert.category}
                      onChange={(e) => setNewAlert({ ...newAlert, category: e.target.value })}
                    >
                      {CATEGORY_OPTIONS.map((c) => (
                        <option key={c} value={c}>
                          {c}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Severity
                    <select
                      value={newAlert.severity}
                      onChange={(e) => setNewAlert({ ...newAlert, severity: e.target.value })}
                    >
                      <option value="info">info</option>
                      <option value="warning">warning</option>
                      <option value="critical">critical</option>
                    </select>
                  </label>
                </div>
                <label>
                  Title
                  <input
                    required
                    value={newAlert.title}
                    onChange={(e) => setNewAlert({ ...newAlert, title: e.target.value })}
                    placeholder="e.g. Pump House Maintenance Window"
                  />
                </label>
                <label>
                  Message
                  <textarea
                    required
                    rows={3}
                    value={newAlert.message}
                    onChange={(e) => setNewAlert({ ...newAlert, message: e.target.value })}
                    placeholder="Actionable field guidance..."
                  />
                </label>
                <label>
                  Action Route (Optional)
                  <input
                    value={newAlert.action_url}
                    onChange={(e) => setNewAlert({ ...newAlert, action_url: e.target.value })}
                    placeholder="/irrigation"
                  />
                </label>
                <button type="submit" className="btn btn-primary">
                  <Send size={16} /> Dispatch Alert
                </button>
              </form>
            </div>
          )}
        </div>
      ) : tab === 'digest' ? (
        <div className="card">
          <h3>Severity-Ranked Action Digest ({digest?.unread_total || 0} unread)</h3>
          <p className="muted">
            Frequency: <strong>{digest?.digest_frequency || 'daily'}</strong> | Quiet Hours Deferred:{' '}
            <strong>{digest?.deferred_quiet_hours_count || 0}</strong>
          </p>
          {(digest?.priority_items || []).length === 0 ? (
            <div className="empty-state">
              <strong>No Unread Digest Items</strong>
              <p className="muted">All urgent alerts have been acknowledged.</p>
            </div>
          ) : (
            <div className="list-stack">
              {digest.priority_items.map((item) => (
                <div key={item.id} className="list-row-card">
                  <div>
                    <StatusBadge status={item.severity} label={item.severity} />{' '}
                    <strong>{item.title}</strong>
                    <p className="muted">{item.message}</p>
                  </div>
                  <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleMarkRead(item.id)}>
                    Acknowledge
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      ) : tab === 'preferences' ? (
        <div className="card">
          <h3>Delivery Preferences & Quiet Hours</h3>
          <form className="form-stack" onSubmit={handleSavePreferences}>
            <div className="two-col-grid">
              <label>
                Minimum Non-Critical Severity
                <select
                  value={prefs.min_severity}
                  onChange={(e) => setPrefs({ ...prefs, min_severity: e.target.value })}
                >
                  <option value="info">All Alerts (Info+)</option>
                  <option value="warning">Warning & Critical Only</option>
                  <option value="critical">Critical Only</option>
                </select>
              </label>
              <label>
                Digest Frequency
                <select
                  value={prefs.digest_frequency}
                  onChange={(e) => setPrefs({ ...prefs, digest_frequency: e.target.value })}
                >
                  <option value="realtime">Realtime</option>
                  <option value="daily">Daily Summary</option>
                  <option value="weekly">Weekly Summary</option>
                </select>
              </label>
              <label>
                Quiet Hours Start (UTC HH:MM)
                <input
                  value={prefs.quiet_hours_start}
                  onChange={(e) => setPrefs({ ...prefs, quiet_hours_start: e.target.value })}
                  placeholder="22:00"
                />
              </label>
              <label>
                Quiet Hours End (UTC HH:MM)
                <input
                  value={prefs.quiet_hours_end}
                  onChange={(e) => setPrefs({ ...prefs, quiet_hours_end: e.target.value })}
                  placeholder="06:00"
                />
              </label>
            </div>

            <div className="btn-row">
              <label className="checkbox-inline">
                <input
                  type="checkbox"
                  checked={prefs.in_app_enabled}
                  onChange={(e) => setPrefs({ ...prefs, in_app_enabled: e.target.checked })}
                />{' '}
                In-App Alerts
              </label>
              <label className="checkbox-inline">
                <input
                  type="checkbox"
                  checked={prefs.email_digest_enabled}
                  onChange={(e) => setPrefs({ ...prefs, email_digest_enabled: e.target.checked })}
                />{' '}
                Email Digest
              </label>
              <label className="checkbox-inline">
                <input
                  type="checkbox"
                  checked={prefs.sms_critical_enabled}
                  onChange={(e) => setPrefs({ ...prefs, sms_critical_enabled: e.target.checked })}
                />{' '}
                SMS for Critical Escalations
              </label>
            </div>

            <div>
              <strong>Mute Non-Critical Categories</strong>
              <div className="btn-row" style={{ marginTop: 8, flexWrap: 'wrap' }}>
                {CATEGORY_OPTIONS.map((cat) => (
                  <label key={cat} className="checkbox-inline">
                    <input
                      type="checkbox"
                      checked={prefs.muted_categories.includes(cat)}
                      onChange={() => toggleMutedCategory(cat)}
                    />{' '}
                    {cat}
                  </label>
                ))}
              </div>
            </div>

            <button type="submit" className="btn btn-primary">
              Save Preferences
            </button>
          </form>
        </div>
      ) : (
        <div className="two-col-grid">
          <div className="card">
            <div className="card-header">
              <h3>Cross-Domain Automation Rules ({rules.length})</h3>
              {canManage && (
                <button type="button" className="btn btn-primary btn-sm" onClick={handleEvaluateAllRules}>
                  <Play size={14} /> Run All Active Rules
                </button>
              )}
            </div>
            {rules.length === 0 ? (
              <div className="empty-state">
                <strong>No Automation Rules Yet</strong>
                <p className="muted">Define trigger-to-action rules linking Weather, Disease, Inventory, and Loans.</p>
              </div>
            ) : (
              <div className="list-stack">
                {rules.map((r) => (
                  <div key={r.id} className="list-row-card">
                    <div className="list-row-main">
                      <div className="btn-row">
                        <StatusBadge status={r.is_active ? 'active' : 'paused'} label={r.is_active ? 'active' : 'paused'} />
                        <StatusBadge status="info" label={`${r.trigger_type} -> ${r.action_type}`} />
                      </div>
                      <strong>{r.name}</strong>
                      <p className="muted">
                        Cooldown: {r.cooldown_minutes}m | Runs: {r.trigger_count}
                        {r.farm_name ? ` | Farm: ${r.farm_name}` : ''}
                      </p>
                    </div>
                    {canManage && (
                      <div className="btn-row">
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => handleEvaluateRule(r.id, true)}
                        >
                          Dry-Run
                        </button>
                        <button
                          type="button"
                          className="btn btn-primary btn-sm"
                          onClick={() => handleEvaluateRule(r.id, false)}
                        >
                          Execute
                        </button>
                        <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleToggleRule(r)}>
                          {r.is_active ? 'Pause' : 'Enable'}
                        </button>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => handleDispatchWebhook(r.id)}
                        >
                          Sign Webhook
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}

            <div style={{ marginTop: 16 }}>
              <label>
                Webhook Endpoint URL (HMAC-SHA256 Signed)
                <input
                  aria-label="Webhook Endpoint URL"
                  value={webhookUrl}
                  onChange={(e) => setWebhookUrl(e.target.value)}
                />
              </label>
              {webhooks.length > 0 && (
                <div className="list-stack" style={{ marginTop: 10 }}>
                  {webhooks.slice(0, 5).map((wh) => (
                    <div key={wh.id} className="list-row-card">
                      <div>
                        <strong>{wh.delivery_uid}</strong> · <code>{wh.target_url}</code>
                        <div className="muted-sm">
                          Digest: <code>{String(wh.payload_sha256 || '').slice(0, 14)}…</code> · {wh.status}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <h4 style={{ marginTop: 20 }}>Recent Rule Executions ({executions.length})</h4>
            <div className="list-stack">
              {executions.slice(0, 8).map((ex) => (
                <div key={ex.id} className="list-row-card">
                  <div>
                    <StatusBadge
                      status={ex.status === 'executed' ? 'completed' : ex.status === 'dry_run' ? 'info' : 'pending'}
                      label={ex.status}
                    />{' '}
                    <strong>{ex.rule_name || `Rule #${ex.rule_id}`}</strong>
                    <p className="muted">{ex.result_summary}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {canManage && (
            <div className="card">
              <h3>
                <Bot size={18} /> Create Workflow Rule
              </h3>
              <form className="form-stack" onSubmit={handleCreateRule}>
                <label>
                  Rule Name
                  <input
                    required
                    value={newRule.name}
                    onChange={(e) => setNewRule({ ...newRule, name: e.target.value })}
                    placeholder="e.g. Auto-Scout Severe Disease Outbreak"
                  />
                </label>
                <label>
                  Target Farm (Optional)
                  <select value={newRule.farm_id} onChange={(e) => setNewRule({ ...newRule, farm_id: e.target.value })}>
                    <option value="">All Accessible Farms</option>
                    {farms.map((f) => (
                      <option key={f.id} value={f.id}>
                        {f.name}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Trigger Condition Source
                  <select
                    value={newRule.trigger_type}
                    onChange={(e) => setNewRule({ ...newRule, trigger_type: e.target.value })}
                  >
                    <option value="weather_advisory">Active Weather Advisory</option>
                    <option value="disease_outbreak">Disease Outbreak Radar</option>
                    <option value="low_inventory">Low Seed / Fertilizer Stock</option>
                    <option value="loan_maturing">Farm Loan Maturing Soon</option>
                    <option value="cold_chain_excursion">Cold-Chain Excursion</option>
                  </select>
                </label>
                <label>
                  Autonomous Action
                  <select
                    value={newRule.action_type}
                    onChange={(e) => setNewRule({ ...newRule, action_type: e.target.value })}
                  >
                    <option value="create_notification">Create Priority Notification</option>
                    <option value="schedule_scouting_mission">Schedule Scouting Mission</option>
                    <option value="pause_irrigation_schedule">Pause Active Irrigation Schedules</option>
                  </select>
                </label>
                <div className="two-col-grid">
                  <label>
                    Cooldown (Minutes)
                    <input
                      type="number"
                      min={0}
                      max={10080}
                      value={newRule.cooldown_minutes}
                      onChange={(e) => setNewRule({ ...newRule, cooldown_minutes: e.target.value })}
                    />
                  </label>
                  <label>
                    Min Severity Threshold
                    <select
                      value={newRule.min_severity}
                      onChange={(e) => setNewRule({ ...newRule, min_severity: e.target.value })}
                    >
                      <option value="info">info</option>
                      <option value="warning">warning</option>
                      <option value="critical">critical</option>
                    </select>
                  </label>
                </div>
                <button type="submit" className="btn btn-primary">
                  Save Workflow Rule
                </button>
              </form>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
