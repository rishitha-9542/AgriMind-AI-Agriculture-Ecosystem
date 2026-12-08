import apiClient from './client';

export const precisionApi = {
  listZones: (params = {}) => apiClient.get('/precision/zones', { params }).then((r) => r.data.data.items),
  createZone: (payload) => apiClient.post('/precision/zones', payload).then((r) => r.data.data),
  deleteZone: (id) => apiClient.delete(`/precision/zones/${id}`).then((r) => r.data.data),
  listPrescriptions: (params = {}) =>
    apiClient.get('/precision/prescriptions', { params }).then((r) => r.data.data.items),
  generateVra: (plotId) => apiClient.post(`/precision/plots/${plotId}/vra/generate`).then((r) => r.data.data),
  transitionPrescription: (id, status) =>
    apiClient.post(`/precision/prescriptions/${id}/transition`, { status }).then((r) => r.data.data),
  getPlotGeojson: (plotId) => apiClient.get(`/precision/plots/${plotId}/geojson`).then((r) => r.data.data),
  listMissions: (params = {}) =>
    apiClient.get('/precision/scouting/missions', { params }).then((r) => r.data.data.items),
  createMission: (payload) => apiClient.post('/precision/scouting/missions', payload).then((r) => r.data.data),
  addObservation: (missionId, payload) =>
    apiClient.post(`/precision/scouting/missions/${missionId}/observations`, payload).then((r) => r.data.data),
  submitMission: (missionId, findingsSummary = '') =>
    apiClient
      .post(`/precision/scouting/missions/${missionId}/submit`, { findings_summary: findingsSummary })
      .then((r) => r.data.data),
  signoffMission: (missionId, findingsSummary = '') =>
    apiClient
      .post(`/precision/scouting/missions/${missionId}/signoff`, { findings_summary: findingsSummary })
      .then((r) => r.data.data),
  getScoutingAnalytics: (params = {}) =>
    apiClient.get('/precision/scouting/analytics', { params }).then((r) => r.data.data),
  logApplication: (rxId, payload) =>
    apiClient.post(`/precision/prescriptions/${rxId}/applications`, payload).then((r) => r.data.data),
  listApplications: (params = {}) =>
    apiClient.get('/precision/applications', { params }).then((r) => r.data.data.items),
};
