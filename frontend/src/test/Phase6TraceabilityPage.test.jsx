import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import TraceabilityPage from '../pages/marketplace/TraceabilityPage';
import apiClient from '../api/client';

vi.mock('../api/client', () => ({
  default: { get: vi.fn(), post: vi.fn() },
  extractErrorMessage: (err, fallback) => err?.message || fallback,
}));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    loading: false,
    hasPermission: (p) => ['marketplace:read', 'marketplace:sell'].includes(p),
  }),
}));

describe('Phase 6 Cold Storage & Traceability Page', () => {
  it('renders warehouse batches and verifies passport chain', async () => {
    const user = userEvent.setup();
    apiClient.get.mockImplementation((url) => {
      if (url === '/farms') {
        return Promise.resolve({ data: { data: { items: [{ id: 1, name: 'Sahyadri Packhouse' }] } } });
      }
      if (url === '/marketplace/storage-lots') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 7,
                  batch_code: 'LOT-ABC123',
                  crop_name: 'Grapes',
                  warehouse_name: 'Cold Room A',
                  quantity_kg: 1200,
                  remaining_kg: 1200,
                  target_temp_c: 2,
                  current_temp_c: 2.3,
                  spoilage_risk_pct: 3.1,
                  status: 'stored',
                  events: [{ id: 1, event_stage: 'stored', location_name: 'Cold Room A', event_hash: 'abc123def456' }],
                },
              ],
            },
          },
        });
      }
      if (url.startsWith('/marketplace/traceability/passport/')) {
        return Promise.resolve({
          data: {
            data: {
              batch_code: 'LOT-ABC123',
              chain_valid: true,
              current_passport_hash: 'abc123def456',
              lot: { crop_name: 'Grapes', warehouse_name: 'Cold Room A', events: [] },
            },
          },
        });
      }
      return Promise.resolve({ data: { data: {} } });
    });

    render(
      <MemoryRouter>
        <TraceabilityPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Cold Storage & Traceability Passports')).toBeInTheDocument();
      expect(screen.getAllByText(/LOT-ABC123/).length).toBeGreaterThan(0);
    });

    await user.type(screen.getByPlaceholderText(/Enter Batch Code/i), 'LOT-ABC123');
    await user.click(screen.getByRole('button', { name: /Verify Integrity Chain/i }));
    await waitFor(() => {
      expect(apiClient.get).toHaveBeenCalledWith('/marketplace/traceability/passport/LOT-ABC123');
    });
  });
});
