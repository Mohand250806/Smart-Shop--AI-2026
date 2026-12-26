import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Award, BellPlus, GitCompare, Heart, Trash2 } from 'lucide-react';
import Button from '../components/Button';
import Modal from '../components/Modal';
import { Spinner } from '../components/Loader';
import { PriceTrendBadge } from '../components/SmartScoreCard';
import { EmptyState, ErrorState } from '../components/StateViews';
import { useCompare } from '../context/CompareContext';
import { useToast } from '../context/ToastContext';
import { useWorkspace } from '../context/WorkspaceContext';
import { useDocumentTitle } from '../hooks/useDocumentTitle';
import { formatDate, formatPrice } from '../utils/formatters';

export default function WishlistPage() {
  useDocumentTitle('Wishlist');
  const navigate = useNavigate();
  const {
    wishlistItems,
    workspaceLoading,
    workspaceError,
    refreshWorkspace,
    removeFromWishlist,
    createPriceAlert,
  } = useWorkspace();
  const { toggleCompare, isInCompare, maxItems } = useCompare();
  const { addToast } = useToast();

  const [alertTargetProduct, setAlertTargetProduct] = useState(null);
  const [targetPriceInput, setTargetPriceInput] = useState('');
  const [savingAlert, setSavingAlert] = useState(false);

  const openAlertModal = (item) => {
    setAlertTargetProduct(item.product);
    setTargetPriceInput(
      item.current_lowest_price ? String(Math.round(item.current_lowest_price * 0.92)) : ''
    );
  };

  const handleSaveAlert = async (e) => {
    e.preventDefault();
    const numeric = Number(targetPriceInput);
    if (!numeric || numeric <= 0) {
      addToast('Enter a positive target price.', 'amber');
      return;
    }
    setSavingAlert(true);
    try {
      const created = await createPriceAlert(alertTargetProduct, numeric);
      addToast(
        created.triggered
          ? `Target met immediately at ${formatPrice(created.current_price, created.currency)}!`
          : `Price alert created for ${alertTargetProduct.title}.`,
        'mint'
      );
      setAlertTargetProduct(null);
    } catch (err) {
      addToast(err.message || 'Unable to create alert.', 'danger');
    } finally {
      setSavingAlert(false);
    }
  };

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
          <span className="badge badge--mint" style={{ marginBlockEnd: '0.5rem' }}>
            PostgreSQL Persistent Wishlist
          </span>
          <h1>Saved Wishlist</h1>
          <p className="text-muted">
            Monitor live lowest retailer prices, historical averages, Smart Shopping Scores, and track price drops.
          </p>
        </div>
        <Link to="/products" className="btn btn--cyan btn--sm">
          Discover More Products
        </Link>
      </header>

      {workspaceLoading && wishlistItems.length === 0 ? (
        <Spinner label="Loading saved wishlist" />
      ) : workspaceError && wishlistItems.length === 0 ? (
        <ErrorState title="Could not load wishlist" message={workspaceError} onRetry={refreshWorkspace} />
      ) : wishlistItems.length === 0 ? (
        <EmptyState
          icon={Heart}
          title="Your wishlist is empty"
          description="Tap the heart icon on any product card to save items in PostgreSQL and monitor price drops."
          actionLabel="Browse Products"
          onAction={() => navigate('/products')}
        />
      ) : (
        <div className="product-grid">
          {wishlistItems.map((item) => {
            const compared = isInCompare(item.product_id);
            return (
              <article
                key={item.id}
                className="oled-card"
                style={{ display: 'grid', gap: '0.85rem', alignContent: 'space-between' }}
              >
                <div style={{ display: 'grid', gap: '0.7rem' }}>
                  <div
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      gap: '0.5rem',
                      flexWrap: 'wrap',
                    }}
                  >
                    <span className="badge badge--cyan">{item.product.category}</span>
                    {item.smart_score !== null && item.smart_score !== undefined && (
                      <span className="badge badge--mint">
                        <Award size={12} aria-hidden="true" />
                        Score {Math.round(item.smart_score)}/100
                      </span>
                    )}
                  </div>

                  <Link
                    to={`/products/${item.product_id}`}
                    className="product-title"
                    style={{ color: 'var(--text-primary)' }}
                  >
                    {item.product.title}
                  </Link>

                  <div style={{ display: 'grid', gap: '0.25rem' }}>
                    <div className="price-primary">
                      {formatPrice(item.current_lowest_price, item.currency)}
                    </div>
                    <div className="text-dim" style={{ fontSize: '0.84rem' }}>
                      Lowest at {item.lowest_store_name || 'No active store offer'}
                    </div>
                  </div>

                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.45rem', alignItems: 'center' }}>
                    <PriceTrendBadge trend={item.price_trend} />
                    <span className="mono text-dim" style={{ fontSize: '0.75rem' }}>
                      Saved {formatDate(item.created_at)}
                    </span>
                  </div>

                  {(item.historical_min_price !== null || item.historical_avg_price !== null) && (
                    <div
                      style={{
                        display: 'grid',
                        gridTemplateColumns: '1fr 1fr',
                        gap: '0.5rem',
                        padding: '0.6rem',
                        borderRadius: 'var(--radius-md)',
                        background: 'var(--bg-elevated)',
                        border: '1px solid var(--border-subtle)',
                        fontSize: '0.78rem',
                      }}
                    >
                      <div>
                        <span className="text-dim">Hist Min:</span>{' '}
                        <strong className="mono text-mint">
                          {formatPrice(item.historical_min_price, item.currency)}
                        </strong>
                      </div>
                      <div>
                        <span className="text-dim">Hist Avg:</span>{' '}
                        <strong className="mono text-cyan">
                          {formatPrice(item.historical_avg_price, item.currency)}
                        </strong>
                      </div>
                    </div>
                  )}
                </div>

                <footer style={{ display: 'flex', flexWrap: 'wrap', gap: '0.45rem' }}>
                  <Link to={`/products/${item.product_id}`} className="btn btn--primary btn--sm" style={{ flex: 1 }}>
                    View Details
                  </Link>
                  <Button
                    size="sm"
                    variant="amber"
                    onClick={() => openAlertModal(item)}
                    aria-label={`Track price for ${item.product.title}`}
                  >
                    <BellPlus size={14} aria-hidden="true" />
                    Track
                  </Button>
                  <Button
                    size="sm"
                    variant={compared ? 'cyan' : 'default'}
                    onClick={() => {
                      const st = toggleCompare(item.product_id);
                      if (st === 'limit') addToast(`Max ${maxItems} items in Compare.`, 'amber');
                      else addToast(st === 'added' ? 'Added to Compare.' : 'Removed from Compare.', 'cyan');
                    }}
                    aria-label={`Compare ${item.product.title}`}
                  >
                    <GitCompare size={14} aria-hidden="true" />
                  </Button>
                  <Button
                    size="sm"
                    variant="danger"
                    onClick={async () => {
                      try {
                        await removeFromWishlist(item.id);
                        addToast('Removed from wishlist.', 'cyan');
                      } catch (err) {
                        addToast(err.message || 'Could not remove item.', 'danger');
                      }
                    }}
                    aria-label={`Remove ${item.product.title} from wishlist`}
                  >
                    <Trash2 size={14} aria-hidden="true" />
                  </Button>
                </footer>
              </article>
            );
          })}
        </div>
      )}

      <Modal
        open={Boolean(alertTargetProduct)}
        onClose={() => setAlertTargetProduct(null)}
        title="Track Product Price from Wishlist"
      >
        {alertTargetProduct && (
          <form onSubmit={handleSaveAlert} style={{ display: 'grid', gap: '1rem' }}>
            <p className="text-muted">
              Alert me when <strong>{alertTargetProduct.title}</strong> drops at or below:
            </p>
            <div className="field-group">
              <label htmlFor="wishlist-alert-price" className="field-label">
                Target Price ({alertTargetProduct.currency || 'INR'})
              </label>
              <input
                id="wishlist-alert-price"
                name="target_price"
                type="number"
                min="1"
                required
                className="input"
                value={targetPriceInput}
                onChange={(e) => setTargetPriceInput(e.target.value)}
              />
            </div>
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.6rem' }}>
              <Button onClick={() => setAlertTargetProduct(null)}>Cancel</Button>
              <Button type="submit" variant="primary" loading={savingAlert}>
                Save Price Alert
              </Button>
            </div>
          </form>
        )}
      </Modal>
    </div>
  );
}
