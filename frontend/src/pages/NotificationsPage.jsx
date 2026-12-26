import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Bell, CheckCheck, Trash2 } from 'lucide-react';
import Button from '../components/Button';
import { Spinner } from '../components/Loader';
import { EmptyState, ErrorState } from '../components/StateViews';
import { useToast } from '../context/ToastContext';
import { useWorkspace } from '../context/WorkspaceContext';
import { useDocumentTitle } from '../hooks/useDocumentTitle';
import { fetchNotificationsApi } from '../services/api';
import { formatDate } from '../utils/formatters';

const NOTIFICATION_FILTERS = [
  'All',
  'Price Drop',
  'Price Target Reached',
  'Wishlist Update',
  'Offer Available',
  'Product Availability Update',
  'System Notification',
];

export default function NotificationsPage() {
  useDocumentTitle('Notifications');
  const navigate = useNavigate();
  const { addToast } = useToast();
  const {
    unreadCount,
    markNotificationRead,
    markAllNotificationsRead,
    deleteNotification,
  } = useWorkspace();

  const [selectedType, setSelectedType] = useState('All');
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [page, setPage] = useState(1);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadNotifications = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await fetchNotificationsApi({
        notification_type: selectedType === 'All' ? undefined : selectedType,
        unread_only: unreadOnly ? 'true' : undefined,
        page,
        page_size: 10,
      });
      setData(res);
    } catch (err) {
      setError(err.message || 'Unable to load notifications.');
    } finally {
      setLoading(false);
    }
  }, [selectedType, unreadOnly, page]);

  useEffect(() => {
    loadNotifications();
  }, [loadNotifications]);

  const handleMarkOne = async (id) => {
    try {
      await markNotificationRead(id);
      await loadNotifications();
    } catch (err) {
      addToast(err.message || 'Could not update notification.', 'danger');
    }
  };

  const handleMarkAll = async () => {
    try {
      await markAllNotificationsRead();
      await loadNotifications();
      addToast('All notifications marked as read.', 'mint');
    } catch (err) {
      addToast(err.message || 'Operation failed.', 'danger');
    }
  };

  const handleDeleteOne = async (id) => {
    try {
      await deleteNotification(id);
      await loadNotifications();
      addToast('Notification deleted.', 'cyan');
    } catch (err) {
      addToast(err.message || 'Could not delete notification.', 'danger');
    }
  };

  const items = data?.items || [];

  return (
    <div className="container" style={{ paddingBlock: '2rem', display: 'grid', gap: '1.5rem' }}>
      <header
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          justifyContent: 'space-between',
          alignItems: 'flex-end',
          gap: '1rem',
        }}
      >
        <div>
          <span className="badge badge--amber" style={{ marginBlockEnd: '0.5rem' }}>
            {unreadCount} Unread • PostgreSQL Persistent
          </span>
          <h1>Notifications</h1>
          <p className="text-muted">
            Price-drop triggers, target alerts, wishlist updates, and system alerts.
          </p>
        </div>

        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
          <Button
            size="sm"
            variant={!unreadOnly ? 'cyan' : 'default'}
            onClick={() => {
              setUnreadOnly(false);
              setPage(1);
            }}
          >
            All Statuses
          </Button>
          <Button
            size="sm"
            variant={unreadOnly ? 'cyan' : 'default'}
            onClick={() => {
              setUnreadOnly(true);
              setPage(1);
            }}
          >
            Unread ({unreadCount})
          </Button>
          {unreadCount > 0 && (
            <Button size="sm" variant="primary" onClick={handleMarkAll}>
              <CheckCheck size={15} aria-hidden="true" />
              Mark All Read
            </Button>
          )}
        </div>
      </header>

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.45rem' }} role="group" aria-label="Filter notifications by category">
        {NOTIFICATION_FILTERS.map((cat) => (
          <Button
            key={cat}
            size="sm"
            variant={selectedType === cat ? 'primary' : 'default'}
            onClick={() => {
              setSelectedType(cat);
              setPage(1);
            }}
          >
            {cat}
          </Button>
        ))}
      </div>

      {loading ? (
        <Spinner label="Loading persistent notifications" />
      ) : error ? (
        <ErrorState title="Could not fetch notifications" message={error} onRetry={loadNotifications} />
      ) : items.length === 0 ? (
        <EmptyState
          icon={Bell}
          title="No notifications match this view"
          description="Set a target price alert on any product or evaluate alerts to generate price-drop notifications here."
          actionLabel="Open Price Tracker"
          onAction={() => navigate('/price-tracker')}
        />
      ) : (
        <div style={{ display: 'grid', gap: '0.75rem' }}>
          {items.map((notif) => (
            <article
              key={notif.id}
              className={`oled-card ${!notif.is_read ? 'oled-card--amber' : ''}`}
              style={{
                display: 'flex',
                flexWrap: 'wrap',
                justifyContent: 'space-between',
                alignItems: 'center',
                gap: '1rem',
              }}
            >
              <div style={{ display: 'grid', gap: '0.25rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
                  <strong>{notif.title}</strong>
                  <span className="badge badge--cyan">{notif.notification_type}</span>
                  {!notif.is_read && <span className="badge badge--amber">UNREAD</span>}
                </div>
                <p className="text-muted">{notif.message}</p>
                <span className="mono text-dim" style={{ fontSize: '0.78rem' }}>
                  {formatDate(notif.created_at)}
                </span>
              </div>

              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.45rem' }}>
                {notif.product_id && (
                  <Link to={`/products/${notif.product_id}`} className="btn btn--cyan btn--sm">
                    View Product
                  </Link>
                )}
                {!notif.is_read && (
                  <Button size="sm" onClick={() => handleMarkOne(notif.id)}>
                    Mark Read
                  </Button>
                )}
                <Button
                  size="sm"
                  variant="danger"
                  onClick={() => handleDeleteOne(notif.id)}
                  aria-label={`Delete notification ${notif.title}`}
                >
                  <Trash2 size={14} aria-hidden="true" />
                </Button>
              </div>
            </article>
          ))}

          {data && data.total_pages > 1 && (
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem' }}>
              <span className="text-dim mono" style={{ fontSize: '0.82rem' }}>
                Page {data.page} of {data.total_pages} ({data.total} total)
              </span>
              <div style={{ display: 'flex', gap: '0.5rem' }}>
                <Button size="sm" disabled={page <= 1} onClick={() => setPage((p) => Math.max(1, p - 1))}>
                  Previous
                </Button>
                <Button
                  size="sm"
                  disabled={page >= data.total_pages}
                  onClick={() => setPage((p) => p + 1)}
                >
                  Next
                </Button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
