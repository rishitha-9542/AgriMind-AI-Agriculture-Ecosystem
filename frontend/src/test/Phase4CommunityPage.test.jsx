import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import apiClient from '../api/client';
import { AuthProvider } from '../context/AuthContext';
import CommunityPage from '../pages/community/CommunityPage';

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

describe('Phase 4 Farmer Community Page', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.setItem('agrimind_access_token', 'comm-token');

    apiClient.get.mockImplementation((url) => {
      if (url === '/auth/me') {
        return Promise.resolve({
          data: { data: { id: 1, full_name: 'Forum Farmer', role: 'farmer', permissions: ['community:read', 'community:post'] } },
        });
      }
      if (url === '/community/posts') {
        return Promise.resolve({
          data: {
            data: {
              items: [
                {
                  id: 7,
                  author_id: 1,
                  author_name: 'Forum Farmer',
                  author_role: 'farmer',
                  category: 'soil_water',
                  title: 'Organic mulching for drip tomatoes',
                  body: 'Need paddy straw advice.',
                  crop_tag: 'Tomato',
                  is_resolved: false,
                  upvotes_count: 3,
                  replies_count: 1,
                },
              ],
              pagination: { page: 1, pages: 1, total: 1 },
            },
          },
        });
      }
      if (url === '/community/posts/7') {
        return Promise.resolve({
          data: {
            data: {
              id: 7,
              author_id: 1,
              title: 'Organic mulching for drip tomatoes',
              body: 'Need paddy straw advice.',
              is_resolved: false,
              replies: [
                {
                  id: 15,
                  author_name: 'Peer Farmer',
                  author_role: 'farmer',
                  body: 'Use 5 cm paddy straw mulch.',
                  is_verified_answer: false,
                },
              ],
            },
          },
        });
      }
      if (url === '/community/contributors') {
        return Promise.resolve({ data: { data: [{ user_id: 9, full_name: 'Dr. Kiran Agro', role: 'agronomist', verified_answers_count: 3, reputation_score: 65 }] } });
      }
      if (url === '/community/stats') {
        return Promise.resolve({ data: { data: { total_posts: 5, resolved_posts: 2, verified_answers: 3, total_upvotes: 12 } } });
      }
      return Promise.reject(new Error(`Unexpected GET ${url}`));
    });
  });

  it('upvotes discussion, views thread replies, and accepts solution', async () => {
    apiClient.post.mockResolvedValue({ data: { data: { id: 7, is_resolved: true, replies: [] } } });

    render(
      <AuthProvider>
        <MemoryRouter>
          <CommunityPage />
        </MemoryRouter>
      </AuthProvider>
    );

    const upvoteBtn = await screen.findByRole('button', { name: '3' });
    fireEvent.click(upvoteBtn);
    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith('/community/posts/7/upvote');
    });

    fireEvent.click(screen.getByRole('button', { name: /Replies \(1\)/i }));
    const acceptBtn = await screen.findByRole('button', { name: /Accept Answer/i });
    fireEvent.click(acceptBtn);
    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith('/community/posts/7/replies/15/accept');
    });
    expect(screen.getByText('Dr. Kiran Agro')).toBeInTheDocument();
  });
});
