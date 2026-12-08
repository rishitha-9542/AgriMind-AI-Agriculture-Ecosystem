import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import CashflowForecastPage from '../pages/finance/CashflowForecastPage';
import apiClient from '../api/client';
import { financeForecastApi } from '../api/financeForecast';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../api/financeForecast', () => ({
  financeForecastApi: {
    listForecasts: vi.fn(),
    listHedgePlans: vi.fn(),
    createHedgePlan: vi.fn(),
  },
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({ loading: false, hasPermission: () => true }),
}));

describe('Phase 7C Cashflow VaR-95% Hedge Simulator UI', () => {
  it('simulates spot vs forward hedge plan and renders VaR protection gain', async () => {
    const user = userEvent.setup();
    apiClient.get.mockResolvedValue({ data: { data: { items: [{ id: 1, name: 'Ujjain Farm' }] } } });
    financeForecastApi.listForecasts.mockResolvedValue([
      {
        id: 21,
        forecast_name: 'Kharif Soybean Liquidity Plan',
        baseline_net_cashflow: 120000,
        lowest_projected_balance: 18000,
        liquidity_gap_months: 0,
        risk_grade: 'healthy',
        monthly_projections: [],
        scenarios: [],
      },
    ]);
    financeForecastApi.listHedgePlans.mockResolvedValue([]);
    financeForecastApi.createHedgePlan.mockResolvedValue({
      id: 4,
      plan_code: 'HEDGE-99C1',
      crop_name: 'Soybean',
      hedge_ratio_pct: 60,
      unhedged_var95_floor: 9500,
      hedged_var95_floor: 52500,
      downside_protection_gain: 43000,
      recommended_action: 'increase_forward_hedge',
    });

    render(
      <MemoryRouter>
        <CashflowForecastPage />
      </MemoryRouter>
    );

    await waitFor(() =>
      expect(screen.getByRole('button', { name: /Simulate VaR-95% Hedge/i })).toBeInTheDocument()
    );
    await user.click(screen.getByRole('button', { name: /Simulate VaR-95% Hedge/i }));
    await waitFor(() => expect(screen.getByText('HEDGE-99C1')).toBeInTheDocument());
    expect(screen.getByText(/increase_forward_hedge/i)).toBeInTheDocument();
  });
});
