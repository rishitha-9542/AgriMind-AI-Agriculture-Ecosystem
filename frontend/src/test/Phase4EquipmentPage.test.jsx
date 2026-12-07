import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import apiClient from '../api/client';
import { AuthProvider } from '../context/AuthContext';
import EquipmentManagementPage from '../pages/equipment/EquipmentManagementPage';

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

describe('Phase 4 Equipment Rental Page', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.setItem('agrimind_access_token', 'eqp-token');

    apiClient.get.mockImplementation((url) => {
      if (url === '/auth/me') {
        return Promise.resolve({
          data: { data: { id: 1, full_name: 'Owner Farmer', role: 'farmer', permissions: ['equipment:read', 'equipment:manage'] } },
        });
      }
      if (url === '/farms') {
        return Promise.resolve({ data: { data: { items: [{ id: 1, name: 'Deccan Farm' }] } } });
      }
      if (url === '/equipment/assets') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 3,
                  asset_code: 'EQP-123456',
                  name: 'Mahindra Arjun 605',
                  category: 'tractor',
                  owner_name: 'Owner Farmer',
                  location_district: 'Pune',
                  hourly_rate: 600,
                  daily_rate: 4200,
                  security_deposit: 5000,
                  availability_status: 'available',
                },
              ],
              pagination: { page: 1, pages: 1, total: 1 },
            },
          },
        });
      }
      if (url === '/equipment/assets/3/availability') {
        return Promise.resolve({
          data: {
            data: { is_available: true, estimated_rental_amount: 4200, security_deposit_required: 5000 },
          },
        });
      }
      if (url === '/equipment/bookings') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 14,
                  booking_code: 'BKG-7788',
                  equipment_name: 'Mahindra Arjun 605',
                  owner_id: 1,
                  renter_name: 'Neighbor Farmer',
                  start_date: '2026-12-10',
                  end_date: '2026-12-11',
                  estimated_rental_amount: 8400,
                  status: 'active',
                },
              ],
              pagination: { page: 1, pages: 1, total: 1 },
            },
          },
        });
      }
      if (url === '/equipment/settlements') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 2,
                  invoice_number: 'RNT-5544',
                  booking_code: 'BKG-1100',
                  equipment_name: 'Kubota Harvester',
                  return_date: '2026-12-03',
                  base_rental_charge: 8000,
                  deposit_refunded: 4000,
                  net_payable_amount: 4000,
                  settlement_status: 'settled',
                },
              ],
              pagination: { page: 1, pages: 1, total: 1 },
            },
          },
        });
      }
      if (url === '/equipment/utilization') {
        return Promise.resolve({
          data: {
            data: [
              {
                equipment_id: 3,
                asset_code: 'EQP-123456',
                equipment_name: 'Mahindra Arjun 605',
                bookings_count: 1,
                logged_hours: 6.5,
                acres_covered: 13.0,
                acres_per_hour: 2.0,
                gross_rental_revenue: 8400,
                net_equipment_profit: 8000,
              },
            ],
          },
        });
      }
      if (url === '/equipment/usage-logs') {
        return Promise.resolve({ data: { data: { items: [], pagination: { page: 1, pages: 1, total: 0 } } } });
      }
      return Promise.reject(new Error(`Unexpected GET ${url}`));
    });
  });

  it('checks equipment availability quote and settles active return booking', async () => {
    apiClient.post.mockResolvedValue({ data: { data: {} } });

    render(
      <AuthProvider>
        <MemoryRouter>
          <EquipmentManagementPage />
        </MemoryRouter>
      </AuthProvider>
    );

    await waitFor(() => {
      expect(screen.getByText('Mahindra Arjun 605')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Book' }));
    await waitFor(() => {
      expect(screen.getByText(/Quoted Total: ₹4200/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Bookings & Dispatch' }));
    const returnBtn = await screen.findByRole('button', { name: 'Return & Settle' });
    fireEvent.click(returnBtn);

    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith('/equipment/bookings/14/return', {
        return_condition: 'good',
        payment_method: 'upi',
      });
    });

    fireEvent.click(screen.getByRole('button', { name: 'Settlements' }));
    await waitFor(() => {
      expect(screen.getByText('RNT-5544')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /Utilization & Usage/i }));
    expect(await screen.findByText(/6\.5 h/)).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText(/Active \/ Approved Booking/i), { target: { value: '14' } });
    fireEvent.change(screen.getByLabelText(/Operator Name/i), { target: { value: 'Mahesh Operator' } });
    fireEvent.click(screen.getByRole('button', { name: /Save Timesheet/i }));
    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith(
        '/equipment/bookings/14/usage-logs',
        expect.objectContaining({ operator_name: 'Mahesh Operator' })
      );
    });
  });
});
