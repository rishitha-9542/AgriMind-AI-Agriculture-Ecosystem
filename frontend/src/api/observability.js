import apiClient from './client';

export const observabilityApi = {
  getOpenApi: () => apiClient.get('/observability/openapi.json'),
  getQueryProfile: () => apiClient.get('/observability/query-profile'),
  getAuditMerkle: (limit = 200) => apiClient.get('/observability/audit-merkle', { params: { limit } }),
};
