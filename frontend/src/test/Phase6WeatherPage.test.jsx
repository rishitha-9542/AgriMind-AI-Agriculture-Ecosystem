import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import WeatherClimatePage from '../pages/weather/WeatherClimatePage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    loading: false,
    hasPermission: (p) => ['weather:read', 'weather:manage'].includes(p),
  }),
}));

describe('Phase 6 Weather & Climate Risk Page', () => {
  it('renders ET0 summary, advisories, and logs new observation', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/farms') {
        return Promise.resolve({ data: { data: { items: [{ id: 1, name: 'Solapur Farm', district: 'Solapur' }] } } });
      }
      if (url === '/weather/observations') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 11,
                  observed_date: '2026-12-08',
                  record_kind: 'observed',
                  temp_min_c: 20,
                  temp_max_c: 32,
                  rainfall_mm: 0,
                  wind_speed_kmh: 7,
                  et0_mm_day: 5.2,
                  spray_window_status: 'optimal',
                },
              ],
              pagination: { page: 1, per_page: 12, total: 1, pages: 1 },
            },
          },
        });
      }
      if (url === '/weather/advisories') {
        return Promise.resolve({ data: { data: { items: [] } } });
      }
      if (url === '/weather/resilience/assessments') {
        return Promise.resolve({ data: { data: { items: [] } } });
      }
      if (url === '/weather/resilience/plans') {
        return Promise.resolve({ data: { data: { items: [] } } });
      }
      if (url === '/weather/resilience/playbooks') {
        return Promise.resolve({ data: { data: { items: [] } } });
      }
      if (url === '/weather/farms/1/summary') {
        return Promise.resolve({
          data: {
            data: {
              total_rainfall_mm: 4.5,
              mean_et0_mm_day: 5.2,
              net_water_balance_mm: -2.1,
              cumulative_gdd_base10: 165,
              active_advisories: 0,
              latest_spray_window: 'optimal',
              series: [{ observed_date: '2026-12-08', et0_mm_day: 5.2, rainfall_mm: 0 }],
            },
          },
        });
      }
      return Promise.resolve({ data: { data: {} } });
    });

    apiClient.post.mockResolvedValueOnce({
      data: { data: { et0_mm_day: 5.4, spray_window_status: 'optimal', generated_advisories: [] } },
    });

    render(
      <MemoryRouter>
        <WeatherClimatePage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Weather & Climate Risk Center')).toBeInTheDocument();
      expect(screen.getByText(/Mean ET0 Demand/i)).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /Compute Indices & Save/i }));
    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith(
        '/weather/observations',
        expect.objectContaining({ farm_id: 1 })
      );
    });
  });
});
