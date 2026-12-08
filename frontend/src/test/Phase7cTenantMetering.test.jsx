import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import EnterpriseReportsPage from '../pages/admin/EnterpriseReportsPage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({ loading: false, hasPermission: () => true }),
}));

describe('Phase 7C Enterprise Tenant Usage Metering UI', () => {
  it('captures a tenant usage snapshot from the Quotas tab and displays metrics', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/reports/quotas') {
        return Promise.resolve({
          data: {
            data: {
              quota: { tier_name: 'enterprise_standard', max_farms: 500, max_plots: 2500, max_iot_devices: 5000, max_users: 1000, api_rate_limit_rpm: 600, retention_days: 365 },
              usage: { farms: 12, plots: 34, iot_devices: 20, users: 8 },
              utilization_pct: { farms: 2.4 },
              breached_limits: [],
            },
          },
        });
      }
      return Promise.resolve({ data: { data: { items: [] } } });
    });

    apiClient.post.mockImplementation((url) => {
      if (url === '/reports/quotas/meter') {
        return Promise.resolve({
          data: {
            data: {
              id: 3,
              snapshot_code: 'METER-AB12',
              tier_name: 'enterprise_standard',
              farms_count: 12,
              plots_count: 34,
              iot_devices_count: 20,
              storage_estimate_mb: 4.8,
              peak_utilization_pct: 2.4,
            },
          },
        });
      }
      return Promise.resolve({ data: { data: {} } });
    });

    render(
      <MemoryRouter>
        <EnterpriseReportsPage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByRole('button', { name: /Tenant Quotas/i })).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: /Tenant Quotas/i }));

    await user.click(screen.getByRole('button', { name: /Capture Tenant Usage Snapshot/i }));
    await waitFor(() => expect(screen.getByText('METER-AB12')).toBeInTheDocument());
    expect(screen.getByText('4.8 MB')).toBeInTheDocument();
  });
});
