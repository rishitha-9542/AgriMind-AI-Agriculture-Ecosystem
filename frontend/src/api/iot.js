import apiClient from './client';

export const iotApi = {
  listDevices: (params = {}) => apiClient.get('/iot/devices', { params }).then((r) => r.data.data),
  registerDevice: (payload) => apiClient.post('/iot/devices', payload).then((r) => r.data.data),
  updateDevice: (deviceId, payload) => apiClient.patch(`/iot/devices/${deviceId}`, payload).then((r) => r.data.data),
  rotateKey: (deviceId) => apiClient.post(`/iot/devices/${deviceId}/rotate-key`).then((r) => r.data.data),
  getDeviceAnalytics: (deviceId, limit = 30) =>
    apiClient.get(`/iot/devices/${deviceId}/analytics`, { params: { limit } }).then((r) => r.data.data),
  ingestTelemetry: (payload) => apiClient.post('/iot/telemetry', payload).then((r) => r.data.data),
  listReadings: (params = {}) => apiClient.get('/iot/readings', { params }).then((r) => r.data.data),
  listRules: (params = {}) => apiClient.get('/iot/rules', { params }).then((r) => r.data.data.items),
  createRule: (payload) => apiClient.post('/iot/rules', payload).then((r) => r.data.data),
  deleteRule: (ruleId) => apiClient.delete(`/iot/rules/${ruleId}`).then((r) => r.data.data),
  exportCsv: (params = {}) => apiClient.get('/iot/readings/export.csv', { params, responseType: 'blob' }),
  listAutomations: (params = {}) => apiClient.get('/iot/automations', { params }).then((r) => r.data.data.items),
  createAutomation: (payload) => apiClient.post('/iot/automations', payload).then((r) => r.data.data),
  updateAutomation: (triggerId, payload) =>
    apiClient.patch(`/iot/automations/${triggerId}`, payload).then((r) => r.data.data),
  simulateAutomation: (triggerId) =>
    apiClient.post(`/iot/automations/${triggerId}/simulate`).then((r) => r.data.data),
  listAutomationExecutions: (params = {}) =>
    apiClient.get('/iot/automations/executions', { params }).then((r) => r.data.data),
  getAutomationSummary: (params = {}) =>
    apiClient.get('/iot/automations/summary', { params }).then((r) => r.data.data),
  getFleetHealth: (params = {}) =>
    apiClient.get('/iot/devices/fleet-health', { params }).then((r) => r.data.data),
  runHeartbeatSweep: (payload = {}) =>
    apiClient.post('/iot/devices/heartbeat-sweep', payload).then((r) => r.data.data),
  ingestBatch: (payload) =>
    apiClient.post('/iot/telemetry/batch', payload).then((r) => r.data.data),
  listCalibrations: (deviceId) =>
    apiClient.get(`/iot/devices/${deviceId}/calibrations`).then((r) => r.data.data.items),
  recordCalibration: (deviceId, payload) =>
    apiClient.post(`/iot/devices/${deviceId}/calibrations`, payload).then((r) => r.data.data),
  listRuleAlerts: (params = {}) =>
    apiClient.get('/iot/rule-alerts', { params }).then((r) => r.data.data.items),
  updateRuleAlertStatus: (alertId, status) =>
    apiClient.post(`/iot/rule-alerts/${alertId}/status`, { status }).then((r) => r.data.data),
  listGatewaySyncs: (params = {}) =>
    apiClient.get('/iot/gateways/sync', { params }).then((r) => r.data.data.items),
  syncGatewayBatch: (payload) =>
    apiClient.post('/iot/gateways/sync', payload).then((r) => r.data.data),
};
