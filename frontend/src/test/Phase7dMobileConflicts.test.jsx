import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import MobileFieldHubPage from '../pages/dashboard/MobileFieldHubPage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

describe('Phase 7D Mobile Offline Sync Conflict Resolution UI', () => {
  it('renders pending sync conflict and resolves via client override button', async () => {
    const user = userEvent.setup();
    let captureRow = {
      id: 91,
      capture_type: 'irrigation_log',
      sync_status: 'conflict_pending',
      notes: 'Stale plot snapshot detected.',
    };
    apiClient.get.mockImplementation((url) => {
      if (url === '/dashboard/mobile-summary') {
        return Promise.resolve({
          data: {
            data: {
              farms: [{ id: 1, name: 'Satara Farm' }],
              plots: [{ id: 2, farm_id: 1, name: 'Plot 2' }],
              recent_captures: [captureRow],
            },
          },
        });
      }
      return Promise.resolve({ data: { data: {} } });
    });

    apiClient.post.mockImplementation((url) => {
      if (url === '/dashboard/mobile-captures/91/resolve-conflict') {
        captureRow = { ...captureRow, sync_status: 'conflict_resolved_client', notes: 'Resolved (client override)' };
        return Promise.resolve({ data: { data: captureRow } });
      }
      return Promise.resolve({ data: { data: {} } });
    });

    render(
      <MemoryRouter>
        <MobileFieldHubPage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByRole('button', { name: /Apply Client Override/i })).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: /Apply Client Override/i }));
    await waitFor(() => expect(screen.getByText('conflict_resolved_client')).toBeInTheDocument());
  });
});
