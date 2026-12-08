import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import DiseaseOutbreakPage from '../pages/ai/DiseaseOutbreakPage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../api/diseaseIntel', () => ({
  diseaseIntelApi: {
    listOutbreaks: vi.fn().mockResolvedValue([]),
    listProtocols: vi.fn().mockResolvedValue([]),
    scanDistrictOutbreaks: vi.fn(),
    createOutbreak: vi.fn(),
    generateProtocol: vi.fn(),
    advanceProtocolStep: vi.fn(),
  },
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({ loading: false }),
}));

describe('Phase 7A Agronomic Anomaly Radar UI', () => {
  it('switches to Agronomic Anomaly Radar tab, scans farm, and resolves anomaly flag', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/farms') {
        return Promise.resolve({ data: { data: { items: [{ id: 12, name: 'Valley Orchard', district: 'Nashik' }] } } });
      }
      if (url === '/ai/anomalies') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 40,
                  domain: 'soil',
                  metric_name: 'soil_ec_ds_m',
                  observed_value: 6.4,
                  baseline_mean: 1.08,
                  z_score: 2.0,
                  severity: 'high',
                  status: 'open',
                  summary: 'Detected soil EC spike.',
                },
              ],
            },
          },
        });
      }
      return Promise.resolve({ data: { data: { items: [] } } });
    });

    apiClient.post.mockResolvedValue({ data: { data: { farm_name: 'Valley Orchard', new_flags_created: 1 } } });

    render(
      <MemoryRouter>
        <DiseaseOutbreakPage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByRole('button', { name: /Agronomic Anomaly Radar/i })).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: /Agronomic Anomaly Radar/i }));

    expect(screen.getByText('soil_ec_ds_m')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /Scan Farm Anomalies/i }));
    await waitFor(() => expect(apiClient.post).toHaveBeenCalledWith('/ai/anomalies/scan', { farm_id: 12 }));

    await user.click(screen.getByRole('button', { name: /Resolve/i }));
    await waitFor(() => expect(apiClient.post).toHaveBeenCalledWith('/ai/anomalies/40/status', { status: 'resolved' }));
  });
});
