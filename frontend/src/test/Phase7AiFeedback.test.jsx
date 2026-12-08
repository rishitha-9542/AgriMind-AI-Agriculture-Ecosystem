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

describe('Phase 7A AI Feedback Loop UI', () => {
  it('submits outcome feedback for an explained crop recommendation', async () => {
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
                  id: 21,
                  recommended_crop: 'maize',
                  confidence_score: 0.89,
                  model_version: 'rf_v2',
                  inputs: { nitrogen: 85, phosphorus: 40, potassium: 40, ph: 6.4, temperature_c: 26, humidity_pct: 70, rainfall_mm: 180 },
                  created_at: '2026-12-08T03:00:00',
                },
              ],
              pagination: null,
            },
          },
        });
      }
      if (url === '/ai/feedback/accuracy-summary') {
        return Promise.resolve({
          data: { data: { total_feedback: 3, avg_rating: 4.7, adoption_rate_pct: 100 } },
        });
      }
      if (url === '/ai/crop-recommendations/21/explain') {
        return Promise.resolve({
          data: {
            data: {
              recommendation_id: 21,
              recommended_crop: 'maize',
              confidence_score: 0.89,
              model_version: 'rf_v2',
              explanation: { summary: 'Balanced NPK.', feature_contributions: [] },
            },
          },
        });
      }
      return Promise.resolve({ data: { data: { items: [] } } });
    });
    apiClient.post.mockResolvedValue({ data: { data: { id: 1, rating_1_to_5: 5 } } });

    render(
      <MemoryRouter>
        <CropRecommendationPage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByRole('button', { name: /Explain/i })).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: /Explain/i }));

    await waitFor(() => expect(screen.getByText('Outcome Feedback Loop')).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: /Submit Feedback/i }));

    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith(
        '/ai/feedback',
        expect.objectContaining({ recommendation_id: 21, rating_1_to_5: 5, adoption_status: 'adopted' })
      );
    });
  });
});
