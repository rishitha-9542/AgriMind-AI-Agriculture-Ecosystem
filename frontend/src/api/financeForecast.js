import apiClient from './client';

export const financeForecastApi = {
  listForecasts: (params = {}) => apiClient.get('/finance/forecasts', { params }).then((r) => r.data.data.items),
  generateForecast: (payload) => apiClient.post('/finance/forecasts/generate', payload).then((r) => r.data.data),
  getForecast: (id) => apiClient.get(`/finance/forecasts/${id}`).then((r) => r.data.data),
  runScenario: (forecastId, payload) =>
    apiClient.post(`/finance/forecasts/${forecastId}/scenarios`, payload).then((r) => r.data.data),
  deleteForecast: (id) => apiClient.delete(`/finance/forecasts/${id}`).then((r) => r.data.data),
  listPolicies: (params = {}) =>
    apiClient.get('/finance/insurance/policies', { params }).then((r) => r.data.data.items),
  createPolicy: (payload) => apiClient.post('/finance/insurance/policies', payload).then((r) => r.data.data),
  checkParametric: (policyId) =>
    apiClient.get(`/finance/insurance/policies/${policyId}/parametric-check`).then((r) => r.data.data),
  listClaims: (params = {}) => apiClient.get('/finance/insurance/claims', { params }).then((r) => r.data.data.items),
  fileClaim: (payload) => apiClient.post('/finance/insurance/claims', payload).then((r) => r.data.data),
  transitionClaim: (claimId, payload) =>
    apiClient.post(`/finance/insurance/claims/${claimId}/transition`, payload).then((r) => r.data.data),
  runFarmParametricAudit: (farmId, payload = {}) =>
    apiClient.post(`/finance/insurance/farms/${farmId}/parametric-audit`, payload).then((r) => r.data.data),
  listHedgePlans: (forecastId) =>
    apiClient.get(`/finance/forecasts/${forecastId}/hedge-plans`).then((r) => r.data.data.items),
  createHedgePlan: (forecastId, payload) =>
    apiClient.post(`/finance/forecasts/${forecastId}/hedge-plans`, payload).then((r) => r.data.data),
};
