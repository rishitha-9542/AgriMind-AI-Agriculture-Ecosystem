import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import ForwardContractsPage from '../pages/marketplace/ForwardContractsPage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    loading: false,
    hasPermission: (p) => ['marketplace:read', 'marketplace:buy', 'marketplace:sell'].includes(p),
  }),
}));

describe('Phase 6 Forward Contracts & Mandi Page', () => {
  it('renders open contracts and accepts contract with selected farm', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/farms') {
        return Promise.resolve({ data: { data: { items: [{ id: 1, name: 'Deccan Producer Farm' }] } } });
      }
      if (url === '/marketplace/contracts') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 31,
                  contract_code: 'FWD-9001',
                  crop_name: 'Soybean',
                  contracted_quantity_kg: 2000,
                  fulfilled_quantity_kg: 0,
                  guaranteed_price_per_kg: 55,
                  total_contract_value: 110000,
                  delivery_district: 'Latur',
                  delivery_window_start: '2026-12-10',
                  delivery_window_end: '2027-01-15',
                  status: 'open',
                },
              ],
            },
          },
        });
      }
      if (url === '/marketplace/pools' || url === '/marketplace/mandi-benchmarks') {
        return Promise.resolve({ data: { data: { items: [] } } });
      }
      return Promise.resolve({ data: { data: {} } });
    });

    apiClient.post.mockResolvedValueOnce({ data: { data: { id: 31, status: 'accepted' } } });

    render(
      <MemoryRouter>
        <ForwardContractsPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Forward Contracts, FPO Pools & Mandi Benchmarks')).toBeInTheDocument();
      expect(screen.getByText(/FWD-9001/)).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /Accept & Lock Farm Supply/i }));
    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith('/marketplace/contracts/31/accept', { farm_id: 1 });
    });
  });
});
