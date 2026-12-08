import apiClient from './client';

export const weatherApi = {
  listObservations: (params = {}) => apiClient.get('/weather/observations', { params }).then((r) => r.data.data),
  logObservation: (payload) => apiClient.post('/weather/observations', payload).then((r) => r.data.data),
  syncFromIot: (farmId) => apiClient.post('/weather/sync-iot', { farm_id: Number(farmId) }).then((r) => r.data.data),
  getFarmSummary: (farmId, days = 14) =>
    apiClient.get(`/weather/farms/${farmId}/summary`, { params: { days } }).then((r) => r.data.data),
  listAdvisories: (params = {}) => apiClient.get('/weather/advisories', { params }).then((r) => r.data.data.items),
  createAdvisory: (payload) => apiClient.post('/weather/advisories', payload).then((r) => r.data.data),
  acknowledgeAdvisory: (id) => apiClient.post(`/weather/advisories/${id}/acknowledge`).then((r) => r.data.data),
  resolveAdvisory: (id) => apiClient.post(`/weather/advisories/${id}/resolve`).then((r) => r.data.data),
};
