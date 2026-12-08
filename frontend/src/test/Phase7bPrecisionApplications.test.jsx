import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import PrecisionAgPage from '../pages/precision/PrecisionAgPage';
import apiClient from '../api/client';
import { precisionApi } from '../api/precision';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../api/precision', () => ({
  precisionApi: {
    listZones: vi.fn(),
    listPrescriptions: vi.fn(),
    listMissions: vi.fn(),
    getScoutingAnalytics: vi.fn(),
    listApplications: vi.fn(),
    logApplication: vi.fn(),
  },
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({ loading: false, hasPermission: () => true }),
}));

describe('Phase 7B Closed-Loop Precision VRA Application UI', () => {
  it('switches to Variable-Rate Prescriptions tab and logs as-applied telemetry', async () => {
    const user = userEvent.setup();
    apiClient.get.mockResolvedValue({ data: { data: { items: [{ id: 2, name: 'Polygon Plot', area_acres: 5 }] } } });
    precisionApi.listZones.mockResolvedValue([]);
    precisionApi.listPrescriptions.mockResolvedValue([
      { id: 33, zone_code: 'Z1', input_category: 'nitrogen_urea', target_rate_per_acre: 45, unit: 'kg', total_quantity_required: 225, rationale: 'Low NDVI', status: 'approved' },
    ]);
    precisionApi.listMissions.mockResolvedValue([]);
    precisionApi.getScoutingAnalytics.mockResolvedValue({});
    precisionApi.listApplications.mockResolvedValue([
      { id: 4, zone_code: 'Z1', planned_quantity: 225, actual_quantity: 228, variance_pct: 1.33, applicator_speed_kmh: 6.5, swath_accuracy_m: 0.4, gps_track_status: 'verified' },
    ]);
    precisionApi.logApplication.mockResolvedValue({ id: 5, variance_pct: 0.5, gps_track_status: 'verified' });

    render(
      <MemoryRouter>
        <PrecisionAgPage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByRole('button', { name: /Variable-Rate Prescriptions/i })).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: /Variable-Rate Prescriptions/i }));

    expect(screen.getByText(/1.33%/i)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /Log As-Applied Telemetry/i }));
    await waitFor(() => expect(precisionApi.logApplication).toHaveBeenCalledWith(33, expect.any(Object)));
  });
});
