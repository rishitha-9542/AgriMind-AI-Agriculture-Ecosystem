import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import DashboardPage from '../pages/dashboard/DashboardPage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    user: { id: 1, full_name: 'Phase6 Farmer', role: 'farmer' },
    hasPermission: () => true,
  }),
}));

describe('Phase 6 Dashboard Executive Pulse', () => {
  it('renders phase6_kpis summary section cleanly', async () => {
    apiClient.get.mockImplementation((url) => {
      if (url === '/dashboard/executive-insights') {
        return Promise.resolve({
          data: {
            data: {
              recommendations: [
                {
                  domain: 'operations',
                  priority: 'medium',
                  action: 'Complete 7 scheduled field crew work order(s).',
                  route: '/operations/tasks',
                },
              ],
            },
          },
        });
      }
      return Promise.resolve({
        data: {
          data: {
            stats: { total_farms: 2, active_farms: 2, total_acreage: 18, total_plots: 4, active_plots: 4 },
            plots_by_status: { active: 4 },
            recent_farms: [],
            recent_activity: [],
            phase6_kpis: {
              iot_devices_total: 5,
              iot_online_count: 4,
              active_weather_advisories: 1,
              crop_rotation_plans: 2,
              vra_prescriptions: 3,
              active_insurance_policies: 1,
              storage_lots_total: 2,
              open_forward_contracts: 1,
              carbon_net_tco2e: 6.4,
              open_field_tasks: 7,
              quality_pass_rate_pct: 100,
              unread_notifications: 3,
            },
          },
        },
      });
    });

    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Phase 6 Smart Precision, Climate & Sustainability Pulse/i)).toBeInTheDocument();
    });
    expect(screen.getByText('6.4 tCO2e')).toBeInTheDocument();
    expect(screen.getByText('Notifications (3)')).toBeInTheDocument();
    expect(screen.getByText(/Complete 7 scheduled field crew work order/i)).toBeInTheDocument();
  });
});
