import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import AssetAccountingPage from '../pages/finance/AssetAccountingPage';

vi.mock('../api/client', () => ({
  default: { get: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, name: 'Cap Farm' }] } } }) },
  extractErrorMessage: (e) => e?.message || 'Error',
}));

vi.mock('../api/assetAccounting', () => ({
  assetAccountingApi: {
    listAssets: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, asset_tag: 'AST-1', asset_name: 'Tractor', depreciation_method: 'WDV', current_book_value_inr: 850000 }] } } }),
  },
}));

describe('AssetAccountingPage', () => {
  it('renders capitalized farm asset register', async () => {
    render(
      <MemoryRouter>
        <AssetAccountingPage />
      </MemoryRouter>
    );
    await waitFor(() => expect(screen.getByText('Fixed Assets & Depreciation Register')).toBeInTheDocument());
    expect(screen.getByText('AST-1')).toBeInTheDocument();
  });
});
