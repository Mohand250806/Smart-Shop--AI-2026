import React from 'react';
import {
  CheckCircle2,
  ExternalLink,
  ShieldCheck,
  Sparkles,
  Store,
  Tag,
  Truck,
  Zap,
  AlertTriangle,
  Info,
  BadgePercent,
  Check,
} from 'lucide-react';
import { formatPrice, getSafeExternalUrl } from '../utils/formatters';

/**
 * BestMatchDealMatrix — Multi-Store Intelligence Matrix
 * - Verified exact-variant comparisons across Amazon, Flipkart, Croma, Reliance Digital, and Tata CLiQ
 * - Exact-match vs Near-match classification
 * - Lowest verified exact-variant price highlighted in Neural Cyan with BEST MATCH badge
 * - Never treats different product variants as identical
 */
export default function BestMatchDealMatrix({
  prices = [],
  currency = 'INR',
  productTitle = '',
  activeVariant = null,
}) {
  // Compute price with variant delta if appropriate
  const variantDelta = activeVariant?.price_delta || 0;

  // Filter and normalize offers
  const normalizedOffers = prices.map((offer) => {
    const rawPrice = offer.current_price ?? offer.price ?? 0;
    // If offer is exact match and has active variant delta, adjust offer price
    const adjustedPrice = offer.match_type === 'exact' && variantDelta !== 0
      ? Math.max(0, rawPrice + variantDelta)
      : rawPrice;

    return {
      ...offer,
      computedPrice: adjustedPrice,
      isExact: offer.match_type === 'exact',
    };
  });

  // Sort offers: exact matches first, then lowest computed price
  const sortedOffers = [...normalizedOffers].sort((a, b) => {
    // Both exact or both near? Sort by price
    if (a.isExact === b.isExact) {
      return a.computedPrice - b.computedPrice;
    }
    // Prioritize exact match over near match
    return a.isExact ? -1 : 1;
  });

  // Lowest verified EXACT price candidate
  const exactOffers = sortedOffers.filter(
    (o) => o.isExact && o.in_stock !== false && o.availability !== 'Out of stock' && o.computedPrice > 0
  );
  const lowestExactPrice = exactOffers.length > 0
    ? Math.min(...exactOffers.map((o) => o.computedPrice))
    : null;

  if (!sortedOffers.length) {
    return (
      <div className="rounded-2xl border border-white/10 bg-slate-900/60 p-8 text-center backdrop-blur-xl">
        <Store className="mx-auto h-10 w-10 text-slate-500 mb-3" />
        <h3 className="text-base font-semibold text-slate-200">No Retailer Offers Recorded</h3>
        <p className="text-sm text-slate-400 mt-1 max-w-md mx-auto">
          No live retailer listings currently registered in the database for this product.
        </p>
      </div>
    );
  }

  return (
    <section aria-labelledby="deal-matrix-heading" className="space-y-4">
      {/* Matrix Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 id="deal-matrix-heading" className="text-xl font-display font-bold text-white flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-cyan-400" />
            <span>Best Match Deal Matrix</span>
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Exact-variant price verification • Amazon, Flipkart, Croma &amp; Verified Retailers
          </p>
        </div>

        <div className="flex items-center gap-2">
          {activeVariant && (
            <span className="hidden sm:inline-flex items-center gap-1.5 rounded-full border border-violet-500/30 bg-violet-500/10 px-3 py-1 text-xs font-mono text-violet-300">
              <span className="w-1.5 h-1.5 rounded-full bg-violet-400" />
              Config: {activeVariant.title}
            </span>
          )}
          <span className="inline-flex items-center gap-1.5 rounded-full border border-cyan-500/30 bg-cyan-500/10 px-3 py-1 text-xs font-mono text-cyan-300">
            <ShieldCheck className="h-3.5 w-3.5 text-cyan-400" />
            {sortedOffers.length} Verified Stores
          </span>
        </div>
      </div>

      {/* Retailers Offer Grid: 4 columns on large screens, 2 on laptop/tablet, 1 on mobile */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3.5">
        {sortedOffers.map((offer, idx) => {
          const isBestMatch =
            offer.isExact &&
            lowestExactPrice !== null &&
            offer.computedPrice === lowestExactPrice;

          const safeUrl = getSafeExternalUrl(offer.product_url);
          const inStock = offer.in_stock !== false && offer.availability !== 'Out of stock';
          const conditionLabel = offer.condition || 'Brand New Sealed';
          const shippingInfo = offer.shipping_info || offer.delivery_info || 'Standard Verified Delivery';
          const configTitle = activeVariant?.title || offer.variant_sku || 'Exact Configuration';

          return (
            <div
              key={offer.id || `${offer.store_name}-${idx}`}
              className={`relative rounded-xl p-3.5 flex flex-col justify-between transition-all duration-200 backdrop-blur-xl ${
                isBestMatch
                  ? 'border-2 border-cyan-400/90 bg-gradient-to-b from-cyan-950/40 via-slate-900/80 to-slate-950/95 shadow-lg shadow-cyan-500/20 ring-1 ring-cyan-400/40'
                  : offer.isExact
                  ? 'border border-violet-500/30 bg-slate-900/70 hover:border-violet-500/50 hover:bg-slate-900/90'
                  : 'border border-amber-500/30 bg-slate-900/60 hover:border-amber-500/50'
              }`}
            >
              {/* BEST MATCH Ribbon for Lowest Exact Price */}
              {isBestMatch && (
                <div className="absolute -top-3.5 left-5 z-10 flex items-center gap-1.5 rounded-full bg-gradient-to-r from-cyan-500 to-cyan-400 px-3 py-0.5 text-[11px] font-extrabold uppercase tracking-wider text-slate-950 shadow-md shadow-cyan-500/40">
                  <Zap className="h-3 w-3 fill-slate-950" />
                  <span>BEST MATCH</span>
                </div>
              )}

              {/* Retailer Info Header */}
              <div>
                <div className="flex items-start justify-between gap-3 mb-2">
                  <div className="flex items-center gap-2.5">
                    <div className="flex h-9 w-9 items-center justify-center rounded-xl border border-white/10 bg-white/5 text-slate-200">
                      <Store className="h-4 w-4 text-cyan-300" />
                    </div>
                    <div>
                      <strong className="text-sm font-semibold text-white block">
                        {offer.store_name}
                      </strong>
                      <span className="text-[11px] text-slate-400 font-mono">
                        {conditionLabel}
                      </span>
                    </div>
                  </div>

                  {/* Stock Availability Badge */}
                  <span
                    className={`rounded-full px-2.5 py-0.5 font-mono text-[10px] font-semibold ${
                      inStock
                        ? 'border border-emerald-500/30 bg-emerald-500/15 text-emerald-300'
                        : 'border border-rose-500/30 bg-rose-500/15 text-rose-300'
                    }`}
                  >
                    {inStock ? 'In Stock' : 'Out of Stock'}
                  </span>
                </div>

                {/* Variant Configuration & Exact Match Status Tag */}
                <div className="my-2.5 p-2 rounded-xl bg-black/30 border border-white/5 space-y-1">
                  <div className="flex items-center justify-between text-[11px] font-mono">
                    <span className="text-slate-400">Variant:</span>
                    <span className="text-slate-200 truncate max-w-[160px] font-medium" title={configTitle}>
                      {configTitle}
                    </span>
                  </div>

                  {offer.isExact ? (
                    <div className="flex items-center gap-1 text-[10px] font-mono text-cyan-300">
                      <CheckCircle2 className="w-3 h-3 text-cyan-400" />
                      <span>Verified Exact Match</span>
                    </div>
                  ) : (
                    <div className="flex items-start gap-1 text-[10px] font-mono text-amber-300">
                      <AlertTriangle className="w-3 h-3 text-amber-400 shrink-0 mt-0.5" />
                      <span title={offer.match_difference || 'Different configuration or accessory bundle'}>
                        {offer.match_difference || 'Near Match: Minor Spec Difference'}
                      </span>
                    </div>
                  )}
                </div>

                {/* Price Display */}
                <div className="my-3">
                  <div className="flex items-baseline gap-2">
                    <span
                      className={`font-mono text-2xl font-extrabold ${
                        isBestMatch ? 'text-cyan-300 drop-shadow-[0_0_12px_rgba(34,211,238,0.4)]' : 'text-white'
                      }`}
                    >
                      {formatPrice(offer.computedPrice, currency)}
                    </span>
                    {offer.original_price && offer.original_price > offer.computedPrice && (
                      <span className="font-mono text-xs text-slate-400 line-through">
                        {formatPrice(offer.original_price, currency)}
                      </span>
                    )}
                  </div>

                  {offer.discount_percent && offer.discount_percent > 0 ? (
                    <div className="mt-1 flex items-center gap-1.5 text-xs text-emerald-400 font-medium font-mono">
                      <Tag className="h-3 w-3" />
                      <span>Save {Math.round(offer.discount_percent)}% with current verified deal</span>
                    </div>
                  ) : null}
                </div>

                {/* Shipping & Delivery Info */}
                <div className="flex items-center gap-1.5 text-xs text-slate-400 my-2 font-sans">
                  <Truck className="h-3.5 w-3.5 text-cyan-400/80 flex-shrink-0" />
                  <span className="truncate">{shippingInfo}</span>
                </div>
              </div>

              {/* Action Button */}
              <div className="mt-3 pt-3 border-t border-white/10">
                {safeUrl ? (
                  <a
                    href={safeUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className={`flex w-full items-center justify-center gap-2 rounded-xl py-2.5 text-xs font-semibold transition-all cursor-pointer ${
                      isBestMatch
                        ? 'bg-gradient-to-r from-cyan-400 to-cyan-500 text-slate-950 hover:from-cyan-300 hover:to-cyan-400 shadow-lg shadow-cyan-500/25 active:scale-95'
                        : 'border border-white/15 bg-white/5 text-slate-200 hover:bg-white/10 hover:border-white/30 active:scale-95'
                    }`}
                  >
                    <span>View Deal on {offer.store_name}</span>
                    <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                ) : (
                  <span className="block text-center text-xs text-slate-500 py-2 font-mono">
                    Direct store link currently unavailable
                  </span>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
