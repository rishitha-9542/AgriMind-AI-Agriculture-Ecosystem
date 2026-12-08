import apiClient from './client';

export const aiRotationApi = {
  recommendSequence: (plotId) =>
    apiClient.post('/ai/rotation/recommend-sequence', { plot_id: Number(plotId) }).then((r) => r.data.data),
  listPlans: (params = {}) => apiClient.get('/ai/rotation/plans', { params }).then((r) => r.data.data.items),
  createPlan: (payload) => apiClient.post('/ai/rotation/plans', payload).then((r) => r.data.data),
  activatePlan: (planId, applyFirstCrop = true) =>
    apiClient
      .post(`/ai/rotation/plans/${planId}/activate`, { apply_first_crop: applyFirstCrop })
      .then((r) => r.data.data),
  simulateYield: (payload) => apiClient.post('/ai/rotation/simulate-yield', payload).then((r) => r.data.data),
};
