import apiClient from './client';

export const remoteSensingApi = {
  listPasses: (params = {}) => apiClient.get('/remote-sensing/passes', { params }),
  createPass: (payload) => apiClient.post('/remote-sensing/passes', payload),
  listIndices: (params = {}) => apiClient.get('/remote-sensing/indices', { params }),
  ingestSpectral: (payload) => apiClient.post('/remote-sensing/indices/ingest', payload),
  getPhenology: (plotId) => apiClient.get(`/remote-sensing/plots/${plotId}/phenology`),
  listDroneFlights: (params = {}) => apiClient.get('/remote-sensing/drone-flights', { params }),
  createDroneFlight: (payload) => apiClient.post('/remote-sensing/drone-flights', payload),
  transitionDroneFlight: (flightId, status) =>
    apiClient.post(`/remote-sensing/drone-flights/${flightId}/transition`, { status }),
};
