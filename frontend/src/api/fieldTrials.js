import apiClient from './client';

export const trialsApi = {
  listTrials: () => apiClient.get('/trials/'),
  createTrial: (payload) => apiClient.post('/trials/', payload),
  addObservations: (trialId, observations) => apiClient.post(`/trials/${trialId}/observations`, { observations }),
  runAnova: (trialId) => apiClient.post(`/trials/${trialId}/anova`),
};
