import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import apiClient from '../api/client';
import { AuthProvider } from '../context/AuthContext';
import MarketplacePage from '../pages/marketplace/MarketplacePage';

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

describe('Phase 4 Marketplace Page', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.setItem('agrimind_access_token', 'mkt-token');

    apiClient.get.mockImplementation((url) => {
      if (url === '/auth/me') {
        return Promise.resolve({
          data: {
            data: {
              id: 2,
              full_name: 'Buyer Farmer',
              role: 'farmer',
              permissions: ['marketplace:read', 'marketplace:sell', 'marketplace:buy'],
            },
          },
        });
      }
      if (url === '/farms') {
        return Promise.resolve({ data: { data: { items: [{ id: 1, name: 'Lotus Farm' }] } } });
      }
      if (url === '/marketplace/listings') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 10,
                  seller_id: 99,
                  seller_name: 'Seller Farmer',
                  title: 'Organic Turmeric',
                  crop_name: 'Turmeric',
                  quality_grade: 'Export Grade',
                  is_organic_certified: true,
                  available_quantity: 500,
                  min_order_quantity: 20,
                  unit: 'kg',
                  price_per_unit: 140,
                  pickup_district: 'Nashik',
                  status: 'active',
                },
              ],
              pagination: { page: 1, pages: 1, total: 1 },
            },
          },
        });
      }
      if (url === '/marketplace/orders') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 30,
                  order_number: 'ORD-5566',
                  order_date: '2026-12-07',
                  buyer_id: 2,
                  buyer_name: 'Buyer Farmer',
                  seller_id: 99,
                  seller_name: 'Seller Farmer',
                  total_amount: 2800,
                  status: 'placed',
                },
              ],
              pagination: { page: 1, pages: 1, total: 1 },
            },
          },
        });
      }
      if (url === '/marketplace/payments') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 40,
                  invoice_number: 'INV-1010',
                  transaction_code: 'PAY-1010',
                  order_number: 'ORD-5566',
                  seller_id: 2,
                  gross_amount: 2800,
                  platform_fee: 56,
                  net_seller_payout: 2744,
                  payment_status: 'paid',
                },
              ],
              pagination: { page: 1, pages: 1, total: 1 },
            },
          },
        });
      }
      if (url === '/marketplace/listings/10/reviews') {
        return Promise.resolve({ data: { data: { listing_id: 10, average_rating: 5, total_reviews: 0, items: [] } } });
      }
      if (url === '/marketplace/offers') {
        return Promise.resolve({ data: { data: { items: [], pagination: { page: 1, pages: 1, total: 0 } } } });
      }
      return Promise.reject(new Error(`Unexpected GET ${url}`));
    });
  });

  it('orders produce lot, pays order, and settles seller payout', async () => {
    apiClient.post.mockResolvedValue({ data: { data: {} } });

    render(
      <AuthProvider>
        <MemoryRouter>
          <MarketplacePage />
        </MemoryRouter>
      </AuthProvider>
    );

    await waitFor(() => {
      expect(screen.getByText('Organic Turmeric')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Buy Lot' }));
    const confirmBtn = await screen.findByRole('button', { name: /Confirm Order/i });
    fireEvent.click(confirmBtn);

    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith('/marketplace/orders', {
        items: [{ listing_id: 10, quantity: 20 }],
        delivery_address: null,
      });
    });

    const payBtn = await screen.findByRole('button', { name: 'Pay Now' });
    fireEvent.click(payBtn);

    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith('/marketplace/orders/30/pay', { payment_method: 'upi' });
    });

    const settleBtn = await screen.findByRole('button', { name: 'Settle Payout' });
    fireEvent.click(settleBtn);

    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith('/marketplace/payments/40/settle', {});
    });

    fireEvent.click(screen.getByRole('button', { name: 'Produce Catalog' }));
    fireEvent.click(await screen.findByRole('button', { name: /Reviews & Quote/i }));
    fireEvent.change(await screen.findByLabelText(/Review Comment/i), { target: { value: 'Fresh export turmeric' } });
    fireEvent.click(screen.getByRole('button', { name: 'Post Review' }));
    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith(
        '/marketplace/listings/10/reviews',
        expect.objectContaining({ comment: 'Fresh export turmeric' })
      );
    });
  });
});
