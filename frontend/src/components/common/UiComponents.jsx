import { AlertCircle, ChevronLeft, ChevronRight, Loader2, X } from 'lucide-react';

export function LoadingState({ message = 'Loading data...' }) {
  return (
    <div className="state-box">
      <Loader2 size={24} className="spin" />
      <span>{message}</span>
    </div>
  );
}

export function ErrorAlert({ message, onDismiss }) {
  if (!message) return null;
  return (
    <div className="alert alert-error" role="alert">
      <AlertCircle size={18} />
      <span>{message}</span>
      {onDismiss && (
        <button type="button" className="icon-btn" onClick={onDismiss} aria-label="Dismiss error">
          <X size={16} />
        </button>
      )}
    </div>
  );
}

export function SuccessAlert({ message, onDismiss }) {
  if (!message) return null;
  return (
    <div className="alert alert-success" role="status">
      <span>{message}</span>
      {onDismiss && (
        <button type="button" className="icon-btn" onClick={onDismiss} aria-label="Dismiss notice">
          <X size={16} />
        </button>
      )}
    </div>
  );
}

export function StatusBadge({ status, label }) {
  const text = label || String(status);
  const normalized = String(status).toLowerCase();
  let variant = 'neutral';
  if (['active', 'true', 'success', 'approved', 'harvested', 'optimal', 'verified', 'completed', 'received', 'in_stock', 'available', 'settled', 'delivered', 'disbursed', 'paid', 'settled_to_farmer', 'accepted'].includes(normalized)) variant = 'success';
  else if (['preparing', 'warning', 'fallow', 'moderate', 'pending', 'paused', 'ordered', 'low_stock', 'excess', 'requested', 'booked', 'rented_out', 'placed', 'confirmed', 'packed', 'dispatched', 'in_transit', 'under_review', 'scheduled', 'picked_up', 'out_for_delivery', 'on_trip', 'countered'].includes(normalized)) variant = 'warning';
  else if (['false', 'inactive', 'failed', 'deactivated', 'critical', 'deficient', 'rejected', 'cancelled', 'expired', 'out_of_stock', 'sold_out', 'maintenance', 'retired', 'disputed', 'out_of_service'].includes(normalized)) variant = 'danger';
  return <span className={`badge badge-${variant}`}>{text}</span>;
}

export function StatCard({ title, value, subtitle, icon: Icon }) {
  return (
    <div className="stat-card">
      <div className="stat-card-header">
        <span className="stat-card-title">{title}</span>
        {Icon && (
          <span className="stat-card-icon">
            <Icon size={18} />
          </span>
        )}
      </div>
      <div className="stat-card-value">{value}</div>
      {subtitle && <div className="stat-card-sub">{subtitle}</div>}
    </div>
  );
}

export function PaginationBar({ pagination, onPageChange }) {
  if (!pagination || pagination.pages <= 1) return null;
  return (
    <div className="pagination-bar">
      <span className="muted-sm">
        Page {pagination.page} of {pagination.pages} ({pagination.total} total)
      </span>
      <div className="pagination-actions">
        <button
          type="button"
          className="btn btn-secondary btn-sm"
          disabled={!pagination.has_prev}
          onClick={() => onPageChange(pagination.page - 1)}
        >
          <ChevronLeft size={16} /> Prev
        </button>
        <button
          type="button"
          className="btn btn-secondary btn-sm"
          disabled={!pagination.has_next}
          onClick={() => onPageChange(pagination.page + 1)}
        >
          Next <ChevronRight size={16} />
        </button>
      </div>
    </div>
  );
}

export function Modal({ title, isOpen, onClose, children }) {
  if (!isOpen) return null;
  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true">
      <div className="modal-panel">
        <div className="modal-header">
          <h3>{title}</h3>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="Close modal">
            <X size={18} />
          </button>
        </div>
        <div className="modal-body">{children}</div>
      </div>
    </div>
  );
}
