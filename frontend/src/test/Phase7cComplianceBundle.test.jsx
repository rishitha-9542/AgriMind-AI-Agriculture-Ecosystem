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

describe('Phase 7C Unified ESG & Governance Compliance Export UI', () => {
  it('loads unified ESG/Governance bundle in Governance tab', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/reports/quotas') {
        return Promise.resolve({
          data: {
            data: {
              quota: { tier_name: 'enterprise_standard', max_farms: 500, max_plots: 2500, max_iot_devices: 5000, max_users: 1000, api_rate_limit_rpm: 600, retention_days: 365 },
              usage: { farms: 5, plots: 10, iot_devices: 8, users: 4 },
              breached_limits: [],
            },
          },
        });
      }
      if (url === '/reports/governance/unified-bundle') {
        return Promise.resolve({
          data: {
            data: {
              unresolved_sla_incidents: 0,
              quota_status: { quota: { tier_name: 'enterprise_standard' } },
              latest_quality_run: { overall_score_pct: 96.5 },
              esg_carbon: { total_minted_tco2e: 18.2 },
              risk_and_finance: { gst_invoices_issued: 4 },
            },
          },
        });
      }
      return Promise.resolve({ data: { data: { items: [] } } });
    });

    render(
      <MemoryRouter>
        <EnterpriseReportsPage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByRole('button', { name: /Data Quality & SLA/i })).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: /Data Quality & SLA/i }));

    await user.click(screen.getByRole('button', { name: /Load Compliance Bundle/i }));
    await waitFor(() => expect(screen.getByText(/Live Governance Bundle Snapshot/i)).toBeInTheDocument());
    expect(screen.getByText(/"minted_tco2e": 18.2/i)).toBeInTheDocument();
  });
});
