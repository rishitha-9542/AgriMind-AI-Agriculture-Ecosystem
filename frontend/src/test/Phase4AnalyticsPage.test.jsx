import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import apiClient from '../api/client';
import { AuthProvider } from '../context/AuthContext';
import AnalyticsPage from '../pages/analytics/AnalyticsPage';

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

describe('Phase 4 Advanced Analytics Page', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.setItem('agrimind_access_token', 'analytics-token');

    apiClient.get.mockImplementation((url) => {
      if (url === '/auth/me') {
        return Promise.resolve({
          data: { data: { id: 1, full_name: 'Analytics Farmer', role: 'farmer', permissions: ['analytics:read'] } },
        });
      }
      if (url === '/analytics/overview') {
        return Promise.resolve({
          data: {
            data: {
              scope: 'user',
              farms: { total_farms: 2, total_acreage: 18.5, total_plots: 5, active_plots: 4 },
              ai_insights: { crop_recommendations_count: 3, disease_detections_count: 2, severe_disease_alerts: 1 },
              soil_and_irrigation: { soil_tests_count: 4, optimal_soil_pct: 75.0, active_irrigation_schedules: 2, total_water_liters: 8400 },
              inventory: { total_stock_value: 24500, low_or_expired_alerts: 1 },
              equipment: { total_assets: 1, rental_bookings_count: 2, rental_revenue_settled: 4800 },
              marketplace: { active_listings: 3, orders_count: 2, gross_sales: 32000, settled_farmer_payouts: 31360 },
              finance: { total_income: 75000, total_expense: 30000, net_profit: 45000, roi_pct: 150.0 },
              schemes: { applications_count: 1, approved_or_disbursed_count: 1, disbursed_subsidies_amount: 12000 },
              community_and_advisory: { consultations_total: 2, consultations_resolved: 2, community_posts: 5, community_resolved_posts: 3 },
              logistics: { shipments_total: 2, delivered_shipments: 2, on_time_rate_pct: 100.0, total_cargo_kg: 1900 },
            },
          },
        });
      }
      if (url === '/analytics/farm-performance') {
        return Promise.resolve({
          data: {
            data: [
              {
                farm_id: 1,
                farm_name: 'Sahyadri Orchard',
                district: 'Nashik',
                acreage: 12,
                plots_count: 3,
                soil_tests_count: 2,
                water_liters: 5000,
                income: 75000,
                expense: 30000,
                net_profit: 45000,
                roi_pct: 150,
                shipments_count: 2,
              },
            ],
          },
        });
      }
      if (url === '/analytics/trends') {
        return Promise.resolve({
          data: { data: [{ month: '2026-12', income: 75000, expense: 30000, net_profit: 45000, marketplace_sales: 32000, shipments_count: 2 }] },
        });
      }
      if (url === '/analytics/benchmarks') {
        return Promise.resolve({
          data: { data: { farms_evaluated: 1, avg_roi_pct: 150, top_profit_farm: { farm_name: 'Sahyadri Orchard', net_profit: 45000 } } },
        });
      }
      return Promise.reject(new Error(`Unexpected GET ${url}`));
    });
  });

  it('renders cross-module KPIs and farm performance breakdown', async () => {
    render(
      <AuthProvider>
        <MemoryRouter>
          <AnalyticsPage />
        </MemoryRouter>
      </AuthProvider>
    );

    expect(await screen.findByText('Advanced Ecosystem Analytics')).toBeInTheDocument();
    expect(await screen.findByText('Sahyadri Orchard')).toBeInTheDocument();
    expect(screen.getByText('ROI: 150%')).toBeInTheDocument();
    expect(screen.getByText('75% Optimal Soil')).toBeInTheDocument();
    expect(screen.getByText(/Average Farm ROI:/i)).toBeInTheDocument();
    expect(screen.getByText('2026-12')).toBeInTheDocument();
  });
});
