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
    listCalibrations: vi.fn(),
    recordCalibration: vi.fn(),
  },
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({ loading: false, hasPermission: () => true }),
}));

describe('Phase 7B IoT Probe Calibration UI', () => {
  it('renders calibration history and applies new probe calibration', async () => {
    const user = userEvent.setup();
    apiClient.get.mockResolvedValue({ data: { data: { items: [{ id: 1, name: 'Lab Farm' }] } } });
    iotApi.listDevices.mockResolvedValue({
      items: [{ id: 5, device_uid: 'CAL-05', name: 'Probe 5', status: 'online', calibration_offset: 1.5 }],
      pagination: { total: 1 },
    });
    iotApi.listReadings.mockResolvedValue({ items: [], pagination: { total: 0 } });
    iotApi.listRules.mockResolvedValue([]);
    iotApi.listAutomations.mockResolvedValue([]);
    iotApi.listAutomationExecutions.mockResolvedValue({ items: [] });
    iotApi.getAutomationSummary.mockResolvedValue({});
    iotApi.getDeviceAnalytics.mockResolvedValue({ series: [], sample_count: 0, anomaly_rate_pct: 0 });
    iotApi.listCalibrations.mockResolvedValue([
      { id: 1, computed_offset: 1.5, reference_reading: 44, measured_reading: 42.5 },
    ]);
    iotApi.recordCalibration.mockResolvedValue({ id: 2, computed_offset: 2.5 });

    render(
      <MemoryRouter>
        <IotTelemetryPage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByText(/Probe Calibration & Offset Log/i)).toBeInTheDocument());
    expect(screen.getByText(/Offset 1.5/i)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /Apply Calibration/i }));
    await waitFor(() => expect(iotApi.recordCalibration).toHaveBeenCalledWith(5, expect.any(Object)));
  });
});
