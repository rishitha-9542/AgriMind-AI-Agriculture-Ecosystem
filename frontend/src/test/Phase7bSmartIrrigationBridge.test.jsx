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

describe('Phase 7B Smart IoT + Weather Irrigation Bridge UI', () => {
  it('runs Live IoT + Weather Sync for selected plot and renders bridge decision', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/irrigation/summary') {
        return Promise.resolve({ data: { data: { total_volume_liters: 0, active_schedules: 0 } } });
      }
      if (url === '/farms') {
        return Promise.resolve({ data: { data: { items: [{ id: 1, name: 'ET Farm' }] } } });
      }
      if (url === '/plots') {
        return Promise.resolve({ data: { data: { items: [{ id: 8, name: 'Drip Block', area_acres: 3 }] } } });
      }
      return Promise.resolve({ data: { data: { items: [], pagination: null } } });
    });

    apiClient.post.mockResolvedValue({
      data: {
        data: {
          decision: 'boost_deficit',
          telemetry_used: { soil_moisture_pct: 18.5, rainfall_mm_day: 0 },
          water_requirement: {
            et0_mm_day: 5.2,
            crop_coefficient_kc: 1.15,
            etc_mm_day: 5.98,
            net_irrigation_mm_day: 6.88,
            recommended_liters_per_event: 42000,
            recommended_interval_days: 2,
            weekly_liters_estimate: 147000,
            application_efficiency_pct: 90,
            advisory_notes: ['Soil moisture is critically low (<25%); prioritize next irrigation cycle.'],
          },
        },
      },
    });

    render(
      <MemoryRouter>
        <IrrigationManagementPage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByRole('button', { name: /Run Live IoT \+ Weather Sync/i })).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: /Run Live IoT \+ Weather Sync/i }));

    await waitFor(() => expect(screen.getByText(/Smart Sensor & ET0 Bridge Decision:/i)).toBeInTheDocument());
    expect(screen.getByText(/Soil Moisture: 18.5%/i)).toBeInTheDocument();
  });
});
