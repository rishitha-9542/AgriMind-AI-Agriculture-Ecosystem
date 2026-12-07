import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import apiClient from '../api/client';
import { AuthProvider } from '../context/AuthContext';
import FinancePage from '../pages/finance/FinancePage';

vi.mock('../api/client', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    patch: vi.fn(),
    delete: vi.fn(),
  },
  tokenStorage: {
    getAccess: vi.fn(() => localStorage.getItem('agrimind_access_token')),
    getRefresh: vi.fn(() => null),
    setTokens: vi.fn(),
    clear: vi.fn(),
  },
  extractErrorMessage: (err, fallback = 'Error') => err?.response?.data?.message || err?.message || fallback,
}));

describe('Phase 4 Farm Finance & Profitability Page', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.setItem('agrimind_access_token', 'fin-token');

    apiClient.get.mockImplementation((url) => {
      if (url === '/auth/me') {
        return Promise.resolve({
          data: { data: { id: 2, full_name: 'Finance Farmer', role: 'farmer', permissions: ['finance:read', 'finance:manage'] } },
        });
      }
      if (url === '/farms') {
        return Promise.resolve({ data: { data: { items: [{ id: 1, name: 'Golden Farm' }] } } });
      }
      if (url === '/finance/profitability') {
        return Promise.resolve({
          data: {
            data: {
              summary: {
                total_income: 50000,
                total_expense: 20000,
                net_profit: 30000,
                roi_pct: 150,
                profit_margin_pct: 60,
                total_acres: 10,
                revenue_per_acre: 5000,
                cost_per_acre: 2000,
              },
              by_crop: [{ crop_name: 'Wheat', income: 50000, expense: 20000, net_profit: 30000, roi_pct: 150 }],
              by_expense_category: [{ category: 'seeds', total_amount: 10000, share_pct: 50 }],
              monthly_cashflow: [{ month: '2026-12', income: 50000, expense: 20000, net_cashflow: 30000 }],
            },
          },
        });
      }
      if (url === '/finance/transactions') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 11,
                  ledger_code: 'FIN-1234',
                  transaction_date: '2026-12-05',
                  entry_type: 'income',
                  category: 'harvest_sale',
                  crop_name: 'Wheat',
                  amount: 50000,
                },
              ],
              pagination: { page: 1, pages: 1, total: 1 },
            },
          },
        });
      }
      if (url === '/finance/budgets') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 5,
                  season: 'Rabi-2026',
                  category: 'fertilizer',
                  farm_name: 'Golden Farm',
                  allocated_amount: 15000,
                  spent_amount: 18000,
                  utilization_pct: 120,
                  is_over_budget: true,
                },
              ],
            },
          },
        });
      }
      if (url === '/finance/loans') {
        return Promise.resolve({ data: { data: { items: [], pagination: { page: 1, pages: 1, total: 0 } } } });
      }
      return Promise.reject(new Error(`Unexpected GET ${url}`));
    });
  });

  it('renders crop ROI table, ledger transactions, and over-budget alerts', async () => {
    render(
      <AuthProvider>
        <MemoryRouter>
          <FinancePage />
        </MemoryRouter>
      </AuthProvider>
    );

    await waitFor(() => {
      expect(screen.getByText('Wheat')).toBeInTheDocument();
      expect(screen.getAllByText('150%').length).toBeGreaterThanOrEqual(1);
    });

    fireEvent.click(screen.getByRole('button', { name: /Ledger/i }));
    await waitFor(() => {
      expect(screen.getByText('FIN-1234')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Budgets' }));
    await waitFor(() => {
      expect(screen.getByText('Over Budget')).toBeInTheDocument();
    });

    apiClient.post.mockResolvedValue({
      data: {
        data: {
          total_cost: 20000,
          breakeven_price_per_unit: 20,
          breakeven_yield_units: 444.4,
          projected_net_profit: 25000,
        },
      },
    });
    fireEvent.click(screen.getByRole('button', { name: /Loans & Break-Even/i }));
    fireEvent.click(await screen.findByRole('button', { name: /Run Break-Even Model/i }));
    expect(await screen.findByText('₹20/unit')).toBeInTheDocument();
  });
});
