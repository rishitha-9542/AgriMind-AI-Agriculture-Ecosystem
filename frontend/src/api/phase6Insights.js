import apiClient from './client';

export const phase6InsightsApi = {
  async fetchExecutivePulse() {
    const res = await apiClient.get('/dashboard/executive-pulse');
    return res.data?.data || {};
  },
  async fetchExecutiveInsights() {
    const res = await apiClient.get('/dashboard/executive-insights');
    return res.data?.data || {};
  },
  async fetchUnreadNotificationSummary() {
    const res = await apiClient.get('/notifications/unread-summary');
    return res.data?.data || { unread_count: 0 };
  },
  async fetchOperationsSummary() {
    const res = await apiClient.get('/operations/summary');
    return res.data?.data || {};
  },
  async fetchCarbonScorecard(farmId) {
    const res = await apiClient.get(`/sustainability/carbon/scorecard/${farmId}`);
    return res.data?.data || {};
  },
};

export function formatPhase6ActionPriority(priority) {
  if (priority === 'high') return 'critical';
  if (priority === 'medium') return 'warning';
  return 'optimal';
}

export function buildExecutivePulseCsv(kpis, insights) {
  const rows = [
    ['Metric', 'Value'],
    ['IoT Devices Total', kpis?.iot_devices_total ?? 0],
    ['IoT Online Count', kpis?.iot_online_count ?? 0],
    ['Active Weather Advisories', kpis?.active_weather_advisories ?? 0],
    ['Active Outbreak Alerts', kpis?.active_outbreak_alerts ?? 0],
    ['Crop Rotation Plans', kpis?.crop_rotation_plans ?? 0],
    ['VRA Prescriptions', kpis?.vra_prescriptions ?? 0],
    ['Scouting Missions', kpis?.scouting_missions ?? 0],
    ['Active Insurance Policies', kpis?.active_insurance_policies ?? 0],
    ['Storage Lots Total', kpis?.storage_lots_total ?? 0],
    ['Open Forward Contracts', kpis?.open_forward_contracts ?? 0],
    ['Net Carbon Sequestered (tCO2e)', kpis?.carbon_net_tco2e ?? 0],
    ['Open Field Work Orders', kpis?.open_field_tasks ?? 0],
    ['Quality Assay Pass Rate (%)', kpis?.quality_pass_rate_pct ?? 100],
    ['Avg Milling Recovery (%)', insights?.avg_milling_recovery_pct ?? 0],
    ['Total Water Applied (L)', insights?.water_applied_liters_total ?? 0],
    ['Telemetry Anomalies Total', insights?.telemetry_anomalies_total ?? 0],
  ];
  return rows.map((r) => r.map((v) => `"${String(v).replace(/"/g, '""')}"`).join(',')).join('\n');
}
