import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import CashflowForecastPage from '../pages/finance/CashflowForecastPage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn(), delete: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    loading: false,
    hasPermission: (p) => ['finance:read', 'finance:manage'].includes(p),
  }),
}));

describe('Phase 6 Cashflow Forecasting Page', () => {
  it('renders forecasts and generates working capital projection', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/farms') {
        return Promise.resolve({ data: { data: { items: [{ id: 1, name: 'Solapur Credit Farm' }] } } });
      }
      if (url === '/finance/forecasts') {
        return Promise.resolve({ data: { data: { items: [] } } });
      }
      return Promise.resolve({ data: { data: {} } });
    });

    apiClient.post.mockResolvedValueOnce({
      data: {
        data: {
          id: 9,
          forecast_name: 'Rabi Working Capital Forecast',
          risk_grade: 'healthy',
          baseline_net_cashflow: 65000,
          lowest_projected_balance: 32000,
          liquidity_gap_months: 0,
          monthly_projections: [],
          scenarios: [],
        },
      },
    });

    render(
      <MemoryRouter>
        <CashflowForecastPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Farm Cashflow Forecasting & Stress Planner')).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /Generate Cashflow Forecast/i }));
    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith(
        '/finance/forecasts/generate',
        expect.objectContaining({ farm_id: 1, horizon_months: 6 })
      );
    });
  });
});
