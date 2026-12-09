import apiClient from './client';

export const knowledgeHubApi = {
  listCrops: (params = {}) => apiClient.get('/knowledge/crops', { params }),
  scoreCropMatrix: (payload) => apiClient.post('/knowledge/crops/suitability-matrix', payload),
  listCropIpm: (cropKey) => apiClient.get(`/knowledge/ipm/${cropKey}`),
  listCommodities: () => apiClient.get('/knowledge/commodities'),
  gradeCommodity: (payload) => apiClient.post('/knowledge/commodities/grade', payload),
  listAgroZones: (state = '') => apiClient.get('/knowledge/agro-zones', { params: { state } }),
  listEquipmentSpecs: () => apiClient.get('/knowledge/equipment-specs'),
  computeEquipmentTco: (payload) => apiClient.post('/knowledge/equipment-tco', payload),
};
