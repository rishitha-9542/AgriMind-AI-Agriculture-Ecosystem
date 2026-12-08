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

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({ loading: false, hasPermission: () => true }),
}));

describe('Phase 6 Disease Outbreak Radar Page', () => {
  it('loads outbreak signals and triggers district scan', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/farms') {
        return Promise.resolve({
          data: { data: { items: [{ id: 1, name: 'Nashik Farm', district: 'Nashik' }] } },
        });
      }
      if (url === '/ai/disease-intel/outbreaks') {
        return Promise.resolve({ data: { data: { items: [] } } });
      }
      if (url === '/ai/disease-intel/protocols') {
        return Promise.resolve({ data: { data: { items: [] } } });
      }
      return Promise.resolve({ data: { data: {} } });
    });

    apiClient.post.mockResolvedValue({
      data: { data: { district: 'Nashik', scanned_positive_cases: 0, generated_alerts: [] } },
    });

    render(
      <MemoryRouter>
        <DiseaseOutbreakPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Crop Disease Intelligence & Outbreak Radar')).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /Scan District Outbreaks/i }));
    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith('/ai/disease-intel/outbreaks/scan', { farm_id: 1 });
    });
  });
});
