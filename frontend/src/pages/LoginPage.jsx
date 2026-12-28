import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  AlertCircle,
  ArrowRight,
  Eye,
  EyeOff,
  Lock,
  Mail,
  ShieldCheck,
  Sparkles,
  X,
} from 'lucide-react';
import Button from '../components/Button';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { useDocumentTitle } from '../hooks/useDocumentTitle';

function summarizeTransfer(transfer) {
  if (!transfer) return '';
  const parts = [];
  if (transfer.wishlist_transferred > 0) {
    parts.push(`${transfer.wishlist_transferred} wishlist item(s)`);
  }
  if (transfer.price_alerts_transferred > 0) {
    parts.push(`${transfer.price_alerts_transferred} price alert(s)`);
  }
  if (transfer.notifications_transferred > 0) {
    parts.push(`${transfer.notifications_transferred} notification(s)`);
  }
  if (transfer.chat_sessions_transferred > 0) {
    parts.push(`${transfer.chat_sessions_transferred} chat(s)`);
  }
  return parts.length > 0 ? ` Migrated ${parts.join(', ')} to your account.` : '';
}

export default function LoginPage() {
  useDocumentTitle('Login — SMARTSHOP AI');
  const navigate = useNavigate();
  const location = useLocation();
  const { login } = useAuth();
  const { addToast } = useToast();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [forgotOpen, setForgotOpen] = useState(false);

  const redirectTo = location.state?.from?.pathname || '/profile';

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    const trimmedEmail = email.trim();
    if (!trimmedEmail || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmedEmail)) {
      setError('Please enter a valid email address.');
      return;
    }
    if (!password) {
      setError('Please enter your password.');
      return;
    }

    setSubmitting(true);
    try {
      const { user, guest_data_transferred } = await login({
        email: trimmedEmail,
        password,
        remember_me: rememberMe,
      });
      const transferNote = summarizeTransfer(guest_data_transferred);
      addToast(`Welcome back, ${user.full_name}!${transferNote}`, 'mint');
      navigate(redirectTo, { replace: true });
    } catch (err) {
      setError(err.message || 'Invalid email or password.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-[calc(100vh-12rem)] flex items-center justify-center px-4 py-10">
      <div className="w-full max-w-md space-y-6">
        {/* Header */}
        <div className="text-center space-y-2">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-indigo-50 dark:bg-[#0D1017] border border-indigo-200 dark:border-[#06B6D4]/30 text-indigo-700 dark:text-[#06B6D4] text-xs font-mono font-semibold">
            <Sparkles className="w-3.5 h-3.5" aria-hidden="true" />
            <span>SMARTSHOP AI Account</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white font-display tracking-tight">
            Sign In to Your Account
          </h1>
          <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-400">
            Access your personal wishlist, price alerts, notifications, and saved shopping preferences.
          </p>
        </div>

        {/* Auth Card */}
        <div className="rounded-2xl bg-white dark:bg-[#0D1017] border border-slate-200 dark:border-white/[0.08] p-6 sm:p-7 shadow-sm space-y-5">
          {error && (
            <div
              role="alert"
              className="flex items-start gap-2.5 p-3 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800/60 text-rose-700 dark:text-rose-300 text-xs sm:text-sm"
            >
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" aria-hidden="true" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            {/* Email */}
            <div className="space-y-1.5">
              <label
                htmlFor="login-email"
                className="block text-xs font-semibold text-slate-700 dark:text-slate-300"
              >
                Email Address
              </label>
              <div className="relative">
                <Mail
                  className="w-4 h-4 text-slate-400 dark:text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none"
                  aria-hidden="true"
                />
                <input
                  id="login-email"
                  name="email"
                  type="email"
                  required
                  autoComplete="email"
                  placeholder="you@example.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full h-11 pl-10 pr-3.5 rounded-xl bg-slate-50 dark:bg-[#131722] border border-slate-200 dark:border-white/[0.1] text-sm text-slate-900 dark:text-white placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none focus:border-indigo-500 dark:focus:border-[#06B6D4] transition-colors"
                />
              </div>
            </div>

            {/* Password */}
            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <label
                  htmlFor="login-password"
                  className="block text-xs font-semibold text-slate-700 dark:text-slate-300"
                >
                  Password
                </label>
                <button
                  type="button"
                  onClick={() => setForgotOpen(true)}
                  className="text-xs font-medium text-indigo-600 dark:text-[#06B6D4] hover:underline cursor-pointer"
                >
                  Forgot Password?
                </button>
              </div>
              <div className="relative">
                <Lock
                  className="w-4 h-4 text-slate-400 dark:text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none"
                  aria-hidden="true"
                />
                <input
                  id="login-password"
                  name="password"
                  type={showPassword ? 'text' : 'password'}
                  required
                  autoComplete="current-password"
                  placeholder="Enter your password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full h-11 pl-10 pr-11 rounded-xl bg-slate-50 dark:bg-[#131722] border border-slate-200 dark:border-white/[0.1] text-sm text-slate-900 dark:text-white placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none focus:border-indigo-500 dark:focus:border-[#06B6D4] transition-colors"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((s) => !s)}
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 p-1.5 rounded-lg text-slate-400 hover:text-slate-700 dark:hover:text-white transition-colors cursor-pointer"
                >
                  {showPassword ? (
                    <EyeOff className="w-4 h-4" aria-hidden="true" />
                  ) : (
                    <Eye className="w-4 h-4" aria-hidden="true" />
                  )}
                </button>
              </div>
            </div>

            {/* Remember Me */}
            <label className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-400 cursor-pointer select-none">
              <input
                type="checkbox"
                checked={rememberMe}
                onChange={(e) => setRememberMe(e.target.checked)}
                className="w-4 h-4 rounded border-slate-300 dark:border-slate-600 text-indigo-600 focus:ring-indigo-500 cursor-pointer"
              />
              <span>Remember me on this device (30-day session)</span>
            </label>

            {/* Submit */}
            <Button
              type="submit"
              variant="primary"
              loading={submitting}
              className="w-full justify-center py-3 rounded-xl font-semibold"
            >
              <span>{submitting ? 'Signing In...' : 'Login'}</span>
              {!submitting && <ArrowRight className="w-4 h-4" aria-hidden="true" />}
            </Button>
          </form>

          <div className="pt-3 border-t border-slate-100 dark:border-white/[0.06] text-center space-y-2">
            <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-400">
              Don&apos;t have an account?{' '}
              <Link
                to="/signup"
                state={location.state}
                className="font-semibold text-indigo-600 dark:text-[#06B6D4] hover:underline"
              >
                Sign Up
              </Link>
            </p>
            <p className="text-[11px] text-slate-500 dark:text-slate-500 flex items-center justify-center gap-1.5">
              <ShieldCheck className="w-3.5 h-3.5 text-emerald-500" aria-hidden="true" />
              <span>Protected with bcrypt password hashing &amp; signed JWT sessions</span>
            </p>
          </div>
        </div>

        {/* Guest Access Notice */}
        <p className="text-center text-xs text-slate-500 dark:text-slate-400">
          Prefer to browse first?{' '}
          <Link to="/products" className="text-indigo-600 dark:text-[#06B6D4] font-medium hover:underline">
            Continue as Guest
          </Link>
        </p>
      </div>

      {/* Honest Forgot Password Info Modal */}
      {forgotOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4"
          role="dialog"
          aria-modal="true"
          aria-labelledby="forgot-modal-title"
        >
          <div className="w-full max-w-sm rounded-2xl bg-white dark:bg-[#0D1017] border border-slate-200 dark:border-white/[0.1] p-5 space-y-3 shadow-2xl">
            <div className="flex items-center justify-between">
              <h2 id="forgot-modal-title" className="text-base font-bold text-slate-900 dark:text-white">
                Password Recovery
              </h2>
              <button
                type="button"
                onClick={() => setForgotOpen(false)}
                className="p-1 rounded-lg text-slate-400 hover:text-slate-700 dark:hover:text-white cursor-pointer"
                aria-label="Close modal"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
              Automated password-reset email delivery is not configured on this server (no SMTP provider set).
              Please contact your SMARTSHOP AI administrator if you need help recovering access.
            </p>
            <div className="pt-1 flex justify-end">
              <Button size="sm" variant="primary" onClick={() => setForgotOpen(false)}>
                Understood
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
