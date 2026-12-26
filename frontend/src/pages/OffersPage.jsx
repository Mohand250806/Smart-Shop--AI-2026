import { useCallback, useEffect, useId, useState } from 'react';
import {
  Clock,
  Copy,
  ExternalLink,
  RefreshCw,
  ShieldCheck,
  Tag,
} from 'lucide-react';
import Button from '../components/Button';
import { Spinner } from '../components/Loader';
import { EmptyState, ErrorState } from '../components/StateViews';
import { useToast } from '../context/ToastContext';
import { useDocumentTitle } from '../hooks/useDocumentTitle';
import {
  fetchOfferCategories,
  fetchOffers,
  fetchStores,
  refreshOffersFromProvider,
} from '../services/api';
import { formatDate, formatPrice, getSafeExternalUrl } from '../utils/formatters';

const EVENT_FILTERS = [
  'All',
  'Amazon Great Indian Festival',
  'Flipkart Big Billion Days',
  'Prime Day',
  'Diwali',
  'New Year sales',
];

export default function OffersPage() {
  useDocumentTitle('Smart Offers Hub — SMARTSHOP AI');
  const { addToast } = useToast();

  const catSelectId = useId();
  const retailerSelectId = useId();
  const offerSortId = useId();

  // Offers Hub state
  const [categories, setCategories] = useState([]);
  const [stores, setStores] = useState([]);
  const [selectedEvent, setSelectedEvent] = useState('All');
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [selectedRetailer, setSelectedRetailer] = useState('All');
  const [offerSort, setOfferSort] = useState('discount_desc');
  const [includeExpired, setIncludeExpired] = useState(true);
  const [offers, setOffers] = useState([]);
  const [refreshingOffers, setRefreshingOffers] = useState(false);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([fetchOfferCategories(), fetchStores()])
      .then(([cats, stList]) => {
        setCategories(Array.isArray(cats) ? cats : []);
        setStores(Array.isArray(stList) ? stList : []);
      })
      .catch(() => {});
  }, []);

  const loadHub = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const offersRes = await fetchOffers({
        event_name: selectedEvent === 'All' ? undefined : selectedEvent,
        category: selectedCategory === 'All' ? undefined : selectedCategory,
        retailer: selectedRetailer === 'All' ? undefined : selectedRetailer,
        sort_by: offerSort,
        include_expired: includeExpired ? 'true' : 'false',
      });
      setOffers(Array.isArray(offersRes) ? offersRes : []);
    } catch (err) {
      setError(err.message || 'Unable to load offers from backend.');
    } finally {
      setLoading(false);
    }
  }, [
    selectedEvent,
    selectedCategory,
    selectedRetailer,
    offerSort,
    includeExpired,
  ]);

  useEffect(() => {
    loadHub();
  }, [loadHub]);

  const handleRefreshOffers = async () => {
    setRefreshingOffers(true);
    try {
      const res = await refreshOffersFromProvider();
      addToast(
        res.offers_created > 0
          ? `Added ${res.offers_created} new live offer(s).`
          : res.notice || 'Offer check finished; existing deals preserved.',
        res.status === 'ok' ? 'mint' : 'amber'
      );
      await loadHub();
    } catch (err) {
      addToast(err.message || 'Offer refresh failed.', 'danger');
    } finally {
      setRefreshingOffers(false);
    }
  };

  const copyCoupon = async (code) => {
    try {
      await navigator.clipboard.writeText(code);
      addToast(`Coupon code "${code}" copied (unverified until retailer checkout).`, 'cyan');
    } catch {
      addToast(`Coupon code: ${code}`, 'amber');
    }
  };

  return (
    <div className="container" style={{ paddingBlock: '2rem', display: 'grid', gap: '2.25rem' }}>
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
            <Tag size={13} aria-hidden="true" />
            Smart Offers Hub
          </span>
          <h1>Smart Offers Hub</h1>
          <p className="text-muted">
            Filter offers by category, retailer, and discount %, and inspect coupon verification status across verified stores.
          </p>
        </div>

        <Button variant="cyan" size="sm" loading={refreshingOffers} onClick={handleRefreshOffers}>
          <RefreshCw size={15} aria-hidden="true" />
          Refresh Offers
        </Button>
      </header>

      {/* Offer Filters Bar */}
      <search className="oled-card" style={{ display: 'grid', gap: '1rem' }}>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '0.85rem' }}>
          <div className="field-group">
            <label htmlFor={catSelectId} className="field-label">Offer Category</label>
            <select
              id={catSelectId}
              className="input"
              value={selectedCategory}
              onChange={(e) => setSelectedCategory(e.target.value)}
            >
              <option value="All">All Categories</option>
              {(categories.length > 0
                ? categories.map((c) => c.category)
                : ['Electronics', 'Smartphones', 'Laptops', 'Home Appliances', 'Fashion', 'Books', 'Beauty', 'Furniture', 'Sports', 'Grocery']
              ).map((cat) => (
                <option key={cat} value={cat}>
                  {cat}
                </option>
              ))}
            </select>
          </div>

          <div className="field-group">
            <label htmlFor={retailerSelectId} className="field-label">Retailer</label>
            <select
              id={retailerSelectId}
              className="input"
              value={selectedRetailer}
              onChange={(e) => setSelectedRetailer(e.target.value)}
            >
              <option value="All">All Retailers</option>
              {stores.map((s) => (
                <option key={s.id} value={s.name}>{s.name}</option>
              ))}
            </select>
          </div>

          <div className="field-group">
            <label htmlFor={offerSortId} className="field-label">Sort Offers</label>
            <select
              id={offerSortId}
              className="input"
              value={offerSort}
              onChange={(e) => setOfferSort(e.target.value)}
            >
              <option value="discount_desc">Highest Discount %</option>
              <option value="expiring_soon">Expiring Soonest</option>
              <option value="newest">Recently Verified</option>
            </select>
          </div>

          <div className="field-group" style={{ justifyContent: 'end' }}>
            <label style={{ display: 'inline-flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer', minBlockSize: '2.5rem' }}>
              <input
                type="checkbox"
                checked={includeExpired}
                onChange={(e) => setIncludeExpired(e.target.checked)}
              />
              <span>Show expired offers</span>
            </label>
          </div>
        </div>

        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.45rem' }} role="group" aria-label="Seasonal event filters">
          {EVENT_FILTERS.map((evt) => (
            <Button
              key={evt}
              size="sm"
              variant={selectedEvent === evt ? 'primary' : 'default'}
              onClick={() => setSelectedEvent(evt)}
            >
              {evt}
            </Button>
          ))}
        </div>
      </search>

      {loading && <Spinner label="Loading offers" />}

      {!loading && error && (
        <ErrorState title="Could not fetch offers" message={error} onRetry={loadHub} />
      )}

      {!loading && !error && (
        <>
          <section aria-labelledby="offers-heading" style={{ display: 'grid', gap: '1rem' }}>
            <h2 id="offers-heading">Smart Offers Hub ({offers.length})</h2>
            {offers.length === 0 ? (
              <EmptyState
                icon={Tag}
                title="No offers match these filters"
                description="Reset category, retailer, or seasonal filters to view all recorded promotions."
                actionLabel="Reset Offer Filters"
                onAction={() => {
                  setSelectedEvent('All');
                  setSelectedCategory('All');
                  setSelectedRetailer('All');
                }}
              />
            ) : (
              <div className="product-grid">
                {offers.map((offer) => {
                  const safeUrl = getSafeExternalUrl(offer.offer_url);
                  return (
                    <article
                      key={offer.id}
                      className={`oled-card ${offer.is_expired ? '' : 'oled-card--amber'}`}
                      style={{
                        display: 'grid',
                        gap: '0.75rem',
                        opacity: offer.is_expired ? 0.65 : 1,
                        alignContent: 'space-between',
                      }}
                    >
                      <div style={{ display: 'grid', gap: '0.55rem' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', gap: '0.45rem', flexWrap: 'wrap' }}>
                          <span className="badge badge--amber">{offer.event_name}</span>
                          {offer.is_expired ? (
                            <span className="badge badge--danger">EXPIRED • UNAVAILABLE</span>
                          ) : offer.is_expiring_soon ? (
                            <span className="badge badge--amber">
                              <Clock size={12} aria-hidden="true" />
                              EXPIRING SOON
                            </span>
                          ) : (
                            <span className="badge badge--mint">
                              <ShieldCheck size={12} aria-hidden="true" />
                              {offer.discount_text}
                            </span>
                          )}
                        </div>

                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.4rem' }}>
                          {offer.category && <span className="badge badge--cyan">{offer.category}</span>}
                          {offer.is_reference_seed && <span className="badge">Reference Dataset</span>}
                        </div>

                        <h3 style={{ fontSize: '1.08rem' }}>{offer.title}</h3>
                        {offer.product_name && (
                          <div className="text-mint" style={{ fontSize: '0.84rem', fontWeight: 600 }}>
                            {offer.product_name}
                          </div>
                        )}
                        <p className="text-muted" style={{ fontSize: '0.88rem' }}>{offer.description}</p>

                        {(offer.offer_price || offer.original_price || offer.discount_percent) && (
                          <div style={{ display: 'flex', alignItems: 'baseline', gap: '0.5rem', flexWrap: 'wrap' }}>
                            {offer.offer_price && (
                              <span className="price-primary">{formatPrice(offer.offer_price)}</span>
                            )}
                            {offer.original_price && (
                              <span className="price-strike">{formatPrice(offer.original_price)}</span>
                            )}
                            {offer.discount_percent && (
                              <span className="mono text-mint" style={{ fontSize: '0.82rem' }}>
                                ({offer.discount_percent}% off)
                              </span>
                            )}
                          </div>
                        )}

                        <div className="text-dim mono" style={{ fontSize: '0.76rem', display: 'grid', gap: '0.15rem' }}>
                          <span>
                            Retailer: {offer.retailer_name || offer.store_name || 'Retailer'}
                            {offer.min_spend ? ` • Min ${formatPrice(offer.min_spend)}` : ''}
                          </span>
                          <span>
                            {offer.valid_from ? `Starts ${formatDate(offer.valid_from)} • ` : ''}
                            {offer.valid_until ? `Expires ${formatDate(offer.valid_until)}` : 'No expiry listed'}
                          </span>
                          <span>Verified: {formatDate(offer.last_verified_at)}</span>
                        </div>
                      </div>

                      <footer style={{ display: 'flex', flexWrap: 'wrap', gap: '0.45rem' }}>
                        {offer.coupon_code && (
                          <Button size="sm" variant="cyan" onClick={() => copyCoupon(offer.coupon_code)}>
                            <Copy size={14} aria-hidden="true" />
                            {offer.coupon_code}
                            {!offer.coupon_verified && ' (Unverified)'}
                          </Button>
                        )}
                        {safeUrl && !offer.is_expired && (
                          <a
                            href={safeUrl}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="btn btn--primary btn--sm"
                            style={{ flex: 1 }}
                          >
                            Visit Retailer Offer
                            <ExternalLink size={14} aria-hidden="true" />
                          </a>
                        )}
                      </footer>
                    </article>
                  );
                })}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
