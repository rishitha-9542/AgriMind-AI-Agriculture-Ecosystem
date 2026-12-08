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
    listGatewaySyncs: vi.fn(),
  },
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({ loading: false, hasPermission: () => true }),
}));

describe('Phase 7B Edge Gateway Sync Ledger UI', () => {
  it('renders Edge LoRaWAN/MQTT Gateway Sync ledger inside Telemetry Log tab', async () => {
    const user = userEvent.setup();
    apiClient.get.mockResolvedValue({ data: { data: { items: [{ id: 1, name: 'Gateway Farm' }] } } });
    iotApi.listDevices.mockResolvedValue({ items: [], pagination: { total: 0 } });
    iotApi.listReadings.mockResolvedValue({ items: [], pagination: { total: 0 } });
    iotApi.listRules.mockResolvedValue([]);
    iotApi.listAutomations.mockResolvedValue([]);
    iotApi.listAutomationExecutions.mockResolvedValue({ items: [] });
    iotApi.getAutomationSummary.mockResolvedValue({});
    iotApi.listGatewaySyncs.mockResolvedValue([
      {
        id: 8,
        gateway_uid: 'LORA-GW-99',
        sync_batch_uid: 'B-9901',
        packets_received: 5,
        packets_ingested: 5,
        anomalies_detected: 0,
        avg_rssi_dbm: -74,
        status: 'completed',
      },
    ]);

    render(
      <MemoryRouter>
        <IotTelemetryPage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByRole('button', { name: /Telemetry Log/i })).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: /Telemetry Log/i }));

    expect(screen.getByText('LORA-GW-99')).toBeInTheDocument();
    expect(screen.getByText(/Ingested 5\/5 packets/i)).toBeInTheDocument();
  });
});
