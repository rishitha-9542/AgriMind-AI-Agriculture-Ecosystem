import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import CarbonLedgerPage from '../pages/sustainability/CarbonLedgerPage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn(), patch: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    loading: false,
    hasPermission: (p) => ['carbon:read', 'carbon:manage'].includes(p),
  }),
}));

describe('Phase 6 Carbon Ledger Page', () => {
  it('renders regenerative practices scorecard and mints credit batch', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/farms') {
        return Promise.resolve({ data: { data: { items: [{ id: 1, name: 'Regen Valley Farm' }] } } });
      }
      if (url.startsWith('/sustainability/carbon/practices')) {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 11,
                  practice_type: 'no_till',
                  area_acres: 6,
                  duration_months: 12,
                  net_verified_tonnes: 3.8,
                  projected_soc_delta_pct: 0.09,
                  estimated_value_inr: 5510,
                  verification_status: 'field_verified',
                },
              ],
            },
          },
        });
      }
      if (url.startsWith('/sustainability/carbon/batches')) {
        return Promise.resolve({ data: { data: { items: [] } } });
      }
      return Promise.resolve({
        data: {
          data: {
            regenerative_score: 64.5,
            grade: 'Steward',
            net_verified_tonnes: 3.8,
            practice_diversity_count: 1,
          },
        },
      });
    });

    apiClient.post.mockResolvedValueOnce({
      data: { data: { id: 5, serial_number: 'AGM-CRB-2026-ABCD', net_credits_tco2e: 3.8 } },
    });

    render(
      <MemoryRouter>
        <CarbonLedgerPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('no_till')).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /Mint Verified Batch/i }));
    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith('/sustainability/carbon/batches/mint', {
        farm_id: 1,
        registry_standard: 'Verra-VM0042',
      });
    });
  });
});
