import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import apiClient from '../api/client';
import { AuthProvider } from '../context/AuthContext';
import InventoryManagementPage from '../pages/inventory/InventoryManagementPage';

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

function renderInventoryPage() {
  return render(
    <AuthProvider>
      <MemoryRouter>
        <InventoryManagementPage />
      </MemoryRouter>
    </AuthProvider>
  );
}

describe('Phase 3 Inventory & Procurement Page', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.setItem('agrimind_access_token', 'inv-token');

    apiClient.get.mockImplementation((url) => {
      if (url === '/auth/me') {
        return Promise.resolve({
          data: { data: { id: 4, full_name: 'Inv Farmer', role: 'farmer', permissions: ['inventory:read', 'inventory:manage'] } },
        });
      }
      if (url === '/inventory/analytics') {
        return Promise.resolve({
          data: {
            data: {
              seed_count: 1,
              fertilizer_count: 1,
              total_inventory_value: 2500,
              low_stock_count: 1,
              expired_count: 0,
              supplier_count: 1,
              open_purchase_orders: 1,
              received_po_spend: 0,
              fertilizer_category_breakdown: { npk_complex: { count: 1, total_value: 2000 } },
              alerts: {
                total_alerts: 1,
                low_or_out_of_stock: [
                  {
                    id: 1,
                    item_type: 'seed',
                    label: 'BPT-5204',
                    sku_code: 'SED-1122',
                    quantity_on_hand: 5,
                    reorder_level: 10,
                    unit: 'kg',
                    stock_status: 'low_stock',
                  },
                ],
                expiring_or_expired: [],
              },
            },
          },
        });
      }
      if (url === '/farms') {
        return Promise.resolve({ data: { data: { items: [{ id: 1, name: 'Integrated Farm' }] } } });
      }
      if (url === '/inventory/seeds') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 1,
                  sku_code: 'SED-1122',
                  crop_name: 'Rice',
                  variety_name: 'BPT-5204',
                  quantity_on_hand: 5,
                  unit: 'kg',
                  total_value: 500,
                  stock_status: 'low_stock',
                },
              ],
              pagination: { page: 1, pages: 1, total: 1 },
            },
          },
        });
      }
      if (url === '/inventory/fertilizers') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 2,
                  sku_code: 'FRT-3344',
                  product_name: 'NPK 19-19-19',
                  npk_ratio: '19-19-19',
                  quantity_on_hand: 50,
                  unit: 'kg',
                  hazard_level: 'caution',
                  stock_status: 'in_stock',
                },
              ],
              pagination: { page: 1, pages: 1, total: 1 },
            },
          },
        });
      }
      if (url === '/inventory/suppliers') {
        return Promise.resolve({
          data: { data: { items: [{ id: 8, supplier_code: 'SUP-01', name: 'Apex Inputs', is_active: true }] } },
        });
      }
      if (url === '/inventory/purchase-orders') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 21,
                  po_number: 'PO-778899',
                  supplier_name: 'Apex Inputs',
                  order_date: '2026-12-07',
                  total_amount: 1200,
                  status: 'ordered',
                },
              ],
            },
          },
        });
      }
      return Promise.reject(new Error(`Unexpected GET ${url}`));
    });
  });

  it('displays low stock analytics, adjusts seed stock, and receives purchase orders', async () => {
    apiClient.post.mockResolvedValue({ data: { data: {} } });

    renderInventoryPage();

    await waitFor(() => {
      expect(screen.getByText(/BPT-5204 \(SED-1122\)/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Seeds' }));
    const issueBtn = await screen.findByRole('button', { name: 'Issue 5' });
    fireEvent.click(issueBtn);

    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith('/inventory/seeds/1/adjust', {
        transaction_type: 'sowing_issue',
        quantity: 5,
      });
    });

    fireEvent.click(screen.getByRole('button', { name: 'Suppliers & POs' }));
    const receiveBtn = await screen.findByRole('button', { name: /Receive Stock/i });
    fireEvent.click(receiveBtn);

    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith('/inventory/purchase-orders/21/receive');
    });
  });
});
