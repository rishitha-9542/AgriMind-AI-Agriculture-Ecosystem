import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import SoilManagementPage from '../pages/soil/SoilManagementPage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    loading: false,
    hasPermission: (p) => ['soil:read', 'soil:manage'].includes(p),
  }),
}));

describe('Phase 7A Soil Trend Intelligence UI', () => {
  it('renders nutrient velocity and degradation radar inside SoilManagementPage', async () => {
    apiClient.get.mockImplementation((url) => {
      if (url === '/soil/overview') {
        return Promise.resolve({ data: { data: { total_soil_tests: 3, plots_tested: 1, rating_distribution: { optimal: 0 }, lab_reports: { verified: 1, pending: 0 }, plots_needing_attention: [] } } });
      }
      if (url === '/farms') {
        return Promise.resolve({ data: { data: { items: [{ id: 1, name: 'Degrading Farm' }] } } });
      }
      if (url === '/plots') {
        return Promise.resolve({ data: { data: { items: [{ id: 5, farm_id: 1, name: 'Slope Strip A', plot_code: 'P5' }] } } });
      }
      if (url === '/soil/plots/5/analysis') {
        return Promise.resolve({
          data: {
            data: {
              has_tests: true,
              latest_test: { health_rating: 'deficient' },
              sample_count: 3,
              soil_health_index: 54,
              health_rating: 'deficient',
              diagnostics: {
                nitrogen: { value: 48, status: 'deficient' },
                phosphorus: { value: 39, status: 'optimal' },
                potassium: { value: 58, status: 'optimal' },
                ph: { value: 5.8, classification: 'moderately_acidic' },
              },
              recommendations: [],
              trend_points: [{ test_id: 1, sample_date: '2026-12-01', sample_code: 'S1', nitrogen_kg_ha: 48, phosphorus_kg_ha: 39, potassium_kg_ha: 58, ph: 5.8, health_rating: 'deficient' }],
            },
          },
        });
      }
      if (url === '/soil/plots/5/trend-intelligence') {
        return Promise.resolve({
          data: {
            data: {
              sample_count: 3,
              trajectory_score: 45.0,
              trajectory_status: 'degrading',
              early_warnings: ['Rapid Nitrogen depletion (-15.5 kg/ha per 30d).'],
              metric_trends: [{ metric: 'nitrogen_kg_ha', label: 'Nitrogen (kg/ha)', first_value: 95, latest_value: 48, total_delta: -47, slope_per_30d: -15.5, direction: 'declining' }],
            },
          },
        });
      }
      return Promise.resolve({ data: { data: { items: [], pagination: null } } });
    });

    render(
      <MemoryRouter>
        <SoilManagementPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Nutrient Velocity & Soil Degradation Radar')).toBeInTheDocument();
    });
    expect(screen.getByText(/Rapid Nitrogen depletion/i)).toBeInTheDocument();
  });
});
