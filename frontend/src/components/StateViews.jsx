import { AlertTriangle, Inbox, RefreshCw } from 'lucide-react';
import Button from './Button';

export function EmptyState({ icon: Icon = Inbox, title, description, actionLabel, onAction }) {
  return (
    <div
      className="oled-card"
      style={{
        display: 'grid',
        placeItems: 'center',
        textAlign: 'center',
        gap: '0.85rem',
        paddingBlock: '3rem',
      }}
    >
      <div className="brand-mark" style={{ inlineSize: '3rem', blockSize: '3rem' }}>
        <Icon size={22} aria-hidden="true" />
      </div>
      <h3>{title}</h3>
      {description && (
        <p className="text-muted" style={{ maxInlineSize: '46ch' }}>
          {description}
        </p>
      )}
      {actionLabel && onAction && (
        <Button variant="primary" onClick={onAction}>
          {actionLabel}
        </Button>
      )}
    </div>
  );
}

export function ErrorState({ title = 'Unable to load data', message, onRetry }) {
  return (
    <div
      className="oled-card"
      role="alert"
      style={{
        borderColor: 'rgba(255, 77, 109, 0.45)',
        display: 'grid',
        gap: '0.85rem',
        justifyItems: 'start',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', color: 'var(--color-danger)' }}>
        <AlertTriangle size={20} aria-hidden="true" />
        <h3 style={{ fontSize: '1.1rem' }}>{title}</h3>
      </div>
      <p className="text-muted">{message}</p>
      {onRetry && (
        <Button variant="cyan" size="sm" onClick={onRetry}>
          <RefreshCw size={15} aria-hidden="true" />
          Retry Request
        </Button>
      )}
    </div>
  );
}
