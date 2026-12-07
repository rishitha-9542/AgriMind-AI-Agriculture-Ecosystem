import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import apiClient from '../api/client';
import { AuthProvider } from '../context/AuthContext';
import IrrigationManagementPage from '../pages/irrigation/IrrigationManagementPage';

vi.mock('../api/client', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    patch: vi.fn(),
    delete: vi.fn(),
  },
  tokenStorage: {
    getAccess: vi.fn(() => localStorage.getItem('agrimind_access_token')),
    getRefresh: vi.fn(() => null),
    setTokens: vi.fn(),
    clear: vi.fn(),
  },
  extractErrorMessage: (err, fallback = 'Error') => err?.response?.data?.message || err?.message || fallback,
}));

function renderIrrigationPage() {
  return render(
    <AuthProvider>
      <MemoryRouter>
        <IrrigationManagementPage />
      </MemoryRouter>
    </AuthProvider>
  );
}

describe('Phase 3 Irrigation & Water Management Page', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.setItem('agrimind_access_token', 'irr-token');

    apiClient.get.mockImplementation((url) => {
      if (url === '/auth/me') {
        return Promise.resolve({
          data: { data: { id: 3, full_name: 'Irr Farmer', role: 'farmer', permissions: ['irrigation:read', 'irrigation:manage'] } },
        });
      }
      if (url === '/irrigation/summary') {
        return Promise.resolve({
          data: {
            data: {
              active_schedules: 1,
              total_schedules: 1,
              total_volume_liters: 8500,
              total_logs: 2,
              avg_moisture_gain_pct: 14.2,
              budget_alerts_triggered: 1,
            },
          },
        });
      }
      if (url === '/farms') {
        return Promise.resolve({ data: { data: { items: [{ id: 1, name: 'Aqua Farm' }] } } });
      }
      if (url === '/plots') {
        return Promise.resolve({ data: { data: { items: [{ id: 7, farm_id: 1, name: 'Orchard West', area_acres: 2.5 }] } } });
      }
      if (url === '/irrigation/schedules') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 12,
                  schedule_code: 'IRR-991100',
                  title: 'Dawn Drip Run',
                  plot_name: 'Orchard West',
                  irrigation_method: 'Drip',
                  planned_liters: 3200,
                  next_run_date: '2026-12-10',
                  status: 'active',
                },
              ],
              pagination: { page: 1, pages: 1, total: 1 },
            },
          },
        });
      }
      if (url === '/irrigation/logs') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 5,
                  log_code: 'WTR-123456',
                  plot_name: 'Orchard West',
                  irrigated_date: '2026-12-05',
                  water_source: 'borewell',
                  volume_liters: 4500,
                  flow_rate_lpm: 75,
                  moisture_gain_pct: 14.2,
                },
              ],
              pagination: { page: 1, pages: 1, total: 1 },
            },
          },
        });
      }
      if (url === '/irrigation/budgets') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 4,
                  farm_name: 'Aqua Farm',
                  water_source: 'borewell',
                  period_start: '2026-12-01',
                  period_end: '2026-12-31',
                  allocated_liters: 10000,
                  consumed_liters: 8500,
                  utilization_pct: 85.0,
                  is_alert_triggered: true,
                },
              ],
              pagination: { page: 1, pages: 1, total: 1 },
            },
          },
        });
      }
      return Promise.reject(new Error(`Unexpected GET ${url}`));
    });
  });

  it('computes crop water requirement and switches to schedules and budget alerts', async () => {
    apiClient.post.mockImplementation((url) => {
      if (url === '/irrigation/water-requirement') {
        return Promise.resolve({
          data: {
            data: {
              et0_mm_day: 4.82,
              crop_coefficient_kc: 1.15,
              etc_mm_day: 5.54,
              net_irrigation_mm_day: 5.54,
              recommended_liters_per_event: 124560,
              recommended_interval_days: 2,
              weekly_liters_estimate: 435960,
              application_efficiency_pct: 90,
              advisory_notes: ['Apply 124,560.0 L every 2 day(s) using Drip (90% efficiency).'],
            },
          },
        });
      }
      if (url === '/irrigation/schedules/12/mark-executed') {
        return Promise.resolve({ data: { data: { id: 12, status: 'active' } } });
      }
      return Promise.resolve({ data: { data: {} } });
    });

    renderIrrigationPage();

    await waitFor(() => {
      expect(screen.getByText(/Local Crop Water Requirement Engine/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /Calculate Water Requirement/i }));
    await waitFor(() => {
      expect(screen.getByText(/4.82 mm\/day/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Schedules' }));
    const runBtn = await screen.findByRole('button', { name: /Run/i });
    fireEvent.click(runBtn);
    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith('/irrigation/schedules/12/mark-executed');
    });

    fireEvent.click(screen.getByRole('button', { name: 'Water Logs & Budgets' }));
    await waitFor(() => {
      expect(screen.getByText(/WTR-123456/i)).toBeInTheDocument();
    });
    expect(screen.getByText('Alert')).toBeInTheDocument();
  });
});
