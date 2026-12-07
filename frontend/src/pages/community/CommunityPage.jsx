import { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, MessageSquare, Plus, ThumbsUp } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import {
  ErrorAlert,
  LoadingState,
  PaginationBar,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

const INITIAL_POST = {
  category: 'crop_care',
  title: '',
  body: '',
  crop_tag: '',
};

export default function CommunityPage() {
  const { user, loading: authLoading, hasPermission } = useAuth();
  const canPost = hasPermission('community:post');

  const [postsData, setPostsData] = useState({ items: [], pagination: null });
  const [page, setPage] = useState(1);
  const [categoryFilter, setCategoryFilter] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedPost, setSelectedPost] = useState(null);

  const [postForm, setPostForm] = useState(INITIAL_POST);
  const [showPostForm, setShowPostForm] = useState(false);
  const [replyText, setReplyText] = useState('');
  const [contributors, setContributors] = useState([]);
  const [communityStats, setCommunityStats] = useState(null);

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadPosts = useCallback(async (targetPage) => {
    try {
      const [res, contribRes, statsRes] = await Promise.all([
        apiClient.get('/community/posts', {
          params: {
            page: targetPage,
            per_page: 10,
            category: categoryFilter || undefined,
            search: searchQuery || undefined,
          },
        }),
        apiClient.get('/community/contributors').catch(() => ({ data: { data: [] } })),
        apiClient.get('/community/stats').catch(() => ({ data: { data: null } })),
      ]);
      setPostsData(res.data.data);
      setContributors(contribRes.data.data || []);
      setCommunityStats(statsRes.data.data || null);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load community discussions.'));
    }
  }, [categoryFilter, searchQuery]);

  const openThread = async (postId) => {
    try {
      const res = await apiClient.get(`/community/posts/${postId}`);
      setSelectedPost(res.data.data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load discussion replies.'));
    }
  };

  useEffect(() => {
    if (!authLoading) {
      setLoading(true);
      loadPosts(page).finally(() => setLoading(false));
    }
  }, [authLoading, page, loadPosts]);

  const handleCreatePost = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    setSuccess('');
    try {
      await apiClient.post('/community/posts', {
        ...postForm,
        crop_tag: postForm.crop_tag || null,
      });
      setSuccess('Discussion posted to the community.');
      setShowPostForm(false);
      setPostForm(INITIAL_POST);
      await loadPosts(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to publish discussion.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleUpvote = async (postId) => {
    setError('');
    try {
      await apiClient.post(`/community/posts/${postId}/upvote`);
      await loadPosts(page);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to toggle upvote.'));
    }
  };

  const handleReply = async (e) => {
    e.preventDefault();
    if (!selectedPost || !replyText.trim()) return;
    setError('');
    try {
      await apiClient.post(`/community/posts/${selectedPost.id}/replies`, { body: replyText });
      setReplyText('');
      setSuccess('Reply posted.');
      await Promise.all([openThread(selectedPost.id), loadPosts(page)]);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to post reply.'));
    }
  };

  const handleAcceptReply = async (postId, replyId) => {
    setError('');
    try {
      const res = await apiClient.post(`/community/posts/${postId}/replies/${replyId}/accept`);
      setSelectedPost(res.data.data);
      setSuccess('Answer accepted & thread marked resolved.');
      await loadPosts(page);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to accept answer.'));
    }
  };

  if (authLoading || loading) {
    return <LoadingState message="Loading farmer community discussions..." />;
  }

  const posts = postsData.items || [];

  return (
    <div className="page-stack">
      <header className="page-header">
        <div>
          <h1>Farmer Community & Knowledge Forum</h1>
          <p className="muted">
            Ask crop & soil questions, share practical field techniques, and read verified agronomist answers.
          </p>
        </div>
        {canPost && (
          <button type="button" className="btn btn-primary" onClick={() => setShowPostForm((v) => !v)}>
            <Plus size={16} /> New Discussion
          </button>
        )}
      </header>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      {communityStats && (
        <section className="card">
          <div className="action-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap' }}>
            <span><strong>{communityStats.total_posts}</strong> Topics ({communityStats.resolved_posts} solved)</span>
            <span><strong>{communityStats.verified_answers}</strong> Verified Agronomist Answers</span>
            <span><strong>{communityStats.total_upvotes}</strong> Helpful Votes</span>
          </div>
        </section>
      )}

      {contributors.length > 0 && (
        <section className="card">
          <h3>Top Community Contributors</h3>
          <div className="list-stack">
            {contributors.slice(0, 5).map((c) => (
              <div key={c.user_id} className="list-row">
                <span><strong>{c.full_name}</strong> ({c.role})</span>
                <span className="muted-sm">{c.verified_answers_count} verified • Score {c.reputation_score}</span>
              </div>
            ))}
          </div>
        </section>
      )}

      {showPostForm && canPost && (
        <section className="card">
          <form className="form-stack" onSubmit={handleCreatePost}>
            <div className="form-grid-3">
              <label className="field">
                <span>Topic Title *</span>
                <input type="text" required value={postForm.title} onChange={(e) => setPostForm({ ...postForm, title: e.target.value })} placeholder="How to manage early blight in tomatoes?" />
              </label>
              <label className="field">
                <span>Category</span>
                <select value={postForm.category} onChange={(e) => setPostForm({ ...postForm, category: e.target.value })}>
                  <option value="crop_care">Crop Care</option>
                  <option value="soil_water">Soil & Water</option>
                  <option value="pests_diseases">Pests & Diseases</option>
                  <option value="machinery_tips">Machinery Tips</option>
                  <option value="market_prices">Market Prices</option>
                  <option value="organic_practices">Organic Practices</option>
                </select>
              </label>
              <label className="field">
                <span>Crop Tag</span>
                <input type="text" value={postForm.crop_tag} onChange={(e) => setPostForm({ ...postForm, crop_tag: e.target.value })} placeholder="Tomato / Wheat" />
              </label>
            </div>
            <label className="field">
              <span>Discussion Details *</span>
              <textarea rows={3} required value={postForm.body} onChange={(e) => setPostForm({ ...postForm, body: e.target.value })} />
            </label>
            <button type="submit" className="btn btn-primary" disabled={submitting}>Publish Topic</button>
          </form>
        </section>
      )}

      <section className="card">
        <div className="card-header">
          <h2>Recent Topics</h2>
          <div className="action-row">
            <input
              type="search"
              placeholder="Search topics..."
              value={searchQuery}
              onChange={(e) => { setSearchQuery(e.target.value); setPage(1); }}
            />
            <select value={categoryFilter} onChange={(e) => { setCategoryFilter(e.target.value); setPage(1); }}>
              <option value="">All Categories</option>
              <option value="crop_care">Crop Care</option>
              <option value="soil_water">Soil & Water</option>
              <option value="pests_diseases">Pests & Diseases</option>
              <option value="machinery_tips">Machinery Tips</option>
              <option value="organic_practices">Organic Practices</option>
            </select>
          </div>
        </div>

        <div className="list-stack">
          {posts.map((p) => (
            <div key={p.id} className="card-inset">
              <div className="card-header">
                <div>
                  <strong>{p.title}</strong>
                  <div className="muted-sm">
                    By {p.author_name} ({p.author_role}) • {p.category.replace('_', ' ')} {p.crop_tag ? `• #${p.crop_tag}` : ''}
                  </div>
                </div>
                <div className="action-row">
                  {p.is_resolved && <StatusBadge status="optimal" label="Resolved" />}
                  {canPost && (
                    <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleUpvote(p.id)}>
                      <ThumbsUp size={14} /> {p.upvotes_count}
                    </button>
                  )}
                  <button type="button" className="btn btn-primary btn-sm" onClick={() => openThread(p.id)}>
                    <MessageSquare size={14} /> Replies ({p.replies_count})
                  </button>
                </div>
              </div>
              <p className="muted-sm">{p.body}</p>
            </div>
          ))}
        </div>
        <PaginationBar pagination={postsData.pagination} onPageChange={setPage} />
      </section>

      {selectedPost && (
        <section className="card">
          <div className="card-header">
            <h2>{selectedPost.title}</h2>
            {selectedPost.is_resolved && <StatusBadge status="optimal" label="Solved" />}
          </div>
          <p>{selectedPost.body}</p>
          <div className="list-stack">
            {(selectedPost.replies || []).map((r) => (
              <div key={r.id} className="list-row">
                <div>
                  <strong>{r.author_name} ({r.author_role})</strong>
                  <p>{r.body}</p>
                </div>
                <div className="action-row">
                  {r.is_verified_answer && <StatusBadge status="verified" label="Verified Answer" />}
                  {user?.id === selectedPost.author_id && !r.is_verified_answer && (
                    <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleAcceptReply(selectedPost.id, r.id)}>
                      <CheckCircle2 size={14} /> Accept Answer
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
          {canPost && (
            <form className="action-row" onSubmit={handleReply}>
              <input
                type="text"
                value={replyText}
                onChange={(e) => setReplyText(e.target.value)}
                placeholder="Share your advice or experience..."
              />
              <button type="submit" className="btn btn-primary btn-sm">Post Reply</button>
            </form>
          )}
        </section>
      )}
    </div>
  );
}
