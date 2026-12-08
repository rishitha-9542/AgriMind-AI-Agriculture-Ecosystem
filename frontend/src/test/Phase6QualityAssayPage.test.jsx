import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import QualityAssayPage from '../pages/marketplace/QualityAssayPage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    loading: false,
    hasPermission: (p) => ['quality:read', 'quality:manage'].includes(p),
  }),
}));

describe('Phase 6 Quality Assay Page', () => {
  it('renders certified assays and grades a new lab sample', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/farms') {
        return Promise.resolve({ data: { data: { items: [{ id: 1, name: 'Millhouse Estate' }] } } });
      }
      if (url.startsWith('/quality/assays')) {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 41,
                  assay_code: 'QAS-EX123',
                  crop_name: 'Soybean',
                  standard_body: 'AGMARK',
                  computed_grade: 'Export Grade',
                  quality_index_score: 96.4,
                  moisture_pct: 11.2,
                  aflatoxin_ppb: 1.5,
                  passed_certification: true,
                },
              ],
            },
          },
        });
      }
      return Promise.resolve({ data: { data: { items: [] } } });
    });

    apiClient.post.mockResolvedValueOnce({
      data: { data: { assay_code: 'QAS-NEW1', computed_grade: 'Grade A', quality_index_score: 92.0 } },
    });

    render(
      <MemoryRouter>
        <QualityAssayPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('QAS-EX123')).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /Compute Grade & Issue Certificate/i }));
    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith(
        '/quality/assays',
        expect.objectContaining({ farm_id: 1, crop_name: 'Soybean' })
      );
    });
  });
});
