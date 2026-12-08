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

vi.mock('../api/crop_rotation', () => ({
  aiRotationApi: {
    listPlans: vi.fn().mockResolvedValue([]),
    recommendSequence: vi.fn(),
    createPlan: vi.fn(),
    simulateYield: vi.fn(),
  },
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({ loading: false }),
}));

describe('Phase 7A Quantile Yield Forecast UI', () => {
  it('switches to Quantile Yield Forecast tab and generates P10/P50/P90 forecast', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/plots') {
        return Promise.resolve({ data: { data: { items: [{ id: 5, name: 'North Loam', area_acres: 4.5 }] } } });
      }
      if (url === '/ai/yield-forecasts') {
        return Promise.resolve({ data: { data: { items: [] } } });
      }
      return Promise.resolve({ data: { data: { items: [] } } });
    });

    apiClient.post.mockResolvedValue({
      data: {
        data: {
          id: 99,
          plot_id: 5,
          plot_name: 'North Loam',
          crop_name: 'Wheat',
          p10_kg_per_acre: 1590,
          p50_kg_per_acre: 1850,
          p90_kg_per_acre: 2070,
          p50_total_kg: 8325,
          estimated_revenue_inr_p50: 199800,
          uncertainty_band_pct: 14,
          factors: { yield_gap_advice: ['Agronomic fertility and moisture indicators are aligned near P90 potential.'] },
        },
      },
    });

    render(
      <MemoryRouter>
        <CropRotationPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Quantile Yield Forecast/i })).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /Quantile Yield Forecast/i }));
    await user.click(screen.getByRole('button', { name: /Generate P10\/P50\/P90 Forecast/i }));

    await waitFor(() => {
      expect(screen.getByText('1850 kg/ac')).toBeInTheDocument();
    });
    expect(screen.getByText('1590 kg/ac')).toBeInTheDocument();
    expect(screen.getByText('2070 kg/ac')).toBeInTheDocument();
  });
});
