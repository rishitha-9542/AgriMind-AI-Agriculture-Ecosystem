import apiClient from './client';

export const watershedApi = {
  listStructures: () => apiClient.get('/watershed/structures'),
  createStructure: (payload) => apiClient.post('/watershed/structures', payload),
  harvestRunoff: (id, rainfallMm) => apiClient.post(`/watershed/structures/${id}/harvest-runoff`, { rainfall_mm: rainfallMm }),
  listAgroforestry: () => apiClient.get('/watershed/agroforestry'),
  createTreeStand: (payload) => apiClient.post('/watershed/agroforestry', payload),
};
