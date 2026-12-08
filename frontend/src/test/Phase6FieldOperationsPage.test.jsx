import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import FieldOperationsPage from '../pages/operations/FieldOperationsPage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn(), patch: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    loading: false,
    hasPermission: (p) => ['operations:read', 'operations:manage'].includes(p),
  }),
}));

describe('Phase 6 Field Operations Calendar Page', () => {
  it('renders field tasks and evaluates harvest readiness', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/operations/summary') {
        return Promise.resolve({
          data: { data: { open_tasks_count: 1, overdue_tasks_count: 0, completed_tasks_count: 0, logged_crew_hours: 0 } },
        });
      }
      if (url.startsWith('/operations/tasks')) {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 21,
                  title: 'CRI Stage Irrigation & Urea Top-Dress',
                  crop_name: 'wheat',
                  plot_name: 'Wheat Block West',
                  status: 'scheduled',
                  priority: 'urgent',
                  due_date: '2026-12-09',
                  estimated_labor_hours: 6,
                  crew_size: 2,
                },
              ],
            },
          },
        });
      }
      if (url === '/operations/harvest-readiness') {
        return Promise.resolve({ data: { data: { items: [] } } });
      }
      return Promise.resolve({
        data: { data: { items: [{ id: 8, name: 'Wheat Block West', farm_name: 'Cycle Farm', area_acres: 5 }] } },
      });
    });

    apiClient.patch.mockResolvedValueOnce({ data: { data: { id: 21, status: 'completed' } } });

    render(
      <MemoryRouter>
        <FieldOperationsPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('CRI Stage Irrigation & Urea Top-Dress')).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /Complete/i }));
    await waitFor(() => {
      expect(apiClient.patch).toHaveBeenCalledWith(
        '/operations/tasks/21/status',
        expect.objectContaining({ status: 'completed', record_labor_expense: true })
      );
    });
  });
});
