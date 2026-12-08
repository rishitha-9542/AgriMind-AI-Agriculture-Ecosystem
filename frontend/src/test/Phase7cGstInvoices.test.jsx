import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import MarketplacePage from '../pages/marketplace/MarketplacePage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    user: { id: 10, role: 'farmer', full_name: 'Seller Farmer' },
    loading: false,
    hasPermission: () => true,
  }),
}));

describe('Phase 7C Marketplace GST Invoice UI', () => {
  it('generates an intra-state CGST/SGST tax invoice from the Orders tab', async () => {
    const user = userEvent.setup();
    let invoiceList = [];
    apiClient.get.mockImplementation((url) => {
      if (url === '/marketplace/listings') return Promise.resolve({ data: { data: { items: [], pagination: null } } });
      if (url === '/marketplace/orders') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 71,
                  order_number: 'ORD-7100',
                  order_date: '2026-12-08',
                  buyer_id: 22,
                  buyer_name: 'Agro Buyer',
                  seller_id: 10,
                  seller_name: 'Seller Farmer',
                  total_amount: 4000,
                  status: 'confirmed',
                },
              ],
              pagination: null,
            },
          },
        });
      }
      if (url === '/marketplace/payments') return Promise.resolve({ data: { data: { items: [], pagination: null } } });
      if (url === '/farms') return Promise.resolve({ data: { data: { items: [] } } });
      if (url === '/marketplace/invoices') return Promise.resolve({ data: { data: { items: invoiceList } } });
      return Promise.resolve({ data: { data: { items: [] } } });
    });

    apiClient.post.mockImplementation((url) => {
      if (url === '/marketplace/orders/71/invoice') {
        const inv = {
          id: 9,
          invoice_number: 'TAXINV-7100',
          hsn_code: '1001',
          supply_type: 'intra_state',
          taxable_amount: 4000,
          cgst_amount: 100,
          sgst_amount: 100,
          igst_amount: 0,
          grand_total_amount: 4200,
        };
        invoiceList = [inv];
        return Promise.resolve({ data: { data: inv } });
      }
      return Promise.resolve({ data: { data: {} } });
    });

    render(
      <MemoryRouter>
        <MarketplacePage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByRole('button', { name: /Orders \(1\)/i })).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: /Orders \(1\)/i }));

    await user.click(screen.getByRole('button', { name: /Generate GST Invoice/i }));
    await waitFor(() => expect(screen.getByText('TAXINV-7100')).toBeInTheDocument());
    expect(screen.getByText(/CGST ₹100 \+ SGST ₹100/i)).toBeInTheDocument();
  });
});
