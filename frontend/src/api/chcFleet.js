import apiClient from './client';

export const chcFleetApi = {
  listCenters: () => apiClient.get('/chc/centers'),
  createCenter: (payload) => apiClient.post('/chc/centers', payload),
  listDispatches: () => apiClient.get('/chc/dispatches'),
  createDispatch: (payload) => apiClient.post('/chc/dispatches', payload),
  completeDispatch: (id) => apiClient.post(`/chc/dispatches/${id}/complete`),
};
