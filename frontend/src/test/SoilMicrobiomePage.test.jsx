import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import SoilMicrobiomePage from '../pages/soil/SoilMicrobiomePage';

vi.mock('../api/client', () => ({
  default: { get: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, name: 'Living Soil' }] } } }) },
  extractErrorMessage: (e) => e?.message || 'Error',
}));

vi.mock('../api/soilMicrobiome', () => ({
  microbiomeApi: {
    listAssays: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, assay_code: 'MIC-1', plot_name: 'Bio Plot', microbial_biomass_c_mg_kg: 400, fungal_bacterial_ratio: 1.0, biological_health_score: 82, health_tier: 'regenerative_thriving' }] } } }),
    listInoculations: vi.fn().mockResolvedValue({ data: { data: { items: [] } } }),
    listCompost: vi.fn().mockResolvedValue({ data: { data: { items: [] } } }),
  },
}));

describe('SoilMicrobiomePage', () => {
  it('renders soil microbiome assays and bio score gauge', async () => {
    render(
      <MemoryRouter>
        <SoilMicrobiomePage />
      </MemoryRouter>
    );
    await waitFor(() => expect(screen.getByText('Soil Microbiome & Biofertilizer Lab')).toBeInTheDocument());
    expect(screen.getByText('MIC-1')).toBeInTheDocument();
  });
});
