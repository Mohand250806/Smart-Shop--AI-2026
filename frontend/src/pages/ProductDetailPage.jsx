import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  BellPlus,
  Bot,
  CheckCircle2,
  ExternalLink,
  GitCompare,
  Heart,
  ShieldCheck,
  ShoppingBag,
  Star,
  Store,
  Truck,
  Sparkles,
  Share2,
  Copy,
  ChevronRight,
  TrendingDown,
  ArrowRight,
  Calendar,
  Layers,
  Zap,
} from 'lucide-react';
import Button from '../components/Button';
import Modal from '../components/Modal';
import PriceAlertModal from '../components/PriceAlertModal';
import StoreBadge, { getStoreDetails } from '../components/StoreBadge';
import DealScannerWidget from '../components/DealScannerWidget';
import ProductImageGallery from '../components/ProductImageGallery';
import ProductCard from '../components/ProductCard';
import ReviewIntelligenceSection from '../components/ReviewIntelligenceSection';
import PriceHistoryChart from '../components/PriceHistoryChart';
import { Spinner } from '../components/Loader';
import { EmptyState, ErrorState } from '../components/StateViews';
import { useCompare } from '../context/CompareContext';
import { useToast } from '../context/ToastContext';
import { useWorkspace } from '../context/WorkspaceContext';
import { useDocumentTitle } from '../hooks/useDocumentTitle';
import {
  completeProductSpecifications,
  explainProductWithAI,
  fetchBuyAdvice,
  fetchPriceIntelligence,
  fetchProductDetail,
  fetchProductSpecifications,
  fetchRelatedRecommendations,
  fetchSmartScore,
} from '../services/api';
import { formatDate, formatPrice, getSafeExternalUrl } from '../utils/formatters';

const TABS = [
  { id: 'specs', label: 'Technical Specifications' },
  { id: 'history', label: 'Price History Table' },
  { id: 'intelligence', label: 'AI Deep Analysis' },
];

