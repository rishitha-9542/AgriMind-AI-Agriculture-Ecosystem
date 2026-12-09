import { render, screen } from '@testing-library/react';
import {
  GaugeMeter,
  HeatMatrixGrid,
  RadarSuitabilityChart,
  StackedBarChart,
  TrendLineChart,
} from '../components/charts';

describe('SVG Visualization Chart Suite', () => {
  it('renders TrendLineChart, StackedBarChart, GaugeMeter, HeatMatrixGrid, and RadarSuitabilityChart', () => {
    render(
      <div>
        <TrendLineChart
          title="NDVI Trend"
          series={[{ name: 'Plot A', data: [{ x: 'W1', y: 0.35 }, { x: 'W2', y: 0.68 }] }]}
        />
        <StackedBarChart
          title="Cost Breakdown"
          items={[{ label: 'Wheat', seed: 1200, fert: 2400 }]}
          keys={[{ key: 'seed', label: 'Seed' }, { key: 'fert', label: 'Fertilizer' }]}
        />
        <GaugeMeter title="Soil Health" value={78} />
        <HeatMatrixGrid
          title="Zone Matrix"
          cells={[{ id: '1', label: 'Z1', value: 0.8 }, { id: '2', label: 'Z2', value: 0.3 }]}
        />
        <RadarSuitabilityChart
          title="Agronomy Fit"
          axes={[
            { label: 'N', value: 80, max: 100 },
            { label: 'P', value: 65, max: 100 },
            { label: 'K', value: 90, max: 100 },
          ]}
        />
      </div>
    );

    expect(screen.getByRole('img', { name: 'NDVI Trend' })).toBeInTheDocument();
    expect(screen.getByRole('img', { name: 'Cost Breakdown' })).toBeInTheDocument();
    expect(screen.getByRole('meter', { name: 'Soil Health' })).toHaveAttribute('aria-valuenow', '78');
    expect(screen.getByText('Z1')).toBeInTheDocument();
    expect(screen.getByRole('img', { name: 'Agronomy Fit' })).toBeInTheDocument();
  });
});
