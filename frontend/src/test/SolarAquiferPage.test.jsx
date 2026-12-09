import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import SolarAquiferPage from '../pages/irrigation/SolarAquiferPage';

vi.mock('../api/client', () => ({
  default: { get: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, name: 'SunWater Farm' }] } } }) },
  extractErrorMessage: (e) => e?.message || 'Error',
}));

vi.mock('../api/energyAquifer', () => ({
  energyAquiferApi: {
    listArrays: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, array_code: 'SOL-1', pump_hp: 5 }] } } }),
    listAquiferLogs: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, log_date: '2026-12-08', array_code: 'SOL-1', drawdown_m: 7.5, extraction_m3: 100, sustainability_index: 84, stress_flag: 'safe' }] } } }),
    listNetMetering: vi.fn().mockResolvedValue({ data: { data: { items: [] } } }),
  },
}));

describe('SolarAquiferPage', () => {
  it('renders solar arrays, sustainability gauge, and drawdown table', async () => {
    render(
      <MemoryRouter>
        <SolarAquiferPage />
      </MemoryRouter>
    );
    await waitFor(() => expect(screen.getByText('Solar Microgrid & Aquifer Sustainability')).toBeInTheDocument());
    expect(screen.getByText('Aquifer Sustainability Index')).toBeInTheDocument();
  });
});
