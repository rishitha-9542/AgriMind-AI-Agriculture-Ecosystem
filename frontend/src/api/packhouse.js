import apiClient from './client';

export const packhouseApi = {
  listFacilities: () => apiClient.get('/packhouse/facilities'),
  createFacility: (payload) => apiClient.post('/packhouse/facilities', payload),
  listBatches: (params = {}) => apiClient.get('/packhouse/batches', { params }),
  createBatch: (payload) => apiClient.post('/packhouse/batches', payload),
  ingestTelemetry: (payload) => apiClient.post('/packhouse/telemetry', payload),
  dispatchBatch: (batchId, payload) => apiClient.post(`/packhouse/batches/${batchId}/dispatch`, payload),
  listManifests: () => apiClient.get('/packhouse/manifests'),
};
