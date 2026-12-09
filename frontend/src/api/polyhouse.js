import apiClient from './client';

export const polyhouseApi = {
  listBays: () => apiClient.get('/polyhouse/bays'),
  createBay: (payload) => apiClient.post('/polyhouse/bays', payload),
  listDoses: () => apiClient.get('/polyhouse/doses'),
  logDose: (payload) => apiClient.post('/polyhouse/doses', payload),
};
