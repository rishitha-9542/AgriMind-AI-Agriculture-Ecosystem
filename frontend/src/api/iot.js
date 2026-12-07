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
};
