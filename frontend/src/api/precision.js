import apiClient from './client';

export const precisionApi = {
  listZones: (params = {}) => apiClient.get('/precision/zones', { params }).then((r) => r.data.data.items),
  createZone: (payload) => apiClient.post('/precision/zones', payload).then((r) => r.data.data),
  deleteZone: (id) => apiClient.delete(`/precision/zones/${id}`).then((r) => r.data.data),
  listPrescriptions: (params = {}) =>
    apiClient.get('/precision/prescriptions', { params }).then((r) => r.data.data.items),
  generateVra: (plotId) => apiClient.post(`/precision/plots/${plotId}/vra/generate`).then((r) => r.data.data),
  transitionPrescription: (id, status) =>
    apiClient.post(`/precision/prescriptions/${id}/transition`, { status }).then((r) => r.data.data),
  getPlotGeojson: (plotId) => apiClient.get(`/precision/plots/${plotId}/geojson`).then((r) => r.data.data),
};
