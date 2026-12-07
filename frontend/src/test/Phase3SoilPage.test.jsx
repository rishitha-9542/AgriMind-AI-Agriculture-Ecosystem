import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import apiClient from '../api/client';
import { AuthProvider } from '../context/AuthContext';
import SoilManagementPage from '../pages/soil/SoilManagementPage';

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

function renderSoilPage() {
  return render(
    <AuthProvider>
      <MemoryRouter>
        <SoilManagementPage />
      </MemoryRouter>
    </AuthProvider>
  );
}

describe('Phase 3 Soil & Lab Management Page', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.setItem('agrimind_access_token', 'soil-token');
  });

  const mockCommonGets = (permissions) => {
    apiClient.get.mockImplementation((url) => {
      if (url === '/auth/me') {
        return Promise.resolve({
          data: { data: { id: 10, full_name: 'Soil User', role: permissions.includes('soil:verify') ? 'agronomist' : 'farmer', permissions } },
        });
      }
      if (url === '/soil/overview') {
        return Promise.resolve({
          data: {
            data: {
              total_soil_tests: 2,
              plots_tested: 1,
              rating_distribution: { optimal: 1, moderate: 1, deficient: 0, critical: 0 },
              lab_reports: { total: 1, pending: 1, verified: 0, rejected: 0 },
              plots_needing_attention: [],
            },
          },
        });
      }
      if (url === '/farms') {
        return Promise.resolve({ data: { data: { items: [{ id: 1, name: 'Green Valley' }] } } });
      }
      if (url === '/plots') {
        return Promise.resolve({
          data: { data: { items: [{ id: 5, farm_id: 1, name: 'North Plot', plot_code: 'PLT-01' }] } },
        });
      }
      if (url === '/soil/plots/5/analysis') {
        return Promise.resolve({
          data: {
            data: {
              has_tests: true,
              sample_count: 1,
              soil_health_index: 84,
              latest_test: { health_rating: 'optimal' },
              diagnostics: {
                nitrogen: { value: 85, status: 'optimal' },
                phosphorus: { value: 45, status: 'optimal' },
                potassium: { value: 72, status: 'optimal' },
                ph: { value: 6.7, classification: 'neutral_optimal' },
              },
              recommendations: [
                {
                  category: 'maintenance',
                  priority: 'low',
                  title: 'Maintain Balanced Nutrient Program',
                  action: 'Retest before Kharif sowing.',
                },
              ],
              trend_points: [
                {
                  test_id: 1,
                  sample_code: 'SOIL-AAA111',
                  sample_date: '2026-12-01',
                  nitrogen_kg_ha: 85,
                  phosphorus_kg_ha: 45,
                  potassium_kg_ha: 72,
                  ph: 6.7,
                  ec_ds_m: 0.7,
                  health_rating: 'optimal',
                },
              ],
            },
          },
        });
      }
      if (url === '/soil/tests') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 1,
                  sample_code: 'SOIL-AAA111',
                  plot_name: 'North Plot',
                  sample_date: '2026-12-01',
                  nitrogen_kg_ha: 85,
                  phosphorus_kg_ha: 45,
                  potassium_kg_ha: 72,
                  ph: 6.7,
                  health_rating: 'optimal',
                },
              ],
              pagination: { page: 1, pages: 1, total: 1 },
            },
          },
        });
      }
      if (url === '/soil/lab-reports') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 9,
                  report_code: 'LAB-112233',
                  lab_name: 'ICAR Soil Lab',
                  plot_name: 'North Plot',
                  report_date: '2026-12-02',
                  status: 'pending',
                  has_attachment: true,
                  original_filename: 'report.pdf',
                },
              ],
              pagination: { page: 1, pages: 1, total: 1 },
            },
          },
        });
      }
      return Promise.reject(new Error(`Unexpected GET ${url}`));
    });
  };

  it('renders soil health index, amendment plan, and hides verification action for farmer', async () => {
    mockCommonGets(['soil:read', 'soil:manage']);
    renderSoilPage();

    await waitFor(() => {
      expect(screen.getByText(/Index 84\/100/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/Maintain Balanced Nutrient Program/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Lab Reports' }));
    await waitFor(() => {
      expect(screen.getByText('LAB-112233')).toBeInTheDocument();
    });
    expect(screen.queryByRole('button', { name: /Verify/i })).not.toBeInTheDocument();
  });

  it('allows agronomist with soil:verify to verify pending lab reports', async () => {
    mockCommonGets(['soil:read', 'soil:manage', 'soil:verify']);
    apiClient.post.mockResolvedValueOnce({ data: { data: { id: 9, status: 'verified' } } });

    renderSoilPage();

    await waitFor(() => {
      expect(screen.getByText(/Soil Testing & Laboratory Health/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Lab Reports' }));
    const verifyBtn = await screen.findByRole('button', { name: /Verify/i });
    fireEvent.click(verifyBtn);

    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith('/soil/lab-reports/9/verify', {
        status: 'verified',
        verification_notes: 'Verified via AgriMind Soil Console.',
      });
    });
  });
});
