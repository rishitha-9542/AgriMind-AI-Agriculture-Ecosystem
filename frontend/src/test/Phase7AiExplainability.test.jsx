import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import CropRecommendationPage from '../pages/ai/CropRecommendationPage';
import DiseaseDetectionPage from '../pages/ai/DiseaseDetectionPage';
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

  it('renders confidence calibration panel on DiseaseDetectionPage scan result', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/ai/models/status') {
        return Promise.resolve({
          data: { data: { disease_detection: { ready: true, status: 'ready', active_model: { version: 'cnn_v2' } } } },
        });
      }
      return Promise.resolve({ data: { data: { items: [] } } });
    });
    apiClient.post.mockResolvedValueOnce({
      data: {
        data: {
          predicted_disease: 'Tomato___Early_blight',
          confidence_score: 0.61,
          severity_level: 'moderate',
          affected_area_pct: 18,
          model_version: 'cnn_v2',
          image_quality: { width: 128, height: 128, is_blurry: true },
          top_predictions: [
            { disease: 'Tomato___Early_blight', confidence: 0.61 },
            { disease: 'Tomato___Late_blight', confidence: 0.35 },
          ],
          treatment_advice: { symptoms: 'Spots', organic_treatment: ['Neem'], chemical_treatment: [], prevention: [] },
          confidence_report: {
            confidence_tier: 'low_review_recommended',
            runner_up_margin: 0.26,
            normalized_entropy: 0.72,
            review_recommended: true,
            review_reasons: ['Primary class confidence below 65% threshold.'],
            differential_diagnosis: { disease: 'Tomato___Late_blight', confidence: 0.35 },
          },
        },
      },
    });

    render(
      <MemoryRouter>
        <DiseaseDetectionPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Upload Leaf Sample')).toBeInTheDocument();
    });

    const file = new File(['dummy'], 'leaf.png', { type: 'image/png' });
    const fileInput = document.querySelector('input[type="file"]');
    await user.upload(fileInput, file);
    await user.click(screen.getByRole('button', { name: /Analyze Leaf Disease/i }));

    await waitFor(() => {
      expect(screen.getByText('Confidence Calibration Telemetry')).toBeInTheDocument();
    });
    expect(screen.getByText(/Primary class confidence below 65%/i)).toBeInTheDocument();
  });
});
