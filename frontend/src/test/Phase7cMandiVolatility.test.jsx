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
    getMandiVolatility: vi.fn(),
  },
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({ loading: false, hasPermission: () => true }),
}));

describe('Phase 7C Mandi Volatility & Hedging Signal UI', () => {
  it('opens Mandi Spot Price tab and computes volatility + forward-lock signal', async () => {
    const user = userEvent.setup();
    apiClient.get.mockResolvedValue({ data: { data: { items: [{ id: 1, name: 'Latur Farm' }] } } });
    supplyChainApi.listContracts.mockResolvedValue([]);
    supplyChainApi.listPools.mockResolvedValue([]);
    supplyChainApi.listBenchmarks.mockResolvedValue([]);
    supplyChainApi.getMandiVolatility.mockResolvedValue({
      crop_name: 'Soybean',
      sample_count: 3,
      cv_volatility_pct: 8.85,
      spread_pct: 21.7,
      trend_direction: 'falling',
      hedging_signal: 'lock_forward_contract',
    });

    render(
      <MemoryRouter>
        <ForwardContractsPage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByRole('button', { name: /Mandi/i })).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: /Mandi/i }));

    await user.click(screen.getByRole('button', { name: /Analyze Price Volatility/i }));
    await waitFor(() => expect(screen.getByText(/CV 8.85%/i)).toBeInTheDocument());
    expect(screen.getByText(/lock forward contract/i)).toBeInTheDocument();
  });
});
