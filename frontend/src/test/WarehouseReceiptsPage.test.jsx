import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import WarehouseReceiptsPage from '../pages/finance/WarehouseReceiptsPage';

vi.mock('../api/client', () => ({
  default: { get: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, name: 'Vault Farm' }] } } }) },
  extractErrorMessage: (e) => e?.message || 'Error',
}));

vi.mock('../api/fintech', () => ({
  fintechApi: {
    listEnwrs: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, enwr_number: 'ENWR-101', commodity: 'Wheat', quantity_quintals: 80, market_valuation_inr: 196000, pledge_status: 'unencumbered' }] } } }),
    listLoans: vi.fn().mockResolvedValue({ data: { data: { items: [] } } }),
    listCreditLines: vi.fn().mockResolvedValue({ data: { data: { items: [] } } }),
  },
}));

describe('WarehouseReceiptsPage', () => {
  it('renders e-NWR collateral registry and LTV gauge', async () => {
    render(
      <MemoryRouter>
        <WarehouseReceiptsPage />
      </MemoryRouter>
    );
    await waitFor(() => expect(screen.getByText('e-NWR Warehouse Receipt Financing')).toBeInTheDocument());
    expect(screen.getByText('Portfolio Pledge LTV%')).toBeInTheDocument();
  });
});
