import apiClient from './client';

export const agronomyRxApi = {
  listNutrients: (params = {}) => apiClient.get('/agronomy-rx/nutrients', { params }),
  generateNutrientBlend: (payload) => apiClient.post('/agronomy-rx/nutrients', payload),
  listPestIpm: () => apiClient.get('/agronomy-rx/pest-ipm'),
  evaluatePestIpm: (payload) => apiClient.post('/agronomy-rx/pest-ipm', payload),
  listSeedCerts: () => apiClient.get('/agronomy-rx/seed-certifications'),
  certifySeedLot: (payload) => apiClient.post('/agronomy-rx/seed-certifications', payload),
};
