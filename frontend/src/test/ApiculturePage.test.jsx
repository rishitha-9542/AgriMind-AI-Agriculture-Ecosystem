import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import ApiculturePage from '../pages/operations/ApiculturePage';

vi.mock('../api/client', () => ({
  default: { get: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, name: 'Orchard' }] } } }) },
  extractErrorMessage: (e) => e?.message || 'Error',
}));

vi.mock('../api/apiculture', () => ({
  apicultureApi: {
    listColonies: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, colony_code: 'API-1', floral_forage_source: 'Mustard' }] } } }),
    listPollination: vi.fn().mockResolvedValue({ data: { data: { items: [] } } }),
    listHoneyLots: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, lot_code: 'HNY-1', floral_origin: 'Mustard', quantity_kg: 50, moisture_pct: 18, agmark_grade: 'AGMARK Special', valuation_inr: 21000 }] } } }),
  },
}));

describe('ApiculturePage', () => {
  it('renders apiculture honey ledger', async () => {
    render(
      <MemoryRouter>
        <ApiculturePage />
      </MemoryRouter>
    );
    await waitFor(() => expect(screen.getByText('Apiculture, Pollination & Honey Traceability')).toBeInTheDocument());
    expect(screen.getByText('HNY-1')).toBeInTheDocument();
  });
});
