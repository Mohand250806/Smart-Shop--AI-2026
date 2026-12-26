import React, { useState, useEffect } from 'react';
import { Link, useLocation } from 'react-router-dom';
import {
  Search,
  Bot,
  Heart,
  Scale,
  Bell,
  User,
  Sun,
  Moon,
  Sparkles,
  Menu,
  X,
  Tag,
  Home,
  LayoutDashboard,
  TrendingDown,
  Youtube,
} from 'lucide-react';
import { useCompare } from '../context/CompareContext';
import { useWorkspace } from '../context/WorkspaceContext';

const SECTION_NAV_LINKS = [
  { label: 'Home', to: '/', icon: Home, match: (p) => p === '/' },
  {
    label: 'Dashboard',
    to: '/dashboard',
    icon: LayoutDashboard,
    match: (p, h) => p === '/dashboard' && h !== '#recommendations',
  },
  { label: 'Product Search', to: '/products', icon: Search, match: (p) => p.startsWith('/products') },
  { label: 'Compare', to: '/compare', icon: Scale, match: (p) => p === '/compare' },
  {
    label: 'AI Picks',
    to: '/dashboard#recommendations',
    icon: Sparkles,
    match: (p, h) => p === '/dashboard' && h === '#recommendations',
  },
  {
    label: 'Price Tracker',
    to: '/price-tracker',
    icon: TrendingDown,
    match: (p) => p === '/price-tracker',
  },
  { label: 'Wishlist', to: '/wishlist', icon: Heart, match: (p) => p === '/wishlist' },
  { label: 'Offers', to: '/offers', icon: Tag, match: (p) => p === '/offers' },
  { label: 'Reviews', to: '/reviews', icon: Youtube, match: (p) => p === '/reviews' },
];

