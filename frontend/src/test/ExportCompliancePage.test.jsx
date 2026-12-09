import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import ExportCompliancePage from '../pages/marketplace/ExportCompliancePage';

vi.mock('../api/client', () => ({
  default: { get: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 10, name: 'Export Block' }] } } }) },
  extractErrorMessage: (e) => e?.message || 'Error',
}));

vi.mock('../api/exportCompliance', () => ({
  exportComplianceApi: {
    listPhiRules: vi.fn().mockResolvedValue({ data: { data: { items: [] } } }),
    listMrlTests: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, sample_code: 'MRL-1', plot_name: 'Export Block', target_market: 'EU_EFSA', max_ratio_to_limit: 0.02, compliance_result: 'pass' }] } } }),
    listCertificates: vi.fn().mockResolvedValue({ data: { data: { items: [] } } }),
  },
}));

describe('ExportCompliancePage', () => {
  it('renders MRL assays and certificate form', async () => {
    render(
      <MemoryRouter>
        <ExportCompliancePage />
      </MemoryRouter>
    );
    await waitFor(() => expect(screen.getByText('Export Biosecurity & MRL Phytosanitary')).toBeInTheDocument());
    expect(screen.getByText('MRL-1')).toBeInTheDocument();
  });
});
