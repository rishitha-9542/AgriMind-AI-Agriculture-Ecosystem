import apiClient from './client';

export const exportComplianceApi = {
  listPhiRules: () => apiClient.get('/export-compliance/phi-rules'),
  createPhiRule: (payload) => apiClient.post('/export-compliance/phi-rules', payload),
  listMrlTests: () => apiClient.get('/export-compliance/mrl-tests'),
  submitMrlTest: (payload) => apiClient.post('/export-compliance/mrl-tests', payload),
  listCertificates: () => apiClient.get('/export-compliance/certificates'),
  issueCertificate: (payload) => apiClient.post('/export-compliance/certificates', payload),
};
