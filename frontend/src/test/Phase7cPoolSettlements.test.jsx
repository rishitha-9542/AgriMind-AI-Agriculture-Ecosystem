import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import ForwardContractsPage from '../pages/marketplace/ForwardContractsPage';
import apiClient from '../api/client';
import { supplyChainApi } from '../api/supplyChain';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../api/supplyChain', () => ({
  supplyChainApi: {
    listContracts: vi.fn(),
    listPools: vi.fn(),
    listBenchmarks: vi.fn(),
    listPoolSettlements: vi.fn(),
    settlePool: vi.fn(),
  },
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({ loading: false, hasPermission: () => true }),
}));

describe('Phase 7C FPO Pool Payout Settlement UI', () => {
  it('opens Cooperative Pools tab, settles an active pool, and displays payout ledger', async () => {
    const user = userEvent.setup();
    apiClient.get.mockResolvedValue({ data: { data: { items: [{ id: 1, name: 'Nashik Farm' }] } } });
    supplyChainApi.listContracts.mockResolvedValue([]);
    supplyChainApi.listBenchmarks.mockResolvedValue([]);
    supplyChainApi.listPools.mockResolvedValue([
      {
        id: 12,
        pool_code: 'FPO-9988',
        title: 'Nashik Onion FPO Lot',
        crop_name: 'Onion',
        floor_price_per_kg: 25,
        committed_quantity_kg: 1000,
        target_quantity_kg: 1000,
        fill_pct: 100,
        status: 'locked_buyer',
      },
    ]);
    supplyChainApi.listPoolSettlements
      .mockResolvedValueOnce([])
      .mockResolvedValue([
        {
          id: 5,
          pool_id: 12,
          settlement_code: 'SETTLE-AA11',
          buyer_name: 'National Agro Processing Ltd',
          net_distributable_amount: 50700,
          member_payouts: [{ farm_id: 1, net_payout: 50700 }],
        },
      ]);
    supplyChainApi.settlePool.mockResolvedValue({
      id: 5,
      pool_id: 12,
      settlement_code: 'SETTLE-AA11',
      buyer_name: 'National Agro Processing Ltd',
      net_distributable_amount: 50700,
      member_payouts: [{ farm_id: 1, net_payout: 50700 }],
    });

    render(
      <MemoryRouter>
        <ForwardContractsPage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByRole('button', { name: /Cooperative FPO Pools/i })).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: /Cooperative FPO Pools/i }));

    await user.click(screen.getByRole('button', { name: /Settle & Distribute Payout/i }));
    await waitFor(() => expect(screen.getByText(/Settlement SETTLE-AA11/i)).toBeInTheDocument());
    expect(supplyChainApi.settlePool).toHaveBeenCalledWith(12, expect.objectContaining({ buyer_name: 'National Agro Processing Ltd' }));
  });
});
