import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import ChcFleetPage from '../pages/equipment/ChcFleetPage';

vi.mock('../api/client', () => ({
  default: { get: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, name: 'Hub Farm' }] } } }) },
  extractErrorMessage: (e) => e?.message || 'Error',
}));

vi.mock('../api/chcFleet', () => ({
  chcFleetApi: {
    listCenters: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, hub_code: 'CHC-1', center_name: 'Karnal CHC' }] } } }),
    listDispatches: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, dispatch_code: 'DSP-1', service_type: 'drone_spray', operator_name: 'Vikram', acres_serviced: 10, total_fee_inr: 4500, status: 'scheduled' }] } } }),
  },
}));

describe('ChcFleetPage', () => {
  it('renders CHC dispatches', async () => {
    render(
      <MemoryRouter>
        <ChcFleetPage />
      </MemoryRouter>
    );
    await waitFor(() => expect(screen.getByText('Custom Hiring Center & Drone Fleet')).toBeInTheDocument());
    expect(screen.getByText('DSP-1')).toBeInTheDocument();
  });
});
