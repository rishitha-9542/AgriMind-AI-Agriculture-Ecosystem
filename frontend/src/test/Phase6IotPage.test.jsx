import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import IotTelemetryPage from '../pages/iot/IotTelemetryPage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    loading: false,
    hasPermission: (p) => ['iot:read', 'iot:manage'].includes(p),
  }),
}));

describe('Phase 6 IoT Telemetry Hub Page', () => {
  it('renders devices, analytics, and ingests new telemetry reading', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/farms') {
        return Promise.resolve({ data: { data: { items: [{ id: 1, name: 'Green Valley Farm' }] } } });
      }
      if (url === '/iot/devices') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 10,
                  farm_id: 1,
                  farm_name: 'Green Valley Farm',
                  device_uid: 'NODE-01',
                  name: 'North Soil Probe',
                  device_type: 'soil_moisture',
                  status: 'online',
                  battery_pct: 88,
                  readings_count: 3,
                },
              ],
              pagination: { page: 1, per_page: 12, total: 1, pages: 1 },
            },
          },
        });
      }
      if (url === '/iot/readings') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 101,
                  device_id: 10,
                  device_name: 'North Soil Probe',
                  recorded_at: '2026-12-08T05:00:00',
                  soil_moisture_pct: 41.5,
                  soil_temp_c: 23.0,
                  battery_pct: 88,
                  is_anomaly: false,
                },
              ],
              pagination: { page: 1, per_page: 12, total: 1, pages: 1 },
            },
          },
        });
      }
      if (url === '/iot/rules') {
        return Promise.resolve({ data: { data: { items: [] } } });
      }
      if (url === '/iot/automations') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 5,
                  name: 'Drip Below 28%',
                  trigger_metric: 'soil_moisture_pct',
                  operator: 'lt',
                  threshold_value: 28,
                  action_type: 'auto_irrigate',
                  action_volume_liters: 500,
                  execution_count: 1,
                  is_active: true,
                },
              ],
            },
          },
        });
      }
      if (url === '/iot/automations/executions') {
        return Promise.resolve({ data: { data: { items: [] } } });
      }
      if (url === '/iot/automations/summary') {
        return Promise.resolve({
          data: { data: { active_triggers: 1, executed_actions: 1, automated_water_liters: 500 } },
        });
      }
      if (url === '/iot/devices/10/analytics') {
        return Promise.resolve({
          data: {
            data: {
              sample_count: 1,
              anomaly_count: 0,
              anomaly_rate_pct: 0,
              metrics: { soil_moisture_pct: { min: 41.5, avg: 41.5, max: 41.5, latest: 41.5 } },
              series: [{ soil_moisture_pct: 41.5, is_anomaly: false }],
            },
          },
        });
      }
      return Promise.resolve({ data: { data: {} } });
    });

    apiClient.post.mockResolvedValueOnce({
      data: { data: { id: 102, is_anomaly: false, anomaly_reason: null } },
    });

    render(
      <MemoryRouter>
        <IotTelemetryPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Smart IoT Sensors & Telemetry Hub')).toBeInTheDocument();
      expect(screen.getByText('North Soil Probe')).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /Submit Reading/i }));
    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith(
        '/iot/telemetry',
        expect.objectContaining({ device_id: 10 })
      );
    });
  });
});
