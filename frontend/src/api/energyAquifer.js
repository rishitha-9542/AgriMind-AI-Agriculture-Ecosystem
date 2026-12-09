import apiClient from './client';

export const energyAquiferApi = {
  listArrays: () => apiClient.get('/energy/arrays'),
  createArray: (payload) => apiClient.post('/energy/arrays', payload),
  listAquiferLogs: () => apiClient.get('/energy/aquifer-logs'),
  logAquifer: (payload) => apiClient.post('/energy/aquifer-logs', payload),
  listNetMetering: () => apiClient.get('/energy/net-metering'),
  logNetMetering: (payload) => apiClient.post('/energy/net-metering', payload),
};
