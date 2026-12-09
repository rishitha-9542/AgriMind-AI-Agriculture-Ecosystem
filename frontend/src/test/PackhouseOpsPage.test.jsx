import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import PackhouseOpsPage from '../pages/logistics/PackhouseOpsPage';

vi.mock('../api/client', () => ({
  default: { get: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, name: 'Cool Farm' }] } } }) },
  extractErrorMessage: (e) => e?.message || 'Error',
}));

vi.mock('../api/packhouse', () => ({
  packhouseApi: {
    listFacilities: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, name: 'Hub A', facility_code: 'PKH-1' }] } } }),
    listBatches: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, batch_code: 'PCB-1', commodity: 'tomato', mass_tonnes: 5, remaining_shelf_days: 12, quality_score_pct: 94, dispatch_priority: 'normal', status: 'cooled' }] } } }),
    listManifests: vi.fn().mockResolvedValue({ data: { data: { items: [] } } }),
  },
}));

describe('PackhouseOpsPage', () => {
  it('renders pre-cooling queue and quality gauge', async () => {
    render(
      <MemoryRouter>
        <PackhouseOpsPage />
      </MemoryRouter>
    );
    await waitFor(() => expect(screen.getByText('Packhouse & Pre-Cooling Cold Chain')).toBeInTheDocument());
    expect(screen.getByText('PCB-1')).toBeInTheDocument();
  });
});
