import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import FinancePage from '../pages/finance/FinancePage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn(), delete: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({ loading: false, hasPermission: () => true }),
}));

describe('Phase 7C Farm Credit Score UI', () => {
  it('evaluates farm creditworthiness score in Credit & Break-Even tab', async () => {
    const user = userEvent.setup();
    let scoreRows = [];
    apiClient.get.mockImplementation((url) => {
      if (url === '/finance/profitability') {
        return Promise.resolve({
          data: { data: { total_income: 225000, total_expense: 50000, net_profit: 175000, profit_margin_pct: 77.8, by_category: [] } },
        });
      }
      if (url === '/finance/transactions') return Promise.resolve({ data: { data: { items: [], pagination: null } } });
      if (url === '/finance/budgets') return Promise.resolve({ data: { data: { items: [] } } });
      if (url === '/farms') return Promise.resolve({ data: { data: { items: [{ id: 3, name: 'Karnal Wheat Estate' }] } } });
      if (url === '/finance/loans') return Promise.resolve({ data: { data: { items: [] } } });
      if (url === '/finance/credit-scores') return Promise.resolve({ data: { data: { items: scoreRows } } });
      return Promise.resolve({ data: { data: { items: [] } } });
    });

    apiClient.post.mockImplementation((url) => {
      if (url === '/finance/credit-scores') {
        const rep = {
          id: 1,
          report_code: 'CRSCORE-88AA',
          farm_name: 'Karnal Wheat Estate',
          credit_score: 812,
          risk_grade: 'AA',
          recommended_credit_limit: 720000,
          debt_service_coverage_ratio: 2.5,
          income_stability_score: 215,
          repayment_history_score: 190,
          contract_coverage_score: 210,
          insurance_protection_score: 197,
        };
        scoreRows = [rep];
        return Promise.resolve({ data: { data: rep } });
      }
      return Promise.resolve({ data: { data: {} } });
    });

    render(
      <MemoryRouter>
        <FinancePage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByRole('button', { name: /Loans & Break-Even/i })).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: /Loans & Break-Even/i }));

    await user.click(screen.getByRole('button', { name: /Evaluate Farm Credit Score/i }));
    await waitFor(() => expect(screen.getByText('812/1000')).toBeInTheDocument());
    expect(screen.getByText('CRSCORE-88AA')).toBeInTheDocument();
  });
});
