import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Activity, Grid2x2, LandPlot, ShieldCheck, Sprout, Tractor, Users } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { buildExecutivePulseCsv, formatPhase6ActionPriority, phase6InsightsApi } from '../../api/phase6Insights';
import { ErrorAlert, LoadingState, StatCard, StatusBadge } from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

const ROLE_GUIDANCE = {
  admin: 'Monitor platform users, manage RBAC role permissions, review audit trails, and oversee all registered farms.',
  farmer: 'Register your farms, manage cultivable plots, track crop cycles, and keep your agricultural profile up to date.',
  agronomist: 'Review farm and plot agronomy records across the ecosystem and recommend crop updates on active plots.',
  field_officer: 'Inspect registered farms, manage plots on farms assigned to you, and log field status transitions.',
};

export default function DashboardPage() {
  const { user } = useAuth();
  const [summary, setSummary] = useState(null);
  const [insights, setInsights] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    apiClient
      .get('/dashboard/summary')
      .then((res) => {
        if (active) setSummary(res.data.data);
      })
      .catch((err) => {
        if (active) setError(extractErrorMessage(err, 'Failed to load dashboard summary.'));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    phase6InsightsApi
      .fetchExecutiveInsights()
      .then((data) => {
        if (active && data && Array.isArray(data.recommendations)) {
          setInsights(data);
        }
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  if (loading) return <LoadingState message="Loading dashboard..." />;

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Welcome back, {user?.full_name}</h1>
          <p className="muted">{ROLE_GUIDANCE[user?.role] || 'Manage your AgriMind workspace.'}</p>
        </div>
        <div className="header-actions">
          {(user?.role === 'farmer' || user?.role === 'admin') && (
            <Link to="/farms" className="btn btn-primary">
              Manage Farms
            </Link>
          )}
          {user?.role === 'admin' && (
            <Link to="/admin/users" className="btn btn-secondary">
              Admin Console
            </Link>
          )}
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />

      {summary && (
        <>
          <div className="stats-grid">
            <StatCard
              title="Accessible Farms"
              value={summary.stats.total_farms}
              subtitle={`${summary.stats.active_farms} active`}
              icon={Tractor}
            />
            <StatCard
              title="Total Acreage"
              value={`${summary.stats.total_acreage} ac`}
              subtitle="Combined registered area"
              icon={LandPlot}
            />
            <StatCard
              title="Total Plots"
              value={summary.stats.total_plots}
              subtitle={`${summary.stats.active_plots} active cultivation`}
              icon={Grid2x2}
            />
            {summary.admin_stats ? (
              <StatCard
                title="Platform Users"
                value={summary.admin_stats.total_users}
                subtitle={`${summary.admin_stats.active_users} active | ${summary.admin_stats.audit_events_total} audit logs`}
                icon={Users}
              />
            ) : summary.stats.assigned_farms !== undefined ? (
              <StatCard
                title="Assigned Farms"
                value={summary.stats.assigned_farms}
                subtitle="Under your field supervision"
                icon={ShieldCheck}
              />
            ) : (
              <StatCard
                title="Active Role"
                value={user?.role_display_name || user?.role}
                subtitle={`${user?.permissions?.length || 0} granted permissions`}
                icon={Sprout}
              />
            )}
          </div>

          {summary.phase3_kpis && (
            <section className="card">
              <div className="card-header">
                <h2>Farm Operations Snapshot</h2>
                <div className="action-row">
                  <Link to="/soil" className="text-link">Soil & Labs</Link>
                  <Link to="/irrigation" className="text-link">Irrigation</Link>
                  <Link to="/inventory" className="text-link">Inventory</Link>
                </div>
              </div>
              <div className="stats-grid">
                <StatCard
                  title="Soil Tests"
                  value={summary.phase3_kpis.soil_tests_total}
                  subtitle="Recorded soil diagnostics"
                />
                <StatCard
                  title="Water Logged"
                  value={`${Number(summary.phase3_kpis.water_liters_logged).toLocaleString()} L`}
                  subtitle={`${summary.phase3_kpis.active_irrigation_schedules} active schedules`}
                />
                <StatCard
                  title="Inventory Value"
                  value={`₹${Number(summary.phase3_kpis.inventory_total_value).toLocaleString()}`}
                  subtitle={`${summary.phase3_kpis.inventory_alerts_count} stock/expiry alerts`}
                />
                <StatCard
                  title="Open Purchase Orders"
                  value={summary.phase3_kpis.open_purchase_orders}
                  subtitle="Awaiting supplier delivery"
                />
              </div>
            </section>
          )}

          <div className="two-col-grid">
            <section className="card">
              <div className="card-header">
                <h2>Plot Status Breakdown</h2>
                <Link to="/plots" className="text-link">
                  View all plots
                </Link>
              </div>
              <div className="status-breakdown">
                {Object.entries(summary.plots_by_status || {}).map(([statusKey, count]) => (
                  <div key={statusKey} className="breakdown-row">
                    <StatusBadge status={statusKey} />
                    <strong>{count} plots</strong>
                  </div>
                ))}
              </div>
            </section>

            <section className="card">
              <div className="card-header">
                <h2>Recent Farms</h2>
                <Link to="/farms" className="text-link">
                  View all farms
                </Link>
              </div>
              {summary.recent_farms.length === 0 ? (
                <p className="muted">No farms registered yet.</p>
              ) : (
                <ul className="compact-list">
                  {summary.recent_farms.map((farm) => (
                    <li key={farm.id}>
                      <div>
                        <Link to={`/farms/${farm.id}`} className="list-title-link">
                          {farm.name}
                        </Link>
                        <div className="muted-sm">
                          {farm.district}, {farm.state} • {farm.total_area_acres} acres ({farm.plots_count} plots)
                        </div>
                      </div>
                      <StatusBadge status={farm.is_active ? 'active' : 'inactive'} />
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>

          {summary.phase4_kpis && (
            <section className="card" style={{ marginBottom: '1.25rem' }}>
              <div className="card-header">
                <h2>Phase 4 Ecosystem &amp; Commerce Summary</h2>
                <Link to="/analytics" className="text-link">
                  Open full analytics
                </Link>
              </div>
              <div className="stats-grid" style={{ marginBottom: '0.75rem' }}>
                <StatCard title="Finance Net Profit" value={`INR ${summary.phase4_kpis.finance_net_profit}`} subtitle="Crop & farm ledger" />
                <StatCard title="Marketplace Sales" value={`INR ${summary.phase4_kpis.marketplace_gross_sales}`} subtitle={`${summary.phase4_kpis.marketplace_orders} orders`} />
                <StatCard title="Rentals & Subsidies" value={`INR ${summary.phase4_kpis.equipment_rental_revenue}`} subtitle={`Subsidies: INR ${summary.phase4_kpis.subsidies_disbursed}`} />
                <StatCard title="Logistics & Advisory" value={`${summary.phase4_kpis.on_time_delivery_pct}% On-Time`} subtitle={`${summary.phase4_kpis.shipments_total} shipments • ${summary.phase4_kpis.consultations_resolved} resolved`} />
              </div>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
                <Link to="/equipment" className="btn btn-secondary btn-sm">Equipment</Link>
                <Link to="/marketplace" className="btn btn-secondary btn-sm">Marketplace</Link>
                <Link to="/finance" className="btn btn-secondary btn-sm">Finance</Link>
                <Link to="/schemes" className="btn btn-secondary btn-sm">Schemes</Link>
                <Link to="/consultations" className="btn btn-secondary btn-sm">Consultations</Link>
                <Link to="/community" className="btn btn-secondary btn-sm">Community</Link>
                <Link to="/logistics" className="btn btn-secondary btn-sm">Logistics</Link>
                <Link to="/analytics" className="btn btn-primary btn-sm">Analytics</Link>
              </div>
            </section>
          )}

          {summary.phase6_kpis && (
            <section className="card">
              <div className="card-header">
                <h2>
                  <ShieldCheck size={18} /> Phase 6 Smart Precision, Climate & Sustainability Pulse
                </h2>
                <div className="btn-row">
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={() => {
                      const csv = buildExecutivePulseCsv(summary.phase6_kpis, insights);
                      const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
                      const url = window.URL.createObjectURL(blob);
                      const a = document.createElement('a');
                      a.href = url;
                      a.setAttribute('download', 'agrimind_phase6_executive_pulse.csv');
                      document.body.appendChild(a);
                      a.click();
                      a.remove();
                      window.URL.revokeObjectURL(url);
                    }}
                  >
                    Export Pulse CSV
                  </button>
                  <Link to="/field-mode" className="text-link">
                    Open Mobile Field Hub
                  </Link>
                </div>
              </div>
              <div className="stats-grid" style={{ marginBottom: '0.9rem' }}>
                <StatCard
                  title="IoT Telemetry Nodes"
                  value={summary.phase6_kpis.iot_devices_total}
                  subtitle={`${summary.phase6_kpis.iot_online_count} online • ${summary.phase6_kpis.active_weather_advisories} weather alerts`}
                />
                <StatCard
                  title="Field Ops & Quality"
                  value={summary.phase6_kpis.open_field_tasks}
                  subtitle={`Open work orders • ${summary.phase6_kpis.quality_pass_rate_pct}% assay pass`}
                />
                <StatCard
                  title="Carbon Sequestered"
                  value={`${summary.phase6_kpis.carbon_net_tco2e} tCO2e`}
                  subtitle={`${summary.phase6_kpis.crop_rotation_plans} rotation plans • ${summary.phase6_kpis.vra_prescriptions} VRA maps`}
                />
                <StatCard
                  title="Supply & Protection"
                  value={summary.phase6_kpis.storage_lots_total}
                  subtitle={`Storage lots • ${summary.phase6_kpis.open_forward_contracts} contracts • ${summary.phase6_kpis.active_insurance_policies} policies`}
                />
              </div>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
                <Link to="/iot" className="btn btn-secondary btn-sm">IoT Hub</Link>
                <Link to="/weather" className="btn btn-secondary btn-sm">Weather & Climate</Link>
                <Link to="/ai/crop-rotation" className="btn btn-secondary btn-sm">Crop Rotation</Link>
                <Link to="/precision-ag" className="btn btn-secondary btn-sm">Precision VRA</Link>
                <Link to="/sustainability/carbon" className="btn btn-secondary btn-sm">Carbon Ledger</Link>
                <Link to="/operations/tasks" className="btn btn-secondary btn-sm">Field Calendar</Link>
                <Link to="/marketplace/quality" className="btn btn-secondary btn-sm">Quality Assays</Link>
                <Link to="/notifications" className="btn btn-primary btn-sm">
                  Notifications ({summary.phase6_kpis.unread_notifications})
                </Link>
              </div>
              {insights?.recommendations?.length > 0 && (
                <div className="list-stack" style={{ marginTop: '0.9rem' }}>
                  {insights.recommendations.map((rec, idx) => (
                    <div key={`${rec.domain}-${idx}`} className="list-row-card">
                      <div className="list-row-main">
                        <div className="btn-row">
                          <StatusBadge status={formatPhase6ActionPriority(rec.priority)} label={rec.priority} />
                          <strong>{rec.domain}</strong>
                        </div>
                        <span className="muted">{rec.action}</span>
                      </div>
                      <Link to={rec.route} className="btn btn-secondary btn-sm">
                        Open
                      </Link>
                    </div>
                  ))}
                </div>
              )}
            </section>
          )}

          <section className="card">
            <div className="card-header">
              <h2>
                <Activity size={18} /> Recent Personal Activity
              </h2>
              <Link to="/profile" className="text-link">
                Full activity log
              </Link>
            </div>
            {summary.recent_activity.length === 0 ? (
              <p className="muted">No recent activity recorded.</p>
            ) : (
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Action</th>
                      <th>Entity</th>
                      <th>Status</th>
                      <th>Timestamp</th>
                    </tr>
                  </thead>
                  <tbody>
                    {summary.recent_activity.map((item) => (
                      <tr key={item.id}>
                        <td>
                          <code>{item.action}</code>
                        </td>
                        <td>
                          {item.entity_type} {item.entity_id ? `#${item.entity_id}` : ''}
                        </td>
                        <td>
                          <StatusBadge status={item.status} />
                        </td>
                        <td className="muted-sm">{new Date(item.created_at).toLocaleString()}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
