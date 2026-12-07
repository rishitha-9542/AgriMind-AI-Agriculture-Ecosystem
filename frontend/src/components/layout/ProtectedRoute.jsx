import { Link, Navigate, Outlet } from 'react-router-dom';
import { ShieldAlert } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { LoadingState } from '../common/UiComponents';

export function ProtectedRoute({ allowedRoles, requiredPermission }) {
  const { user, loading, hasPermission } = useAuth();

  if (loading) {
    return (
      <div className="centered-page">
        <LoadingState message="Verifying session..." />
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  const roleDenied = allowedRoles && !allowedRoles.includes(user.role);
  const permDenied = requiredPermission && !hasPermission(requiredPermission);
  if (roleDenied || permDenied) {
    return (
      <div className="card access-denied-card">
        <ShieldAlert size={36} className="text-danger" />
        <h2>Access Denied</h2>
        <p>Your current role ({user.role_display_name || user.role}) does not have permission to view this section.</p>
        <Link to="/dashboard" className="btn btn-primary">
          Return to Dashboard
        </Link>
      </div>
    );
  }

  return <Outlet />;
}
