import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import CropInsurancePage from '../pages/finance/CropInsurancePage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    loading: false,
    hasPermission: (p) => ['finance:read', 'finance:manage'].includes(p),
  }),
}));

describe('Phase 6 Crop Insurance & Claims Page', () => {
  it('enrolls policy and runs parametric trigger check', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/farms') {
        return Promise.resolve({ data: { data: { items: [{ id: 1, name: 'Marathwada Farm' }] } } });
      }
      if (url === '/finance/insurance/policies') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 21,
                  policy_number: 'POL-TEST1',
                  crop_name: 'Soybean',
                  scheme_name: 'PMFBY',
                  sum_insured: 120000,
                  farmer_premium_share: 2400,
                  subsidy_amount: 3600,
                  status: 'active',
                },
              ],
            },
          },
        });
      }
      if (url === '/finance/insurance/claims') {
        return Promise.resolve({ data: { data: { items: [] } } });
      }
      if (url === '/finance/insurance/policies/21/parametric-check') {
        return Promise.resolve({
          data: {
            data: {
              policy_number: 'POL-TEST1',
              observed_weather_days: 5,
              observed_rainfall_mm: 0,
              computed_rainfall_deficit_pct: 100,
              policy_trigger_threshold_pct: 30,
              parametric_trigger_met: true,
            },
          },
        });
      }
      return Promise.resolve({ data: { data: {} } });
    });

    render(
      <MemoryRouter>
        <CropInsurancePage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Crop Insurance & Weather Loss Claims')).toBeInTheDocument();
      expect(screen.getByText(/POL-TEST1/)).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /Check Trigger/i }));
    await waitFor(() => {
      expect(apiClient.get).toHaveBeenCalledWith('/finance/insurance/policies/21/parametric-check');
    });
  });
});
