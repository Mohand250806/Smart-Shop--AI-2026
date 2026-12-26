import { useEffect, useState } from 'react';
import { LogOut, ShieldCheck, UserCheck } from 'lucide-react';
import Button from '../components/Button';
import Dropdown from '../components/Dropdown';
import { Spinner } from '../components/Loader';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { useDocumentTitle } from '../hooks/useDocumentTitle';

export default function ProfilePage() {
  useDocumentTitle('User Profile & Authentication');
  const { user, loading, login, register, updateProfile, logout } = useAuth();
  const { addToast } = useToast();

  const [mode, setMode] = useState('login');
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState('');

  // Auth form fields
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');

  // Profile edit fields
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

  const handleAuthSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setFormError('');
    try {
      if (mode === 'login') {
        await login({ email, password });
        addToast('Signed in successfully.', 'mint');
      } else {
        await register({
          email,
          full_name: fullName,
          password,
          preferred_currency: 'INR',
        });
        addToast('Account created and signed in.', 'mint');
      }
    } catch (err) {
      setFormError(err.message || 'Authentication failed.');
    } finally {
      setSubmitting(false);
    }
  };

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

  return (
    <div className="container" style={{ paddingBlock: '2rem', maxInlineSize: '46rem', display: 'grid', gap: '1.5rem' }}>
      <header>
        <span className="badge badge--cyan" style={{ marginBlockEnd: '0.5rem' }}>
          <ShieldCheck size={13} aria-hidden="true" />
          JWT + bcrypt Authentication
        </span>
        <h1>{user ? 'User Profile & Preferences' : 'Sign In or Create Account'}</h1>
        <p className="text-muted">
          {user
            ? 'Manage your SMART SHOP account details and shopping budget preferences.'
            : 'Authenticate directly against the FastAPI PostgreSQL user service.'}
        </p>
      </header>

      {formError && (
        <div className="oled-card" role="alert" style={{ borderColor: 'rgba(255,77,109,0.5)' }}>
          <strong className="text-amber">Request Error: </strong>
          <span>{formError}</span>
        </div>
      )}

      {!user ? (
        <section className="oled-card oled-card--cyan" style={{ display: 'grid', gap: '1.25rem' }}>
          <div style={{ display: 'flex', gap: '0.5rem' }}>
            <Button
              size="sm"
              variant={mode === 'login' ? 'primary' : 'default'}
              onClick={() => {
                setMode('login');
                setFormError('');
              }}
            >
              Sign In
            </Button>
            <Button
              size="sm"
              variant={mode === 'register' ? 'primary' : 'default'}
              onClick={() => {
                setMode('register');
                setFormError('');
              }}
            >
              Create Account
            </Button>
          </div>

          <form onSubmit={handleAuthSubmit} style={{ display: 'grid', gap: '1rem' }}>
            {mode === 'register' && (
              <div className="field-group">
                <label htmlFor="auth-fullname" className="field-label">
                  Full Name
                </label>
                <input
                  id="auth-fullname"
                  type="text"
                  required
                  minLength={2}
                  autoComplete="name"
                  className="input"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                />
              </div>
            )}

            <div className="field-group">
              <label htmlFor="auth-email" className="field-label">
                Email Address
              </label>
              <input
                id="auth-email"
                type="email"
                required
                autoComplete="email"
                className="input"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>

            <div className="field-group">
              <label htmlFor="auth-password" className="field-label">
                Password
              </label>
              <input
                id="auth-password"
                type="password"
                required
                minLength={8}
                autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
                className="input"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
              {mode === 'register' && (
                <span className="field-hint">Minimum 8 characters, hashed securely with bcrypt.</span>
              )}
            </div>

            <Button type="submit" variant="primary" loading={submitting}>
              {mode === 'login' ? 'Sign In' : 'Create SMART SHOP Account'}
            </Button>
          </form>
        </section>
      ) : (
        <section className="oled-card oled-card--mint" style={{ display: 'grid', gap: '1.25rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
              <UserCheck size={22} color="#00ffa3" aria-hidden="true" />
              <div>
                <h2 style={{ fontSize: '1.2rem' }}>{user.full_name}</h2>
                <span className="mono text-muted" style={{ fontSize: '0.86rem' }}>
                  {user.email}
                </span>
              </div>
            </div>
            <Button
              variant="danger"
              size="sm"
              onClick={() => {
                logout();
                addToast('Signed out.', 'cyan');
              }}
            >
              <LogOut size={15} aria-hidden="true" />
              Sign Out
            </Button>
          </div>

          <form onSubmit={handleProfileSave} style={{ display: 'grid', gap: '1rem' }}>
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
      )}
    </div>
  );
}
