import { useState } from 'react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { Sprout } from 'lucide-react';
import { extractErrorMessage } from '../../api/client';
import { ErrorAlert } from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

export default function RegisterPage() {
  const { user, register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    password: '',
    confirm_password: '',
    role: 'farmer',
    phone: '',
    district: '',
    state: '',
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  if (user) {
    return <Navigate to="/dashboard" replace />;
  }

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (form.password !== form.confirm_password) {
      setError('Passwords do not match.');
      return;
    }
    if (form.password.length < 8) {
      setError('Password must be at least 8 characters and include uppercase, lowercase, and a number.');
      return;
    }

    setSubmitting(true);
    try {
      await register({
        full_name: form.full_name.trim(),
        email: form.email.trim(),
        password: form.password,
        role: form.role,
        phone: form.phone.trim() || null,
        district: form.district.trim() || null,
        state: form.state.trim() || null,
      });
      navigate('/dashboard');
    } catch (err) {
      setError(extractErrorMessage(err, 'Registration failed.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card auth-card-wide">
        <div className="auth-header">
          <div className="auth-logo">
            <Sprout size={28} />
          </div>
          <h1>Create AgriMind Account</h1>
          <p>Register as a Farmer, Agronomist, or Field Officer.</p>
        </div>

        <ErrorAlert message={error} onDismiss={() => setError('')} />

        <form onSubmit={handleSubmit} className="form-grid">
          <label className="form-field">
            <span>Full Name *</span>
            <input
              type="text"
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              placeholder="Ramesh Patel"
              required
            />
          </label>

          <label className="form-field">
            <span>Email Address *</span>
            <input
              type="email"
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              placeholder="ramesh@example.com"
              required
            />
          </label>

          <label className="form-field">
            <span>Role *</span>
            <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>
              <option value="farmer">Farmer</option>
              <option value="agronomist">Agronomist</option>
              <option value="field_officer">Field Officer</option>
            </select>
          </label>

          <label className="form-field">
            <span>Phone Number</span>
            <input
              type="tel"
              value={form.phone}
              onChange={(e) => setForm({ ...form, phone: e.target.value })}
              placeholder="+91-9876543210"
            />
          </label>

          <label className="form-field">
            <span>District</span>
            <input
              type="text"
              value={form.district}
              onChange={(e) => setForm({ ...form, district: e.target.value })}
              placeholder="Nashik"
            />
          </label>

          <label className="form-field">
            <span>State</span>
            <input
              type="text"
              value={form.state}
              onChange={(e) => setForm({ ...form, state: e.target.value })}
              placeholder="Maharashtra"
            />
          </label>

          <label className="form-field">
            <span>Password *</span>
            <input
              type="password"
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              placeholder="Min 8 chars, upper, lower, digit"
              required
            />
          </label>

          <label className="form-field">
            <span>Confirm Password *</span>
            <input
              type="password"
              value={form.confirm_password}
              onChange={(e) => setForm({ ...form, confirm_password: e.target.value })}
              placeholder="Re-enter password"
              required
            />
          </label>

          <div className="form-span-2">
            <button type="submit" className="btn btn-primary btn-full" disabled={submitting}>
              {submitting ? 'Creating Account...' : 'Create Account'}
            </button>
          </div>
        </form>

        <div className="auth-footer">
          Already registered? <Link to="/login">Sign in</Link>
        </div>
      </div>
    </div>
  );
}
