import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { vi } from 'vitest';
import FarmDetailPage from '../pages/farms/FarmDetailPage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn(), put: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    user: { id: 1 },
    loading: false,
    hasPermission: () => false,
  }),
}));

describe('Phase 7A Farm AI Agronomy Briefing UI', () => {
  it('renders unified AI Agronomy Briefing card inside FarmDetailPage', async () => {
    apiClient.get.mockImplementation((url) => {
      if (url === '/farms/9') {
        return Promise.resolve({
          data: {
            data: {
              id: 9,
              farm_code: 'FRM-009',
              name: 'Riverbend Farm',
              district: 'Satara',
              state: 'Maharashtra',
              owner_name: 'Rishitha',
              total_area_acres: 10,
              ownership_type: 'owned',
              is_active: true,
              plots: [],
            },
          },
        });
      }
      if (url === '/plots/metadata') {
        return Promise.resolve({ data: { data: { soil_types: ['Loamy'], irrigation_types: ['Drip'], plot_statuses: ['active'] } } });
      }
      if (url === '/ai/farms/9/insights') {
        return Promise.resolve({
          data: {
            data: {
              farm_id: 9,
              readiness_tier: 'monitor',
              open_anomaly_count: 1,
              active_outbreak_count: 1,
              lowest_soil_trajectory_score: 68.5,
              latest_forecasts: [{ crop_name: 'Wheat', p50_kg_per_acre: 1850 }],
              priority_actions: ['Active district outbreak: Stripe Rust on Wheat.'],
            },
          },
        });
      }
      return Promise.resolve({ data: { data: {} } });
    });

    render(
      <MemoryRouter initialEntries={['/farms/9']}>
        <Routes>
          <Route path="/farms/:farmId" element={<FarmDetailPage />} />
        </Routes>
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByText('AI Agronomy Briefing')).toBeInTheDocument());
    expect(screen.getByText('Wheat (1850 kg/ac)')).toBeInTheDocument();
    expect(screen.getByText('68.5/100')).toBeInTheDocument();
    expect(screen.getByText(/Stripe Rust on Wheat/i)).toBeInTheDocument();
  });
});
