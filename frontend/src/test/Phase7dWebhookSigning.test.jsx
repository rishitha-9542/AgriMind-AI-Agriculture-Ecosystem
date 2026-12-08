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
  useAuth: () => ({ loading: false, hasPermission: () => true }),
}));

describe('Phase 7D Signed Automation Webhook UI', () => {
  it('dispatches HMAC-SHA256 signed webhook from Automation Rules tab', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/notifications/automation-rules') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 17,
                  name: 'Frost Webhook Dispatch',
                  trigger_type: 'weather_advisory',
                  action_type: 'create_notification',
                  cooldown_minutes: 30,
                  trigger_count: 1,
                  is_active: true,
                },
              ],
            },
          },
        });
      }
      if (url === '/notifications/digest') return Promise.resolve({ data: { data: {} } });
      if (url === '/notifications/preferences') return Promise.resolve({ data: { data: null } });
      return Promise.resolve({ data: { data: { items: [] } } });
    });

    apiClient.post.mockImplementation((url) => {
      if (url === '/notifications/automation-rules/17/dispatch-webhook') {
        return Promise.resolve({
          data: {
            data: {
              id: 5,
              delivery_uid: 'WHK-7711BB',
              target_url: 'https://hooks.agrimind.example/alerts',
              payload_sha256: 'deadbeef1234567890abcdef',
              status: 'signed_queued',
            },
          },
        });
      }
      return Promise.resolve({ data: { data: {} } });
    });

    render(
      <MemoryRouter>
        <NotificationsPage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByRole('button', { name: /Automation Studio/i })).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: /Automation Studio/i }));

    await user.click(screen.getByRole('button', { name: /Sign Webhook/i }));
    await waitFor(() => expect(screen.getByText('WHK-7711BB')).toBeInTheDocument());
  });
});
