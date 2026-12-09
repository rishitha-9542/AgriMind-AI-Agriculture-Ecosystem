import { useEffect, useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  Activity,
  Award,
  BarChart3,
  Bell,
  CalendarCheck2,
  CloudSun,
  Compass,
  Cpu,
  Droplets,
  FileSpreadsheet,
  FlaskConical,
  Grid2x2,
  Handshake,
  HeartPulse,
  Landmark,
  LayoutDashboard,
  Leaf,
  LogOut,
  Menu,
  MessageSquare,
  Package,
  QrCode,
  Radar,
  Radio,
  Repeat,
  ScanSearch,
  ShieldCheck,
  Smartphone,
  Sprout,
  Stethoscope,
  Store,
  Tractor,
  TrendingUp,
  Truck,
  Umbrella,
  UserCircle,
  Users,
  Wallet,
  Wrench,
  X,
} from 'lucide-react';
import apiClient from '../../api/client';
import { useAuth } from '../../context/AuthContext';

export default function AppLayout() {
  const { user, logout, hasPermission } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    let active = true;
    if (!hasPermission('notifications:read')) return undefined;
    apiClient
      .get('/notifications/unread-summary')
      .then((res) => {
        if (active) setUnreadCount(res.data?.data?.unread_count || 0);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [hasPermission]);

  const navItems = [
    { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard, show: true },
    { to: '/field-mode', label: 'Mobile Field Hub', icon: Smartphone, show: true },
    {
      to: '/farms',
      label: 'Farms',
      icon: Tractor,
      show:
        hasPermission('farms:read_all') ||
        hasPermission('farms:read_own') ||
        hasPermission('farms:read_assigned'),
    },
    {
      to: '/plots',
      label: 'Plots',
      icon: Grid2x2,
      show:
        hasPermission('plots:read_all') ||
        hasPermission('plots:read_own') ||
        hasPermission('plots:read_assigned'),
    },
    { to: '/profile', label: 'My Profile', icon: UserCircle, show: hasPermission('profile:manage_own') },
    { to: '/ai/crop-advisor', label: 'Crop Advisor', icon: Sprout, show: hasPermission('ai:predict') },
    { to: '/ai/crop-rotation', label: 'Rotation Planner', icon: Repeat, show: hasPermission('ai:predict') },
    { to: '/ai/disease-scanner', label: 'Disease Scanner', icon: ScanSearch, show: hasPermission('ai:predict') },
    { to: '/ai/disease-outbreaks', label: 'Outbreak Radar', icon: Radar, show: hasPermission('ai:predict') },
    { to: '/soil', label: 'Soil & Labs', icon: FlaskConical, show: hasPermission('soil:read') },
    { to: '/irrigation', label: 'Irrigation & Water', icon: Droplets, show: hasPermission('irrigation:read') },
    { to: '/inventory', label: 'Inputs & Inventory', icon: Package, show: hasPermission('inventory:read') },
    { to: '/equipment', label: 'Equipment Rental', icon: Wrench, show: hasPermission('equipment:read') },
    { to: '/marketplace', label: 'Marketplace', icon: Store, show: hasPermission('marketplace:read') },
    {
      to: '/marketplace/traceability',
      label: 'Traceability',
      icon: QrCode,
      show: hasPermission('marketplace:read'),
    },
    {
      to: '/marketplace/contracts',
      label: 'Contracts & Mandi',
      icon: Handshake,
      show: hasPermission('marketplace:read'),
    },
    {
      to: '/marketplace/quality',
      label: 'Quality Grading',
      icon: Award,
      show: hasPermission('quality:read'),
    },
    { to: '/finance', label: 'Farm Finance', icon: Wallet, show: hasPermission('finance:read') },
    { to: '/finance/forecast', label: 'Cashflow Planner', icon: TrendingUp, show: hasPermission('finance:read') },
    { to: '/finance/insurance', label: 'Crop Insurance', icon: Umbrella, show: hasPermission('finance:read') },
    { to: '/schemes', label: 'Govt Schemes', icon: Landmark, show: hasPermission('schemes:read') },
    { to: '/consultations', label: 'Expert Advice', icon: Stethoscope, show: hasPermission('consultation:read') },
    { to: '/community', label: 'Community', icon: MessageSquare, show: hasPermission('community:read') },
    { to: '/logistics', label: 'Logistics', icon: Truck, show: hasPermission('logistics:read') },
    { to: '/analytics', label: 'Analytics', icon: BarChart3, show: hasPermission('analytics:read') },
    { to: '/iot', label: 'IoT Sensors', icon: Radio, show: hasPermission('iot:read') },
    { to: '/weather', label: 'Weather & Climate', icon: CloudSun, show: hasPermission('weather:read') },
    { to: '/precision-ag', label: 'Precision Ag', icon: Compass, show: hasPermission('precision:read') },
    { to: '/sustainability/carbon', label: 'Carbon & Regen', icon: Leaf, show: hasPermission('carbon:read') },
    { to: '/operations/tasks', label: 'Field Ops Calendar', icon: CalendarCheck2, show: hasPermission('operations:read') },
    { to: '/notifications', label: 'Notifications', icon: Bell, show: hasPermission('notifications:read') },
    { to: '/remote-sensing', label: 'Remote Sensing', icon: Radar, show: hasPermission('precision:read') },
    { to: '/livestock', label: 'Dairy & Livestock', icon: HeartPulse, show: hasPermission('operations:read') },
    { to: '/fpo', label: 'FPO Governance', icon: Landmark, show: hasPermission('marketplace:read') },
    { to: '/packhouse', label: 'Packhouse Ops', icon: Package, show: hasPermission('logistics:read') },
    { to: '/agronomy/prescriptions', label: 'Agronomy Rx & IPM', icon: FlaskConical, show: hasPermission('soil:read') },
    { to: '/finance/warehouse-receipts', label: 'e-NWR Financing', icon: Wallet, show: hasPermission('finance:read') },
    { to: '/marketplace/export-compliance', label: 'Export MRL & Phyto', icon: ShieldCheck, show: hasPermission('quality:read') },
    { to: '/irrigation/solar-aquifer', label: 'Solar & Aquifer', icon: Droplets, show: hasPermission('irrigation:read') },
    { to: '/ai/field-trials', label: 'Field Trials ANOVA', icon: BarChart3, show: hasPermission('ai:predict') },
    { to: '/operations/workforce', label: 'Workforce Payroll', icon: Users, show: hasPermission('operations:read') },
    { to: '/admin/observability', label: 'API Observability', icon: Cpu, show: hasPermission('audit:read') },
    { to: '/irrigation/calculators', label: 'Engineering Studio', icon: Compass, show: hasPermission('irrigation:read') },
    { to: '/ai/knowledge-hub', label: 'Knowledge Hub', icon: Sprout, show: hasPermission('ai:history_read') },
    { to: '/operations/apiculture', label: 'Apiculture & Honey', icon: Award, show: hasPermission('operations:read') },
    { to: '/sustainability/watershed', label: 'Watershed & Trees', icon: Leaf, show: hasPermission('carbon:read') },
    { to: '/finance/assets', label: 'Fixed Assets', icon: Wallet, show: hasPermission('finance:read') },
    { to: '/soil/microbiome', label: 'Soil Microbiome', icon: FlaskConical, show: hasPermission('soil:read') },
    { to: '/equipment/chc-fleet', label: 'CHC & Drone Fleet', icon: Wrench, show: hasPermission('equipment:read') },
    { to: '/irrigation/polyhouse', label: 'Polyhouse & Hydro', icon: CloudSun, show: hasPermission('irrigation:read') },
    { to: '/security-compliance', label: 'Privacy & API Keys', icon: ShieldCheck, show: hasPermission('profile:manage_own') },
    { to: '/schemes-eligibility', label: 'Schemes & Subsidies', icon: Landmark, show: hasPermission('finance:read') },
    { to: '/spray-stewardship', label: 'Spray PHI & MRL', icon: ShieldCheck, show: hasPermission('quality:read') },
  ].filter((item) => item.show);

  const adminItems = [
    { to: '/admin/users', label: 'Users', icon: Users, show: hasPermission('users:read') },
    { to: '/admin/roles', label: 'Roles & RBAC', icon: ShieldCheck, show: hasPermission('roles:read') },
    { to: '/admin/audit-logs', label: 'Audit Logs', icon: Activity, show: hasPermission('audit:read') },
    { to: '/admin/ai-models', label: 'AI Models', icon: Cpu, show: hasPermission('ai:models_manage') },
    { to: '/admin/reports', label: 'Enterprise Reports', icon: FileSpreadsheet, show: hasPermission('reports:read') },
  ].filter((item) => item.show);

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
            {hasPermission('notifications:read') && (
              <NavLink to="/notifications" className="btn btn-secondary btn-sm" aria-label="Notification inbox">
                <Bell size={16} />
                {unreadCount > 0 && <span className="role-pill">{unreadCount}</span>}
              </NavLink>
            )}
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

      <nav className="mobile-bottom-nav" aria-label="Mobile quick dock">
        <NavLink to="/dashboard" className={({ isActive }) => `mobile-dock-link ${isActive ? 'active' : ''}`}>
          <LayoutDashboard size={18} />
          <span>Home</span>
        </NavLink>
        <NavLink to="/field-mode" className={({ isActive }) => `mobile-dock-link ${isActive ? 'active' : ''}`}>
          <Smartphone size={18} />
          <span>Field Hub</span>
        </NavLink>
        <NavLink to="/farms" className={({ isActive }) => `mobile-dock-link ${isActive ? 'active' : ''}`}>
          <Tractor size={18} />
          <span>My Farms</span>
        </NavLink>
        {hasPermission('weather:read') && (
          <NavLink to="/weather" className={({ isActive }) => `mobile-dock-link ${isActive ? 'active' : ''}`}>
            <CloudSun size={18} />
            <span>Weather</span>
          </NavLink>
        )}
        {hasPermission('notifications:read') && (
          <NavLink to="/notifications" className={({ isActive }) => `mobile-dock-link ${isActive ? 'active' : ''}`}>
            <Bell size={18} />
            <span>Inbox</span>
          </NavLink>
        )}
      </nav>
    </div>
  );
}
