import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import PolyhousePage from '../pages/irrigation/PolyhousePage';

vi.mock('../api/client', () => ({
  default: { get: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, name: 'Hydro Farm' }] } } }) },
  extractErrorMessage: (e) => e?.message || 'Error',
}));

vi.mock('../api/polyhouse', () => ({
  polyhouseApi: {
    listBays: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, bay_code: 'PLY-1', active_crop: 'Bell Pepper' }] } } }),
    listDoses: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, bay_code: 'PLY-1', measured_ec_ds_m: 1.8, measured_ph: 6.2, vpd_kpa: 1.4, stock_a_b_dose_ml: 720, acid_base_adjust_ml: 45 }] } } }),
  },
}));

describe('PolyhousePage', () => {
  it('renders polyhouse bays and dosing table', async () => {
    render(
      <MemoryRouter>
        <PolyhousePage />
      </MemoryRouter>
    );
    await waitFor(() => expect(screen.getByText('Polyhouse & Hydroponics Control')).toBeInTheDocument());
    expect(screen.getByText('PLY-1')).toBeInTheDocument();
  });
});
