import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import apiClient from '../api/client';
import { AuthProvider } from '../context/AuthContext';
import LogisticsPage from '../pages/logistics/LogisticsPage';

vi.mock('../api/client', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    patch: vi.fn(),
    delete: vi.fn(),
  },
  tokenStorage: {
    getAccess: vi.fn(() => localStorage.getItem('agrimind_access_token')),
    getRefresh: vi.fn(() => null),
    setTokens: vi.fn(),
    clear: vi.fn(),
  },
  extractErrorMessage: (err, fallback = 'Error') => err?.response?.data?.message || err?.message || fallback,
}));

describe('Phase 4 Agricultural Logistics Page', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.setItem('agrimind_access_token', 'logistics-token');

    apiClient.get.mockImplementation((url) => {
      if (url === '/auth/me') {
        return Promise.resolve({
          data: { data: { id: 1, full_name: 'Hub Officer', role: 'field_officer', permissions: ['logistics:read', 'logistics:manage'] } },
        });
      }
      if (url === '/logistics/analytics') {
        return Promise.resolve({
          data: {
            data: {
              total_vehicles: 2,
              available_vehicles: 1,
              refrigerated_vehicles: 1,
              total_shipments: 1,
              active_shipments: 1,
              delivered_shipments: 0,
              on_time_deliveries: 0,
              on_time_rate_pct: 100,
              total_cargo_kg: 1200,
              total_freight_cost: 3600,
            },
          },
        });
      }
      if (url === '/logistics/shipments') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 9,
                  shipment_code: 'SHP-1009',
                  origin_location: 'Nashik Packhouse',
                  destination_location: 'Mumbai Cold Bay',
                  cargo_description: 'Fresh Grapes',
                  cargo_weight_kg: 1200,
                  estimated_cost: 3600,
                  status: 'scheduled',
                  checkpoint_count: 1,
                },
              ],
              pagination: { page: 1, pages: 1, total: 1 },
            },
          },
        });
      }
      if (url === '/logistics/vehicles') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 3,
                  vehicle_code: 'VEH-COLD01',
                  registration_number: 'MH-15-TR-1001',
                  vehicle_type: 'refrigerated_van',
                  driver_name: 'Ramesh K',
                  capacity_kg: 2500,
                  is_refrigerated: true,
                  status: 'available',
                },
              ],
              pagination: { page: 1, pages: 1, total: 1 },
            },
          },
        });
      }
      if (url === '/logistics/shipments/9') {
        return Promise.resolve({
          data: {
            data: {
              id: 9,
              shipment_code: 'SHP-1009',
              origin_location: 'Nashik Packhouse',
              destination_location: 'Mumbai Cold Bay',
              status: 'scheduled',
              checkpoints: [
                { id: 1, location_name: 'Nashik Packhouse', checkpoint_status: 'scheduled', temperature_c: 4.0, notes: 'Dispatch scheduled' },
              ],
            },
          },
        });
      }
      if (url === '/logistics/alerts') {
        return Promise.resolve({ data: { data: [{ id: 5, shipment_code: 'SHP-1009', recorded_temp_c: 8.5, target_temp_c: 4.0, severity: 'critical', status: 'open' }] } });
      }
      if (url === '/logistics/estimate') {
        return Promise.resolve({ data: { data: { estimated_cost: 2880, rate_per_km: 24, estimated_transit_hours: 2.9, available_matching_vehicles: 1 } } });
      }
      return Promise.reject(new Error(`Unexpected GET ${url}`));
    });
  });

  it('tracks shipment timeline and records checkpoint update', async () => {
    apiClient.post.mockResolvedValue({
      data: {
        data: {
          id: 9,
          shipment_code: 'SHP-1009',
          status: 'in_transit',
          cold_chain_alert: false,
          checkpoints: [],
        },
      },
    });

    render(
      <AuthProvider>
        <MemoryRouter>
          <LogisticsPage />
        </MemoryRouter>
      </AuthProvider>
    );

    const trackBtn = await screen.findByRole('button', { name: /Track \(1\)/i });
    fireEvent.click(trackBtn);

    const locInput = await screen.findByLabelText(/Checkpoint Location/i);
    fireEvent.change(locInput, { target: { value: 'Thane Highway Hub' } });
    fireEvent.click(screen.getByRole('button', { name: /Log Checkpoint/i }));

    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith(
        '/logistics/shipments/9/checkpoints',
        expect.objectContaining({ location_name: 'Thane Highway Hub', checkpoint_status: 'in_transit' })
      );
    });

    fireEvent.click(screen.getByRole('button', { name: /Cold-Chain Alerts & Quote/i }));
    expect(await screen.findByText(/8\.5 C/i)).toBeInTheDocument();
  });
});
