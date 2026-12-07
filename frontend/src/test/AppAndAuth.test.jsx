import { describe, expect, it, vi, beforeEach } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { ErrorAlert, PaginationBar, StatCard, StatusBadge } from '../components/common/UiComponents';
import { ProtectedRoute } from '../components/layout/ProtectedRoute';
import AppLayout from '../components/layout/AppLayout';
import LoginPage from '../pages/auth/LoginPage';
import apiClient from '../api/client';
import { AuthProvider } from '../context/AuthContext';

vi.mock('../api/client', () => {
  const mockGet = vi.fn();
  const mockPost = vi.fn();
  return {
    default: {
      get: mockGet,
      post: mockPost,
      put: vi.fn(),
      patch: vi.fn(),
      delete: vi.fn(),
    },
    tokenStorage: {
      getAccess: vi.fn(() => localStorage.getItem('agrimind_access_token')),
      getRefresh: vi.fn(() => localStorage.getItem('agrimind_refresh_token')),
      setTokens: vi.fn((a, r) => {
        if (a) localStorage.setItem('agrimind_access_token', a);
        if (r) localStorage.setItem('agrimind_refresh_token', r);
      }),
      clear: vi.fn(() => {
        localStorage.removeItem('agrimind_access_token');
        localStorage.removeItem('agrimind_refresh_token');
      }),
    },
    extractErrorMessage: (err, fallback = 'Error') => err?.response?.data?.message || err?.message || fallback,
  };
});

describe('UI Components', () => {
  it('renders StatCard, StatusBadge, ErrorAlert, and PaginationBar', () => {
    const onDismiss = vi.fn();
    const onPageChange = vi.fn();

    render(
      <div>
        <StatCard title="Accessible Farms" value={5} subtitle="4 active" />
        <StatusBadge status="active" />
        <ErrorAlert message="Invalid credentials" onDismiss={onDismiss} />
        <PaginationBar
          pagination={{ page: 2, pages: 3, total: 30, has_prev: true, has_next: true }}
          onPageChange={onPageChange}
        />
      </div>
    );

    expect(screen.getByText('Accessible Farms')).toBeInTheDocument();
    expect(screen.getByText('5')).toBeInTheDocument();
    expect(screen.getByText('active')).toBeInTheDocument();
    expect(screen.getByText('Invalid credentials')).toBeInTheDocument();

    fireEvent.click(screen.getByLabelText('Dismiss error'));
    expect(onDismiss).toHaveBeenCalledTimes(1);

    fireEvent.click(screen.getByText('Next'));
    expect(onPageChange).toHaveBeenCalledWith(3);
  });
});

describe('ProtectedRoute & Role-Based Navigation', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('redirects unauthenticated users to /login', async () => {
    render(
      <AuthProvider>
        <MemoryRouter initialEntries={['/dashboard']}>
          <Routes>
            <Route path="/login" element={<div>Login Screen</div>} />
            <Route element={<ProtectedRoute />}>
              <Route path="/dashboard" element={<div>Secret Dashboard</div>} />
            </Route>
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    );

    await waitFor(() => {
      expect(screen.getByText('Login Screen')).toBeInTheDocument();
    });
  });

  it('blocks users missing required permissions and renders role-based nav links', async () => {
    localStorage.setItem('agrimind_access_token', 'fake-token');
    apiClient.get.mockResolvedValueOnce({
      data: {
        data: {
          id: 2,
          full_name: 'Ramesh Farmer',
          role: 'farmer',
          role_display_name: 'Farmer',
          permissions: ['farms:read_own', 'plots:read_own', 'profile:manage_own', 'dashboard:farmer'],
        },
      },
    });

    render(
      <AuthProvider>
        <MemoryRouter initialEntries={['/admin/users']}>
          <Routes>
            <Route element={<ProtectedRoute />}>
              <Route element={<AppLayout />}>
                <Route path="/dashboard" element={<div>Dashboard Body</div>} />
                <Route element={<ProtectedRoute requiredPermission="users:read" />}>
                  <Route path="/admin/users" element={<div>Admin Users Body</div>} />
                </Route>
              </Route>
            </Route>
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    );

    await waitFor(() => {
      expect(screen.getByText('Access Denied')).toBeInTheDocument();
    });
    expect(screen.queryByText('Users')).not.toBeInTheDocument();
    expect(screen.getByText('Farms')).toBeInTheDocument();
    expect(screen.getByText('Plots')).toBeInTheDocument();
  });

  it('shows Admin navigation links when user has admin permissions', async () => {
    localStorage.setItem('agrimind_access_token', 'admin-token');
    apiClient.get.mockResolvedValueOnce({
      data: {
        data: {
          id: 1,
          full_name: 'System Admin',
          role: 'admin',
          role_display_name: 'Admin',
          permissions: [
            'users:read',
            'roles:read',
            'audit:read',
            'farms:read_all',
            'plots:read_all',
            'profile:manage_own',
            'dashboard:admin',
          ],
        },
      },
    });

    render(
      <AuthProvider>
        <MemoryRouter initialEntries={['/admin/users']}>
          <Routes>
            <Route element={<ProtectedRoute />}>
              <Route element={<AppLayout />}>
                <Route element={<ProtectedRoute requiredPermission="users:read" />}>
                  <Route path="/admin/users" element={<div>Admin Users Body</div>} />
                </Route>
              </Route>
            </Route>
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    );

    await waitFor(() => {
      expect(screen.getByText('Admin Users Body')).toBeInTheDocument();
    });
    expect(screen.getByText('Users')).toBeInTheDocument();
    expect(screen.getByText('Roles & RBAC')).toBeInTheDocument();
    expect(screen.getByText('Audit Logs')).toBeInTheDocument();
  });

  it('submits login form and handles invalid login errors', async () => {
    apiClient.post.mockRejectedValueOnce({
      response: { data: { message: 'Invalid email or password.' } },
    });

    render(
      <AuthProvider>
        <MemoryRouter initialEntries={['/login']}>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    );

    fireEvent.change(screen.getByPlaceholderText('farmer@example.com'), {
      target: { value: 'bad@test.com' },
    });
    fireEvent.change(screen.getByPlaceholderText('Enter your password'), {
      target: { value: 'Wrong123' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Sign In' }));

    await waitFor(() => {
      expect(screen.getByText('Invalid email or password.')).toBeInTheDocument();
    });
  });
});
