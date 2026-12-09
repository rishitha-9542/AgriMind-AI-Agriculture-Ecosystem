import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import LivestockHubPage from '../pages/operations/LivestockHubPage';

vi.mock('../api/client', () => ({
  default: {
    get: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, name: 'Gokul Dairy' }] } } }),
  },
  extractErrorMessage: (e) => e?.message || 'Error',
}));

vi.mock('../api/livestock', () => ({
  livestockApi: {
    listHerds: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, herd_code: 'HRD-101', species: 'cattle', breed: 'Gir', head_count: 10, lactating_count: 6, status: 'active' }] } } }),
    listMilkLogs: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, herd_code: 'HRD-101', log_date: '2026-12-08', liters_produced: 95, fat_pct: 4.5, gross_revenue_inr: 4600, manure_compost_kg: 60 }] } } }),
    listVetEvents: vi.fn().mockResolvedValue({ data: { data: { items: [] } } }),
    listRations: vi.fn().mockResolvedValue({ data: { data: { items: [] } } }),
  },
}));

describe('LivestockHubPage', () => {
  it('renders dairy herds, milk revenue, and charts', async () => {
    render(
      <MemoryRouter>
        <LivestockHubPage />
      </MemoryRouter>
    );
    await waitFor(() => expect(screen.getByText('Dairy, Livestock & Mixed Farming')).toBeInTheDocument());
    expect(screen.getByText('Daily Milk Production Trend (L)')).toBeInTheDocument();
  });
});