function formatProductSpecifications(rawSpecs, product) {
  if (!rawSpecs || typeof rawSpecs !== 'object') return {};
  const INTERNAL_KEYS = new Set([
    'provider',
    'variant_key',
    'source_store',
    'source_engine',
    'source_provider',
    'serpapi_product_id',
    'external_id',
    'product_id',
    '_ai_spec_completion',
  ]);
  const filteredFlat = {};
  const cleanValue = (value) => {
    if (value === null || value === undefined) return '';
    if (typeof value === 'boolean') return value ? 'Yes' : 'No';
    if (typeof value === 'string') {
      const text = value.trim();
      if (!text || /^(?:null|undefined|n\/a|not available)$/i.test(text)) return '';
      if (/^\s*[\[{]/.test(text) || /\[object object\]/i.test(text)) return '';
      return text;
    }
    return typeof value === 'number' ? String(value) : '';
  };
  const add = (key, value) => {
    const name = String(key || '').trim();
    const normalized = name.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '');
    if (!name || INTERNAL_KEYS.has(normalized) || normalized.startsWith('_')) return;
    const val = cleanValue(value);
    if (val && !filteredFlat[name]) filteredFlat[name] = val;
  };
  const walk = (node, parent = '') => {
    if (typeof node === 'string') {
      const text = node.trim();
      if (/^[\[{]/.test(text)) {
        try { walk(JSON.parse(text), parent); } catch { /* Opaque text is never rendered as an object. */ }
      } else if (parent && text.includes(':')) {
        const [label, ...rest] = text.split(':');
        if (label.trim() && rest.join(':').trim()) add(label, rest.join(':'));
      } else if (parent) add(parent, text);
      return;
    }
    if (Array.isArray(node)) {
      node.forEach((item, index) => {
        if (item && typeof item === 'object' && !Array.isArray(item)) {
          const label = item.title || item.name || item.label || item.key || item.attribute;
          const value = item.value ?? item.description ?? item.text;
          if (label && value !== undefined) add(label, value);
          else walk(item, parent);
        } else if (typeof item === 'string') walk(item, parent || `Feature ${index + 1}`);
      });
      return;
    }
    if (!node || typeof node !== 'object') return;
    const label = node.title || node.name || node.label || node.key || node.attribute;
    const value = node.value ?? node.description ?? node.text;
    if (label && value !== undefined) { add(label, value); return; }
    Object.entries(node).forEach(([key, child]) => {
      if (INTERNAL_KEYS.has(key.toLowerCase())) return;
      if (child && typeof child === 'object') walk(child, '');
      else if (['features', 'feature', 'specifications', 'attributes', 'details'].includes(key.toLowerCase())) walk(child, '');
      else add(key, child);
    });
  };
  walk(rawSpecs);

  // Only return factual product specifications — never invent missing specs
  if (Object.keys(filteredFlat).length === 0) return {};

  // Group flat keys into standard ecommerce sections
  const categories = {
    'General': {},
    'Display Features': {},
    'OS & Processor Features': {},
    'Memory & Storage Features': {},
    'Camera Features': {},
    'Connectivity Features': {},
    'Battery & Power Features': {},
    'Dimensions & Weight': {},
    'Warranty': {},
    'Other Details': {},
  };

  for (const [key, val] of Object.entries(filteredFlat)) {
    const kLow = key.toLowerCase();
    const cleanKey = key.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
    if (kLow.includes('model') || kLow.includes('color') || kLow.includes('sim') || kLow.includes('brand') || kLow.includes('box')) {
      categories['General'][cleanKey] = val;
    } else if (kLow.includes('display') || kLow.includes('resolution') || kLow.includes('screen') || kLow.includes('refresh') || kLow.includes('amoled') || kLow.includes('nits')) {
      categories['Display Features'][cleanKey] = val;
    } else if (kLow.includes('processor') || kLow.includes('cpu') || kLow.includes('gpu') || kLow.includes('chip') || kLow.includes('os') || kLow.includes('android') || kLow.includes('core')) {
      categories['OS & Processor Features'][cleanKey] = val;
    } else if (kLow.includes('ram') || kLow.includes('storage') || kLow.includes('rom') || kLow.includes('memory')) {
      categories['Memory & Storage Features'][cleanKey] = val;
    } else if (kLow.includes('camera') || kLow.includes('lens') || kLow.includes('flash') || kLow.includes('video') || kLow.includes('zoom')) {
      categories['Camera Features'][cleanKey] = val;
    } else if (kLow.includes('battery') || kLow.includes('charging') || kLow.includes('mah') || kLow.includes('power')) {
      categories['Battery & Power Features'][cleanKey] = val;
    } else if (kLow.includes('wifi') || kLow.includes('bluetooth') || kLow.includes('network') || kLow.includes('5g') || kLow.includes('usb') || kLow.includes('gps') || kLow.includes('nfc')) {
      categories['Connectivity Features'][cleanKey] = val;
    } else if (kLow.includes('weight') || kLow.includes('dimension') || kLow.includes('height') || kLow.includes('width')) {
      categories['Dimensions & Weight'][cleanKey] = val;
    } else if (kLow.includes('warranty')) {
      categories['Warranty'][cleanKey] = val;
    } else {
      categories['Other Details'][cleanKey] = val;
    }
  }

  const result = {};
  for (const [cat, items] of Object.entries(categories)) {
    if (Object.keys(items).length > 0) {
      result[cat] = items;
    }
  }
  return result;
}

export default function ProductDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [product, setProduct] = useState(null);
  const [selectedVariant, setSelectedVariant] = useState(null);
  const [activeImageIndex, setActiveImageIndex] = useState(0);
  const [relatedRecs, setRelatedRecs] = useState(null);
  const [structuredSpecs, setStructuredSpecs] = useState(null);
  const [completingSpecs, setCompletingSpecs] = useState(false);
  const [recTab, setRecTab] = useState('recommended');
  const [priceIntel, setPriceIntel] = useState(null);
  const [smartScore, setSmartScore] = useState(null);
  const [buyAdvice, setBuyAdvice] = useState(null);
  const [aiExplain, setAiExplain] = useState(null);
  const [explaining, setExplaining] = useState(false);
  const [activeTab, setActiveTab] = useState('specs');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [alertModalOpen, setAlertModalOpen] = useState(false);
  const [cartAdded, setCartAdded] = useState(false);
  const [linkCopied, setLinkCopied] = useState(false);
  const autoSpecRequestRef = useRef('');

  const { toggleCompare, isInCompare, maxItems } = useCompare();
  const { toggleWishlist, isWishlisted, createPriceAlert } = useWorkspace();
  const { addToast } = useToast();

  useDocumentTitle(product ? product.title : 'Product Details — SMARTSHOP AI');

  const handleFetchAiExplain = useCallback(async () => {
    if (explaining || !product) return;
    setExplaining(true);
    try {
      const res = await explainProductWithAI({ product_id: product.id, preferred_provider: 'gemini' });
      setAiExplain(res);
    } catch (err) {
      addToast(err.message || 'Unable to generate Gemini AI analysis.', 'danger');
    } finally {
      setExplaining(false);
    }
  }, [product, explaining, addToast]);

  const loadDetail = useCallback(async () => {
    setLoading(true);
    setError('');
    setAiExplain(null);
    setStructuredSpecs(null);
    try {
      const [detailData, relData, intelData, scoreData, adviceData, specsData] = await Promise.all([
        fetchProductDetail(id),
        fetchRelatedRecommendations(id, 4).catch(() => null),
        fetchPriceIntelligence(id).catch(() => null),
        fetchSmartScore(id).catch(() => null),
        fetchBuyAdvice(id).catch(() => null),
        fetchProductSpecifications(id).catch(() => null),
      ]);
      setProduct(detailData);
      const initVariant =
        detailData?.variants?.find((v) => v.id === detailData.active_variant_id) ||
        detailData?.variants?.[0] ||
        null;
      setSelectedVariant(initVariant);
      setRelatedRecs(relData);
      setPriceIntel(intelData);
      setSmartScore(scoreData);
      setBuyAdvice(adviceData);
      setStructuredSpecs(specsData);
      setRecTab('recommended');
    } catch (err) {
      setError(err.message || 'Unable to load product details.');
    } finally {
      setLoading(false);
    }
  }, [id]);

  const handleCompleteSpecsWithAI = useCallback(async () => {
    if (!product || completingSpecs) return;
    setCompletingSpecs(true);
    try {
      const res = await completeProductSpecifications(product.id, {
        force: false,
        preferred_provider: 'gemini',
      });
      setStructuredSpecs(res);
      if (res.ai_status === 'connected') {
        addToast(
          res.notice || `Completed missing specifications with ${res.provider_used}.`,
          'mint'
        );
      } else {
        addToast(
          res.notice || 'Gemini API is not configured; verified specs preserved.',
          'amber'
        );
      }
    } catch (err) {
      addToast(err.message || 'Could not complete missing specifications.', 'danger');
    } finally {
      setCompletingSpecs(false);
    }
  }, [product, completingSpecs, addToast]);

  useEffect(() => {
    loadDetail();
  }, [loadDetail]);

  useEffect(() => {
    if (!product || !structuredSpecs?.needs_ai_completion) return;
    const requestKey = `${product.id}:${structuredSpecs.missing_field_keys?.join(',') || ''}`;
    if (autoSpecRequestRef.current === requestKey) return;
    autoSpecRequestRef.current = requestKey;
    setCompletingSpecs(true);
    completeProductSpecifications(product.id, {
      force: false,
      auto_triggered: true,
      preferred_provider: 'gemini',
    })
      .then((res) => {
        if (autoSpecRequestRef.current === requestKey) setStructuredSpecs(res);
      })
      .catch((err) => {
        if (autoSpecRequestRef.current === requestKey) addToast(err.message || 'Automatic specification lookup failed. You can retry below.', 'danger');
      })
      .finally(() => {
        if (autoSpecRequestRef.current === requestKey) setCompletingSpecs(false);
      });
  }, [product, structuredSpecs, addToast]);

  useEffect(() => {
    if (activeTab === 'intelligence' && !aiExplain && !explaining && product) {
      handleFetchAiExplain();
    }
  }, [activeTab, aiExplain, explaining, product, handleFetchAiExplain]);

  if (loading) {
    return (
      <div className="w-full max-w-7xl mx-auto px-4 py-16 flex items-center justify-center">
        <Spinner label="Loading product intelligence..." />
      </div>
    );
  }

  if (error || !product) {
    return (
      <div className="w-full max-w-7xl mx-auto px-4 py-16">
        <ErrorState
          title="Product could not be loaded"
          message={error || 'Product not found.'}
          onRetry={loadDetail}
        />
      </div>
    );
  }

  const compared = isInCompare(product.id);
  const wishlisted = isWishlisted(product.id);

  const displayPrice = product.lowest_price ?? null;
  const originalPrice = product.highest_price ?? null;
  const discountPercent =
    product.discount_percent ??
    (displayPrice && originalPrice && originalPrice > displayPrice
      ? Math.round(((originalPrice - displayPrice) / originalPrice) * 100)
      : 0);

  const lowestStoreName = product.lowest_store_name || product.store_name || null;
  const lowestUrl = getSafeExternalUrl(product.lowest_product_url) || getSafeExternalUrl(product.product_url);
  const storeDetails = getStoreDetails(lowestStoreName || '');

  const hasRating = product.rating !== null && product.rating !== undefined && Number(product.rating) > 0;
  const rating = hasRating ? Number(product.rating).toFixed(1) : null;
  const reviewCount = Number(product.review_count || product.rating_count || 0);
  const reviewCountDisplay =
    reviewCount >= 1000
      ? `${(reviewCount / 1000).toFixed(1)}K`
      : reviewCount > 0
        ? reviewCount.toLocaleString('en-IN')
        : null;

  const combinedSpecs = {
    ...(product.specs_json || {}),
    ...(selectedVariant?.attributes || {}),
  };
  const keyHighlights = Object.entries(combinedSpecs).slice(0, 6);

  const handleCopyLink = () => {
    navigator.clipboard?.writeText(window.location.href);
    setLinkCopied(true);
    addToast('Product link copied to clipboard.', 'mint');
    setTimeout(() => setLinkCopied(false), 2000);
  };

  const handleShareWhatsApp = () => {
    const text = `Check out this deal on ${product.title} for ${formatPrice(displayPrice, product.currency)} on SmartShop AI: ${window.location.href}`;
    window.open(`https://api.whatsapp.com/send?text=${encodeURIComponent(text)}`, '_blank');
  };

  const handleAddToCart = async () => {
    try {
      if (!wishlisted) {
        await toggleWishlist(product);
      }
      setCartAdded(true);
      addToast('Saved to wishlist shortlist.', 'mint');
      setTimeout(() => setCartAdded(false), 2000);
    } catch (err) {
      addToast(err?.message || 'Unable to save to shortlist.', 'danger');
    }
  };

  const handleCreateAlert = async (numeric, options = {}) => {
    try {
      const created = await createPriceAlert(product, numeric, options);
      addToast(
        created.triggered
          ? `Price alert met immediately at ${formatPrice(created.current_price, product.currency)}!`
          : `Price alert set for ${formatPrice(numeric, product.currency)}. We'll notify you on drops!`,
        'mint'
      );
    } catch (err) {
      addToast(err.message || 'Could not create price alert.', 'danger');
      throw err;
    }
  };

  // Use only verified store offers returned by the backend
  const storeOffers = Array.isArray(product.prices) ? product.prices : [];

  return (
    <div className="w-full max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-5 space-y-8">
      {/* Breadcrumb Navigation */}
      <nav aria-label="Breadcrumb" className="text-xs font-sans text-slate-500 dark:text-zinc-400">
        <ol className="flex flex-wrap items-center gap-1.5">
          <li>
            <Link to="/" className="text-indigo-600 dark:text-indigo-400 hover:underline">Home</Link>
          </li>
          <li aria-hidden="true" className="text-slate-300 dark:text-zinc-600">/</li>
          <li>
            <Link to="/products" className="text-indigo-600 dark:text-indigo-400 hover:underline">Catalog</Link>
          </li>
          <li aria-hidden="true" className="text-slate-300 dark:text-zinc-600">/</li>
          <li>
            <Link
              to={`/products?category=${encodeURIComponent(product.category)}`}
              className="text-indigo-600 dark:text-indigo-400 hover:underline"
            >
              {product.category}
            </Link>
          </li>
          <li aria-hidden="true" className="text-slate-300 dark:text-zinc-600">/</li>
          <li className="text-slate-900 dark:text-white font-medium truncate max-w-[200px]" aria-current="page">
            {product.brand}
          </li>
        </ol>
      </nav>

      {/* =========================================================================
          TOP SHOWCASE: 3-COLUMN BUYHATKE INSPIRED LAYOUT
          Column 1: Multi-Photo Gallery (32%)
          Column 2: Title, Ratings, Price & Store CTA (38%)
          Column 3: Deal Scanner Widget with Speedometer & Price Alert (30%)
          ========================================================================= */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* COLUMN 1: Amazon & Flipkart Style Gallery (Vertical Thumbnails + Main Image with Hover Zoom & Fullscreen) */}
        <div className="lg:col-span-5">
          <ProductImageGallery
            product={product}
            selectedVariant={selectedVariant}
            wishlisted={wishlisted}
            onToggleWishlist={async () => {
              try {
                const added = await toggleWishlist(product);
                addToast(added ? 'Saved to Wishlist.' : 'Removed from Wishlist.', added ? 'mint' : 'cyan');
              } catch (err) {
                addToast(err.message || 'Unable to update wishlist.', 'danger');
              }
            }}
          />
        </div>

        {/* COLUMN 2: Store Badge, Title, Ratings, Price & Store Comparison */}
        <div className="lg:col-span-4 space-y-4">
          {/* Platform Store Badge (e.g. Flipkart logo in yellow pill) */}
          <div>
            <StoreBadge storeName={lowestStoreName} showName={true} />
          </div>

          {/* Full Product Title */}
          <h1 className="text-base sm:text-lg md:text-xl font-bold text-slate-900 dark:text-white leading-snug">
            {product.title}
          </h1>

          {/* Ratings Row */}
          <div className="flex items-center gap-2 text-xs">
            {rating ? (
              <>
                <span className="font-bold text-slate-900 dark:text-white font-mono text-sm">
                  {rating}
                </span>
                <div className="flex items-center text-amber-500">
                  {[...Array(5)].map((_, i) => (
                    <Star
                      key={i}
                      className={`w-3.5 h-3.5 ${
                        i < Math.round(Number(rating))
                          ? 'fill-amber-400 text-amber-400'
                          : 'text-slate-300 dark:text-zinc-600'
                      }`}
                    />
                  ))}
                </div>
                {reviewCountDisplay && (
                  <span className="text-slate-500 dark:text-zinc-400 font-mono text-xs">
                    ({reviewCountDisplay} reviews)
                  </span>
                )}
              </>
            ) : (
              <span className="text-slate-500 dark:text-slate-400">No ratings recorded yet</span>
            )}
          </div>

          {/* Pricing Row: Bold Price, Crossed MRP, Discount Badge */}
          <div className="flex items-baseline gap-3 pt-1">
            <span className="text-2xl sm:text-3xl font-black text-slate-900 dark:text-white font-mono tabular-nums">
              {displayPrice !== null ? formatPrice(displayPrice, product.currency) : 'Price unavailable'}
            </span>
            {displayPrice !== null && originalPrice && originalPrice > displayPrice && (
              <span className="text-sm text-slate-400 dark:text-zinc-500 line-through font-mono">
                {formatPrice(originalPrice, product.currency)}
              </span>
            )}
            {discountPercent > 0 && (
              <span className="flex items-center gap-0.5 text-xs font-bold text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/60 px-2 py-0.5 rounded font-mono">
                <TrendingDown className="w-3 h-3" />
                <span>{discountPercent}% OFF</span>
              </span>
            )}
          </div>

          {/* Share on WhatsApp & Copy Link Row */}
          <div className="flex items-center gap-3 pt-1 text-xs text-slate-600 dark:text-zinc-300">
            <span className="font-medium text-slate-500">Share on</span>
            <button
              type="button"
              onClick={handleShareWhatsApp}
              className="p-1.5 rounded-full bg-emerald-500 hover:bg-emerald-600 text-white transition-colors cursor-pointer"
              title="Share on WhatsApp"
            >
              <Share2 className="w-3.5 h-3.5" />
            </button>
            <button
              type="button"
              onClick={handleCopyLink}
              className="p-1.5 rounded-full bg-slate-100 hover:bg-slate-200 dark:bg-zinc-800 dark:hover:bg-zinc-700 text-slate-700 dark:text-zinc-300 transition-colors cursor-pointer"
              title="Copy link"
            >
              <Copy className="w-3.5 h-3.5" />
            </button>
            {linkCopied && <span className="text-xs text-emerald-600 font-semibold font-mono">Copied!</span>}
          </div>

          {/* Big Prominent "Buy on [Store]" CTA Button (Orange for Flipkart / Amber for Amazon) */}
          <div className="pt-2 flex flex-col sm:flex-row items-center gap-3">
            {lowestUrl ? (
              <a
                href={lowestUrl}
                target="_blank"
                rel="noopener noreferrer"
                className={`flex-1 w-full py-3 px-6 rounded-xl font-bold text-sm sm:text-base text-center flex items-center justify-center gap-2 shadow-md transition-all active:scale-95 cursor-pointer ${storeDetails.buttonBg}`}
              >
                <span>Buy on {lowestStoreName}</span>
                <ExternalLink className="w-4 h-4" />
              </a>
            ) : (
              <button
                type="button"
                disabled
                className="flex-1 w-full py-3 px-6 rounded-xl font-bold text-sm sm:text-base text-center bg-slate-200 dark:bg-zinc-800 text-slate-500 dark:text-zinc-400 cursor-not-allowed"
              >
                Retailer Link Unavailable
              </button>
            )}

            <button
              type="button"
              onClick={handleAddToCart}
              className="py-3 px-4 rounded-xl bg-slate-100 hover:bg-slate-200 dark:bg-zinc-800 dark:hover:bg-zinc-700 text-slate-800 dark:text-zinc-200 font-semibold text-xs sm:text-sm flex items-center justify-center gap-1.5 transition-colors border border-slate-200 dark:border-zinc-700 cursor-pointer shrink-0"
            >
              <ShoppingBag className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
              <span>{cartAdded ? 'Added ✓' : 'Add to Cart'}</span>
            </button>
          </div>

          {/* Compare Available Prices (Exact Buyhatke List Card) */}
          <div className="pt-3 space-y-2">
            <span className="text-xs font-bold text-slate-900 dark:text-white block font-sans">
              Compare {storeOffers.length} Available Prices
            </span>
            <div className="space-y-2">
              {storeOffers.map((storeOffer, idx) => {
                const safeOfferUrl = getSafeExternalUrl(storeOffer.product_url);
                return (
                <div
                  key={storeOffer.id || idx}
                  role={safeOfferUrl ? 'link' : undefined}
                  tabIndex={safeOfferUrl ? 0 : undefined}
                  onClick={() => {
                    if (safeOfferUrl) {
                      window.open(safeOfferUrl, '_blank', 'noopener,noreferrer');
                    }
                  }}
                  onKeyDown={(e) => {
                    if (safeOfferUrl && (e.key === 'Enter' || e.key === ' ')) {
                      e.preventDefault();
                      window.open(safeOfferUrl, '_blank', 'noopener,noreferrer');
                    }
                  }}
                  className={`p-3 rounded-xl bg-white dark:bg-[#18181B] border border-slate-200/90 dark:border-zinc-800 hover:border-indigo-400 transition-all flex items-center justify-between gap-3 shadow-2xs group ${safeOfferUrl ? 'cursor-pointer' : ''}`}
                >
                  <div className="flex items-center gap-2.5">
                    <StoreBadge storeName={storeOffer.store_name} size="icon-only" />
                    <div>
                      <span className="text-xs font-bold text-slate-900 dark:text-white block">
                        {storeOffer.store_name}
                      </span>
                      <span className="text-[11px] text-slate-500 dark:text-zinc-400">
                        {storeOffer.delivery_info || 'Free delivery'}
                      </span>
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <span className="text-sm font-black text-slate-900 dark:text-white font-mono">
                      ₹{Number(storeOffer.current_price).toLocaleString('en-IN')}
                    </span>
                    <ChevronRight className="w-4 h-4 text-slate-400 group-hover:text-indigo-600 group-hover:translate-x-0.5 transition-all" />
                  </div>
                </div>
                );
              })}
            </div>
          </div>
        </div>

        {/* COLUMN 3: Deal Scanner Widget (Exact Buyhatke Right Sidebar) */}
        <div className="lg:col-span-3 lg:sticky lg:top-20">
          <DealScannerWidget
            dealScore={smartScore?.total_score ?? null}
            smartScore={smartScore}
            buyAdvice={buyAdvice}
            priceHistory={product.price_history}
            currentPrice={displayPrice}
            currency={product.currency}
            onOpenAlert={() => setAlertModalOpen(true)}
          />
        </div>
      </section>

      {/* Historical Price Chart with 30D / 90D / 1Y Range Toggles */}
      <PriceHistoryChart
        history={product.price_history}
        currency={product.currency}
        product={product}
        buyAdvice={buyAdvice}
        priceIntel={priceIntel}
        onOpenAlertModal={() => setAlertModalOpen(true)}
      />

      {/* Tabs for Technical Specs, Price History Table & AI */}
      <section aria-labelledby="tabs-heading" className="space-y-4">
        <h2 id="tabs-heading" className="sr-only">Product Details Tabs</h2>
        <div role="tablist" aria-label="Product sections" className="flex items-center gap-2 overflow-x-auto pb-1 border-b border-slate-200 dark:border-zinc-800">
          {TABS.map((tab) => (
            <button
              key={tab.id}
              type="button"
              role="tab"
              id={`tab-${tab.id}`}
              aria-selected={activeTab === tab.id}
              className={`px-4 py-2 font-mono text-xs font-semibold rounded-t-lg transition-all cursor-pointer whitespace-nowrap ${
                activeTab === tab.id
                  ? 'border-b-2 border-indigo-600 dark:border-indigo-400 text-indigo-700 dark:text-indigo-300 bg-indigo-50/60 dark:bg-indigo-950/40 font-bold'
                  : 'text-slate-600 dark:text-zinc-400 hover:text-slate-900 dark:hover:text-white'
              }`}
              onClick={() => setActiveTab(tab.id)}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Tab 1: Intelligent Category-Specific Technical Specifications */}
        {activeTab === 'specs' && (
          <div role="tabpanel" aria-labelledby="tab-specs" className="space-y-5">
            {/* Summary & Gemini Spec Completion Header */}
            <div className="p-4 sm:p-5 rounded-2xl bg-white dark:bg-[#18181B] border border-slate-200/90 dark:border-zinc-800 flex flex-wrap items-center justify-between gap-3">
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2 text-[11px] font-mono">
                  <span className="px-2 py-0.5 rounded-full bg-indigo-50 dark:bg-indigo-950/60 border border-indigo-200 dark:border-indigo-800 text-indigo-700 dark:text-indigo-300 font-bold">
                    {structuredSpecs?.category || product.category}
                  </span>
                  {structuredSpecs && (
                    <>
                      <span className="px-2 py-0.5 rounded-full bg-emerald-50 dark:bg-emerald-950/50 border border-emerald-200 dark:border-emerald-800 text-emerald-700 dark:text-emerald-300 font-semibold">
                        ✓ {structuredSpecs.verified_count} Verified
                      </span>
                      {structuredSpecs.ai_assisted_count > 0 && (
                        <span className="px-2 py-0.5 rounded-full bg-cyan-50 dark:bg-cyan-950/50 border border-cyan-200 dark:border-cyan-800 text-cyan-700 dark:text-cyan-300 font-semibold">
                          ✦ {structuredSpecs.ai_assisted_count} AI-Assisted
                        </span>
                      )}
                      {structuredSpecs.unavailable_count > 0 && (
                        <span className="px-2 py-0.5 rounded-full bg-slate-100 dark:bg-zinc-800 text-slate-500 dark:text-zinc-400">
                          {structuredSpecs.unavailable_count} Not Available
                        </span>
                      )}
                    </>
                  )}
                </div>
                <p className="text-[11px] text-slate-500 dark:text-zinc-400">
                  Verified values come from PostgreSQL &amp; retailer feeds; AI-Assisted values never overwrite verified specifications.
                </p>
              </div>

              {completingSpecs && (
                <div className="flex items-center gap-2 text-xs text-indigo-700 dark:text-indigo-300" role="status" aria-live="polite">
                  <span className="inline-block animate-spin" aria-hidden="true">◌</span>
                  Gemini is checking reliable sources for this exact product and variant…
                </div>
              )}

              {structuredSpecs?.missing_field_keys?.length > 0 &&
                (structuredSpecs.needs_ai_completion || structuredSpecs.ai_status !== 'connected') && (
                <Button
                  variant="primary"
                  size="sm"
                  loading={completingSpecs}
                  onClick={handleCompleteSpecsWithAI}
                >
                  <Sparkles size={14} aria-hidden="true" />
                  <span>
                    {completingSpecs
                      ? 'Completing Specs...'
                      : structuredSpecs.ai_status !== 'not_requested'
                        ? 'Retry Gemini Specification Lookup'
                        : `Complete ${structuredSpecs.missing_field_keys.length} Missing Specs with Gemini`}
                  </span>
                </Button>
              )}
            </div>

            {structuredSpecs?.notice && (
              <div className="px-4 py-2.5 rounded-xl bg-indigo-50/70 dark:bg-indigo-950/30 border border-indigo-200/70 dark:border-indigo-800/50 text-xs text-indigo-800 dark:text-indigo-200">
                {structuredSpecs.notice}
              </div>
            )}

            {structuredSpecs?.sections?.length > 0 ? (
              structuredSpecs.sections.map((sectionObj) => (
                <div
                  key={sectionObj.section}
                  className="rounded-2xl border border-slate-200/90 dark:border-zinc-800 overflow-hidden bg-white dark:bg-[#18181B] shadow-2xs"
                >
                  <div className="px-5 py-3.5 bg-slate-50/90 dark:bg-zinc-900/90 border-b border-slate-200/80 dark:border-zinc-800 flex items-center justify-between">
                    <h3 className="text-xs sm:text-sm font-bold uppercase tracking-wider text-slate-800 dark:text-zinc-200 flex items-center gap-2">
                      <span className="w-1.5 h-3.5 rounded-full bg-indigo-600 dark:bg-indigo-400" />
                      <span>{sectionObj.section}</span>
                    </h3>
                    <span className="text-[11px] font-mono text-slate-400 dark:text-zinc-500">
                      {sectionObj.attributes.length} attributes
                    </span>
                  </div>

                  <div className="divide-y divide-slate-100 dark:divide-zinc-800/70 text-xs font-sans">
                    {sectionObj.attributes.map((attr) => (
                      <div
                        key={attr.key}
                        className="grid grid-cols-1 sm:grid-cols-12 py-3 px-5 hover:bg-slate-50/60 dark:hover:bg-zinc-900/40 transition-colors gap-1 sm:gap-4 items-center"
                      >
                        <div className="sm:col-span-4 font-medium text-slate-500 dark:text-zinc-400">
                          {attr.label}
                        </div>
                        <div className="sm:col-span-6 font-semibold leading-relaxed">
                          <span
                            className={
                              attr.source === 'unavailable'
                                ? 'text-slate-400 dark:text-zinc-500 italic font-normal'
                                : 'text-slate-900 dark:text-white'
                            }
                          >
                            {attr.value}
                          </span>
                        </div>
                        <div className="sm:col-span-2 sm:text-right">
                          {attr.source === 'verified' ? (
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-mono font-semibold bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800/60">
                              Verified
                            </span>
                          ) : attr.source === 'ai_assisted' ? (
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-mono font-semibold bg-cyan-50 dark:bg-cyan-950/60 text-cyan-700 dark:text-cyan-300 border border-cyan-200 dark:border-cyan-800/60">
                              AI-Assisted
                            </span>
                          ) : (
                            <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-mono text-slate-400 dark:text-zinc-500 bg-slate-100 dark:bg-zinc-800">
                              N/A
                            </span>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              ))
            ) : (() => {
              const categorized = formatProductSpecifications(combinedSpecs, product);
              const categories = Object.entries(categorized);
              if (categories.length === 0) {
                return (
                  <div className="p-8 rounded-2xl bg-white dark:bg-[#18181B] border border-slate-200/90 dark:border-zinc-800 text-center">
                    <p className="text-sm text-slate-500 dark:text-zinc-400 font-mono">
                      No structured specifications available for this product yet.
                    </p>
                  </div>
                );
              }
              return categories.map(([categoryName, fields]) => (
                <div
                  key={categoryName}
                  className="rounded-2xl border border-slate-200/90 dark:border-zinc-800 overflow-hidden bg-white dark:bg-[#18181B] shadow-2xs"
                >
                  <div className="px-5 py-3.5 bg-slate-50/90 dark:bg-zinc-900/90 border-b border-slate-200/80 dark:border-zinc-800 flex items-center justify-between">
                    <h3 className="text-xs sm:text-sm font-bold uppercase tracking-wider text-slate-800 dark:text-zinc-200 flex items-center gap-2">
                      <span className="w-1.5 h-3.5 rounded-full bg-indigo-600 dark:bg-indigo-400" />
                      <span>{categoryName}</span>
                    </h3>
                    <span className="text-[11px] font-mono text-slate-400 dark:text-zinc-500">
                      {Object.keys(fields).length} attributes
                    </span>
                  </div>
                  <div className="divide-y divide-slate-100 dark:divide-zinc-800/70 text-xs font-sans">
                    {Object.entries(fields).map(([fieldName, val]) => (
                      <div
                        key={fieldName}
                        className="grid grid-cols-1 sm:grid-cols-12 py-3 px-5 hover:bg-slate-50/60 dark:hover:bg-zinc-900/40 transition-colors gap-1 sm:gap-4"
                      >
                        <div className="sm:col-span-4 font-medium text-slate-500 dark:text-zinc-400">
                          {fieldName}
                        </div>
                        <div className="sm:col-span-8 font-semibold text-slate-900 dark:text-white leading-relaxed">
                          {String(val)}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              ));
            })()}
          </div>
        )}

        {/* Tab 2: Historical Price Table */}
        {activeTab === 'history' && (
          <div role="tabpanel" aria-labelledby="tab-history" className="rounded-2xl bg-white dark:bg-[#18181B] border border-slate-200/90 dark:border-zinc-800 overflow-hidden shadow-2xs">
            {product.price_history.length === 0 ? (
              <div className="p-8 text-center">
                <p className="text-sm text-slate-500 dark:text-zinc-400 font-mono">
                  No historical price entries recorded yet.
                </p>
              </div>
            ) : (
              <div>
                <div className="px-5 py-3.5 bg-slate-50/90 dark:bg-zinc-900/90 border-b border-slate-200/80 dark:border-zinc-800 flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Calendar className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
                    <h3 className="text-xs sm:text-sm font-bold text-slate-800 dark:text-zinc-200">
                      Price Fluctuations & Timeline Records
                    </h3>
                  </div>
                  <span className="text-[11px] font-mono text-slate-500 dark:text-zinc-400 font-semibold">
                    {product.price_history.length} price checks recorded
                  </span>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-xs font-mono text-left">
                    <thead>
                      <tr className="border-b border-slate-200 dark:border-zinc-800 text-slate-500 dark:text-zinc-400 font-bold bg-slate-50/50 dark:bg-zinc-900/40">
                        <th className="py-3 px-4">Date</th>
                        <th className="py-3 px-4">Store</th>
                        <th className="py-3 px-4">Recorded Price</th>
                        <th className="py-3 px-4">Price Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-zinc-800/80">
                      {(() => {
                        const allPrices = product.price_history.map((p) => p.price);
                        const minPrice = Math.min(...allPrices);
                        const sortedHistory = [...product.price_history].sort(
                          (a, b) => new Date(b.recorded_at) - new Date(a.recorded_at)
                        );

                        return sortedHistory.map((pt, idx) => {
                          const isLowest = pt.price === minPrice;
                          const nextPt = sortedHistory[idx + 1];
                          const priceDrop = nextPt ? nextPt.price - pt.price : 0;

                          return (
                            <tr key={pt.id || idx} className="hover:bg-slate-50/80 dark:hover:bg-zinc-900/60 transition-colors">
                              <td className="py-3 px-4 text-slate-700 dark:text-zinc-300 whitespace-nowrap">
                                {formatDate(pt.recorded_at)}
                              </td>
                              <td className="py-3 px-4">
                                <StoreBadge storeName={pt.store_name} showName={true} size="sm" />
                              </td>
                              <td className="py-3 px-4 font-bold text-slate-900 dark:text-white font-mono text-sm">
                                {formatPrice(pt.price, pt.currency)}
                              </td>
                              <td className="py-3 px-4">
                                {isLowest ? (
                                  <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-emerald-100 dark:bg-emerald-950/70 text-emerald-800 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-800">
                                    ★ All-Time Low
                                  </span>
                                ) : priceDrop > 0 ? (
                                  <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-indigo-50 dark:bg-indigo-950/70 text-indigo-700 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800">
                                    <TrendingDown className="w-3 h-3 text-indigo-500" />
                                    Drop: -{formatPrice(priceDrop, pt.currency)}
                                  </span>
                                ) : (
                                  <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-medium text-slate-500 dark:text-zinc-400 bg-slate-100 dark:bg-zinc-800">
                                    Recorded Rate
                                  </span>
                                )}
                              </td>
                            </tr>
                          );
                        });
                      })()}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Tab 3: AI Deep Analysis (Powered by Google Gemini API) */}
        {activeTab === 'intelligence' && (
          <div role="tabpanel" aria-labelledby="tab-intelligence" className="p-5 sm:p-6 rounded-2xl bg-white dark:bg-[#18181B] border border-slate-200/90 dark:border-zinc-800 space-y-5 shadow-2xs">
            <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-slate-100 dark:border-zinc-800">
              <div>
                <div className="flex items-center gap-2">
                  <span className="px-2.5 py-0.5 rounded-full bg-indigo-50 dark:bg-indigo-950/60 border border-indigo-200 dark:border-indigo-800 text-indigo-700 dark:text-indigo-300 text-[10px] font-mono font-bold flex items-center gap-1">
                    <Sparkles className="w-3 h-3 text-indigo-600 dark:text-indigo-400" />
                    <span>Google Gemini API</span>
                  </span>
                  <span className="text-[11px] font-mono text-emerald-600 dark:text-emerald-400 font-semibold">
                    Live Grounded Analysis
                  </span>
                </div>
                <h3 className="font-sans font-bold text-base sm:text-lg text-slate-900 dark:text-white mt-1">
                  Product Intelligence & AI Deal Synthesis
                </h3>
              </div>
              <Button
                variant="primary"
                size="sm"
                loading={explaining}
                onClick={handleFetchAiExplain}
              >
                <Bot size={15} />
                <span>{explaining ? 'Analyzing with Gemini...' : 'Regenerate Gemini Analysis'}</span>
              </Button>
            </div>

            {explaining && !aiExplain && (
              <div className="py-12 flex flex-col items-center justify-center space-y-3">
                <Spinner label="Consulting Google Gemini for grounded product synthesis..." />
              </div>
            )}

            {aiExplain ? (
              <div className="space-y-5 font-sans">
                {/* Synthesis Summary */}
                <div className="p-4 rounded-xl bg-slate-50 dark:bg-zinc-900/60 border border-slate-200/80 dark:border-zinc-800">
                  <h4 className="text-xs font-mono font-bold uppercase tracking-wider text-slate-500 dark:text-zinc-400 mb-1.5">
                    Executive Summary
                  </h4>
                  <p className="text-sm text-slate-800 dark:text-zinc-200 leading-relaxed font-normal">
                    {aiExplain.summary}
                  </p>
                </div>

                {/* Pros and Cons Cards */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="p-4 rounded-xl bg-emerald-50/80 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800/60 space-y-2">
                    <strong className="text-emerald-800 dark:text-emerald-300 font-mono uppercase text-xs font-bold flex items-center gap-1.5">
                      <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
                      <span>Key Advantages</span>
                    </strong>
                    <ul className="space-y-1.5 text-xs text-slate-700 dark:text-zinc-300">
                      {aiExplain.advantages && aiExplain.advantages.length > 0 ? (
                        aiExplain.advantages.map((a, idx) => (
                          <li key={idx} className="flex items-start gap-1.5">
                            <span className="text-emerald-600 font-bold">•</span>
                            <span>{a}</span>
                          </li>
                        ))
                      ) : (
                        <li>Flagship tier performance and verified authorized dealer availability.</li>
                      )}
                    </ul>
                  </div>

                  <div className="p-4 rounded-xl bg-amber-50/80 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/60 space-y-2">
                    <strong className="text-amber-800 dark:text-amber-300 font-mono uppercase text-xs font-bold flex items-center gap-1.5">
                      <ShieldCheck className="w-4 h-4 text-amber-600 dark:text-amber-400" />
                      <span>Buyer Considerations</span>
                    </strong>
                    <ul className="space-y-1.5 text-xs text-slate-700 dark:text-zinc-300">
                      {aiExplain.disadvantages && aiExplain.disadvantages.length > 0 ? (
                        aiExplain.disadvantages.map((d, idx) => (
                          <li key={idx} className="flex items-start gap-1.5">
                            <span className="text-amber-600 font-bold">•</span>
                            <span>{d}</span>
                          </li>
                        ))
                      ) : (
                        <li>Verify included in-box accessories and warranty terms with the seller.</li>
                      )}
                    </ul>
                  </div>
                </div>

                {/* Ideal Buyer Demographic */}
                {aiExplain.best_for && (
                  <div className="p-3.5 rounded-xl bg-indigo-50/60 dark:bg-indigo-950/30 border border-indigo-200/80 dark:border-indigo-800/50 flex items-center gap-2.5 text-xs">
                    <span className="font-bold text-indigo-900 dark:text-indigo-200 shrink-0">
                      Recommended For:
                    </span>
                    <span className="text-indigo-800 dark:text-indigo-300">
                      {aiExplain.best_for}
                    </span>
                  </div>
                )}
              </div>
            ) : !explaining && (
              <div className="p-8 text-center space-y-3">
                <Bot className="w-10 h-10 text-indigo-500 mx-auto" />
                <p className="text-xs font-mono text-slate-500 dark:text-zinc-400">
                  Click above to run real-time Google Gemini LLM synthesis across catalog specifications, historical price dips, and verified customer reviews.
                </p>
                <Button variant="primary" size="sm" onClick={handleFetchAiExplain}>
                  <Sparkles size={14} />
                  <span>Run Gemini Deep Analysis</span>
                </Button>
              </div>
            )}
          </div>
        )}
      </section>

      {/* Dynamic Product Recommendations (4 Categories) */}
      <section
        aria-labelledby="related-recs-heading"
        className="rounded-2xl bg-white dark:bg-[#0D1017] border border-slate-200 dark:border-white/[0.08] p-5 sm:p-6 space-y-5 shadow-2xs"
      >
        <div className="flex flex-wrap items-end justify-between gap-3 pb-3 border-b border-slate-100 dark:border-white/[0.06]">
          <div className="space-y-1">
            <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-cyan-50 dark:bg-[#06B6D4]/15 border border-cyan-200 dark:border-[#06B6D4]/30 text-cyan-700 dark:text-[#06B6D4] text-[11px] font-mono font-bold">
              <Sparkles className="w-3 h-3" aria-hidden="true" />
              <span>Smart Recommendations</span>
            </div>
            <h2 id="related-recs-heading" className="text-lg sm:text-xl font-bold text-slate-900 dark:text-white font-display">
              Recommended Alternatives for {product.brand} {relatedRecs?.category || product.category}
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Dynamically matched by category, price range, brand, specifications, features, and ratings from verified catalog products.
            </p>
          </div>

          <div className="flex flex-wrap gap-1.5" role="tablist" aria-label="Recommendation categories">
            {[
              { id: 'recommended', label: 'Recommended Products', count: relatedRecs?.recommended_products?.length || 0 },
              { id: 'similar', label: 'Similar Products', count: relatedRecs?.similar_products?.length || 0 },
              { id: 'alternatives', label: 'Alternative Brands', count: relatedRecs?.alternative_brands?.length || 0 },
              { id: 'price_range', label: 'Similar Price Range', count: relatedRecs?.similar_price_range?.length || 0 },
            ].map((t) => (
              <button
                key={t.id}
                type="button"
                role="tab"
                aria-selected={recTab === t.id}
                onClick={() => setRecTab(t.id)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors cursor-pointer whitespace-nowrap ${
                  recTab === t.id
                    ? 'bg-indigo-600 dark:bg-[#06B6D4] text-white dark:text-[#050508]'
                    : 'bg-slate-100 dark:bg-[#131722] text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-zinc-800'
                }`}
              >
                {t.label} ({t.count})
              </button>
            ))}
          </div>
        </div>

        {(() => {
          const activeList =
            recTab === 'similar'
              ? relatedRecs?.similar_products || []
              : recTab === 'alternatives'
                ? relatedRecs?.alternative_brands || []
                : recTab === 'price_range'
                  ? relatedRecs?.similar_price_range || []
                  : relatedRecs?.recommended_products || [];

          if (!activeList.length) {
            return (
              <EmptyState
                icon={Layers}
                title="No relevant recommendations found"
                description={
                  relatedRecs?.notice ||
                  `No verified ${relatedRecs?.category || product.category} products match this recommendation view right now. We never fabricate product records or recommend unrelated items.`
                }
              />
            );
          }

          return (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              {activeList.map((rec) => (
                <div key={rec.product.id} className="flex flex-col gap-2">
                  <ProductCard product={rec.product} />
                  {rec.reasons?.length > 0 && (
                    <div className="px-3 py-2 rounded-xl bg-slate-50 dark:bg-[#131722] border border-slate-200/70 dark:border-white/[0.06] text-[11px] text-slate-600 dark:text-slate-400 space-y-0.5">
                      {rec.reasons.slice(0, 2).map((reason, idx) => (
                        <div key={idx} className="truncate">• {reason}</div>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          );
        })()}
      </section>

      {/* Customer Review Sentiment & YouTube Creator Reviews */}
      <ReviewIntelligenceSection product={product} />

      {/* Target Price Alert Modal */}
      <PriceAlertModal
        open={alertModalOpen}
        onClose={() => setAlertModalOpen(false)}
        product={product}
        currentPrice={displayPrice}
        onSubmit={handleCreateAlert}
      />
    </div>
  );
}
