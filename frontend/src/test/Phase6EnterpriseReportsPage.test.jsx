import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import EnterpriseReportsPage from '../pages/admin/EnterpriseReportsPage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    loading: false,
    hasPermission: (p) => ['reports:read', 'reports:manage'].includes(p),
  }),
}));

describe('Phase 6 Enterprise Reports Page', () => {
  it('renders tenant quotas, report definitions, and runs executive snapshot', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/reports/definitions') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 12,
                  report_code: 'RPT-EXEC',
                  title: 'Weekly Farm Compliance Audit',
                  report_domain: 'farm_compliance',
                  cadence: 'weekly',
                  output_format: 'csv',
                },
              ],
            },
          },
        });
      }
      if (url === '/reports/runs') {
        return Promise.resolve({ data: { data: { items: [] } } });
      }
      if (url === '/reports/governance/diagnostics') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 3,
                  overall_score_pct: 91.5,
                  total_issues_found: 1,
                  critical_issues_count: 1,
                  checks_breakdown: [{ check: 'iot_device_heartbeat_sla', checked_count: 10, issue_count: 1 }],
                },
              ],
            },
          },
        });
      }
      if (url === '/reports/governance/incidents') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 55,
                  incident_code: 'SLA-NODE-1',
                  category: 'iot_offline',
                  severity: 'critical',
                  entity_type: 'IotDevice',
                  entity_id: 9,
                  title: 'IoT Device NODE-1 offline',
                  status: 'open',
                },
              ],
            },
          },
        });
      }
      return Promise.resolve({
        data: {
          data: {
            quota: {
              tier_name: 'enterprise_standard',
              max_farms: 500,
              max_plots: 2500,
              max_iot_devices: 5000,
              max_users: 1000,
              api_rate_limit_rpm: 600,
              retention_days: 365,
            },
            usage: { farms: 14, plots: 42, iot_devices: 28, users: 19 },
            utilization_pct: { farms: 2.8, plots: 1.68, iot_devices: 0.56, users: 1.9 },
            breached_limits: [],
          },
        },
      });
    });

    apiClient.post.mockResolvedValueOnce({
      data: {
        data: { id: 99, report_domain: 'executive_summary', row_count: 5, summary_metrics: { farms: 14 } },
      },
    });

    render(
      <MemoryRouter>
        <EnterpriseReportsPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Weekly Farm Compliance Audit')).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /Run Executive Snapshot/i }));
    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith('/reports/run', { report_domain: 'executive_summary' });
    });

    await user.click(screen.getByRole('button', { name: /Data Quality & SLA/i }));
    await waitFor(() => {
      expect(screen.getByText('IoT Device NODE-1 offline')).toBeInTheDocument();
    });
  });
});
