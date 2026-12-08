import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import WeatherClimatePage from '../pages/weather/WeatherClimatePage';
import apiClient from '../api/client';
import { weatherApi } from '../api/weather';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../api/weather', () => ({
  weatherApi: {
    listObservations: vi.fn(),
    listAdvisories: vi.fn(),
    getFarmSummary: vi.fn(),
    listAssessments: vi.fn(),
    listPlans: vi.fn(),
    listPlaybooks: vi.fn(),
    scanExtremes: vi.fn(),
    listExtremes: vi.fn(),
    resolveExtreme: vi.fn(),
  },
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({ loading: false, hasPermission: () => true }),
}));

describe('Phase 7B Microclimate Frost & Heatwave UI', () => {
  it('scans farm extremes and resolves active frost alert in Advisories tab', async () => {
    const user = userEvent.setup();
    apiClient.get.mockResolvedValue({ data: { data: { items: [{ id: 3, name: 'Orchard', district: 'Shimla' }] } } });
    weatherApi.listObservations.mockResolvedValue({ items: [], pagination: null });
    weatherApi.listAdvisories.mockResolvedValue([]);
    weatherApi.getFarmSummary.mockResolvedValue({ total_rainfall_mm: 0, mean_et0_mm_day: 2.1, net_water_balance_mm: -2.1, active_advisories: 0, series: [] });
    weatherApi.listAssessments.mockResolvedValue([]);
    weatherApi.listPlans.mockResolvedValue([]);
    weatherApi.listPlaybooks.mockResolvedValue([]);
    weatherApi.scanExtremes.mockResolvedValue({ new_events_count: 1 });
    weatherApi.listExtremes.mockResolvedValue([
      { id: 77, hazard_kind: 'frost', severity: 'critical', observed_value: 0.5, threshold_value: 3.5, status: 'active', mitigation_advice: 'Cover tender shoots.' },
    ]);
    weatherApi.resolveExtreme.mockResolvedValue({ id: 77, status: 'resolved' });

    render(
      <MemoryRouter>
        <WeatherClimatePage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByRole('button', { name: /Scan Frost & Heatwave/i })).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: /Scan Frost & Heatwave/i }));
    await waitFor(() => expect(weatherApi.scanExtremes).toHaveBeenCalledWith('3'));

    await user.click(screen.getByRole('button', { name: /Advisories/i }));
    expect(screen.getByText(/Cover tender shoots\./i)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /Resolve Extreme/i }));
    await waitFor(() => expect(weatherApi.resolveExtreme).toHaveBeenCalledWith(77));
  });
});
