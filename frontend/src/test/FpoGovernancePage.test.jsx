import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import FpoGovernancePage from '../pages/marketplace/FpoGovernancePage';

vi.mock('../api/client', () => ({
  default: {
    get: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, name: 'Sahyadri Farm' }] } } }),
  },
  extractErrorMessage: (e) => e?.message || 'Error',
}));

vi.mock('../api/fpoGovernance', () => ({
  fpoApi: {
    listFpos: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, name: 'Sahyadri FPC', registration_number: 'FPO-101' }] } } }),
    listMembers: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, certificate_no: 'CERT-1', farm_name: 'Sahyadri Farm', shares_held: 20, paid_up_capital_inr: 2000, patronage_volume_quintals: 50 }] } } }),
    listDividends: vi.fn().mockResolvedValue({ data: { data: { items: [] } } }),
    listResolutions: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, title: 'Cold Chain Expansion', votes_for: 4, votes_against: 0, status: 'open' }] } } }),
  },
}));

describe('FpoGovernancePage', () => {
  it('renders shareholder ledger and AGM resolutions', async () => {
    render(
      <MemoryRouter>
        <FpoGovernancePage />
      </MemoryRouter>
    );
    await waitFor(() => expect(screen.getByText('FPO Cooperative Governance & Equity')).toBeInTheDocument());
    expect(screen.getByText('Cold Chain Expansion')).toBeInTheDocument();
  });
});
