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
  useAuth: () => ({ loading: false, hasPermission: () => true }),
}));

describe('Phase 7C Carbon Credit Tranche Transfers UI', () => {
  it('allocates a partial carbon tranche to buyer and renders registry transfer ledger', async () => {
    const user = userEvent.setup();
    let transferList = [];
    apiClient.get.mockImplementation((url) => {
      if (url === '/farms') return Promise.resolve({ data: { data: { items: [{ id: 1, name: 'Satara Carbon Plot' }] } } });
      if (url.startsWith('/sustainability/carbon/practices')) return Promise.resolve({ data: { data: { items: [] } } });
      if (url.startsWith('/sustainability/carbon/batches')) {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 11,
                  serial_number: 'CRB-2026-8811',
                  registry_standard: 'Verra-VM0042',
                  net_credits_tco2e: 12.5,
                  total_valuation_inr: 18125,
                  status: 'minted',
                },
              ],
            },
          },
        });
      }
      if (url.startsWith('/sustainability/carbon/scorecard')) return Promise.resolve({ data: { data: null } });
      if (url.startsWith('/sustainability/carbon/transfers')) return Promise.resolve({ data: { data: { items: transferList } } });
      return Promise.resolve({ data: { data: { items: [] } } });
    });

    apiClient.post.mockImplementation((url) => {
      if (url === '/sustainability/carbon/batches/11/allocate') {
        const xfer = {
          id: 4,
          transfer_code: 'CRBX-7721AA',
          batch_serial_number: 'CRB-2026-8811',
          buyer_entity: 'Deccan Green Foods Ltd',
          tonnes_transferred: 1.0,
          total_consideration_inr: 1450,
          registry_certificate_hash: 'abcdef1234567890abcdef1234567890',
        };
        transferList = [xfer];
        return Promise.resolve({ data: { data: xfer } });
      }
      return Promise.resolve({ data: { data: {} } });
    });

    render(
      <MemoryRouter>
        <CarbonLedgerPage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByRole('button', { name: /Carbon Credit Registry/i })).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: /Carbon Credit Registry/i }));

    await user.click(screen.getByRole('button', { name: /Allocate Buyer Tranche/i }));
    await waitFor(() => expect(screen.getByText(/CRBX-7721AA — Deccan Green Foods Ltd/i)).toBeInTheDocument());
  });
});
