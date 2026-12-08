import apiClient from './client';

export const supplyChainApi = {
  listLots: (params = {}) => apiClient.get('/marketplace/storage-lots', { params }).then((r) => r.data.data.items),
  createLot: (payload) => apiClient.post('/marketplace/storage-lots', payload).then((r) => r.data.data),
  addTraceEvent: (lotId, payload) =>
    apiClient.post(`/marketplace/storage-lots/${lotId}/events`, payload).then((r) => r.data.data),
  verifyPassport: (batchCode) =>
    apiClient.get(`/marketplace/traceability/passport/${encodeURIComponent(batchCode)}`).then((r) => r.data.data),
};
