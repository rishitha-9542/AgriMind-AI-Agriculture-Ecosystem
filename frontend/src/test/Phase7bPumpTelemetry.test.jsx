import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import IrrigationManagementPage from '../pages/irrigation/IrrigationManagementPage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({ loading: false, hasPermission: () => true }),
}));

describe('Phase 7B Pump & Energy Telemetry UI', () => {
  it('switches to Pump & Energy tab and logs telemetry run', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/irrigation/summary') {
        return Promise.resolve({ data: { data: { total_volume_liters: 1000, active_schedules: 1 } } });
      }
      if (url === '/farms') {
        return Promise.resolve({ data: { data: { items: [{ id: 1, name: 'Solar Farm' }] } } });
      }
      if (url === '/plots') {
        return Promise.resolve({ data: { data: { items: [{ id: 2, name: 'Plot B' }] } } });
      }
      if (url === '/irrigation/pump-efficiency') {
        return Promise.resolve({
          data: { data: { total_runs: 1, total_energy_kwh: 2.6, solar_energy_share_pct: 100, cavitation_alerts: 0 } },
        });
      }
      if (url === '/irrigation/pump-telemetry') {
        return Promise.resolve({
          data: { data: { items: [{ id: 10, pump_name: 'Solar Borewell', energy_source: 'solar', energy_kwh: 2.6, water_pumped_liters: 6000, specific_energy_kwh_per_1000l: 0.43, cavitation_alert: false }] } },
        });
      }
      return Promise.resolve({ data: { data: { items: [], pagination: null } } });
    });

    apiClient.post.mockResolvedValue({
      data: { data: { id: 11, energy_kwh: 2.625, specific_energy_kwh_per_1000l: 0.423, cavitation_alert: false } },
    });

    render(
      <MemoryRouter>
        <IrrigationManagementPage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByRole('button', { name: /Pump & Energy/i })).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: /Pump & Energy/i }));

    expect(screen.getByText('Solar Borewell')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /Save Pump Telemetry/i }));
    await waitFor(() => expect(apiClient.post).toHaveBeenCalledWith('/irrigation/pump-telemetry', expect.any(Object)));
  });
});
