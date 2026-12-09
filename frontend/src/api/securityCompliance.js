import apiClient from './client';

export const securityComplianceApi = {
  listConsents: () => apiClient.get('/security-compliance/consents'),
  grantConsent: (payload) => apiClient.post('/security-compliance/consents', payload),
  revokeConsent: (id) => apiClient.post(`/security-compliance/consents/${id}/revoke`),
  listApiKeys: () => apiClient.get('/security-compliance/api-keys'),
  issueApiKey: (payload) => apiClient.post('/security-compliance/api-keys', payload),
  revokeApiKey: (id) => apiClient.post(`/security-compliance/api-keys/${id}/revoke`),
};
