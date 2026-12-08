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
  listPlaybooks: () => apiClient.get('/weather/resilience/playbooks').then((r) => r.data.data.items),
  listAssessments: (params = {}) =>
    apiClient.get('/weather/resilience/assessments', { params }).then((r) => r.data.data.items),
  evaluateResilience: (payload) =>
    apiClient.post('/weather/resilience/assessments/evaluate', payload).then((r) => r.data.data),
  listPlans: (params = {}) => apiClient.get('/weather/resilience/plans', { params }).then((r) => r.data.data.items),
  createPlan: (payload) => apiClient.post('/weather/resilience/plans', payload).then((r) => r.data.data),
  transitionPlan: (id, payload) =>
    apiClient.post(`/weather/resilience/plans/${id}/transition`, payload).then((r) => r.data.data),
  scanExtremes: (farmId) =>
    apiClient.post(`/weather/farms/${farmId}/extremes-scan`, {}).then((r) => r.data.data),
  listExtremes: (farmId) =>
    apiClient.get(`/weather/farms/${farmId}/extremes`).then((r) => r.data.data.items),
  resolveExtreme: (eventId) =>
    apiClient.post(`/weather/extremes/${eventId}/resolve`, {}).then((r) => r.data.data),
};
