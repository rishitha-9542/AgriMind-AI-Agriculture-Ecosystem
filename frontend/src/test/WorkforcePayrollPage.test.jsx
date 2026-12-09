import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import WorkforcePayrollPage from '../pages/operations/WorkforcePayrollPage';

vi.mock('../api/client', () => ({
  default: { get: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, name: 'Labor Farm' }] } } }) },
  extractErrorMessage: (e) => e?.message || 'Error',
}));

vi.mock('../api/workforce', () => ({
  workforceApi: {
    listWorkers: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, worker_code: 'WRK-1', full_name: 'Ramesh' }] } } }),
    listAttendance: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, work_date: '2026-12-08', worker_name: 'Ramesh', task_label: 'harvest', hours_worked: 8, harvest_kg: 40, earned_wage_inr: 560 }] } } }),
    listPayrolls: vi.fn().mockResolvedValue({ data: { data: { items: [] } } }),
  },
}));

describe('WorkforcePayrollPage', () => {
  it('renders worker muster and wages', async () => {
    render(
      <MemoryRouter>
        <WorkforcePayrollPage />
      </MemoryRouter>
    );
    await waitFor(() => expect(screen.getByText('Workforce Muster & Payroll')).toBeInTheDocument());
    expect(screen.getByText('Ramesh')).toBeInTheDocument();
  });
});
