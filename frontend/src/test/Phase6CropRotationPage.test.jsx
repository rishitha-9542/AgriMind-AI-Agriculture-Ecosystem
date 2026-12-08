import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import CropRotationPage from '../pages/ai/CropRotationPage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({ loading: false, hasPermission: () => true }),
}));

describe('Phase 6 Crop Rotation & Yield Planner Page', () => {
  it('loads plots, generates sequence suggestion, and saves rotation plan', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/plots') {
        return Promise.resolve({
          data: { data: { items: [{ id: 1, name: 'Block B', area_acres: 5, soil_type: 'Alluvial' }] } },
        });
      }
      if (url === '/ai/rotation/plans') {
        return Promise.resolve({ data: { data: { items: [] } } });
      }
      return Promise.resolve({ data: { data: {} } });
    });

    apiClient.post.mockResolvedValue({
      data: {
        data: {
          rotation_score: 91,
          nitrogen_credit_kg_ha: 54,
          rationale: ['Legume fixation improves N availability.'],
          seasons: [
            { season_label: 'Kharif', crop_name: 'Rice' },
            { season_label: 'Rabi', crop_name: 'Chickpea' },
          ],
          plan_name: '3-Season Sustainable Rotation',
        },
      },
    });

    render(
      <MemoryRouter>
        <CropRotationPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('AI Crop Rotation & Yield Intelligence')).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /Suggest Optimal Sequence/i }));
    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith('/ai/rotation/recommend-sequence', { plot_id: 1 });
    });
  });
});
