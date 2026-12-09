import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import EngineeringCalculatorsPage from '../pages/irrigation/EngineeringCalculatorsPage';

describe('EngineeringCalculatorsPage', () => {
  it('renders interactive Penman, Pump, and Salinity studio', () => {
    render(
      <MemoryRouter>
        <EngineeringCalculatorsPage />
      </MemoryRouter>
    );
    expect(screen.getByText('Precision Engineering & Physics Studio')).toBeInTheDocument();
  });
});
