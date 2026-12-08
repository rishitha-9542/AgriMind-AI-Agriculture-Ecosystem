import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import PrecisionAgPage from '../pages/precision/PrecisionAgPage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn(), delete: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    loading: false,
    hasPermission: (p) => ['precision:read', 'precision:manage'].includes(p),
  }),
}));

describe('Phase 6 Precision Agriculture Spatial Hub', () => {
  it('renders mapped GeoJSON zones and generates VRA prescriptions', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/plots') {
        return Promise.resolve({
          data: { data: { items: [{ id: 1, name: 'East Block', area_acres: 6 }] } },
        });
      }
      if (url === '/precision/zones') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 11,
                  zone_code: 'Z1-HIGH',
                  zone_name: 'Ridge Zone',
                  zone_class: 'high_vigor',
                  area_acres: 3,
                  ndvi_score: 0.72,
                  ndwi_score: 0.2,
                  moisture_index: 50,
                  geojson_polygon: {
                    type: 'Polygon',
                    coordinates: [[[74.4, 15.8], [74.5, 15.8], [74.5, 15.9], [74.4, 15.9], [74.4, 15.8]]],
                  },
                },
              ],
            },
          },
        });
      }
      if (url === '/precision/prescriptions') {
        return Promise.resolve({ data: { data: { items: [] } } });
      }
      if (url === '/precision/scouting/missions') {
        return Promise.resolve({ data: { data: { items: [] } } });
      }
      if (url === '/precision/scouting/analytics') {
        return Promise.resolve({ data: { data: { total_missions: 0, signed_off_missions: 0, mean_severity_score: 0 } } });
      }
      return Promise.resolve({ data: { data: {} } });
    });

    apiClient.post.mockResolvedValueOnce({
      data: {
        data: {
          prescriptions_created: 1,
          total_nitrogen_urea_kg: 90,
          inventory_stock_kg: 120,
          inventory_shortfall_kg: 0,
        },
      },
    });

    render(
      <MemoryRouter>
        <PrecisionAgPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Precision Agriculture & Geospatial Zones')).toBeInTheDocument();
      expect(screen.getAllByText(/Ridge Zone/i).length).toBeGreaterThan(0);
    });

    await user.click(screen.getByRole('button', { name: /Generate VRA Map/i }));
    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith('/precision/plots/1/vra/generate');
    });
  });
});
