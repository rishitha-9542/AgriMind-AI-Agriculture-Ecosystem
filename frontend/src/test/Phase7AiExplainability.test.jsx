import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import CropRecommendationPage from '../pages/ai/CropRecommendationPage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    loading: false,
    hasPermission: () => true,
  }),
}));

describe('Phase 7A Crop Recommendation Explainability UI', () => {
  it('loads explanation for history item and renders feature contributions', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/ai/models/status') {
        return Promise.resolve({
          data: { data: { crop_recommendation: { ready: true, status: 'ready', active_model: { version: 'rf_v2', algorithm: 'RF' } } } },
        });
      }
      if (url === '/ai/crop-recommendations') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 14,
                  recommended_crop: 'rice',
                  confidence_score: 0.91,
                  model_version: 'rf_v2',
                  inputs: { nitrogen: 90, phosphorus: 42, potassium: 43, ph: 6.5, temperature_c: 24, humidity_pct: 80, rainfall_mm: 200 },
                  created_at: '2026-12-08T03:00:00',
                },
              ],
              pagination: null,
            },
          },
        });
      }
      if (url === '/ai/crop-recommendations/14/explain') {
        return Promise.resolve({
          data: {
            data: {
              recommendation_id: 14,
              recommended_crop: 'rice',
              confidence_score: 0.91,
              model_version: 'rf_v2',
              explanation: {
                summary: 'Decision led by nitrogen, potassium with 0 limiting parameter(s).',
                feature_contributions: [
                  {
                    feature: 'nitrogen',
                    model_importance_pct: 28.5,
                    alignment_score_pct: 94.0,
                    impact_direction: 'positive',
                    guidance: 'Within target agronomic window.',
                  },
                ],
              },
            },
          },
        });
      }
      return Promise.resolve({ data: { data: { items: [] } } });
    });

    render(
      <MemoryRouter>
        <CropRecommendationPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Explain/i })).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /Explain/i }));
    await waitFor(() => {
      expect(screen.getByText('Explainable Feature Drivers')).toBeInTheDocument();
    });
    expect(screen.getByText('28.5%')).toBeInTheDocument();
  });
});
