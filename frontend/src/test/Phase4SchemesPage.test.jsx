import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import apiClient from '../api/client';
import { AuthProvider } from '../context/AuthContext';
import SchemesPage from '../pages/schemes/SchemesPage';

vi.mock('../api/client', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    patch: vi.fn(),
    delete: vi.fn(),
  },
  tokenStorage: {
    getAccess: vi.fn(() => localStorage.getItem('agrimind_access_token')),
    getRefresh: vi.fn(() => null),
    setTokens: vi.fn(),
    clear: vi.fn(),
  },
  extractErrorMessage: (err, fallback = 'Error') => err?.response?.data?.message || err?.message || fallback,
}));

describe('Phase 4 Government Schemes & Eligibility Page', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.setItem('agrimind_access_token', 'sch-token');

    apiClient.get.mockImplementation((url) => {
      if (url === '/auth/me') {
        return Promise.resolve({
          data: { data: { id: 5, full_name: 'Scheme Farmer', role: 'farmer', permissions: ['schemes:read', 'schemes:apply'] } },
        });
      }
      if (url === '/farms') {
        return Promise.resolve({ data: { data: { items: [{ id: 1, name: 'Orchard Farm', total_area_acres: 5, state: 'Maharashtra' }] } } });
      }
      if (url === '/schemes') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 3,
                  scheme_code: 'PMKSY-PDMC',
                  title: 'PMKSY Per Drop More Crop',
                  ministry_or_agency: 'MoA',
                  state_scope: 'All India',
                  max_benefit_amount: 75000,
                  description: 'Micro-irrigation subsidy.',
                },
              ],
              pagination: { page: 1, pages: 1, total: 1 },
            },
          },
        });
      }
      if (url === '/schemes/3/eligibility') {
        return Promise.resolve({
          data: { data: { eligible: true, eligibility_score: 100, unmatched_reasons: [] } },
        });
      }
      if (url === '/schemes/applications') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 19,
                  application_code: 'APP-7788',
                  scheme_code: 'PMKSY-PDMC',
                  scheme_title: 'PMKSY Per Drop More Crop',
                  farm_name: 'Orchard Farm',
                  applied_date: '2026-12-07',
                  eligibility_score: 100,
                  status: 'submitted',
                },
              ],
              pagination: { page: 1, pages: 1, total: 1 },
            },
          },
        });
      }
      if (url === '/schemes/deadlines') {
        return Promise.resolve({ data: { data: [{ scheme_id: 3, scheme_code: 'PMKSY-PDMC', title: 'PMKSY Per Drop More Crop', application_deadline: '2026-12-25', days_remaining: 18 }] } });
      }
      if (url === '/schemes/bookmarks') {
        return Promise.resolve({ data: { data: [{ id: 1, scheme_id: 3 }] } });
      }
      if (url === '/schemes/eligibility-matrix') {
        return Promise.resolve({ data: { data: [{ scheme_id: 3, scheme_code: 'PMKSY-PDMC', title: 'PMKSY Per Drop More Crop', max_benefit_amount: 75000, eligibility_score: 100, eligible: true }] } });
      }
      return Promise.reject(new Error(`Unexpected GET ${url}`));
    });
  });

  it('evaluates farm eligibility and submits subsidy application', async () => {
    apiClient.post.mockResolvedValue({ data: { data: { id: 20 } } });

    render(
      <AuthProvider>
        <MemoryRouter>
          <SchemesPage />
        </MemoryRouter>
      </AuthProvider>
    );

    await waitFor(() => {
      expect(screen.getByText(/PMKSY Per Drop More Crop \(PMKSY-PDMC\)/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Check Eligibility' }));
    await waitFor(() => {
      expect(screen.getByText('Eligible (100%)')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Apply' }));
    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith('/schemes/applications', {
        scheme_id: 3,
        farm_id: 1,
      });
    });

    fireEvent.click(screen.getByRole('button', { name: /Deadlines & Matrix/i }));
    expect(await screen.findByText(/18d left/i)).toBeInTheDocument();
  });
});
