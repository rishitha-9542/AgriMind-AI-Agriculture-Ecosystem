import { useCallback, useEffect, useState } from 'react';
import { BarChart3, Download, RefreshCw, TrendingUp } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { ErrorAlert, LoadingState, StatCard } from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

export default function AnalyticsPage() {
  const { loading: authLoading } = useAuth();
  const [overview, setOverview] = useState(null);
  const [farmRows, setFarmRows] = useState([]);
  const [trends, setTrends] = useState([]);
  const [benchmarks, setBenchmarks] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [ovRes, perfRes, trRes, bnRes] = await Promise.all([
        apiClient.get('/analytics/overview'),
        apiClient.get('/analytics/farm-performance'),
        apiClient.get('/analytics/trends').catch(() => ({ data: { data: [] } })),
        apiClient.get('/analytics/benchmarks').catch(() => ({ data: { data: null } })),
      ]);
      setOverview(ovRes.data.data);
      setFarmRows(perfRes.data.data || []);
      setTrends(trRes.data.data || []);
      setBenchmarks(bnRes.data.data || null);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load advanced ecosystem analytics.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!authLoading) loadAnalytics();
  }, [authLoading, loadAnalytics]);

  const handleDownloadCsv = async () => {
    try {
      const res = await apiClient.get('/analytics/export.csv', { responseType: 'blob' });
      const blob = new Blob([res.data], { type: 'text/csv;charset=utf-8;' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'agrimind_farm_performance.csv';
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(extractErrorMessage(err, 'CSV export failed.'));
    }
  };

  if (loading || authLoading) return <LoadingState message="Aggregating cross-module analytics..." />;

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Advanced Ecosystem Analytics</h1>
          <p className="muted">
            Unified telemetry across AI advisories, soil &amp; water, inventory, rentals, marketplace, finance, and logistics.
          </p>
        </div>
        <div className="header-actions">
          <button type="button" className="btn btn-secondary" onClick={loadAnalytics}>
            <RefreshCw size={16} />
            <span>Refresh</span>
          </button>
          <button type="button" className="btn btn-primary" onClick={handleDownloadCsv}>
            <Download size={16} />
            <span>Export Performance CSV</span>
          </button>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />

      {overview && (
        <>
          <div className="stats-grid" style={{ marginBottom: '1.25rem' }}>
            <StatCard
              title="Net Farm Profit"
              value={`INR ${overview.finance.net_profit}`}
              subtitle={`ROI: ${overview.finance.roi_pct}%`}
              icon={TrendingUp}
            />
            <StatCard
              title="Marketplace Volume"
              value={`INR ${overview.marketplace.gross_sales}`}
              subtitle={`${overview.marketplace.orders_count} orders • Settled INR ${overview.marketplace.settled_farmer_payouts}`}
              icon={BarChart3}
            />
            <StatCard
              title="Logistics On-Time"
              value={`${overview.logistics.on_time_rate_pct}%`}
              subtitle={`${overview.logistics.delivered_shipments}/${overview.logistics.shipments_total} delivered`}
              icon={BarChart3}
            />
            <StatCard
              title="AI & Soil Readiness"
              value={`${overview.soil_and_irrigation.optimal_soil_pct}% Optimal Soil`}
              subtitle={`${overview.ai_insights.crop_recommendations_count} crop recs • ${overview.ai_insights.disease_detections_count} disease scans`}
              icon={BarChart3}
            />
          </div>

          <div className="grid-two" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '1rem', marginBottom: '1.25rem' }}>
            <section className="card">
              <h3>Resources &amp; Agronomy</h3>
              <ul className="compact-list">
                <li><span>Farms / Plots</span><strong>{overview.farms.total_farms} farms ({overview.farms.total_plots} plots, {overview.farms.total_acreage} ac)</strong></li>
                <li><span>Soil Tests</span><strong>{overview.soil_and_irrigation.soil_tests_count} ({overview.soil_and_irrigation.optimal_soil_pct}% optimal)</strong></li>
                <li><span>Water Logged</span><strong>{overview.soil_and_irrigation.total_water_liters} L ({overview.soil_and_irrigation.active_irrigation_schedules} schedules)</strong></li>
                <li><span>Input Inventory Value</span><strong>INR {overview.inventory.total_stock_value} ({overview.inventory.low_or_expired_alerts} alerts)</strong></li>
              </ul>
            </section>
            <section className="card">
              <h3>Commerce, Subsidies &amp; Community</h3>
              <ul className="compact-list">
                <li><span>Equipment Rentals</span><strong>{overview.equipment.rental_bookings_count} bookings (INR {overview.equipment.rental_revenue_settled})</strong></li>
                <li><span>Govt Subsidies Disbursed</span><strong>INR {overview.schemes.disbursed_subsidies_amount} ({overview.schemes.approved_or_disbursed_count} approved)</strong></li>
                <li><span>Expert Consultations</span><strong>{overview.community_and_advisory.consultations_resolved} / {overview.community_and_advisory.consultations_total} resolved</strong></li>
                <li><span>Community Knowledge</span><strong>{overview.community_and_advisory.community_posts} posts ({overview.community_and_advisory.community_resolved_posts} solved)</strong></li>
              </ul>
            </section>
          </div>
        </>
      )}

      <section className="card">
        <h3>Per-Farm Cross-Module Performance</h3>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Farm</th>
                <th>District</th>
                <th>Acreage</th>
                <th>Soil Tests</th>
                <th>Water (L)</th>
                <th>Income</th>
                <th>Expense</th>
                <th>Net Profit</th>
                <th>ROI</th>
                <th>Shipments</th>
              </tr>
            </thead>
            <tbody>
              {farmRows.map((row) => (
                <tr key={row.farm_id}>
                  <td>{row.farm_name}</td>
                  <td>{row.district}</td>
                  <td>{row.acreage} ac</td>
                  <td>{row.soil_tests_count}</td>
                  <td>{row.water_liters}</td>
                  <td>INR {row.income}</td>
                  <td>INR {row.expense}</td>
                  <td>INR {row.net_profit}</td>
                  <td>{row.roi_pct}%</td>
                  <td>{row.shipments_count}</td>
                </tr>
              ))}
              {farmRows.length === 0 && (
                <tr>
                  <td colSpan={10} className="muted">No scoped farms available for analytics breakdown.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      {benchmarks && (
        <section className="card" style={{ marginTop: '1rem' }}>
          <h3>Ecosystem Benchmarks</h3>
          <p>
            Average Farm ROI: <strong>{benchmarks.avg_roi_pct}%</strong> across {benchmarks.farms_evaluated} farm(s)
            {benchmarks.top_profit_farm ? ` • Top Profit Farm: ${benchmarks.top_profit_farm.farm_name} (INR ${benchmarks.top_profit_farm.net_profit})` : ''}
          </p>
        </section>
      )}

      {trends.length > 0 && (
        <section className="card" style={{ marginTop: '1rem' }}>
          <h3>Monthly Cashflow &amp; Logistics Trends</h3>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Month</th>
                  <th>Income</th>
                  <th>Expense</th>
                  <th>Net Profit</th>
                  <th>Marketplace Volume</th>
                  <th>Shipments</th>
                </tr>
              </thead>
              <tbody>
                {trends.map((t) => (
                  <tr key={t.month}>
                    <td>{t.month}</td>
                    <td>INR {t.income}</td>
                    <td>INR {t.expense}</td>
                    <td>INR {t.net_profit}</td>
                    <td>INR {t.marketplace_sales}</td>
                    <td>{t.shipments_count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
