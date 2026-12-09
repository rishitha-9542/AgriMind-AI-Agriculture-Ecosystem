import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import AgronomyPrescriptionsPage from '../pages/soil/AgronomyPrescriptionsPage';

vi.mock('../api/client', () => ({
  default: {
    get: vi.fn((url) => {
      if (url === '/farms') return Promise.resolve({ data: { data: { items: [{ id: 1, name: 'Rx Farm' }] } } });
      return Promise.resolve({ data: { data: { items: [{ id: 10, name: 'Block 1' }] } } });
    }),
  },
  extractErrorMessage: (e) => e?.message || 'Error',
}));

vi.mock('../api/agronomyRx', () => ({
  agronomyRxApi: {
    listNutrients: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, plot_name: 'Block 1', crop_name: 'wheat', target_yield_t_ha: 5, total_product_kg: 320, estimated_cost_inr: 6400, deficit: { N: 80, P2O5: 30, K2O: 45, S: 10 } }] } } }),
    listPestIpm: vi.fn().mockResolvedValue({ data: { data: { items: [] } } }),
    listSeedCerts: vi.fn().mockResolvedValue({ data: { data: { items: [] } } }),
  },
}));

describe('AgronomyPrescriptionsPage', () => {
  it('renders nutrient blends and radar chart', async () => {
    render(
      <MemoryRouter>
        <AgronomyPrescriptionsPage />
      </MemoryRouter>
    );
    await waitFor(() => expect(screen.getByText('Agronomy Prescriptions, Pest IPM & Seed Viability')).toBeInTheDocument());
    expect(screen.getByText('Block 1')).toBeInTheDocument();
  });
});
