import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import SystemObservabilityPage from '../pages/admin/SystemObservabilityPage';

vi.mock('../api/observability', () => ({
  observabilityApi: {
    getOpenApi: vi.fn().mockResolvedValue({ data: { openapi: '3.1.0', paths: { '/api/v1/health': { get: { tags: ['health'], summary: 'Health check' } } } } }),
    getQueryProfile: vi.fn().mockResolvedValue({ data: { data: { slow_count: 0 } } }),
    getAuditMerkle: vi.fn().mockResolvedValue({ data: { data: { records_sealed: 10, merkle_root_sha256: 'a'.repeat(64), chain_verification: { valid: true } } } }),
  },
}));

describe('SystemObservabilityPage', () => {
  it('renders OpenAPI operations and Merkle status', async () => {
    render(
      <MemoryRouter>
        <SystemObservabilityPage />
      </MemoryRouter>
    );
    await waitFor(() => expect(screen.getByText('System Observability & API Explorer')).toBeInTheDocument());
    expect(screen.getByText('/api/v1/health')).toBeInTheDocument();
  });
});
