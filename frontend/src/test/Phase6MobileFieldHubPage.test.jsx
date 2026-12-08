import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, vi } from 'vitest';
import MobileFieldHubPage from '../pages/dashboard/MobileFieldHubPage';
import apiClient from '../api/client';
import { clearOfflineQueue } from '../utils/offlineQueue';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

describe('Phase 6 Mobile Field Hub Page', () => {
  beforeEach(() => {
    clearOfflineQueue();
    vi.clearAllMocks();
  });

  it('queues offline captures locally and syncs outbox batch when online', async () => {
    const user = userEvent.setup();
    apiClient.get.mockResolvedValue({
      data: {
        data: {
          farms: [{ id: 1, name: 'Pocket Plot Farm' }],
          plots: [{ id: 10, farm_id: 1, name: 'Sugarcane Strip' }],
          active_weather_advisories_count: 1,
          unread_notifications_count: 2,
          recent_captures: [],
        },
      },
    });
    apiClient.post.mockResolvedValueOnce({
      data: {
        data: {
          batch: { applied_items_count: 1, duplicate_skipped_count: 0 },
          results: [{ offline_client_id: 'mob-test', sync_status: 'applied' }],
        },
      },
    });

    render(
      <MemoryRouter>
        <MobileFieldHubPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Quick Touch Field Capture')).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /Simulate Offline/i }));
    await user.click(screen.getByRole('button', { name: /Queue Capture Offline/i }));

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Sync Outbox \(1\)/i })).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /Switch Online/i }));
    await user.click(screen.getByRole('button', { name: /Sync Outbox \(1\)/i }));

    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith(
        '/dashboard/mobile-sync',
        expect.objectContaining({ items: expect.any(Array) })
      );
    });
  });
});
