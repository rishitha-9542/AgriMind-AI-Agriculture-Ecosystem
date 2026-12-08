import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import IrrigationManagementPage from '../pages/irrigation/IrrigationManagementPage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({ loading: false, hasPermission: () => true }),
}));

describe('Phase 7B Fertigation Injector UI', () => {
  it('switches to Fertigation Injector tab and injects dosing batch', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/irrigation/summary') {
        return Promise.resolve({ data: { data: { total_volume_liters: 0, active_schedules: 0 } } });
      }
      if (url === '/farms') {
        return Promise.resolve({ data: { data: { items: [{ id: 1, name: 'Greenhouse' }] } } });
      }
      if (url === '/plots') {
        return Promise.resolve({ data: { data: { items: [{ id: 4, name: 'Polyhouse Bay A' }] } } });
      }
      if (url === '/irrigation/fertigation-runs') {
        return Promise.resolve({
          data: { data: { items: [{ id: 2, plot_name: 'Polyhouse Bay A', recipe_name: 'NPK Mix', target_ec_ds_m: 1.8, observed_ec_ds_m: 1.75, concentrate_kg: 1.17, ec_deviation_status: 'optimal' }] } },
        });
      }
      return Promise.resolve({ data: { data: { items: [], pagination: null } } });
    });

    apiClient.post.mockResolvedValue({
      data: { data: { id: 3, concentrate_kg: 1.17, ec_deviation_status: 'optimal' } },
    });

    render(
      <MemoryRouter>
        <IrrigationManagementPage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByRole('button', { name: /Fertigation Injector/i })).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: /Fertigation Injector/i }));

    expect(screen.getByText('NPK Mix')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /Inject Fertigation Batch/i }));
    await waitFor(() => expect(apiClient.post).toHaveBeenCalledWith('/irrigation/fertigation-runs', expect.any(Object)));
  });
});
