import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import apiClient from '../api/client';
import { AuthProvider } from '../context/AuthContext';
import CropRecommendationPage from '../pages/ai/CropRecommendationPage';
import DiseaseDetectionPage from '../pages/ai/DiseaseDetectionPage';
import AiModelsPage from '../pages/ai/AiModelsPage';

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

function renderWithAuth(ui) {
  return render(
    <AuthProvider>
      <MemoryRouter>{ui}</MemoryRouter>
    </AuthProvider>
  );
}

describe('Phase 2 AI Pages', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.setItem('agrimind_access_token', 'ai-token');
  });

  it('shows MODEL_NOT_TRAINED banner and disables prediction when crop model is absent', async () => {
    apiClient.get.mockImplementation((url) => {
      if (url === '/auth/me') {
        return Promise.resolve({
          data: { data: { id: 2, full_name: 'Farmer A', role: 'farmer', permissions: ['ai:predict', 'ai:history_read'] } },
        });
      }
      if (url === '/ai/models/status') {
        return Promise.resolve({
          data: {
            data: {
              crop_recommendation: { ready: false, status: 'not_trained', message: 'No trained local model artifact found.' },
            },
          },
        });
      }
      if (url === '/farms' || url === '/plots' || url === '/ai/crop-recommendations') {
        return Promise.resolve({ data: { data: { items: [], pagination: { page: 1, pages: 1, total: 0 } } } });
      }
      return Promise.reject(new Error(`Unexpected GET ${url}`));
    });

    renderWithAuth(<CropRecommendationPage />);

    await waitFor(() => {
      expect(screen.getByText(/Local Model Not Trained \(MODEL_NOT_TRAINED\)/i)).toBeInTheDocument();
    });
    expect(screen.getByRole('button', { name: /Predict Suitable Crop/i })).toBeDisabled();
  });

  it('submits crop parameters and renders top candidates and soil diagnostics when model is ready', async () => {
    apiClient.get.mockImplementation((url) => {
      if (url === '/auth/me') {
        return Promise.resolve({
          data: { data: { id: 2, full_name: 'Farmer A', role: 'farmer', permissions: ['ai:predict', 'ai:history_read'] } },
        });
      }
      if (url === '/ai/models/status') {
        return Promise.resolve({
          data: {
            data: {
              crop_recommendation: {
                ready: true,
                status: 'ready',
                active_model: { version: 'v1.0.0', algorithm: 'RandomForestClassifier' },
              },
            },
          },
        });
      }
      if (url === '/farms' || url === '/plots' || url === '/ai/crop-recommendations') {
        return Promise.resolve({ data: { data: { items: [], pagination: { page: 1, pages: 1, total: 0 } } } });
      }
      return Promise.reject(new Error(`Unexpected GET ${url}`));
    });

    apiClient.post.mockResolvedValueOnce({
      data: {
        data: {
          id: 1,
          recommended_crop: 'rice',
          confidence_score: 0.92,
          model_version: 'v1.0.0',
          top_candidates: [
            { crop: 'rice', confidence: 0.92 },
            { crop: 'maize', confidence: 0.05 },
          ],
          soil_analysis: {
            fertility_summary: 'Balanced soil & climate profile',
            parameters: {
              ph: { value: 6.5, unit: 'pH', status: 'optimal', note: 'Soil pH is favorable.' },
            },
          },
        },
      },
    });

    renderWithAuth(<CropRecommendationPage />);

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Predict Suitable Crop/i })).not.toBeDisabled();
    });

    fireEvent.click(screen.getByRole('button', { name: /Predict Suitable Crop/i }));

    await waitFor(() => {
      expect(screen.getByText('Recommended crop: rice')).toBeInTheDocument();
    });
    expect(screen.getByText('Balanced soil & climate profile')).toBeInTheDocument();
  });

  it('shows MODEL_NOT_TRAINED banner on DiseaseDetectionPage when CNN is untrained', async () => {
    apiClient.get.mockImplementation((url) => {
      if (url === '/auth/me') {
        return Promise.resolve({
          data: { data: { id: 2, full_name: 'Farmer A', role: 'farmer', permissions: ['ai:predict', 'ai:history_read'] } },
        });
      }
      if (url === '/ai/models/status') {
        return Promise.resolve({
          data: {
            data: {
              disease_detection: { ready: false, status: 'not_trained', message: 'No CNN trained yet.' },
            },
          },
        });
      }
      if (url === '/farms' || url === '/plots' || url === '/ai/disease-detections') {
        return Promise.resolve({ data: { data: { items: [], pagination: { page: 1, pages: 1, total: 0 } } } });
      }
      return Promise.reject(new Error(`Unexpected GET ${url}`));
    });

    renderWithAuth(<DiseaseDetectionPage />);

    await waitFor(() => {
      expect(screen.getByText(/Local CNN Not Trained \(MODEL_NOT_TRAINED\)/i)).toBeInTheDocument();
    });
    expect(screen.getByRole('button', { name: /Analyze Leaf Disease/i })).toBeDisabled();
  });

  it('uploads leaf image and renders disease diagnosis, severity, and treatment on DiseaseDetectionPage', async () => {
    global.URL.createObjectURL = vi.fn(() => 'blob:mock-leaf-preview');
    global.URL.revokeObjectURL = vi.fn();

    apiClient.get.mockImplementation((url) => {
      if (url === '/auth/me') {
        return Promise.resolve({
          data: { data: { id: 2, full_name: 'Farmer A', role: 'farmer', permissions: ['ai:predict', 'ai:history_read'] } },
        });
      }
      if (url === '/ai/models/status') {
        return Promise.resolve({
          data: {
            data: {
              disease_detection: {
                ready: true,
                status: 'ready',
                active_model: { version: 'v1.0.0', algorithm: 'LocalLeafCNN' },
              },
            },
          },
        });
      }
      if (url === '/farms' || url === '/plots' || url === '/ai/disease-detections') {
        return Promise.resolve({ data: { data: { items: [], pagination: { page: 1, pages: 1, total: 0 } } } });
      }
      return Promise.reject(new Error(`Unexpected GET ${url}`));
    });

    apiClient.post.mockResolvedValueOnce({
      data: {
        data: {
          id: 11,
          crop_name: 'Tomato',
          predicted_disease: 'Tomato___Early_blight',
          confidence_score: 0.94,
          severity_level: 'moderate',
          affected_area_pct: 22.5,
          model_version: 'v1.0.0',
          image_url: '/api/v1/ai/disease-detections/image/sample.png',
          image_quality: { width: 256, height: 256, is_blurry: false },
          top_predictions: [{ disease: 'Tomato___Early_blight', confidence: 0.94 }],
          treatment_advice: {
            disease_display_name: 'Early Blight (Alternaria)',
            symptoms: 'Dark brown concentric ring lesions.',
            organic_treatment: ['Apply neem oil spray.'],
            chemical_treatment: ['Apply protectant fungicide.'],
            prevention: ['Use drip irrigation.'],
          },
        },
      },
    });

    const { container } = renderWithAuth(<DiseaseDetectionPage />);

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Analyze Leaf Disease/i })).not.toBeDisabled();
    });

    const fileInput = container.querySelector('input[type="file"]');
    const leafFile = new File([new Uint8Array([137, 80, 78, 71])], 'tomato_blight.png', { type: 'image/png' });
    fireEvent.change(fileInput, { target: { files: [leafFile] } });
    fireEvent.click(screen.getByRole('button', { name: /Analyze Leaf Disease/i }));

    await waitFor(() => {
      expect(screen.getByText('Scan complete: Tomato___Early_blight')).toBeInTheDocument();
    });
    expect(screen.getByText('Early Blight (Alternaria)')).toBeInTheDocument();
    expect(screen.getByText('Severity: moderate')).toBeInTheDocument();
    expect(screen.getByText('22.5%')).toBeInTheDocument();
    expect(screen.getByText('Apply neem oil spray.')).toBeInTheDocument();
  });

  it('renders AiModelsPage and allows syncing and activating local versions', async () => {
    apiClient.get.mockImplementation((url) => {
      if (url === '/auth/me') {
        return Promise.resolve({
          data: { data: { id: 1, full_name: 'Admin', role: 'admin', permissions: ['ai:models_manage'] } },
        });
      }
      if (url === '/ai/models/status') {
        return Promise.resolve({
          data: {
            data: {
              crop_recommendation: { ready: true, status: 'ready', message: 'Ready', active_model: { version: 'v1.0.0', algorithm: 'RandomForestClassifier' } },
            },
          },
        });
      }
      if (url === '/ai/models') {
        return Promise.resolve({
          data: {
            data: [
              { id: 1, task_type: 'crop_recommendation', version: 'v1.0.0', algorithm: 'RandomForestClassifier', metrics: { accuracy: 0.95, f1_macro: 0.94 }, artifact_exists: true, is_active: true },
              { id: 2, task_type: 'crop_recommendation', version: 'v1.1.0', algorithm: 'ExtraTreesClassifier', metrics: { accuracy: 0.97, f1_macro: 0.97 }, artifact_exists: true, is_active: false },
            ],
          },
        });
      }
      return Promise.reject(new Error(`Unexpected GET ${url}`));
    });
    apiClient.patch.mockResolvedValueOnce({ data: { data: { id: 2, is_active: true } } });

    renderWithAuth(<AiModelsPage />);

    await waitFor(() => {
      expect(screen.getByText('Local AI Model Registry')).toBeInTheDocument();
    });
    expect(screen.getByText('ExtraTreesClassifier')).toBeInTheDocument();

    const activateBtns = screen.getAllByRole('button', { name: 'Activate' });
    fireEvent.click(activateBtns[1]);

    await waitFor(() => {
      expect(screen.getByText('Activated crop_recommendation v1.1.0.')).toBeInTheDocument();
    });
  });
});