export default function EcommerceHeader() {
  const location = useLocation();
  const { compareIds } = useCompare();
  const { wishlistItems, unreadCount } = useWorkspace();

  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [isDarkMode, setIsDarkMode] = useState(() => {
    if (typeof window !== 'undefined') {
      const saved = localStorage.getItem('smartshop_oled_theme');
      return saved !== 'light';
    }
    return true;
  });

  useEffect(() => {
    const root = document.documentElement;
    if (isDarkMode) {
      root.classList.add('dark');
      root.style.colorScheme = 'dark';
      localStorage.setItem('smartshop_oled_theme', 'dark');
    } else {
      root.classList.remove('dark');
      root.style.colorScheme = 'light';
      localStorage.setItem('smartshop_oled_theme', 'light');
    }
  }, [isDarkMode]);

  const toggleTheme = () => {
    setIsDarkMode((prev) => {
      const next = !prev;
      const root = document.documentElement;
      if (next) {
        root.classList.add('dark');
        root.style.colorScheme = 'dark';
        localStorage.setItem('smartshop_oled_theme', 'dark');
      } else {
        root.classList.remove('dark');
        root.style.colorScheme = 'light';
        localStorage.setItem('smartshop_oled_theme', 'light');
      }
      return next;
    });
  };

  return (
    <header className="sticky top-0 z-50 w-full bg-white/95 dark:bg-[#050508]/90 backdrop-blur-xl border-b border-slate-200 dark:border-white/[0.08] transition-colors">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-14 sm:h-16 flex items-center justify-between gap-3">
        {/* Left: Brand Logo */}
        <Link to="/" className="flex items-center gap-2.5 shrink-0 group focus:outline-none">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-tr from-[#8B5CF6] to-[#06B6D4] p-[1px] shadow-[0_0_16px_rgba(6,182,212,0.22)]">
            <div className="h-full w-full bg-white dark:bg-[#0D1017] rounded-[11px] flex items-center justify-center">
              <Sparkles className="h-4 w-4 text-indigo-600 dark:text-[#06B6D4] group-hover:scale-110 transition-transform" />
            </div>
          </div>
          <div className="leading-tight">
            <span className="font-extrabold text-base sm:text-lg tracking-tight text-slate-900 dark:text-white font-display">
              SMARTSHOP <span className="text-indigo-600 dark:text-[#06B6D4]">AI</span>
            </span>
            <span className="hidden sm:block text-[10px] uppercase font-mono tracking-wider text-slate-500 dark:text-slate-400">
              Universal Deal Intelligence
            </span>
          </div>
        </Link>

        {/* Right Utility Actions */}
        <div className="flex items-center gap-1 sm:gap-1.5">
          {/* Compare Matrix */}
          <Link
            to="/compare"
            title="Compare Products"
            className="relative p-2 rounded-xl text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-[#131722] hover:text-slate-900 dark:hover:text-white transition-colors"
          >
            <Scale className="w-4 h-4 sm:w-[18px] sm:h-[18px]" />
            {compareIds?.length > 0 && (
              <span className="absolute top-0.5 right-0.5 flex h-4 min-w-4 px-1 items-center justify-center rounded-full bg-[#06B6D4] text-[10px] font-mono font-bold text-[#050508]">
                {compareIds.length}
              </span>
            )}
          </Link>

          {/* Wishlist */}
          <Link
            to="/wishlist"
            title="Wishlist"
            className="relative p-2 rounded-xl text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-[#131722] hover:text-slate-900 dark:hover:text-white transition-colors"
          >
            <Heart className="w-4 h-4 sm:w-[18px] sm:h-[18px]" />
            {wishlistItems?.length > 0 && (
              <span className="absolute top-0.5 right-0.5 flex h-4 min-w-4 px-1 items-center justify-center rounded-full bg-[#8B5CF6] text-[10px] font-mono font-bold text-white">
                {wishlistItems.length}
              </span>
            )}
          </Link>

          {/* Notifications / Price Alerts */}
          <Link
            to="/notifications"
            title="Price Alert Notifications"
            className="relative p-2 rounded-xl text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-[#131722] hover:text-slate-900 dark:hover:text-white transition-colors"
          >
            <Bell className="w-4 h-4 sm:w-[18px] sm:h-[18px]" />
            {unreadCount > 0 && (
              <span className="absolute top-0.5 right-0.5 flex h-4 min-w-4 px-1 items-center justify-center rounded-full bg-[#10B981] text-[10px] font-mono font-bold text-[#04130d]">
                {unreadCount}
              </span>
            )}
          </Link>

          {/* User Profile */}
          <Link
            to="/profile"
            title="Profile & Settings"
            className="p-2 rounded-xl text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-[#131722] hover:text-slate-900 dark:hover:text-white transition-colors"
          >
            <User className="w-4 h-4 sm:w-[18px] sm:h-[18px]" />
          </Link>

          {/* Dark / Light Theme Toggle */}
          <button
            type="button"
            onClick={toggleTheme}
            aria-label="Toggle Dark/Light Mode"
            className="p-2 rounded-xl text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-[#131722] transition-colors cursor-pointer"
          >
            {isDarkMode ? (
              <Sun className="w-4 h-4 sm:w-[18px] sm:h-[18px] text-amber-400" />
            ) : (
              <Moon className="w-4 h-4 sm:w-[18px] sm:h-[18px] text-slate-600" />
            )}
          </button>

          {/* Mobile Menu Toggle */}
          <button
            type="button"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="md:hidden p-2 rounded-xl text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-[#131722]"
            aria-label="Open mobile navigation"
          >
            {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>
      </div>

      {/* Desktop / Tablet Section Navigation Strip (Single Clean Row) */}
      <nav
        aria-label="SMARTSHOP AI Sections"
        className="hidden md:block border-t border-slate-200/70 dark:border-white/[0.06] bg-slate-50/80 dark:bg-[#0D1017]/90"
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex items-center justify-between gap-1 overflow-x-auto scrollbar-none py-1.5">
          {SECTION_NAV_LINKS.map((item) => {
            const Icon = item.icon;
            const active = item.match(location.pathname, location.hash);
            return (
              <Link
                key={item.label}
                to={item.to}
                className={`inline-flex items-center gap-1.5 whitespace-nowrap px-2.5 py-1.5 rounded-lg text-xs font-medium transition-colors shrink-0 ${
                  active
                    ? item.isCopilot
                      ? 'bg-[#06B6D4]/15 text-[#06B6D4] border border-[#06B6D4]/40'
                      : 'bg-[#8B5CF6]/20 text-white border border-[#8B5CF6]/40'
                    : item.isCopilot
                      ? 'text-indigo-600 dark:text-[#06B6D4] hover:bg-indigo-50 dark:hover:bg-[#131722] border border-transparent hover:border-[#06B6D4]/30'
                      : 'text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white hover:bg-slate-200/60 dark:hover:bg-[#131722]'
                }`}
              >
                <Icon className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </div>
      </nav>

      {/* Mobile Sub-Navigation Tray */}
      {mobileMenuOpen && (
        <div className="md:hidden p-4 border-t border-slate-200 dark:border-white/[0.08] bg-white dark:bg-[#0D1017] animate-fade-in">
          <div className="grid grid-cols-2 gap-2">
            {SECTION_NAV_LINKS.map((item) => {
              const Icon = item.icon;
              const active = item.match(location.pathname, location.hash);
              return (
                <Link
                  key={item.label}
                  to={item.to}
                  onClick={() => setMobileMenuOpen(false)}
                  className={`flex items-center gap-2 p-2.5 rounded-xl text-xs font-semibold border ${
                    active
                      ? 'bg-[#8B5CF6]/20 border-[#8B5CF6]/40 text-white'
                      : item.isCopilot
                        ? 'bg-[#06B6D4]/10 border-[#06B6D4]/30 text-[#06B6D4]'
                        : 'bg-slate-50 dark:bg-[#131722] border-slate-200 dark:border-white/[0.08] text-slate-700 dark:text-slate-200'
                  }`}
                >
                  <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />
                  <span className="truncate">{item.label}</span>
                </Link>
              );
            })}
          </div>
        </div>
      )}
    </header>
  );
}
