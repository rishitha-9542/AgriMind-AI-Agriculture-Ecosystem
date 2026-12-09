import apiClient from './client';

export const assetAccountingApi = {
  listAssets: () => apiClient.get('/accounting/assets'),
  createAsset: (payload) => apiClient.post('/accounting/assets', payload),
  depreciateAsset: (id, payload = {}) => apiClient.post(`/accounting/assets/${id}/depreciate`, payload),
};
