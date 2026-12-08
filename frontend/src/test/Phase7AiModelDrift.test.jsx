import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import AiModelsPage from '../pages/ai/AiModelsPage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn(), patch: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

describe('Phase 7A Model Drift Evaluation UI', () => {
  it('renders drift reports and triggers drift check on a model', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/ai/models/status') {
        return Promise.resolve({ data: { data: {} } });
      }
      if (url === '/ai/models') {
        return Promise.resolve({
          data: {
            data: [
              {
                id: 7,
                task_type: 'crop_recommendation',
                version: 'rf_v2',
                algorithm: 'RF',
                metrics: { accuracy: 0.94, f1_macro: 0.93 },
                artifact_exists: true,
                is_active: true,
              },
            ],
          },
        });
      }
      if (url === '/ai/models/monitoring') {
        return Promise.resolve({ data: { data: { snapshots: [], rollback_candidates: {} } } });
      }
      if (url === '/ai/models/drift-reports') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 3,
                  task_type: 'crop_recommendation',
                  model_version: 'rf_v2',
                  sample_size: 24,
                  overall_psi: 0.52,
                  avg_confidence: 0.62,
                  drift_status: 'significant_drift',
                  retraining_recommended: true,
                },
              ],
            },
          },
        });
      }
      return Promise.resolve({ data: { data: {} } });
    });

    apiClient.post.mockResolvedValue({
      data: { data: { drift_status: 'significant_drift', overall_psi: 0.52 } },
    });

    render(
      <MemoryRouter>
        <AiModelsPage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByText(/Feature & Prediction Drift \(PSI\)/i)).toBeInTheDocument());
    expect(screen.getByText('Retrain Advised')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /Check Drift/i }));
    await waitFor(() => expect(apiClient.post).toHaveBeenCalledWith('/ai/models/7/drift-check', {}));
  });
});
