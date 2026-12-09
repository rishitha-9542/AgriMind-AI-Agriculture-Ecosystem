import apiClient from './client';

export const microbiomeApi = {
  listAssays: () => apiClient.get('/microbiome/assays'),
  createAssay: (payload) => apiClient.post('/microbiome/assays', payload),
  listInoculations: () => apiClient.get('/microbiome/inoculations'),
  createInoculation: (payload) => apiClient.post('/microbiome/inoculations', payload),
  listCompost: () => apiClient.get('/microbiome/compost-batches'),
  createCompost: (payload) => apiClient.post('/microbiome/compost-batches', payload),
};
