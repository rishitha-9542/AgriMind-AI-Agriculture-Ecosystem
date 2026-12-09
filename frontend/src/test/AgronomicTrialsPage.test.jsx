import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import AgronomicTrialsPage from '../pages/ai/AgronomicTrialsPage';

vi.mock('../api/client', () => ({
  default: { get: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, name: 'Research Farm' }] } } }) },
  extractErrorMessage: (e) => e?.message || 'Error',
}));

vi.mock('../api/fieldTrials', () => ({
  trialsApi: {
    listTrials: vi.fn().mockResolvedValue({ data: { data: { items: [{ id: 1, trial_code: 'TRL-1', title: 'Wheat Strip', crop_name: 'Wheat', status: 'active' }] } } }),
  },
}));

describe('AgronomicTrialsPage', () => {
  it('renders trial protocols table', async () => {
    render(
      <MemoryRouter>
        <AgronomicTrialsPage />
      </MemoryRouter>
    );
    await waitFor(() => expect(screen.getByText('Agronomic Field Trials & RCBD ANOVA')).toBeInTheDocument());
    expect(screen.getByText('TRL-1')).toBeInTheDocument();
  });
});
