import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import RemoteSensingPage from '../pages/precision/RemoteSensingPage';

vi.mock('../api/client', () => ({
  default: {
    get: vi.fn((url) => {
      if (url === '/farms') return Promise.resolve({ data: { data: { items: [{ id: 1, name: 'SkyView Farm' }] } } });
      if (url === '/plots') return Promise.resolve({ data: { data: { items: [{ id: 10, name: 'Plot A', current_crop: 'Wheat' }] } } });
      return Promise.resolve({ data: { data: {} } });
    }),
  },
  extractErrorMessage: (e) => e?.message || 'Error',
}));

vi.mock('../api/remoteSensing', () => ({
  remoteSensingApi: {
    listPasses: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, tile_id: 'T43QFA', provider: 'Sentinel-2', cloud_cover_pct: 5, qa_status: 'usable' }] } } }),
    listIndices: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, plot_id: 10, days_after_sowing: 30, ndvi_mean: 0.62, ndre_mean: 0.34, ndwi_mean: 0.12, dominant_vigor_class: 'moderate_vigor' }] } } }),
    listDroneFlights: vi.fn().mockResolvedValue({ data: { data: { items: [] } } }),
    getPhenology: vi.fn().mockResolvedValue({ data: { data: { phenology_phase: 'vegetative_greenup' } } }),
  },
}));

describe('RemoteSensingPage', () => {
  it('renders satellite passes, vegetation indices, and charts', async () => {
    render(
      <MemoryRouter>
        <RemoteSensingPage />
      </MemoryRouter>
    );
    await waitFor(() => expect(screen.getByText('Satellite & Drone Remote Sensing')).toBeInTheDocument());
    expect(screen.getByText('Canopy NDVI & NDRE Progression')).toBeInTheDocument();
  });
});
