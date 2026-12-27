import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { useAuth } from './AuthContext';
import {
  addWishlistItemApi,
  createPriceAlertApi,
  deleteNotificationApi,
  deletePriceAlertApi,
  deleteWishlistItemApi,
  evaluatePriceAlertsApi,
  fetchNotificationsApi,
  fetchPriceAlerts,
  fetchWishlist,
  markAllNotificationsReadApi,
  markNotificationReadApi,
  updatePriceAlertApi,
} from '../services/api';

const WorkspaceContext = createContext(null);

export function WorkspaceProvider({ children }) {
  const { user, loading: authLoading } = useAuth();
  const [wishlistItems, setWishlistItems] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [workspaceLoading, setWorkspaceLoading] = useState(true);
  const [workspaceError, setWorkspaceError] = useState('');

  const refreshWorkspace = useCallback(async () => {
    setWorkspaceLoading(true);
    setWorkspaceError('');
    try {
      const [wishRes, alertsRes, notifRes] = await Promise.all([
        fetchWishlist(),
        fetchPriceAlerts(),
        fetchNotificationsApi({ page: 1, page_size: 25 }),
      ]);
      setWishlistItems(wishRes.items || []);
      setAlerts(Array.isArray(alertsRes) ? alertsRes : []);
      setNotifications(notifRes.items || []);
      setUnreadCount(notifRes.unread_count ?? 0);
    } catch (err) {
      setWorkspaceError(err.message || 'Unable to sync workspace with backend database.');
    } finally {
      setWorkspaceLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!authLoading) {
      refreshWorkspace();
    }
  }, [authLoading, user?.id, refreshWorkspace]);

  const isWishlisted = useCallback(
    (productId) => wishlistItems.some((item) => item.product_id === productId),
    [wishlistItems]
  );

  const toggleWishlist = useCallback(
    async (product, notes = '') => {
      const existing = wishlistItems.find((item) => item.product_id === product.id);
      if (existing) {
        await deleteWishlistItemApi(existing.id);
        setWishlistItems((prev) => prev.filter((item) => item.id !== existing.id));
        return false;
      }
      const created = await addWishlistItemApi({ product_id: product.id, notes: notes || undefined });
      setWishlistItems((prev) => [created, ...prev]);
      return true;
    },
    [wishlistItems]
  );

  const removeFromWishlist = useCallback(
    async (wishlistIdOrProductId) => {
      const target = wishlistItems.find(
        (item) => item.id === wishlistIdOrProductId || item.product_id === wishlistIdOrProductId
      );
      if (!target) return;
      await deleteWishlistItemApi(target.id);
      setWishlistItems((prev) => prev.filter((item) => item.id !== target.id));
    },
    [wishlistItems]
  );

  const createPriceAlert = useCallback(
    async (product, targetPrice, options = {}) => {
      const created = await createPriceAlertApi({
        product_id: product.id,
        target_price: Number(targetPrice),
        store_id: options.storeId || null,
        target_drop_percent: options.targetDropPercent ? Number(options.targetDropPercent) : null,
        currency: product.currency || 'INR',
      });
      setAlerts((prev) => [created, ...prev]);
      if (created.triggered) {
        await refreshWorkspace();
      }
      return created;
    },
    [refreshWorkspace]
  );

  const updateAlert = useCallback(async (alertId, payload) => {
    const updated = await updatePriceAlertApi(alertId, payload);
    setAlerts((prev) => prev.map((a) => (a.id === alertId ? updated : a)));
    if (updated.triggered) {
      const notifRes = await fetchNotificationsApi({ page: 1, page_size: 25 }).catch(() => null);
      if (notifRes) {
        setNotifications(notifRes.items || []);
        setUnreadCount(notifRes.unread_count ?? 0);
      }
    }
    return updated;
  }, []);

  const toggleAlertActive = useCallback(
    async (alertId) => {
      const current = alerts.find((a) => a.id === alertId);
      if (!current) return null;
      return updateAlert(alertId, { is_active: !current.is_active });
    },
    [alerts, updateAlert]
  );

  const removeAlert = useCallback(async (alertId) => {
    await deletePriceAlertApi(alertId);
    setAlerts((prev) => prev.filter((a) => a.id !== alertId));
  }, []);

  const evaluateAlertsNow = useCallback(async () => {
    const res = await evaluatePriceAlertsApi();
    await refreshWorkspace();
    return res;
  }, [refreshWorkspace]);

  const markNotificationRead = useCallback(async (notifId) => {
    const wasUnread = notifications.some((n) => n.id === notifId && !n.is_read);
    const updated = await markNotificationReadApi(notifId);
    setNotifications((prev) => prev.map((n) => (n.id === notifId ? updated : n)));
    if (wasUnread) {
      setUnreadCount((c) => Math.max(0, c - 1));
    }
    return updated;
  }, [notifications]);

  const markAllNotificationsRead = useCallback(async () => {
    await markAllNotificationsReadApi();
    setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
    setUnreadCount(0);
  }, []);

  const deleteNotification = useCallback(
    async (notifId) => {
      const target = notifications.find((n) => n.id === notifId);
      await deleteNotificationApi(notifId);
      setNotifications((prev) => prev.filter((n) => n.id !== notifId));
      if (target && !target.is_read) {
        setUnreadCount((c) => Math.max(0, c - 1));
      }
    },
    [notifications]
  );

  return (
    <WorkspaceContext.Provider
      value={{
        wishlistItems,
        alerts,
        notifications,
        unreadCount,
        workspaceLoading,
        workspaceError,
        refreshWorkspace,
        isWishlisted,
        toggleWishlist,
        removeFromWishlist,
        createPriceAlert,
        updateAlert,
        toggleAlertActive,
        removeAlert,
        evaluateAlertsNow,
        markNotificationRead,
        markAllNotificationsRead,
        deleteNotification,
      }}
    >
      {children}
    </WorkspaceContext.Provider>
  );
}

export function useWorkspace() {
  const ctx = useContext(WorkspaceContext);
  if (!ctx) throw new Error('useWorkspace must be used within WorkspaceProvider');
  return ctx;
}
