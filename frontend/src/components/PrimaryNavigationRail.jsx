import { Link, NavLink, useLocation } from 'react-router-dom';
import {
  Bell,
  Bot,
  ChevronLeft,
  ChevronRight,
  Flame,
  GitCompare,
  Heart,
  Home,
  Layers,
  Search,
  Sparkles,
  TrendingDown,
  User,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useCompare } from '../context/CompareContext';
import { useWorkspace } from '../context/WorkspaceContext';

export default function PrimaryNavigationRail({ drawerOpen, onToggleDrawer, hasContextualContent }) {
  const { user } = useAuth();
  const { compareIds } = useCompare();
  const { wishlistItems, unreadCount } = useWorkspace();
  const location = useLocation();

  const navItems = [
    { to: '/', label: 'Launchpad', icon: Home, end: true },
    { to: '/products', label: 'Universal Search', icon: Search },
    {
      to: '/assistant',
      label: 'AI Copilot',
      icon: Bot,
      isViolet: true,
      highlight: true,
    },
    {
      to: '/compare',
      label: 'Side-by-Side Compare',
      icon: GitCompare,
      badge: compareIds.length > 0 ? compareIds.length : null,
    },
    { to: '/offers', label: 'Deal Intelligence', icon: Flame },
    { to: '/price-tracker', label: 'Price-Drop Radar', icon: TrendingDown },
    {
      to: '/wishlist',
      label: 'Saved Matrix',
      icon: Heart,
      badge: wishlistItems.length > 0 ? wishlistItems.length : null,
    },
    { to: '/about', label: 'System Nexus', icon: Layers },
  ];

  return (
    <>
      {/* Desktop / Tablet Slim Rail */}
      <aside className="primary-rail hidden md:flex" aria-label="Primary Platform Navigation">
        {/* Brand Orb Logo */}
        <div className="flex flex-col items-center gap-4">
          <Link
            to="/"
            className="group relative flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-violet-600/30 to-cyan-500/20 p-2 border border-violet-500/30 shadow-lg shadow-violet-500/10 transition-all duration-300 hover:scale-105 hover:border-cyan-400/60 hover:shadow-cyan-500/25"
            title="SMARTSHOP AI — Nexus"
          >
            <Sparkles className="h-5 w-5 text-cyan-300 transition-transform duration-300 group-hover:rotate-12 group-hover:text-cyan-200" />
            <span className="sr-only">SMARTSHOP AI</span>
          </Link>

          {/* Contextual Drawer Toggle */}
          {hasContextualContent && (
            <button
              type="button"
              onClick={onToggleDrawer}
              className="flex h-7 w-7 items-center justify-center rounded-lg border border-white/10 bg-white/5 text-slate-400 hover:text-white hover:border-violet-500/40 hover:bg-violet-500/10 transition-colors"
              title={drawerOpen ? 'Collapse Contextual Drawer' : 'Expand Contextual Drawer'}
              aria-label={drawerOpen ? 'Collapse contextual drawer' : 'Expand contextual drawer'}
            >
              {drawerOpen ? <ChevronLeft className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
            </button>
          )}
        </div>

        {/* Core Navigation Items */}
        <nav className="flex flex-col items-center gap-2.5 my-auto" aria-label="Modules">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = item.end
              ? location.pathname === item.to
              : location.pathname.startsWith(item.to);

            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={`rail-nav-item group relative ${item.isViolet ? 'active-violet' : ''}`}
                title={item.label}
              >
                <Icon
                  className={`h-5 w-5 transition-transform duration-200 group-hover:scale-110 ${
                    isActive
                      ? item.isViolet
                        ? 'text-violet-400 drop-shadow-[0_0_8px_rgba(139,92,246,0.6)]'
                        : 'text-cyan-400 drop-shadow-[0_0_8px_rgba(34,211,238,0.6)]'
                      : 'text-slate-400 group-hover:text-slate-200'
                  }`}
                />

                {item.badge && (
                  <span className="absolute -top-1 -right-1 flex h-4 min-w-[1rem] items-center justify-center rounded-full bg-cyan-500 px-1 font-mono text-[10px] font-bold text-slate-950 shadow-sm shadow-cyan-500/50">
                    {item.badge}
                  </span>
                )}

                {/* Accessible Tooltip */}
                <span className="pointer-events-none absolute left-14 z-50 whitespace-nowrap rounded-md border border-white/10 bg-slate-900/95 px-2.5 py-1 text-xs font-medium text-slate-200 shadow-xl opacity-0 translate-x-1 group-hover:opacity-100 group-hover:translate-x-0 transition-all duration-150">
                  {item.label}
                </span>
              </NavLink>
            );
          })}
        </nav>

        {/* Bottom Utility Actions */}
        <div className="flex flex-col items-center gap-3">
          {/* Notifications */}
          <NavLink
            to="/notifications"
            className="rail-nav-item relative group"
            title={`Notifications (${unreadCount} unread)`}
          >
            <Bell className="h-5 w-5 text-slate-400 group-hover:text-slate-200 transition-colors" />
            {unreadCount > 0 && (
              <span className="absolute -top-1 -right-1 flex h-4 min-w-[1rem] items-center justify-center rounded-full bg-amber-400 px-1 font-mono text-[10px] font-bold text-slate-950 shadow-sm shadow-amber-400/50">
                {unreadCount}
              </span>
            )}
            <span className="pointer-events-none absolute left-14 z-50 whitespace-nowrap rounded-md border border-white/10 bg-slate-900/95 px-2.5 py-1 text-xs font-medium text-slate-200 shadow-xl opacity-0 translate-x-1 group-hover:opacity-100 group-hover:translate-x-0 transition-all duration-150">
              Notifications
            </span>
          </NavLink>

          {/* User Profile */}
          <NavLink
            to="/profile"
            className="rail-nav-item group"
            title={user ? `Profile: ${user.full_name}` : 'Sign In'}
          >
            <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-white/10 bg-slate-800/80 group-hover:border-cyan-400/50 group-hover:text-cyan-300 transition-colors">
              <User className="h-4 w-4 text-slate-300 group-hover:text-cyan-300" />
            </div>
            <span className="pointer-events-none absolute left-14 z-50 whitespace-nowrap rounded-md border border-white/10 bg-slate-900/95 px-2.5 py-1 text-xs font-medium text-slate-200 shadow-xl opacity-0 translate-x-1 group-hover:opacity-100 group-hover:translate-x-0 transition-all duration-150">
              {user ? user.full_name : 'Account'}
            </span>
          </NavLink>
        </div>
      </aside>

      {/* Mobile Responsive Bottom Dock */}
      <nav
        className="md:hidden fixed bottom-0 left-0 right-0 z-50 flex h-16 items-center justify-around border-t border-white/10 bg-slate-950/90 px-2 backdrop-blur-xl"
        aria-label="Mobile Navigation"
      >
        <NavLink
          to="/"
          end
          className={({ isActive }) =>
            `flex flex-col items-center justify-center gap-1 text-[11px] font-medium transition-colors ${
              isActive ? 'text-cyan-400' : 'text-slate-400 hover:text-slate-200'
            }`
          }
        >
          <Home className="h-5 w-5" />
          <span>Home</span>
        </NavLink>

        <NavLink
          to="/products"
          className={({ isActive }) =>
            `flex flex-col items-center justify-center gap-1 text-[11px] font-medium transition-colors ${
              isActive ? 'text-cyan-400' : 'text-slate-400 hover:text-slate-200'
            }`
          }
        >
          <Search className="h-5 w-5" />
          <span>Search</span>
        </NavLink>

        <NavLink
          to="/assistant"
          className={({ isActive }) =>
            `relative -top-3 flex h-12 w-12 items-center justify-center rounded-full bg-gradient-to-tr from-violet-600 to-cyan-500 text-white shadow-lg shadow-violet-500/30 transition-transform ${
              isActive ? 'scale-105 ring-2 ring-cyan-300' : 'hover:scale-105'
            }`
          }
        >
          <Bot className="h-6 w-6" />
          <span className="sr-only">AI Copilot</span>
        </NavLink>

        <NavLink
          to="/compare"
          className={({ isActive }) =>
            `relative flex flex-col items-center justify-center gap-1 text-[11px] font-medium transition-colors ${
              isActive ? 'text-cyan-400' : 'text-slate-400 hover:text-slate-200'
            }`
          }
        >
          <GitCompare className="h-5 w-5" />
          {compareIds.length > 0 && (
            <span className="absolute -top-1 right-2 flex h-3.5 min-w-[0.9rem] items-center justify-center rounded-full bg-cyan-400 px-0.5 text-[9px] font-bold text-slate-950">
              {compareIds.length}
            </span>
          )}
          <span>Compare</span>
        </NavLink>

        <NavLink
          to="/profile"
          className={({ isActive }) =>
            `flex flex-col items-center justify-center gap-1 text-[11px] font-medium transition-colors ${
              isActive ? 'text-cyan-400' : 'text-slate-400 hover:text-slate-200'
            }`
          }
        >
          <User className="h-5 w-5" />
          <span>Profile</span>
        </NavLink>
      </nav>
    </>
  );
}
