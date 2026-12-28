import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Bell,
  Heart,
  LogIn,
  LogOut,
  ShieldCheck,
  TrendingDown,
  UserCheck,
  UserPlus,
} from 'lucide-react';
import Button from '../components/Button';
import Dropdown from '../components/Dropdown';
import { Spinner } from '../components/Loader';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { useWorkspace } from '../context/WorkspaceContext';
import { useDocumentTitle } from '../hooks/useDocumentTitle';
import { formatDate } from '../utils/formatters';

export default function ProfilePage() {
  useDocumentTitle('User Profile & Account — SMARTSHOP AI');
  const { user, loading, updateProfile, logout } = useAuth();
  const { wishlistItems, alerts, unreadCount } = useWorkspace();
  const { addToast } = useToast();

  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState('');

  const [editName, setEditName] = useState('');
  const [editCurrency, setEditCurrency] = useState('INR');
  const [editBudget, setEditBudget] = useState('');

  useEffect(() => {
    if (user) {
      setEditName(user.full_name || '');
      setEditCurrency(user.preferred_currency || 'INR');
      setEditBudget(user.budget_preference ? String(user.budget_preference) : '');
    }
  }, [user]);

  if (loading) {
    return (
      <div className="container" style={{ paddingBlock: '3rem' }}>
        <Spinner label="Checking authentication session" />
      </div>
    );
  }

  const handleProfileSave = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setFormError('');
    try {
      await updateProfile({
        full_name: editName,
        preferred_currency: editCurrency,
        budget_preference: editBudget ? Number(editBudget) : null,
      });
      addToast('Profile preferences updated.', 'mint');
    } catch (err) {
      setFormError(err.message || 'Failed to update profile.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleSignOut = async () => {
    await logout();
    addToast('Signed out successfully.', 'cyan');
  };

  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <header className="space-y-1.5">
        <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-indigo-50 dark:bg-[#0D1017] border border-indigo-200 dark:border-[#06B6D4]/30 text-indigo-700 dark:text-[#06B6D4] text-xs font-mono font-semibold">
          <ShieldCheck className="w-3.5 h-3.5" aria-hidden="true" />
          <span>SMARTSHOP AI Account</span>
        </span>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white font-display">
          {user ? 'Your Account & Preferences' : 'Guest Session'}
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400">
          {user
            ? 'Manage your account profile, currency, budget preferences, and linked shopping trackers.'
            : 'Sign in or create an account to keep your wishlist, price alerts, and notifications permanently synced.'}
        </p>
      </header>

      {formError && (
        <div
          role="alert"
          className="p-3.5 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800/60 text-rose-700 dark:text-rose-300 text-sm"
        >
          <strong>Error: </strong>
          {formError}
        </div>
      )}

      {!user ? (
        <section className="rounded-2xl bg-white dark:bg-[#0D1017] border border-slate-200 dark:border-white/[0.08] p-6 sm:p-8 space-y-5">
          <div className="space-y-1.5">
            <h2 className="text-lg font-bold text-slate-900 dark:text-white">
              You are browsing as a Guest
            </h2>
            <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
              Guests can search products, compare stores, and use public AI tools without registering.
              When you log in or sign up, any items in your guest wishlist, price alerts, or notifications
              will be transferred safely to your account.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <Link
              to="/wishlist"
              className="p-4 rounded-xl bg-slate-50 dark:bg-[#131722] border border-slate-200 dark:border-white/[0.06] hover:border-[#8B5CF6]/40 transition-colors"
            >
              <div className="text-xs text-slate-500 dark:text-slate-400 flex items-center gap-1.5">
                <Heart className="w-3.5 h-3.5 text-[#8B5CF6]" /> Guest Wishlist
              </div>
              <div className="text-xl font-bold font-mono text-slate-900 dark:text-white mt-1">
                {wishlistItems.length}
              </div>
            </Link>
            <Link
              to="/price-tracker"
              className="p-4 rounded-xl bg-slate-50 dark:bg-[#131722] border border-slate-200 dark:border-white/[0.06] hover:border-[#06B6D4]/40 transition-colors"
            >
              <div className="text-xs text-slate-500 dark:text-slate-400 flex items-center gap-1.5">
                <TrendingDown className="w-3.5 h-3.5 text-[#06B6D4]" /> Price Alerts
              </div>
              <div className="text-xl font-bold font-mono text-slate-900 dark:text-white mt-1">
                {alerts.length}
              </div>
            </Link>
            <Link
              to="/notifications"
              className="p-4 rounded-xl bg-slate-50 dark:bg-[#131722] border border-slate-200 dark:border-white/[0.06] hover:border-[#10B981]/40 transition-colors"
            >
              <div className="text-xs text-slate-500 dark:text-slate-400 flex items-center gap-1.5">
                <Bell className="w-3.5 h-3.5 text-[#10B981]" /> Unread Alerts
              </div>
              <div className="text-xl font-bold font-mono text-slate-900 dark:text-white mt-1">
                {unreadCount}
              </div>
            </Link>
          </div>

          <div className="flex flex-wrap items-center gap-3 pt-1">
            <Link
              to="/login"
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl text-sm font-semibold text-white bg-gradient-to-r from-[#8B5CF6] to-[#06B6D4] hover:opacity-95 transition-opacity"
            >
              <LogIn className="w-4 h-4" />
              <span>Login</span>
            </Link>
            <Link
              to="/signup"
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl text-sm font-semibold text-slate-800 dark:text-slate-100 bg-slate-100 dark:bg-[#131722] border border-slate-200 dark:border-white/[0.1] hover:border-indigo-400 dark:hover:border-[#06B6D4]/50 transition-colors"
            >
              <UserPlus className="w-4 h-4" />
              <span>Create Account</span>
            </Link>
          </div>
        </section>
      ) : (
        <div className="space-y-6">
          {/* Quick Account Overview */}
          <section className="rounded-2xl bg-white dark:bg-[#0D1017] border border-emerald-200 dark:border-[#10B981]/30 p-6 space-y-5">
            <div className="flex flex-wrap justify-between items-center gap-4">
              <div className="flex items-center gap-3">
                <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-tr from-[#8B5CF6] to-[#06B6D4] text-white font-bold text-lg uppercase">
                  {(user.full_name || user.email || 'U').slice(0, 1)}
                </div>
                <div>
                  <h2 className="text-lg font-bold text-slate-900 dark:text-white flex items-center gap-2">
                    <span>{user.full_name}</span>
                    <UserCheck className="w-4 h-4 text-emerald-500" aria-hidden="true" />
                  </h2>
                  <p className="text-xs font-mono text-slate-500 dark:text-slate-400">{user.email}</p>
                  {user.created_at && (
                    <p className="text-[11px] text-slate-400 mt-0.5">
                      Member since {formatDate(user.created_at)}
                    </p>
                  )}
                </div>
              </div>

              <Button variant="danger" size="sm" onClick={handleSignOut}>
                <LogOut size={15} aria-hidden="true" />
                <span>Sign Out</span>
              </Button>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <Link
                to="/wishlist"
                className="p-4 rounded-xl bg-slate-50 dark:bg-[#131722] border border-slate-200 dark:border-white/[0.06] hover:border-[#8B5CF6]/40 transition-colors"
              >
                <div className="text-xs text-slate-500 dark:text-slate-400 flex items-center gap-1.5">
                  <Heart className="w-3.5 h-3.5 text-[#8B5CF6]" /> My Wishlist
                </div>
                <div className="text-xl font-bold font-mono text-slate-900 dark:text-white mt-1">
                  {wishlistItems.length}
                </div>
              </Link>
              <Link
                to="/price-tracker"
                className="p-4 rounded-xl bg-slate-50 dark:bg-[#131722] border border-slate-200 dark:border-white/[0.06] hover:border-[#06B6D4]/40 transition-colors"
              >
                <div className="text-xs text-slate-500 dark:text-slate-400 flex items-center gap-1.5">
                  <TrendingDown className="w-3.5 h-3.5 text-[#06B6D4]" /> My Price Alerts
                </div>
                <div className="text-xl font-bold font-mono text-slate-900 dark:text-white mt-1">
                  {alerts.length}
                </div>
              </Link>
              <Link
                to="/notifications"
                className="p-4 rounded-xl bg-slate-50 dark:bg-[#131722] border border-slate-200 dark:border-white/[0.06] hover:border-[#10B981]/40 transition-colors"
              >
                <div className="text-xs text-slate-500 dark:text-slate-400 flex items-center gap-1.5">
                  <Bell className="w-3.5 h-3.5 text-[#10B981]" /> Unread Notifications
                </div>
                <div className="text-xl font-bold font-mono text-slate-900 dark:text-white mt-1">
                  {unreadCount}
                </div>
              </Link>
            </div>
          </section>

          {/* Preferences Form */}
          <section className="rounded-2xl bg-white dark:bg-[#0D1017] border border-slate-200 dark:border-white/[0.08] p-6 space-y-4">
            <h3 className="text-base font-bold text-slate-900 dark:text-white">
              Profile Preferences
            </h3>

            <form onSubmit={handleProfileSave} className="space-y-4">
              <div className="field-group">
                <label htmlFor="profile-name" className="field-label">
                  Full Name
                </label>
                <input
                  id="profile-name"
                  type="text"
                  required
                  minLength={2}
                  className="input"
                  value={editName}
                  onChange={(e) => setEditName(e.target.value)}
                />
              </div>

              <Dropdown
                label="Preferred Currency"
                value={editCurrency}
                onChange={setEditCurrency}
                options={[
                  { value: 'INR', label: 'INR (₹)' },
                  { value: 'USD', label: 'USD ($)' },
                ]}
              />

              <div className="field-group">
                <label htmlFor="profile-budget" className="field-label">
                  Default Target Budget ({editCurrency})
                </label>
                <input
                  id="profile-budget"
                  type="number"
                  min="0"
                  className="input"
                  placeholder="e.g. 50000"
                  value={editBudget}
                  onChange={(e) => setEditBudget(e.target.value)}
                />
              </div>

              <Button type="submit" variant="primary" loading={submitting}>
                Save Profile Preferences
              </Button>
            </form>
          </section>
        </div>
      )}
    </div>
  );
}
