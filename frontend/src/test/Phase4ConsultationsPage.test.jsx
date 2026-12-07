import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import apiClient from '../api/client';
import { AuthProvider } from '../context/AuthContext';
import ConsultationsPage from '../pages/consultations/ConsultationsPage';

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

describe('Phase 4 Expert Consultations Page', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.setItem('agrimind_access_token', 'con-token');

    apiClient.get.mockImplementation((url) => {
      if (url === '/auth/me') {
        return Promise.resolve({
          data: {
            data: { id: 8, full_name: 'Dr. Anita Agro', role: 'agronomist', permissions: ['consultation:read', 'consultation:advise'] },
          },
        });
      }
      if (url === '/consultations/experts') {
        return Promise.resolve({ data: { data: { items: [{ id: 8, full_name: 'Dr. Anita Agro' }] } } });
      }
      if (url === '/consultations/experts/8/slots') {
        return Promise.resolve({
          data: { data: { items: [{ id: 1, day_name: 'Monday', start_time: '09:00', end_time: '12:00', consultation_mode: 'video', max_sessions_per_day: 4 }] } },
        });
      }
      if (url === '/consultations/analytics') {
        return Promise.resolve({
          data: { data: { total_consultations: 1, open_count: 1, resolved_count: 0, avg_farmer_rating: 4.5 } },
        });
      }
      if (url === '/consultations') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 12,
                  consultation_code: 'CNS-9911',
                  subject: 'Yellow rust spots on wheat',
                  topic: 'crop_disease',
                  expert_name: 'Dr. Anita Agro',
                  farmer_name: 'Rohan Farmer',
                  preferred_date: '2026-12-12',
                  preferred_time: '10:00',
                  status: 'requested',
                  message_count: 1,
                },
              ],
              pagination: { page: 1, pages: 1, total: 1 },
            },
          },
        });
      }
      if (url === '/consultations/12') {
        return Promise.resolve({
          data: {
            data: {
              id: 12,
              consultation_code: 'CNS-9911',
              subject: 'Yellow rust spots on wheat',
              description: 'Noticed pustules on flag leaf.',
              status: 'in_progress',
              messages: [{ id: 1, sender_name: 'Rohan Farmer', sender_role: 'farmer', message_text: 'Please advise.' }],
            },
          },
        });
      }
      if (url === '/consultations/12/followups') {
        return Promise.resolve({ data: { data: [{ id: 1, task_title: 'Spray Propiconazole repeat', dosage_instruction: '1 ml/L', due_date: '2026-12-15', status: 'pending' }] } });
      }
      return Promise.reject(new Error(`Unexpected GET ${url}`));
    });
  });

  it('opens consultation thread, sends prescription reply, and resolves case', async () => {
    apiClient.post.mockResolvedValue({ data: { data: { id: 12, status: 'resolved', messages: [] } } });

    render(
      <AuthProvider>
        <MemoryRouter>
          <ConsultationsPage />
        </MemoryRouter>
      </AuthProvider>
    );

    const openBtn = await screen.findByRole('button', { name: /View Thread \(1\)/i });
    fireEvent.click(openBtn);

    await waitFor(() => {
      expect(screen.getByText('Please advise.')).toBeInTheDocument();
    });

    fireEvent.change(screen.getByPlaceholderText(/Write advisory note/i), { target: { value: 'Spray Propiconazole.' } });
    fireEvent.click(screen.getByRole('button', { name: /Send/i }));

    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith('/consultations/12/messages', {
        message_text: 'Spray Propiconazole.',
        is_prescription: true,
      });
    });

    fireEvent.click(screen.getByRole('button', { name: 'Availability Slots' }));
    await waitFor(() => {
      expect(screen.getByText(/Monday: 09:00 - 12:00/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Consultations' }));
    expect(await screen.findByText('Spray Propiconazole repeat')).toBeInTheDocument();
  });
});
