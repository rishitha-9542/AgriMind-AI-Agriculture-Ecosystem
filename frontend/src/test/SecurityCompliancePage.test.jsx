import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import SecurityCompliancePage from '../pages/admin/SecurityCompliancePage';

vi.mock('../api/securityCompliance', () => ({
  securityComplianceApi: {
    listConsents: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, purpose_code: 'credit', recipient_party: 'Bank', granted: true }] } } }),
    listApiKeys: vi.fn().mockResolvedValue({ data: { data: { items: [] } } }),
  },
}));

describe('SecurityCompliancePage', () => {
  it('renders DPDP consent ledger', async () => {
    render(
      <MemoryRouter>
        <SecurityCompliancePage />
      </MemoryRouter>
    );
    await waitFor(() => expect(screen.getByText('Privacy Consents (DPDP) & Scoped API Keys')).toBeInTheDocument());
    expect(screen.getByText('Bank')).toBeInTheDocument();
  });
});
