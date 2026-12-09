import apiClient from './client';

export const apicultureApi = {
  listColonies: () => apiClient.get('/apiculture/colonies'),
  createColony: (payload) => apiClient.post('/apiculture/colonies', payload),
  listPollination: () => apiClient.get('/apiculture/pollination'),
  createPollination: (payload) => apiClient.post('/apiculture/pollination', payload),
  listHoneyLots: () => apiClient.get('/apiculture/honey-lots'),
  createHoneyLot: (payload) => apiClient.post('/apiculture/honey-lots', payload),
};
