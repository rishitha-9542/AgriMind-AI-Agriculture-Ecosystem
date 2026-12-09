import apiClient from './client';

export const workforceApi = {
  listWorkers: () => apiClient.get('/workforce/workers'),
  createWorker: (payload) => apiClient.post('/workforce/workers', payload),
  listAttendance: () => apiClient.get('/workforce/attendance'),
  logAttendance: (payload) => apiClient.post('/workforce/attendance', payload),
  listPayrolls: () => apiClient.get('/workforce/payrolls'),
  runPayroll: (payload) => apiClient.post('/workforce/payrolls', payload),
};
