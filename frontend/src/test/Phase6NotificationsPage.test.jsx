import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import NotificationsPage from '../pages/notifications/NotificationsPage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn(), patch: vi.fn(), put: vi.fn(), delete: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    loading: false,
    hasPermission: (p) => ['notifications:read', 'notifications:manage'].includes(p),
  }),
}));

describe('Phase 6 Notifications Page', () => {
  it('renders alerts and syncs cross-module alerts', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url.startsWith('/notifications/automation-rules/executions')) {
        return Promise.resolve({
          data: {
            data: {
              items: [{ id: 10, rule_id: 7, rule_name: 'Rain Pause Guard', status: 'executed', result_summary: 'Paused 1 schedule.' }],
            },
          },
        });
      }
      if (url.startsWith('/notifications/automation-rules')) {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 7,
                  name: 'Rain Pause Guard',
                  trigger_type: 'weather_advisory',
                  action_type: 'pause_irrigation_schedule',
                  cooldown_minutes: 60,
                  trigger_count: 1,
                  is_active: true,
                },
              ],
            },
          },
        });
      }
      if (url.startsWith('/notifications/digest')) {
        return Promise.resolve({ data: { data: { unread_total: 1, priority_items: [] } } });
      }
      if (url.startsWith('/notifications/preferences')) {
        return Promise.resolve({
          data: {
            data: {
              min_severity: 'info',
              digest_frequency: 'daily',
              muted_categories: [],
            },
          },
        });
      }
      if (url.startsWith('/notifications')) {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 101,
                  category: 'weather',
                  severity: 'critical',
                  title: 'Weather Advisory: Peak Heat Stress',
                  message: 'Run drip cycle after 17:00.',
                  action_url: '/weather',
                  is_read: false,
                  channel: 'in_app',
                },
              ],
              unread_summary: { unread_count: 1, critical_unread: 1, warning_unread: 0 },
            },
          },
        });
      }
      return Promise.resolve({ data: { data: { items: [{ id: 1, name: 'Alert Farm' }] } } });
    });

    apiClient.post.mockResolvedValueOnce({ data: { data: { created_total: 2 } } });

    render(
      <MemoryRouter>
        <NotificationsPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Weather Advisory: Peak Heat Stress')).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /Sync Live Alerts/i }));
    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith('/notifications/sync-alerts', {});
    });

    await user.click(screen.getByRole('button', { name: /Automation Studio/i }));
    await waitFor(() => {
      expect(screen.getAllByText('Rain Pause Guard').length).toBeGreaterThanOrEqual(1);
    });
  });
});
