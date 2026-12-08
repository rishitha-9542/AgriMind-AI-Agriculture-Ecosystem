import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import CropInsurancePage from '../pages/finance/CropInsurancePage';
import apiClient from '../api/client';
import { financeForecastApi } from '../api/financeForecast';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../api/financeForecast', () => ({
  financeForecastApi: {
    listPolicies: vi.fn(),
    listClaims: vi.fn(),
    runFarmParametricAudit: vi.fn(),
  },
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({ loading: false, hasPermission: () => true }),
}));

describe('Phase 7C Parametric Insurance Audit UI', () => {
  it('runs farm-wide parametric trigger audit and renders auto-filed summary', async () => {
    const user = userEvent.setup();
    apiClient.get.mockResolvedValue({ data: { data: { items: [{ id: 8, name: 'Parbhani Farm' }] } } });
    financeForecastApi.listPolicies.mockResolvedValue([
      {
        id: 4,
        policy_number: 'POL-8080',
        crop_name: 'Cotton',
        scheme_name: 'PMFBY',
        sum_insured: 150000,
        farmer_premium_share: 2500,
        subsidy_amount: 5000,
        status: 'active',
      },
    ]);
    financeForecastApi.listClaims.mockResolvedValue([]);
    financeForecastApi.runFarmParametricAudit.mockResolvedValue({
      farm_id: 8,
      farm_name: 'Parbhani Farm',
      policies_scanned: 1,
      triggered_count: 1,
      microclimate_extreme_events_count: 2,
      auto_filed_claims: [{ claim_number: 'CLM-AUTO1' }],
      results: [],
    });

    render(
      <MemoryRouter>
        <CropInsurancePage />
      </MemoryRouter>
    );

    await waitFor(() =>
      expect(screen.getByRole('button', { name: /Run Farm Parametric Audit/i })).toBeInTheDocument()
    );
    await user.click(screen.getByRole('button', { name: /Run Farm Parametric Audit/i }));
    await waitFor(() =>
      expect(screen.getByText(/Farm Parametric Insurance Audit — Parbhani Farm/i)).toBeInTheDocument()
    );
    expect(screen.getByText(/Triggered Policies: 1/i)).toBeInTheDocument();
  });
});
