import apiClient from './client';

export const diseaseIntelApi = {
  listOutbreaks: (params = {}) => apiClient.get('/ai/disease-intel/outbreaks', { params }).then((r) => r.data.data.items),
  createOutbreak: (payload) => apiClient.post('/ai/disease-intel/outbreaks', payload).then((r) => r.data.data),
  scanDistrictOutbreaks: (farmId) =>
    apiClient.post('/ai/disease-intel/outbreaks/scan', { farm_id: Number(farmId) }).then((r) => r.data.data),
  updateOutbreakStatus: (alertId, status) =>
    apiClient.post(`/ai/disease-intel/outbreaks/${alertId}/status`, { status }).then((r) => r.data.data),
  listProtocols: (params = {}) => apiClient.get('/ai/disease-intel/protocols', { params }).then((r) => r.data.data.items),
  generateProtocol: (payload) =>
    apiClient.post('/ai/disease-intel/protocols/generate', payload).then((r) => r.data.data),
  advanceStep: (protocolId) =>
    apiClient.post(`/ai/disease-intel/protocols/${protocolId}/advance-step`).then((r) => r.data.data),
};
