import { useEffect, useState, type ReactNode } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  BarChart3,
  CalendarRange,
  Compass,
  FileText,
  FolderUp,
  LayoutDashboard,
  Lightbulb,
  LogOut,
  Menu,
  MessageSquareQuote,
  Scale,
  Settings,
  X,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { SyntheticBanner } from '../ui/Badges';

const NAV_GROUPS = [
  {
    label: 'Overview',
    items: [
      { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
      { to: '/data-studio', label: 'Data Studio', icon: FolderUp },
    ],
  },
  {
    label: 'Annual Intelligence',
    items: [
      { to: '/analysis', label: 'Analysis', icon: BarChart3 },
      { to: '/timeline', label: 'Monthly Timeline', icon: CalendarRange },
      { to: '/insights', label: 'Insights', icon: Lightbulb },
    ],
  },
  {
    label: 'Dialogue & Planning',
    items: [
      { to: '/ask', label: 'Ask Your Year', icon: MessageSquareQuote },
      { to: '/reality-check', label: 'Reality Check', icon: Scale },
      { to: '/year-ahead', label: 'Year Ahead', icon: Compass },
      { to: '/reports', label: 'Annual Reports', icon: FileText },
    ],
  },
  {
    label: 'Account',
    items: [{ to: '/settings', label: 'Settings & Privacy', icon: Settings }],
  },
];

const YEARS = [2023, 2024, 2025, 2026, 2027];

export function AppShell({ children }: { children: ReactNode }) {
  const { user, workspaces, activeWorkspace, targetYear, setActiveWorkspaceId, setTargetYear, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    if (!mobileOpen) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setMobileOpen(false);
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [mobileOpen]);

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const sidebarContent = (
    <div className="flex flex-col h-full bg-ivory-dark border-r border-stone-border">
      {/* Brand */}
      <div className="px-5 py-5 border-b border-stone-border flex items-center justify-between">
        <NavLink to="/dashboard" className="block" onClick={() => setMobileOpen(false)}>
          <div className="font-editorial text-xl text-charcoal leading-none tracking-tight">
            YearLens <span className="text-terracotta">AI</span>
          </div>
          <div className="text-[10px] uppercase tracking-[0.14em] text-ink-muted mt-1">
            Annual Intelligence
          </div>
        </NavLink>
        <button
          type="button"
          className="lg:hidden p-1.5 text-charcoal-soft hover:text-charcoal"
          onClick={() => setMobileOpen(false)}
          aria-label="Close navigation"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* Workspace & Year Controls */}
      <div className="px-4 py-4 border-b border-stone-border space-y-3 bg-stone-surface/40">
        <div>
          <label htmlFor="ws-select" className="block text-[10px] font-semibold uppercase tracking-[0.1em] text-ink-muted mb-1">
            Workspace
          </label>
          <select
            id="ws-select"
            value={activeWorkspace?.id || ''}
            onChange={(e) => setActiveWorkspaceId(e.target.value)}
            className="w-full text-xs bg-ivory border border-stone-border rounded-sm px-2.5 py-1.5 text-charcoal focus:border-navy"
          >
            {workspaces.map((ws) => (
              <option key={ws.id} value={ws.id}>
                {ws.name} {ws.is_synthetic ? '(Demo)' : ''}
              </option>
            ))}
          </select>
        </div>
        <div className="flex items-center justify-between gap-2">
          <label htmlFor="year-select" className="text-[10px] font-semibold uppercase tracking-[0.1em] text-ink-muted">
            Review Year
          </label>
          <select
            id="year-select"
            value={targetYear}
            onChange={(e) => setTargetYear(Number(e.target.value))}
            className="text-xs font-mono bg-ivory border border-stone-border rounded-sm px-2 py-1 text-charcoal focus:border-navy"
          >
            {YEARS.map((y) => (
              <option key={y} value={y}>
                {y}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Navigation */}
      <nav aria-label="Main navigation" className="flex-1 overflow-y-auto px-3 py-4 space-y-5">
        {NAV_GROUPS.map((group) => (
          <div key={group.label}>
            <p className="px-2.5 text-[10px] font-semibold uppercase tracking-[0.12em] text-ink-muted mb-1.5">
              {group.label}
            </p>
            <ul className="space-y-0.5">
              {group.items.map(({ to, label, icon: Icon }) => (
                <li key={to}>
                  <NavLink
                    to={to}
                    onClick={() => setMobileOpen(false)}
                    className={({ isActive }) =>
                      `flex items-center gap-2.5 px-2.5 py-2 text-sm rounded-sm transition-colors border-l-2 ${
                        isActive
                          ? 'bg-ivory text-charcoal font-medium border-terracotta'
                          : 'text-charcoal-soft hover:bg-stone-surface/60 hover:text-charcoal border-transparent'
                      }`
                    }
                  >
                    <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />
                    <span>{label}</span>
                  </NavLink>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </nav>

      {/* Footer user card */}
      <div className="p-4 border-t border-stone-border bg-ivory-dark">
        <div className="flex items-center justify-between gap-2">
          <div className="min-w-0">
            <p className="text-xs font-medium text-charcoal truncate">{user?.full_name || user?.email}</p>
            <p className="text-[11px] text-ink-muted truncate">{user?.email}</p>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            title="Log out"
            aria-label="Log out"
            className="p-2 text-charcoal-soft hover:text-terracotta-dark hover:bg-terracotta-tint rounded-sm transition-colors cursor-pointer"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-ivory flex">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 sticky top-0 h-screen">{sidebarContent}</aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-charcoal/40"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-10 w-72 max-w-[85vw] h-full">{sidebarContent}</aside>
        </div>
      )}

      {/* Main Column */}
      <div className="flex-1 min-w-0 flex flex-col">
        {/* Mobile Top Bar */}
        <header className="lg:hidden sticky top-0 z-30 bg-ivory border-b border-stone-border px-4 py-3 flex items-center justify-between">
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            className="p-1.5 -ml-1.5 text-charcoal hover:bg-stone-surface rounded-sm"
            aria-label="Open navigation"
            aria-expanded={mobileOpen}
          >
            <Menu className="w-5 h-5" />
          </button>
          <span className="font-editorial text-lg text-charcoal">
            YearLens <span className="text-terracotta">AI</span>
          </span>
          <span className="text-xs font-mono text-ink-muted">{targetYear}</span>
        </header>

        <main id="main-content" className="flex-1 w-full max-w-6xl mx-auto px-5 sm:px-8 py-7 sm:py-9">
          {activeWorkspace?.is_synthetic && (
            <div className="mb-6">
              <SyntheticBanner />
            </div>
          )}
          {children}
        </main>
      </div>
    </div>
  );
}
