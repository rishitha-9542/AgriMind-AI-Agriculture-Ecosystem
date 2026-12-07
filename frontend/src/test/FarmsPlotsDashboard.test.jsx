import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import apiClient from '../api/client';
import { AuthProvider } from '../context/AuthContext';
import DashboardPage from '../pages/dashboard/DashboardPage';
import FarmsPage from '../pages/farms/FarmsPage';
import FarmDetailPage from '../pages/farms/FarmDetailPage';
import PlotDetailPage from '../pages/farms/PlotDetailPage';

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

function renderWithAuth(ui, initialEntry = '/') {
  return render(
    <AuthProvider>
      <MemoryRouter initialEntries={[initialEntry]}>{ui}</MemoryRouter>
    </AuthProvider>
  );
}

describe('Dashboard, Farms, Officer Assignment, and Plot Pages', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.setItem('agrimind_access_token', 'test-token');
  });

  it('renders DashboardPage KPI cards and recent farms', async () => {
    apiClient.get.mockImplementation((url) => {
      if (url === '/auth/me') {
        return Promise.resolve({
          data: {
            data: {
              id: 2,
              full_name: 'Suresh Farmer',
              role: 'farmer',
              role_display_name: 'Farmer',
              permissions: ['farms:read_own', 'plots:read_own', 'dashboard:farmer'],
            },
          },
        });
      }
      if (url === '/dashboard/summary') {
        return Promise.resolve({
          data: {
            data: {
              role: 'farmer',
              stats: { total_farms: 2, active_farms: 2, total_acreage: 14.5, total_plots: 4, active_plots: 3 },
              plots_by_status: { active: 3, preparing: 1, fallow: 0, harvested: 0 },
              recent_farms: [
                {
                  id: 1,
                  name: 'Green Valley',
                  district: 'Nashik',
                  state: 'Maharashtra',
                  total_area_acres: 10,
                  plots_count: 3,
                  is_active: true,
                },
              ],
              recent_activity: [],
            },
          },
        });
      }
      return Promise.reject(new Error(`Unexpected GET ${url}`));
    });

    renderWithAuth(<DashboardPage />);

    await waitFor(() => {
      expect(screen.getByText(/Welcome back, Suresh Farmer/i)).toBeInTheDocument();
    });
    expect(screen.getByText('14.5 ac')).toBeInTheDocument();
    expect(screen.getByText('Green Valley')).toBeInTheDocument();
  });

  it('supports Assigned to me filter for Field Officers on FarmsPage', async () => {
    apiClient.get.mockImplementation((url, config) => {
      if (url === '/auth/me') {
        return Promise.resolve({
          data: {
            data: {
              id: 4,
              full_name: 'Officer Meera',
              role: 'field_officer',
              role_display_name: 'Field Officer',
              permissions: ['farms:read_all', 'farms:read_assigned', 'farms:manage_assigned'],
            },
          },
        });
      }
      if (url === '/farms') {
        const assignedOnly = config?.params?.assigned_to_me === 'true';
        return Promise.resolve({
          data: {
            data: {
              items: assignedOnly
                ? [
                    {
                      id: 1,
                      farm_code: 'FRM-001',
                      name: 'Assigned Farm',
                      owner_name: 'Farmer A',
                      assigned_officer_name: 'Officer Meera',
                      district: 'Pune',
                      state: 'Maharashtra',
                      total_area_acres: 6,
                      plots_count: 1,
                      ownership_type: 'owned',
                      is_active: true,
                    },
                  ]
                : [
                    {
                      id: 1,
                      farm_code: 'FRM-001',
                      name: 'Assigned Farm',
                      owner_name: 'Farmer A',
                      assigned_officer_name: 'Officer Meera',
                      district: 'Pune',
                      state: 'Maharashtra',
                      total_area_acres: 6,
                      plots_count: 1,
                      ownership_type: 'owned',
                      is_active: true,
                    },
                    {
                      id: 2,
                      farm_code: 'FRM-002',
                      name: 'Other Farm',
                      owner_name: 'Farmer B',
                      assigned_officer_name: null,
                      district: 'Satara',
                      state: 'Maharashtra',
                      total_area_acres: 8,
                      plots_count: 0,
                      ownership_type: 'owned',
                      is_active: true,
                    },
                  ],
              pagination: { page: 1, pages: 1, total: assignedOnly ? 1 : 2, has_prev: false, has_next: false },
            },
          },
        });
      }
      return Promise.reject(new Error(`Unexpected GET ${url}`));
    });

    renderWithAuth(<FarmsPage />);

    await waitFor(() => {
      expect(screen.getByText('Other Farm')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByLabelText('Assigned to me'));

    await waitFor(() => {
      expect(screen.queryByText('Other Farm')).not.toBeInTheDocument();
      expect(screen.getByText('Assigned Farm')).toBeInTheDocument();
    });
  });

  it('allows Admin to assign and remove Field Officer on FarmDetailPage', async () => {
    let currentOfficer = null;
    apiClient.get.mockImplementation((url) => {
      if (url === '/auth/me') {
        return Promise.resolve({
          data: {
            data: {
              id: 1,
              full_name: 'Admin User',
              role: 'admin',
              permissions: ['farms:read_all', 'farms:manage_all', 'plots:read_all', 'plots:manage_all'],
            },
          },
        });
      }
      if (url === '/farms/10') {
        return Promise.resolve({
          data: {
            data: {
              id: 10,
              name: 'Sunrise Acres',
              farm_code: 'FRM-010',
              district: 'Pune',
              state: 'Maharashtra',
              owner_id: 2,
              owner_name: 'Ramesh',
              assigned_officer_id: currentOfficer?.id || null,
              assigned_officer_name: currentOfficer?.full_name || null,
              total_area_acres: 12,
              ownership_type: 'owned',
              is_active: true,
              plots: [],
            },
          },
        });
      }
      if (url === '/plots/metadata') {
        return Promise.resolve({ data: { data: { soil_types: ['Loamy'], irrigation_types: ['Drip'], plot_statuses: ['active'] } } });
      }
      if (url === '/farms/field-officers') {
        return Promise.resolve({ data: { data: [{ id: 7, full_name: 'Officer Kiran', email: 'kiran@test.com' }] } });
      }
      return Promise.reject(new Error(`Unexpected GET ${url}`));
    });

    apiClient.put.mockImplementation((url, payload) => {
      if (url === '/farms/10') {
        currentOfficer = payload.assigned_officer_id ? { id: 7, full_name: 'Officer Kiran' } : null;
        return Promise.resolve({
          data: {
            data: {
              id: 10,
              name: 'Sunrise Acres',
              farm_code: 'FRM-010',
              district: 'Pune',
              state: 'Maharashtra',
              owner_id: 2,
              owner_name: 'Ramesh',
              assigned_officer_id: currentOfficer?.id || null,
              assigned_officer_name: currentOfficer?.full_name || null,
              total_area_acres: 12,
              ownership_type: 'owned',
              is_active: true,
              plots: [],
            },
          },
        });
      }
      return Promise.reject(new Error(`Unexpected PUT ${url}`));
    });

    renderWithAuth(
      <Routes>
        <Route path="/farms/:farmId" element={<FarmDetailPage />} />
      </Routes>,
      '/farms/10'
    );

    await waitFor(() => {
      expect(screen.getByText('Field Officer Assignment')).toBeInTheDocument();
    });

    fireEvent.change(screen.getByLabelText('Assigned Field Officer'), { target: { value: '7' } });
    fireEvent.click(screen.getByRole('button', { name: 'Save Assignment' }));

    await waitFor(() => {
      expect(screen.getByText('Assigned Officer Kiran to this farm.')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Remove' }));

    await waitFor(() => {
      expect(screen.getByText('Field Officer assignment removed.')).toBeInTheDocument();
    });
  });

  it('locks structural plot inputs for Agronomist and renders plot history', async () => {
    apiClient.get.mockImplementation((url) => {
      if (url === '/auth/me') {
        return Promise.resolve({
          data: {
            data: {
              id: 3,
              full_name: 'Dr. Rao',
              role: 'agronomist',
              permissions: ['plots:read_all', 'plots:update_crop'],
            },
          },
        });
      }
      if (url === '/plots/5') {
        return Promise.resolve({
          data: {
            data: {
              id: 5,
              farm_id: 10,
              farm_name: 'Sunrise Acres',
              plot_code: 'PLT-01',
              name: 'North Block',
              area_acres: 4,
              soil_type: 'Loamy',
              irrigation_type: 'Drip',
              current_crop: 'Wheat',
              status: 'active',
              history: [
                {
                  id: 1,
                  event_type: 'created',
                  new_status: 'active',
                  new_crop: 'Wheat',
                  notes: 'Plot initialized',
                  changed_by_name: 'Ramesh',
                  created_at: '2026-12-07T10:00:00',
                },
              ],
            },
          },
        });
      }
      if (url === '/plots/metadata') {
        return Promise.resolve({ data: { data: { soil_types: ['Loamy'], irrigation_types: ['Drip'], plot_statuses: ['active'] } } });
      }
      return Promise.reject(new Error(`Unexpected GET ${url}`));
    });

    renderWithAuth(
      <Routes>
        <Route path="/plots/:plotId" element={<PlotDetailPage />} />
      </Routes>,
      '/plots/5'
    );

    await waitFor(() => {
      expect(screen.getByText('North Block')).toBeInTheDocument();
    });

    expect(screen.getByLabelText('Plot Name')).toBeDisabled();
    expect(screen.getByLabelText('Current Crop')).not.toBeDisabled();
    expect(screen.queryByRole('button', { name: /Delete Plot/i })).not.toBeInTheDocument();
    expect(screen.getByText('Plot initialized')).toBeInTheDocument();
  });
});
