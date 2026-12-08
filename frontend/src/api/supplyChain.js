import apiClient from './client';

export const supplyChainApi = {
  listLots: (params = {}) => apiClient.get('/marketplace/storage-lots', { params }).then((r) => r.data.data.items),
  createLot: (payload) => apiClient.post('/marketplace/storage-lots', payload).then((r) => r.data.data),
  addTraceEvent: (lotId, payload) =>
    apiClient.post(`/marketplace/storage-lots/${lotId}/events`, payload).then((r) => r.data.data),
  verifyPassport: (batchCode) =>
    apiClient.get(`/marketplace/traceability/passport/${encodeURIComponent(batchCode)}`).then((r) => r.data.data),
  listContracts: (params = {}) => apiClient.get('/marketplace/contracts', { params }).then((r) => r.data.data.items),
  createContract: (payload) => apiClient.post('/marketplace/contracts', payload).then((r) => r.data.data),
  acceptContract: (contractId, farmId) =>
    apiClient.post(`/marketplace/contracts/${contractId}/accept`, { farm_id: Number(farmId) }).then((r) => r.data.data),
  fulfillContract: (contractId, deliveredQtyKg) =>
    apiClient
      .post(`/marketplace/contracts/${contractId}/fulfill`, { delivered_quantity_kg: Number(deliveredQtyKg) })
      .then((r) => r.data.data),
  listPools: (params = {}) => apiClient.get('/marketplace/pools', { params }).then((r) => r.data.data.items),
  createPool: (payload) => apiClient.post('/marketplace/pools', payload).then((r) => r.data.data),
  pledgePool: (poolId, farmId, qtyKg) =>
    apiClient
      .post(`/marketplace/pools/${poolId}/pledge`, { farm_id: Number(farmId), quantity_kg: Number(qtyKg) })
      .then((r) => r.data.data),
  listBenchmarks: (params = {}) =>
    apiClient.get('/marketplace/mandi-benchmarks', { params }).then((r) => r.data.data.items),
  addBenchmark: (payload) => apiClient.post('/marketplace/mandi-benchmarks', payload).then((r) => r.data.data),
  getMandiVolatility: (cropName) =>
    apiClient.get('/marketplace/mandi/volatility', { params: { crop_name: cropName } }).then((r) => r.data.data),
  listPoolSettlements: (poolId) =>
    apiClient
      .get('/marketplace/pools/settlements', { params: poolId ? { pool_id: poolId } : {} })
      .then((r) => r.data.data.items),
  settlePool: (poolId, payload) =>
    apiClient.post(`/marketplace/pools/${poolId}/settle`, payload).then((r) => r.data.data),
};
