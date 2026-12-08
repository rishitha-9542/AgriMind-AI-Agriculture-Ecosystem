import apiClient from './client';

export const financeForecastApi = {
  listForecasts: (params = {}) => apiClient.get('/finance/forecasts', { params }).then((r) => r.data.data.items),
  generateForecast: (payload) => apiClient.post('/finance/forecasts/generate', payload).then((r) => r.data.data),
  getForecast: (id) => apiClient.get(`/finance/forecasts/${id}`).then((r) => r.data.data),
  runScenario: (forecastId, payload) =>
    apiClient.post(`/finance/forecasts/${forecastId}/scenarios`, payload).then((r) => r.data.data),
  deleteForecast: (id) => apiClient.delete(`/finance/forecasts/${id}`).then((r) => r.data.data),
};
