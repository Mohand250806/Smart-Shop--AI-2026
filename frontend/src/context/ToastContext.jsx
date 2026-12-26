import { createContext, useCallback, useContext, useState } from 'react';
import { CheckCircle2, Info, AlertTriangle, X } from 'lucide-react';

const ToastContext = createContext(null);

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);

  const removeToast = useCallback((id) => {
    setToasts((prev) => prev.filter((item) => item.id !== id));
  }, []);

  const addToast = useCallback(
    (messageOrObj, variant = 'mint', duration = 3600) => {
      let resolvedMessage = '';
      let resolvedVariant = variant;
      if (messageOrObj && typeof messageOrObj === 'object') {
        const title = messageOrObj.title ? `${messageOrObj.title}: ` : '';
        resolvedMessage = `${title}${messageOrObj.message || ''}`.trim() || 'Notification';
        const t = messageOrObj.type;
        if (t === 'danger' || t === 'error') resolvedVariant = 'danger';
        else if (t === 'warning' || t === 'amber') resolvedVariant = 'amber';
        else if (t === 'info' || t === 'cyan') resolvedVariant = 'cyan';
        else resolvedVariant = 'mint';
      } else {
        resolvedMessage = String(messageOrObj || '');
      }
      const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
      setToasts((prev) => [...prev.slice(-3), { id, message: resolvedMessage, variant: resolvedVariant }]);
      if (duration > 0) {
        setTimeout(() => removeToast(id), duration);
      }
    },
    [removeToast]
  );

  const renderIcon = (variant) => {
    if (variant === 'amber' || variant === 'danger') {
      return <AlertTriangle size={18} color={variant === 'danger' ? '#ff4d6d' : '#ffb020'} aria-hidden="true" />;
    }
    if (variant === 'cyan') {
      return <Info size={18} color="#00e5ff" aria-hidden="true" />;
    }
    return <CheckCircle2 size={18} color="#00ffa3" aria-hidden="true" />;
  };

  return (
    <ToastContext.Provider value={{ addToast }}>
      {children}
      <div className="toast-stack" role="status" aria-live="polite" aria-atomic="true">
        {toasts.map((toast) => (
          <div
            key={toast.id}
            className="toast-item fade-in-up"
            style={{
              borderColor:
                toast.variant === 'danger'
                  ? 'rgba(255, 77, 109, 0.55)'
                  : toast.variant === 'amber'
                  ? 'var(--border-amber)'
                  : toast.variant === 'cyan'
                  ? 'var(--border-cyan)'
                  : 'var(--border-mint)',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', fontSize: '0.88rem' }}>
              {renderIcon(toast.variant)}
              <span>{toast.message}</span>
            </div>
            <button
              type="button"
              className="btn btn--ghost btn--sm"
              style={{ minBlockSize: '1.75rem', padding: '0.2rem 0.4rem' }}
              onClick={() => removeToast(toast.id)}
              aria-label="Dismiss notification"
            >
              <X size={15} aria-hidden="true" />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error('useToast must be used within ToastProvider');
  return ctx;
}
