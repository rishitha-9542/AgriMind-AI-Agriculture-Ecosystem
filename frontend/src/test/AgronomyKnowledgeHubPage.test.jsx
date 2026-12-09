import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import AgronomyKnowledgeHubPage from '../pages/ai/AgronomyKnowledgeHubPage';

vi.mock('../api/knowledgeHub', () => ({
  knowledgeHubApi: {
    listCrops: vi.fn().mockResolvedValue({ data: { data: { items: [{ crop_key: 'wheat', botanical_name: 'Triticum aestivum', category: 'cereal', gdd_maturity: 1750, seasonal_water_mm: 480, max_ec_threshold_ds_m: 6.0 }] } } }),
    listCommodities: vi.fn().mockResolvedValue({ data: { data: { items: [] } } }),
    listAgroZones: vi.fn().mockResolvedValue({ data: { data: { items: [] } } }),
    listEquipmentSpecs: vi.fn().mockResolvedValue({ data: { data: { items: [] } } }),
  },
}));

describe('AgronomyKnowledgeHubPage', () => {
  it('renders 45-crop knowledge encyclopedia', async () => {
    render(
      <MemoryRouter>
        <AgronomyKnowledgeHubPage />
      </MemoryRouter>
    );
    await waitFor(() => expect(screen.getByText('Agronomy Knowledge & Standards Hub')).toBeInTheDocument());
    expect(screen.getByText('Triticum aestivum')).toBeInTheDocument();
  });
});
