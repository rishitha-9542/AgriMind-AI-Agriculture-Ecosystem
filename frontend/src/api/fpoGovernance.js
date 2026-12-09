import apiClient from './client';

export const fpoApi = {
  listFpos: () => apiClient.get('/fpo/organizations'),
  createFpo: (payload) => apiClient.post('/fpo/organizations', payload),
  listMembers: (fpoId) => apiClient.get(`/fpo/organizations/${fpoId}/members`),
  allotShares: (fpoId, payload) => apiClient.post(`/fpo/organizations/${fpoId}/members`, payload),
  listDividends: (fpoId) => apiClient.get(`/fpo/organizations/${fpoId}/dividends`),
  declareDividend: (fpoId, payload) => apiClient.post(`/fpo/organizations/${fpoId}/dividends`, payload),
  listResolutions: (fpoId) => apiClient.get(`/fpo/organizations/${fpoId}/resolutions`),
  createResolution: (fpoId, payload) => apiClient.post(`/fpo/organizations/${fpoId}/resolutions`, payload),
  castVote: (resId, choice) => apiClient.post(`/fpo/resolutions/${resId}/vote`, { choice }),
};
