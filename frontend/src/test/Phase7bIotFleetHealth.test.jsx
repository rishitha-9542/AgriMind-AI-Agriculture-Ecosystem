import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import IotTelemetryPage from '../pages/iot/IotTelemetryPage';
import apiClient from '../api/client';
import { iotApi } from '../api/iot';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../api/iot', () => ({
  iotApi: {
    listDevices: vi.fn(),
    listReadings: vi.fn(),
    listRules: vi.fn(),
    listAutomations: vi.fn(),
    listAutomationExecutions: vi.fn(),
    getAutomationSummary: vi.fn(),
    getDeviceAnalytics: vi.fn(),
    getFleetHealth: vi.fn(),
    runHeartbeatSweep: vi.fn(),
  },
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({ loading: false, hasPermission: () => true }),
}));

describe('Phase 7B IoT Fleet Health & Heartbeat UI', () => {
  it('displays fleet health bar and triggers heartbeat sweep', async () => {
    const user = userEvent.setup();
    apiClient.get.mockResolvedValue({ data: { data: { items: [{ id: 1, name: 'Sensor Farm' }] } } });
    iotApi.listDevices.mockResolvedValue({ items: [{ id: 2, device_uid: 'UID-1', name: 'Node 1', status: 'online', battery_pct: 80 }], pagination: { total: 1 } });
    iotApi.listReadings.mockResolvedValue({ items: [], pagination: { total: 0 } });
    iotApi.listRules.mockResolvedValue([]);
    iotApi.listAutomations.mockResolvedValue([]);
    iotApi.listAutomationExecutions.mockResolvedValue({ items: [] });
    iotApi.getAutomationSummary.mockResolvedValue({});
    iotApi.getDeviceAnalytics.mockResolvedValue({ series: [] });
    iotApi.getFleetHealth.mockResolvedValue({
      total_devices: 1,
      online_count: 1,
      offline_count: 0,
      stale_online_count: 1,
      low_battery_count: 0,
      weak_signal_count: 1,
      avg_battery_pct: 80,
    });
    iotApi.runHeartbeatSweep.mockResolvedValue({ checked_count: 1, marked_offline_count: 1, offline_device_uids: ['UID-1'] });

    render(
      <MemoryRouter>
        <IotTelemetryPage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByText(/Fleet Health Diagnostic:/i)).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: /Run Heartbeat Sweep/i }));
    await waitFor(() => expect(iotApi.runHeartbeatSweep).toHaveBeenCalled());
  });
});
