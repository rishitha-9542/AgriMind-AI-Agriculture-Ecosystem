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

describe('Phase 7A AiModelsPage Monitoring & Rollback', () => {
  it('displays health snapshots and triggers snapshot capture', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/ai/models/status') {
        return Promise.resolve({
          data: { data: { crop_recommendation: { ready: true, status: 'ready', active_model: { version: 'rf_v2', algorithm: 'RF' } } } },
        });
      }
      if (url === '/ai/models') {
        return Promise.resolve({
          data: {
            data: [
              { id: 2, task_type: 'crop_recommendation', version: 'rf_v2', algorithm: 'RF', metrics: { accuracy: 0.99 }, artifact_exists: true, is_active: true },
            ],
          },
        });
      }
      return Promise.resolve({
        data: {
          data: {
            snapshots: [
              { id: 10, task_type: 'crop_recommendation', model_version: 'rf_v2', health_status: 'healthy', predictions_total: 12, avg_confidence: 0.92, low_confidence_rate_pct: 0 },
            ],
            rollback_candidates: { crop_recommendation: [{ id: 1, version: 'rf_v1' }] },
          },
        },
      });
    });

    apiClient.post.mockResolvedValueOnce({ data: { data: { health_status: 'healthy', predictions_total: 13 } } });

    render(
      <MemoryRouter>
        <AiModelsPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Production Health Snapshots & Rollback')).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /Snapshot Health/i }));
    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith('/ai/models/2/health-snapshot', {});
    });
  });
});
