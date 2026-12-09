import apiClient from './client';

export const livestockApi = {
  listHerds: (params = {}) => apiClient.get('/livestock/herds', { params }),
  createHerd: (payload) => apiClient.post('/livestock/herds', payload),
  listMilkLogs: (params = {}) => apiClient.get('/livestock/milk-logs', { params }),
  logMilk: (payload) => apiClient.post('/livestock/milk-logs', payload),
  listVetEvents: (params = {}) => apiClient.get('/livestock/vet-events', { params }),
  logVetEvent: (payload) => apiClient.post('/livestock/vet-events', payload),
  listRations: (params = {}) => apiClient.get('/livestock/rations', { params }),
  computeRation: (payload) => apiClient.post('/livestock/rations', payload),
};
