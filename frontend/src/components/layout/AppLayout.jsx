import { useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  Activity,
  Grid2x2,
  LayoutDashboard,
  LogOut,
  Menu,
  ShieldCheck,
  Sprout,
  Tractor,
  UserCircle,
  Users,
  X,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

export default function AppLayout() {
  const { user, logout, hasRole } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const navItems = [
    { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/farms', label: 'Farms', icon: Tractor },
    { to: '/plots', label: 'Plots', icon: Grid2x2 },
    { to: '/profile', label: 'My Profile', icon: UserCircle },
  ];

  const adminItems = hasRole('admin')
    ? [
        { to: '/admin/users', label: 'Users', icon: Users },
        { to: '/admin/roles', label: 'Roles & RBAC', icon: ShieldCheck },
        { to: '/admin/audit-logs', label: 'Audit Logs', icon: Activity },
      ]
    : [];

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const initials = (user?.full_name || 'A')
    .split(' ')
    .map((p) => p[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  return (
    <div className="app-shell">
      {sidebarOpen && <div className="sidebar-overlay" onClick={() => setSidebarOpen(false)} />}

      <aside className={`sidebar ${sidebarOpen ? 'open' : ''}`}>
        <div className="sidebar-brand">
          <div className="brand-lockup">
            <Sprout size={24} />
            <div>
              <strong>AgriMind</strong>
              <span>AI Agriculture</span>
            </div>
          </div>
          <button
            type="button"
            className="icon-btn mobile-only"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close navigation"
          >
            <X size={20} />
          </button>
        </div>

        <nav className="sidebar-nav">
          <div className="nav-section-label">Workspace</div>
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
                onClick={() => setSidebarOpen(false)}
              >
                <Icon size={18} />
                <span>{item.label}</span>
              </NavLink>
            );
          })}

          {adminItems.length > 0 && (
            <>
              <div className="nav-section-label">Administration</div>
              {adminItems.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
                    onClick={() => setSidebarOpen(false)}
                  >
                    <Icon size={18} />
                    <span>{item.label}</span>
                  </NavLink>
                );
              })}
            </>
          )}
        </nav>

        <div className="sidebar-footer">
          <button type="button" className="btn btn-secondary btn-full" onClick={handleLogout}>
            <LogOut size={16} /> Sign Out
          </button>
        </div>
      </aside>

      <div className="app-main-wrap">
        <header className="topbar">
          <div className="topbar-left">
            <button
              type="button"
              className="icon-btn mobile-only"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open navigation"
            >
              <Menu size={22} />
            </button>
            <span className="topbar-subtitle">Local-First Precision Agriculture Platform</span>
          </div>

          <div className="topbar-user">
            {user?.profile?.profile_image_url ? (
              <img src={user.profile.profile_image_url} alt={user.full_name} className="avatar-img" />
            ) : (
              <div className="avatar-fallback">{initials}</div>
            )}
            <div className="topbar-user-meta">
              <strong>{user?.full_name}</strong>
              <span className="role-pill">{user?.role_display_name || user?.role}</span>
            </div>
          </div>
        </header>

        <main className="page-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
