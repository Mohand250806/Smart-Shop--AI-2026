import { useEffect, useId, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  BellRing,
  Edit3,
  PauseCircle,
  PlayCircle,
  Plus,
  RefreshCw,
  Trash2,
  TrendingDown,
} from 'lucide-react';
import Button from '../components/Button';
import Modal from '../components/Modal';
import { Spinner } from '../components/Loader';
import { EmptyState, ErrorState } from '../components/StateViews';
import { useToast } from '../context/ToastContext';
import { useWorkspace } from '../context/WorkspaceContext';
import { useDocumentTitle } from '../hooks/useDocumentTitle';
import { fetchProductDetail, fetchSchedulerStatus, searchProducts } from '../services/api';
import { formatDate, formatPrice, formatShortDate } from '../utils/formatters';

export default function PriceTrackerPage() {
  useDocumentTitle('Price Tracking & Alerts');
  const productSelectId = useId();
  const storeSelectId = useId();
  const targetInputId = useId();
  const pctInputId = useId();
  const [searchParams] = useSearchParams();
  const queryProductId = searchParams.get('product_id');

  const {
    alerts,
    notifications,
    workspaceLoading,
    workspaceError,
    refreshWorkspace,
    createPriceAlert,
    updateAlert,
    toggleAlertActive,
    removeAlert,
    evaluateAlertsNow,
  } = useWorkspace();
  const { addToast } = useToast();

  const [catalog, setCatalog] = useState([]);
  const [selectedId, setSelectedId] = useState('');
  const [selectedStoreId, setSelectedStoreId] = useState('');
  const [selectedDetail, setSelectedDetail] = useState(null);
  const [targetInput, setTargetInput] = useState('');
  const [dropPctInput, setDropPctInput] = useState('');
  const [creating, setCreating] = useState(false);
  const [evaluating, setEvaluating] = useState(false);
  const [schedulerInfo, setSchedulerInfo] = useState(null);

  const [editingAlert, setEditingAlert] = useState(null);
  const [editTargetValue, setEditTargetValue] = useState('');
  const [savingEdit, setSavingEdit] = useState(false);

  useEffect(() => {
    searchProducts({ page: 1, page_size: 25 })
      .then((res) => {
        const items = res.items || [];
        setCatalog(items);
        if (queryProductId) {
          setSelectedId(String(queryProductId));
        } else if (items.length > 0) {
          setSelectedId(String(items[0].id));
        }
      })
      .catch(() => {
        setCatalog([]);
        if (queryProductId) setSelectedId(String(queryProductId));
      });

    fetchSchedulerStatus().then(setSchedulerInfo).catch(() => setSchedulerInfo(null));
  }, [queryProductId]);

  useEffect(() => {
    if (!selectedId) {
      setSelectedDetail(null);
      return;
    }
    setSelectedStoreId('');
    fetchProductDetail(selectedId)
      .then((detail) => {
        setSelectedDetail(detail);
        if (detail.lowest_price) {
          setTargetInput(String(Math.round(detail.lowest_price * 0.92)));
        }
      })
      .catch(() => setSelectedDetail(null));
  }, [selectedId]);

  const handleCreateAlert = async (e) => {
    e.preventDefault();
    if (!selectedDetail) return;
    const num = Number(targetInput);
    if (!num || num <= 0) {
      addToast('Enter a valid positive target price.', 'amber');
      return;
    }
    setCreating(true);
    try {
      const created = await createPriceAlert(selectedDetail, num, {
        storeId: selectedStoreId ? Number(selectedStoreId) : null,
        targetDropPercent: dropPctInput ? Number(dropPctInput) : null,
      });
      setDropPctInput('');
      addToast(
        created.triggered
          ? 'Target met immediately! Notification created in PostgreSQL.'
          : `Monitoring ${selectedDetail.title} below ${formatPrice(num, created.currency)}.`,
        created.triggered ? 'mint' : 'cyan'
      );
    } catch (err) {
      addToast(err.message || 'Unable to create price alert.', 'danger');
    } finally {
      setCreating(false);
    }
  };

  const handleEvaluateAll = async () => {
    setEvaluating(true);
    try {
      const res = await evaluateAlertsNow();
      addToast(
        res.notifications_created > 0
          ? `Evaluated ${res.evaluated_count} alert(s); ${res.notifications_created} notification(s) fired.`
          : `Evaluated ${res.evaluated_count} active alert(s); no new triggers.`,
        'cyan'
      );
    } catch (err) {
      addToast(err.message || 'Evaluation failed.', 'danger');
    } finally {
      setEvaluating(false);
    }
  };

  const handleSaveEdit = async (e) => {
    e.preventDefault();
    const num = Number(editTargetValue);
    if (!num || num <= 0 || !editingAlert) {
      addToast('Enter a valid positive target price.', 'amber');
      return;
    }
    setSavingEdit(true);
    try {
      await updateAlert(editingAlert.id, { target_price: num });
      addToast('Alert target updated.', 'mint');
      setEditingAlert(null);
    } catch (err) {
      addToast(err.message || 'Could not update alert.', 'danger');
    } finally {
      setSavingEdit(false);
    }
  };

  const chartPoints = (selectedDetail?.price_history || []).map((pt) => ({
    date: formatShortDate(pt.recorded_at),
    price: pt.price,
  }));

  const activeAlerts = alerts.filter((a) => !a.triggered);
  const triggeredAlerts = alerts.filter((a) => a.triggered);
  const alertHistoryNotifs = notifications.filter(
    (n) => n.notification_type === 'Price Drop' || n.notification_type === 'Price Target Reached'
  );

  return (
    <div className="container" style={{ paddingBlock: '2rem', display: 'grid', gap: '1.75rem' }}>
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
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.45rem', marginBlockEnd: '0.5rem' }}>
            <span className="badge badge--cyan">PostgreSQL Price Alerts</span>
            {schedulerInfo && (
              <span className={`badge ${schedulerInfo.running ? 'badge--mint' : 'badge--amber'}`}>
                Scheduler: {schedulerInfo.running ? 'Active' : 'Manual / Disabled'}
              </span>
            )}
          </div>
          <h1>Price Tracking & Alert Monitor</h1>
          <p className="text-muted">
            Monitor lowest store or retailer-specific prices with persistent target triggers and drop notifications.
          </p>
        </div>

        <Button variant="cyan" size="sm" loading={evaluating} onClick={handleEvaluateAll}>
          <RefreshCw size={15} aria-hidden="true" />
          Evaluate Alerts Now
        </Button>
      </header>

      {/* Tracker Setup & Live Price History Chart */}
      <section
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))',
          gap: '1.25rem',
        }}
      >
        <form
          onSubmit={handleCreateAlert}
          aria-labelledby="create-alert-heading"
          className="oled-card oled-card--mint"
          style={{ display: 'grid', gap: '0.95rem', alignContent: 'start' }}
        >
          <h2 id="create-alert-heading">Create New Price Alert</h2>

          <div className="field-group">
            <label htmlFor={productSelectId} className="field-label">
              Catalog Product
            </label>
            <select
              id={productSelectId}
              name="product_id"
              className="input"
              value={selectedId}
              onChange={(e) => setSelectedId(e.target.value)}
            >
              {catalog.length > 0 ? (
                catalog.map((p) => (
                  <option key={p.id} value={String(p.id)}>
                    {p.title.slice(0, 42)} — {formatPrice(p.lowest_price, p.currency)}
                  </option>
                ))
              ) : (
                <option value="">No catalog products loaded</option>
              )}
            </select>
          </div>

          <div className="field-group">
            <label htmlFor={storeSelectId} className="field-label">
              Monitored Retailer
            </label>
            <select
              id={storeSelectId}
              name="store_id"
              className="input"
              value={selectedStoreId}
              onChange={(e) => setSelectedStoreId(e.target.value)}
            >
              <option value="">Lowest Available Price (Any Store)</option>
              {(selectedDetail?.prices || []).map((offer) => (
                <option key={offer.store_id} value={String(offer.store_id)}>
                  {offer.store_name} ({formatPrice(offer.current_price, offer.currency)})
                </option>
              ))}
            </select>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem' }}>
            <div className="field-group">
              <label htmlFor={targetInputId} className="field-label">
                Target Price (INR)
              </label>
              <input
                id={targetInputId}
                name="target_price"
                type="number"
                min="1"
                required
                className="input"
                value={targetInput}
                onChange={(e) => setTargetInput(e.target.value)}
              />
            </div>

            <div className="field-group">
              <label htmlFor={pctInputId} className="field-label">
                Min Drop % (Optional)
              </label>
              <input
                id={pctInputId}
                name="target_drop_percent"
                type="number"
                min="1"
                max="95"
                step="0.5"
                placeholder="e.g. 10"
                className="input"
                value={dropPctInput}
                onChange={(e) => setDropPctInput(e.target.value)}
              />
            </div>
          </div>

          <Button type="submit" variant="primary" loading={creating} disabled={!selectedDetail}>
            <Plus size={16} aria-hidden="true" />
            Create Price Alert
          </Button>
        </form>

        <figure className="oled-card" style={{ margin: 0, display: 'grid', gap: '0.85rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
            <figcaption style={{ fontSize: '1.15rem', fontWeight: 700 }}>
              {selectedDetail ? selectedDetail.title : 'Price Trend Preview'}
            </figcaption>
            {selectedDetail?.lowest_price && (
              <span className="badge badge--mint">
                Now: {formatPrice(selectedDetail.lowest_price, selectedDetail.currency)}
              </span>
            )}
          </div>

          {chartPoints.length === 0 ? (
            <p className="text-muted">Select a product with recorded price history to visualize trends.</p>
          ) : (
            <div style={{ inlineSize: '100%', blockSize: '230px' }}>
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chartPoints} margin={{ top: 8, right: 12, left: 4, bottom: 0 }}>
                  <defs>
                    <linearGradient id="trackerCyanFill" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#00e5ff" stopOpacity={0.35} />
                      <stop offset="95%" stopColor="#00e5ff" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid stroke="rgba(255,255,255,0.08)" strokeDasharray="3 3" />
                  <XAxis dataKey="date" stroke="#7f8ca0" fontSize={12} />
                  <YAxis stroke="#7f8ca0" fontSize={12} tickFormatter={(v) => `₹${Math.round(v / 1000)}k`} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0e121a',
                      border: '1px solid rgba(0,229,255,0.45)',
                      borderRadius: '0.65rem',
                    }}
                    formatter={(value) => [formatPrice(value, 'INR'), 'Price']}
                  />
                  <Area type="monotone" dataKey="price" stroke="#00e5ff" strokeWidth={2.5} fill="url(#trackerCyanFill)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
        </figure>
      </section>

      {workspaceLoading && alerts.length === 0 ? (
        <Spinner label="Loading price alerts" />
      ) : workspaceError && alerts.length === 0 ? (
        <ErrorState title="Unable to load alerts" message={workspaceError} onRetry={refreshWorkspace} />
      ) : (
        <>
          {/* Active & Paused Alerts */}
          <section aria-labelledby="active-alerts-heading" style={{ display: 'grid', gap: '1rem' }}>
            <h2 id="active-alerts-heading">Active & Paused Alerts ({activeAlerts.length})</h2>
            {activeAlerts.length === 0 ? (
              <EmptyState
                icon={TrendingDown}
                title="No pending monitoring alerts"
                description="Create an alert above or visit any product card to monitor target price drops."
              />
            ) : (
              <div style={{ display: 'grid', gap: '0.75rem' }}>
                {activeAlerts.map((alert) => (
                  <article
                    key={alert.id}
                    className="oled-card"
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
                        <BellRing size={16} color={alert.is_active ? '#ffb020' : '#7f8ca0'} aria-hidden="true" />
                        <Link to={`/products/${alert.product_id}`} style={{ fontWeight: 700 }}>
                          {alert.product_title}
                        </Link>
                        <span className={`badge ${alert.is_active ? 'badge--amber' : ''}`}>
                          {alert.is_active ? 'MONITORING' : 'PAUSED'}
                        </span>
                        <span className="badge badge--cyan">
                          {alert.store_name || 'Lowest Across Stores'}
                        </span>
                      </div>
                      <div className="text-muted" style={{ fontSize: '0.86rem' }}>
                        Target: <span className="mono text-mint">{formatPrice(alert.target_price, alert.currency)}</span>
                        {alert.target_drop_percent ? ` (or -${alert.target_drop_percent}%)` : ''} • Current:{' '}
                        <span className="mono">
                          {alert.current_price !== null
                            ? formatPrice(alert.current_price, alert.currency)
                            : 'Price unavailable'}
                        </span>
                        {alert.last_evaluated_at && ` • Checked ${formatDate(alert.last_evaluated_at)}`}
                      </div>
                    </div>

                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.45rem' }}>
                      <Button
                        size="sm"
                        onClick={() => {
                          setEditingAlert(alert);
                          setEditTargetValue(String(alert.target_price));
                        }}
                      >
                        <Edit3 size={14} aria-hidden="true" />
                        Edit Target
                      </Button>
                      <Button
                        size="sm"
                        onClick={async () => {
                          try {
                            await toggleAlertActive(alert.id);
                          } catch (err) {
                            addToast(err.message || 'Update failed.', 'danger');
                          }
                        }}
                      >
                        {alert.is_active ? (
                          <PauseCircle size={15} aria-hidden="true" />
                        ) : (
                          <PlayCircle size={15} aria-hidden="true" />
                        )}
                        {alert.is_active ? 'Pause' : 'Resume'}
                      </Button>
                      <Button
                        size="sm"
                        variant="danger"
                        onClick={async () => {
                          await removeAlert(alert.id);
                          addToast('Alert deleted.', 'cyan');
                        }}
                        aria-label={`Delete alert for ${alert.product_title}`}
                      >
                        <Trash2 size={15} aria-hidden="true" />
                      </Button>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>

          {/* Triggered Alert History */}
          {triggeredAlerts.length > 0 && (
            <section aria-labelledby="triggered-alerts-heading" style={{ display: 'grid', gap: '1rem' }}>
              <h2 id="triggered-alerts-heading">Triggered Alerts ({triggeredAlerts.length})</h2>
              <div style={{ display: 'grid', gap: '0.75rem' }}>
                {triggeredAlerts.map((alert) => (
                  <article
                    key={alert.id}
                    className="oled-card oled-card--mint"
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
                        <BellRing size={16} color="#00ffa3" aria-hidden="true" />
                        <Link to={`/products/${alert.product_id}`} style={{ fontWeight: 700 }}>
                          {alert.product_title}
                        </Link>
                        <span className="badge badge--mint">TARGET MET ({alert.trigger_count}x)</span>
                      </div>
                      <div className="text-muted" style={{ fontSize: '0.86rem' }}>
                        Triggered at{' '}
                        <span className="mono text-mint">
                          {formatPrice(alert.last_triggered_price ?? alert.current_price, alert.currency)}
                        </span>{' '}
                        (target {formatPrice(alert.target_price, alert.currency)}) on {formatDate(alert.triggered_at)}
                      </div>
                    </div>

                    <div style={{ display: 'flex', gap: '0.45rem' }}>
                      <Button
                        size="sm"
                        onClick={() => {
                          setEditingAlert(alert);
                          setEditTargetValue(String(Math.max(1, Math.round((alert.current_price || alert.target_price) * 0.92))));
                        }}
                      >
                        Set Lower Target
                      </Button>
                      <Button
                        size="sm"
                        variant="danger"
                        onClick={async () => {
                          await removeAlert(alert.id);
                          addToast('Alert removed.', 'cyan');
                        }}
                        aria-label={`Remove triggered alert for ${alert.product_title}`}
                      >
                        <Trash2 size={15} aria-hidden="true" />
                      </Button>
                    </div>
                  </article>
                ))}
              </div>
            </section>
          )}

          {/* Previous Alert Notifications */}
          {alertHistoryNotifs.length > 0 && (
            <section aria-labelledby="prev-notifs-heading" style={{ display: 'grid', gap: '0.85rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem' }}>
                <h2 id="prev-notifs-heading">Previous Price-Alert Notifications</h2>
                <Link to="/notifications" className="btn btn--cyan btn--sm">
                  View All Notifications
                </Link>
              </div>
              <div style={{ display: 'grid', gap: '0.6rem' }}>
                {alertHistoryNotifs.slice(0, 5).map((n) => (
                  <div key={n.id} className="oled-card" style={{ padding: '0.85rem 1rem', display: 'flex', justifyContent: 'space-between', gap: '0.75rem', flexWrap: 'wrap' }}>
                    <div>
                      <strong>{n.title}</strong>
                      <p className="text-muted" style={{ fontSize: '0.86rem' }}>{n.message}</p>
                    </div>
                    <span className="mono text-dim" style={{ fontSize: '0.76rem' }}>{formatDate(n.created_at)}</span>
                  </div>
                ))}
              </div>
            </section>
          )}
        </>
      )}

      <Modal open={Boolean(editingAlert)} onClose={() => setEditingAlert(null)} title="Edit Alert Target Price">
        {editingAlert && (
          <form onSubmit={handleSaveEdit} style={{ display: 'grid', gap: '1rem' }}>
            <p className="text-muted">
              Update target price for <strong>{editingAlert.product_title}</strong>:
            </p>
            <div className="field-group">
              <label htmlFor="edit-alert-price" className="field-label">
                New Target Price ({editingAlert.currency})
              </label>
              <input
                id="edit-alert-price"
                name="target_price"
                type="number"
                min="1"
                required
                className="input"
                value={editTargetValue}
                onChange={(e) => setEditTargetValue(e.target.value)}
              />
            </div>
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.6rem' }}>
              <Button onClick={() => setEditingAlert(null)}>Cancel</Button>
              <Button type="submit" variant="primary" loading={savingEdit}>
                Save Target
              </Button>
            </div>
          </form>
        )}
      </Modal>
    </div>
  );
}
