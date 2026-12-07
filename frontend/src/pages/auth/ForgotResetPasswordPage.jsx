import { useState } from 'react';
import { Link } from 'react-router-dom';
import { KeyRound } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { ErrorAlert, SuccessAlert } from '../../components/common/UiComponents';

export default function ForgotResetPasswordPage() {
  const [step, setStep] = useState('request');
  const [email, setEmail] = useState('');
  const [token, setToken] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [devTokenNotice, setDevTokenNotice] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleRequest = async (e) => {
    e.preventDefault();
    setError('');
    setMessage('');
    setSubmitting(true);
    try {
      const res = await apiClient.post('/auth/forgot-password', { email: email.trim() });
      const data = res.data.data;
      setMessage(data.message);
      if (data.local_reset_token) {
        setDevTokenNotice(data.local_reset_token);
        setToken(data.local_reset_token);
      }
      setStep('reset');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleReset = async (e) => {
    e.preventDefault();
    setError('');
    setMessage('');
    setSubmitting(true);
    try {
      const res = await apiClient.post('/auth/reset-password', {
        token: token.trim(),
        new_password: newPassword,
      });
      setMessage(res.data.message);
      setStep('done');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="auth-header">
          <div className="auth-logo">
            <KeyRound size={28} />
          </div>
          <h1>Password Recovery</h1>
          <p>Request a password reset token and set a new password locally.</p>
        </div>

        <ErrorAlert message={error} onDismiss={() => setError('')} />
        <SuccessAlert message={message} />

        {devTokenNotice && step === 'reset' && (
          <div className="alert alert-info">
            <div>
              <strong>Local Dev Reset Token:</strong> <code>{devTokenNotice}</code>
            </div>
          </div>
        )}

        {step === 'request' && (
          <form onSubmit={handleRequest} className="form-stack">
            <label className="form-field">
              <span>Account Email</span>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                required
              />
            </label>
            <button type="submit" className="btn btn-primary btn-full" disabled={submitting}>
              {submitting ? 'Generating...' : 'Generate Reset Token'}
            </button>
          </form>
        )}

        {step === 'reset' && (
          <form onSubmit={handleReset} className="form-stack">
            <label className="form-field">
              <span>Reset Token</span>
              <input
                type="text"
                value={token}
                onChange={(e) => setToken(e.target.value)}
                placeholder="Paste reset token"
                required
              />
            </label>
            <label className="form-field">
              <span>New Password</span>
              <input
                type="password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="Min 8 chars, upper, lower, digit"
                required
              />
            </label>
            <button type="submit" className="btn btn-primary btn-full" disabled={submitting}>
              {submitting ? 'Updating...' : 'Reset Password'}
            </button>
          </form>
        )}

        <div className="auth-footer">
          <Link to="/login">Back to Sign In</Link>
        </div>
      </div>
    </div>
  );
}
