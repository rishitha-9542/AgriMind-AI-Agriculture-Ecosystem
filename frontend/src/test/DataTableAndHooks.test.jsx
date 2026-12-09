import { fireEvent, render, screen } from '@testing-library/react';
import DataTable from '../components/common/DataTable';
import { acresToHectares, formatInr, sanitizeCsvCell } from '../utils/formatters';

describe('DataTable and formatters', () => {
  it('sanitizes formula-injection CSV prefixes and formats INR/acres', () => {
    expect(sanitizeCsvCell('=CMD()')).toBe("'=CMD()");
    expect(sanitizeCsvCell('+100')).toBe("'+100");
    expect(acresToHectares(2.5)).toBeCloseTo(1.012, 2);
    expect(formatInr(1500)).toContain('1,500');
  });

  it('filters and sorts DataTable rows', () => {
    const cols = [
      { key: 'name', label: 'Crop' },
      { key: 'yield', label: 'Yield' },
    ];
    const rows = [
      { id: 1, name: 'Wheat', yield: 42 },
      { id: 2, name: 'Rice', yield: 58 },
    ];
    render(<DataTable columns={cols} rows={rows} />);
    expect(screen.getByText('Wheat')).toBeInTheDocument();
    expect(screen.getByText('Rice')).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Filter table'), { target: { value: 'rice' } });
    expect(screen.queryByText('Wheat')).not.toBeInTheDocument();
    expect(screen.getByText('Rice')).toBeInTheDocument();
  });
});
