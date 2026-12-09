import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import WatershedAgroforestryPage from '../pages/sustainability/WatershedAgroforestryPage';

vi.mock('../api/client', () => ({
  default: { get: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, name: 'Catchment Farm' }] } } }) },
  extractErrorMessage: (e) => e?.message || 'Error',
}));

vi.mock('../api/watershed', () => ({
  watershedApi: {
    listStructures: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, structure_code: 'WSH-1', structure_type: 'farm_pond', capacity_m3: 2000, current_storage_m3: 1000, fill_pct: 50 }] } } }),
    listAgroforestry: vi.fn().mockResolvedValue({ data: { data: { items: [] } } }),
  },
}));

describe('WatershedAgroforestryPage', () => {
  it('renders watershed structures table', async () => {
    render(
      <MemoryRouter>
        <WatershedAgroforestryPage />
      </MemoryRouter>
    );
    await waitFor(() => expect(screen.getByText('Watershed Conservation & Agroforestry')).toBeInTheDocument());
    expect(screen.getByText('WSH-1')).toBeInTheDocument();
  });
});
