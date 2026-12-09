import apiClient from './client';

export const schemesAdvisoryApi = {
  getCatalog: (params = {}) => apiClient.get('/schemes-advisory/catalog', { params }),
  matchEligibility: (payload) => apiClient.post('/schemes-advisory/match', payload),
};
