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
    listRuleAlerts: vi.fn(),
    updateRuleAlertStatus: vi.fn(),
  },
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({ loading: false, hasPermission: () => true }),
}));

describe('Phase 7B IoT Rule Alert Incidents UI', () => {
  it('opens Alert Rules tab, lists triggered incident, and resolves it', async () => {
    const user = userEvent.setup();
    apiClient.get.mockResolvedValue({ data: { data: { items: [{ id: 1, name: 'Alert Farm' }] } } });
    iotApi.listDevices.mockResolvedValue({ items: [], pagination: { total: 0 } });
    iotApi.listReadings.mockResolvedValue({ items: [], pagination: { total: 0 } });
    iotApi.listRules.mockResolvedValue([]);
    iotApi.listAutomations.mockResolvedValue([]);
    iotApi.listAutomationExecutions.mockResolvedValue({ items: [] });
    iotApi.getAutomationSummary.mockResolvedValue({});
    iotApi.listRuleAlerts.mockResolvedValue([
      {
        id: 19,
        rule_name: 'Dry Soil Threshold',
        metric_key: 'soil_moisture_pct',
        severity: 'critical',
        status: 'open',
        message: 'Node A: soil_moisture_pct=18.2',
      },
    ]);
    iotApi.updateRuleAlertStatus.mockResolvedValue({ id: 19, status: 'resolved' });

    render(
      <MemoryRouter>
        <IotTelemetryPage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByRole('button', { name: /Alert Rules/i })).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: /Alert Rules/i }));

    expect(screen.getByText('Dry Soil Threshold')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /Resolve Alert/i }));
    await waitFor(() => expect(iotApi.updateRuleAlertStatus).toHaveBeenCalledWith(19, 'resolved'));
  });
});
