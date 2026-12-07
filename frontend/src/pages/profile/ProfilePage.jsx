import { useCallback, useEffect, useState } from 'react';
import { Camera } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import {
  ErrorAlert,
  LoadingState,
  PaginationBar,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

export default function ProfilePage() {
  const { setUser } = useAuth();
  const [profileData, setProfileData] = useState(null);
  const [form, setForm] = useState({});
  const [passwords, setPasswords] = useState({ current_password: '', new_password: '' });
  const [activity, setActivity] = useState({ items: [], pagination: null });
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadProfile = useCallback(async () => {
    try {
      const res = await apiClient.get('/profile');
      const u = res.data.data;
      setProfileData(u);
      setForm({
        full_name: u.full_name || '',
        phone: u.profile?.phone || '',
        alternate_phone: u.profile?.alternate_phone || '',
        address_line1: u.profile?.address_line1 || '',
        address_line2: u.profile?.address_line2 || '',
        city: u.profile?.city || '',
        district: u.profile?.district || '',
        state: u.profile?.state || '',
        postal_code: u.profile?.postal_code || '',
        country: u.profile?.country || 'India',
        bio: u.profile?.bio || '',
        email_alerts: u.profile?.notification_preferences?.email_alerts ?? true,
        in_app_alerts: u.profile?.notification_preferences?.in_app_alerts ?? true,
      });
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  const loadActivity = useCallback(async (targetPage) => {
    try {
      const res = await apiClient.get('/profile/activity', { params: { page: targetPage, per_page: 10 } });
      setActivity(res.data.data);
    } catch {
      // Handled gracefully
    }
  }, []);

  useEffect(() => {
    loadProfile();
  }, [loadProfile]);

  useEffect(() => {
    loadActivity(page);
  }, [page, loadActivity]);

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setSaving(true);
    try {
      const res = await apiClient.put('/profile', {
        full_name: form.full_name,
        phone: form.phone || null,
        alternate_phone: form.alternate_phone || null,
        address_line1: form.address_line1 || null,
        address_line2: form.address_line2 || null,
        city: form.city || null,
        district: form.district || null,
        state: form.state || null,
        postal_code: form.postal_code || null,
        country: form.country || 'India',
        bio: form.bio || null,
        notification_preferences: {
          email_alerts: Boolean(form.email_alerts),
          in_app_alerts: Boolean(form.in_app_alerts),
        },
      });
      setProfileData(res.data.data);
      setUser(res.data.data);
      setSuccess('Profile updated successfully.');
      loadActivity(1);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleImageUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError('');
    setSuccess('');
    const formData = new FormData();
    formData.append('image', file);
    try {
      const res = await apiClient.post('/profile/image', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setProfileData(res.data.data);
      setUser(res.data.data);
      setSuccess('Profile image updated.');
      loadActivity(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to upload profile image.'));
    }
  };

  const handleChangePassword = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    try {
      await apiClient.post('/auth/change-password', passwords);
      setPasswords({ current_password: '', new_password: '' });
      setSuccess('Password changed successfully.');
      loadActivity(1);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  if (loading) return <LoadingState message="Loading profile..." />;

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>My Profile & Account Settings</h1>
          <p className="muted">
            {profileData?.email} • Role: <strong>{profileData?.role_display_name}</strong>
          </p>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      <div className="two-col-grid">
        <section className="card">
          <div className="profile-avatar-row">
            {profileData?.profile?.profile_image_url ? (
              <img
                src={profileData.profile.profile_image_url}
                alt={profileData.full_name}
                className="avatar-lg"
              />
            ) : (
              <div className="avatar-lg avatar-fallback">{(profileData?.full_name || 'U')[0].toUpperCase()}</div>
            )}
            <div>
              <h3>{profileData?.full_name}</h3>
              <p className="muted-sm">JPG, PNG, or WEBP up to 10MB</p>
              <label className="btn btn-secondary btn-sm upload-btn">
                <Camera size={15} /> Upload Photo
                <input type="file" accept="image/png,image/jpeg,image/webp" hidden onChange={handleImageUpload} />
              </label>
            </div>
          </div>

          <form onSubmit={handleSaveProfile} className="form-grid">
            <label className="form-field">
              <span>Full Name *</span>
              <input
                type="text"
                value={form.full_name || ''}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                required
              />
            </label>
            <label className="form-field">
              <span>Phone</span>
              <input
                type="text"
                value={form.phone || ''}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
              />
            </label>
            <label className="form-field">
              <span>Alternate Phone</span>
              <input
                type="text"
                value={form.alternate_phone || ''}
                onChange={(e) => setForm({ ...form, alternate_phone: e.target.value })}
              />
            </label>
            <label className="form-field">
              <span>City / Village</span>
              <input
                type="text"
                value={form.city || ''}
                onChange={(e) => setForm({ ...form, city: e.target.value })}
              />
            </label>
            <label className="form-field">
              <span>District</span>
              <input
                type="text"
                value={form.district || ''}
                onChange={(e) => setForm({ ...form, district: e.target.value })}
              />
            </label>
            <label className="form-field">
              <span>State</span>
              <input
                type="text"
                value={form.state || ''}
                onChange={(e) => setForm({ ...form, state: e.target.value })}
              />
            </label>
            <label className="form-field form-span-2">
              <span>Address Line 1</span>
              <input
                type="text"
                value={form.address_line1 || ''}
                onChange={(e) => setForm({ ...form, address_line1: e.target.value })}
              />
            </label>
            <label className="form-field">
              <span>Postal Code</span>
              <input
                type="text"
                value={form.postal_code || ''}
                onChange={(e) => setForm({ ...form, postal_code: e.target.value })}
              />
            </label>
            <label className="form-field">
              <span>Country</span>
              <input
                type="text"
                value={form.country || ''}
                onChange={(e) => setForm({ ...form, country: e.target.value })}
              />
            </label>
            <label className="form-field form-span-2">
              <span>Bio / Notes</span>
              <textarea
                rows={3}
                value={form.bio || ''}
                onChange={(e) => setForm({ ...form, bio: e.target.value })}
              />
            </label>

            <div className="form-span-2 checkbox-group">
              <label className="checkbox-item">
                <input
                  type="checkbox"
                  checked={Boolean(form.in_app_alerts)}
                  onChange={(e) => setForm({ ...form, in_app_alerts: e.target.checked })}
                />
                <span>Enable in-app operational alerts</span>
              </label>
              <label className="checkbox-item">
                <input
                  type="checkbox"
                  checked={Boolean(form.email_alerts)}
                  onChange={(e) => setForm({ ...form, email_alerts: e.target.checked })}
                />
                <span>Receive summary notifications</span>
              </label>
            </div>

            <div className="form-span-2">
              <button type="submit" className="btn btn-primary" disabled={saving}>
                {saving ? 'Saving...' : 'Save Profile'}
              </button>
            </div>
          </form>
        </section>

        <div className="page-stack">
          <section className="card">
            <h2>Change Password</h2>
            <form onSubmit={handleChangePassword} className="form-stack">
              <label className="form-field">
                <span>Current Password</span>
                <input
                  type="password"
                  value={passwords.current_password}
                  onChange={(e) => setPasswords({ ...passwords, current_password: e.target.value })}
                  required
                />
              </label>
              <label className="form-field">
                <span>New Password</span>
                <input
                  type="password"
                  value={passwords.new_password}
                  onChange={(e) => setPasswords({ ...passwords, new_password: e.target.value })}
                  required
                />
              </label>
              <button type="submit" className="btn btn-secondary">
                Update Password
              </button>
            </form>
          </section>

          <section className="card">
            <h2>My Activity History</h2>
            {activity.items.length === 0 ? (
              <p className="muted">No activity recorded yet.</p>
            ) : (
              <>
                <div className="table-wrap">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Action</th>
                        <th>Status</th>
                        <th>Time</th>
                      </tr>
                    </thead>
                    <tbody>
                      {activity.items.map((item) => (
                        <tr key={item.id}>
                          <td>
                            <code>{item.action}</code>
                          </td>
                          <td>
                            <StatusBadge status={item.status} />
                          </td>
                          <td className="muted-sm">{new Date(item.created_at).toLocaleString()}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <PaginationBar pagination={activity.pagination} onPageChange={setPage} />
              </>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
