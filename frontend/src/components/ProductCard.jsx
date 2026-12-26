import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Heart,
  Scale,
  Bell,
  Star,
  ExternalLink,
  Headphones,
  Laptop,
  Package,
  Smartphone,
  Tv,
  Watch,
} from 'lucide-react';
import { useCompare } from '../context/CompareContext';
import { useWorkspace } from '../context/WorkspaceContext';
import { useToast } from '../context/ToastContext';
import { formatPrice, getSafeExternalUrl } from '../utils/formatters';
import StoreBadge from './StoreBadge';

export default function ProductCard({
  product,
  onSelectProduct,
  onToggleWishlist,
  onOpenPriceAlert,
  onToggleCompare,
}) {
  const navigate = useNavigate();
  const compareContext = useCompare();
  const workspaceContext = useWorkspace();
  const toastContext = useToast();

  const [imageError, setImageError] = useState(false);

  if (!product) return null;

  const productId = product.id || product.product_id;
  const productName = product.title || product.product_name || product.name || 'Product';
  const brandName = product.brand || '';
  const currency = product.currency || 'INR';

  const rawPrice = product.lowest_price ?? product.price ?? null;
  const hasPrice = rawPrice !== null && rawPrice !== undefined && Number(rawPrice) > 0;
  const price = hasPrice ? Number(rawPrice) : null;

  const rawOriginal = product.highest_price ?? product.mrp ?? product.originalPrice ?? null;
  const originalPrice =
    rawOriginal !== null && rawOriginal !== undefined && Number(rawOriginal) > 0
      ? Number(rawOriginal)
      : null;

  const rawDiscount =
    product.discount_percent ??
    product.discount_percentage ??
    product.discountPercent ??
    (price && originalPrice && originalPrice > price
      ? Math.round(((originalPrice - price) / originalPrice) * 100)
      : 0);
  const discountPercent = rawDiscount > 0 ? Math.round(Number(rawDiscount)) : 0;

  const hasRating = product.rating !== null && product.rating !== undefined && Number(product.rating) > 0;
  const rating = hasRating ? Number(product.rating).toFixed(1) : null;
  const rawReviewCount = Number(product.review_count || product.rating_count || product.reviewCount || 0);
  const reviewCountDisplay =
    rawReviewCount >= 1000
      ? `${(rawReviewCount / 1000).toFixed(1)}K`
      : rawReviewCount > 0
        ? rawReviewCount.toLocaleString('en-IN')
        : null;

  const lowestStoreName =
    product.lowest_store_name || product.store_name || product.stores?.[0]?.store || null;
  const lowestStoreUrl = getSafeExternalUrl(
    product.lowest_product_url || product.product_url || product.stores?.[0]?.url
  );

  const isInWishlist = workspaceContext?.isWishlisted
    ? workspaceContext.isWishlisted(productId)
    : false;

  const isCompared = compareContext?.isInCompare
    ? compareContext.isInCompare(productId)
    : false;

  const handleCardClick = () => {
    if (onSelectProduct) {
      onSelectProduct(productId);
    } else {
      navigate(`/products/${productId}`);
    }
  };

  const handleWishlistToggle = async (e) => {
    e.stopPropagation();
    if (onToggleWishlist) {
      onToggleWishlist(product);
    } else if (workspaceContext?.toggleWishlist) {
      try {
        const added = await workspaceContext.toggleWishlist(product);
        toastContext?.addToast?.(
          added
            ? `Saved "${productName.slice(0, 32)}" to wishlist.`
            : `Removed "${productName.slice(0, 32)}" from wishlist.`,
          added ? 'mint' : 'cyan'
        );
      } catch (err) {
        toastContext?.addToast?.(err?.message || 'Unable to update wishlist.', 'danger');
      }
    }
  };

  const handleCompareToggle = (e) => {
    e.stopPropagation();
    if (onToggleCompare) {
      onToggleCompare(product);
    } else if (compareContext?.toggleCompare) {
      const status = compareContext.toggleCompare(productId);
      if (status === 'limit') {
        toastContext?.addToast?.('You can compare up to 4 products at once.', 'amber');
      } else {
        toastContext?.addToast?.(
          status === 'added' ? 'Added to side-by-side comparison.' : 'Removed from comparison.',
          'cyan'
        );
      }
    }
  };

  const handleAlertClick = (e) => {
    e.stopPropagation();
    if (onOpenPriceAlert) {
      onOpenPriceAlert(product);
    } else {
      navigate(`/price-tracker?product_id=${productId}`);
    }
  };

  const handleBuyClick = (e) => {
    e.stopPropagation();
    if (lowestStoreUrl) {
      window.open(lowestStoreUrl, '_blank', 'noopener,noreferrer');
    } else {
      navigate(`/products/${productId}`);
    }
  };

  return (
    <article
      onClick={handleCardClick}
      className="group relative flex flex-col justify-between rounded-2xl bg-white dark:bg-[#0D1017] border border-slate-200 dark:border-white/[0.08] hover:border-[#06B6D4]/45 hover:shadow-[0_0_22px_rgba(6,182,212,0.12)] transition-all duration-200 overflow-hidden cursor-pointer p-3.5"
    >
      {/* Product Image Area */}
      <div className="relative h-44 sm:h-48 w-full flex items-center justify-center p-2.5 rounded-xl bg-slate-50 dark:bg-[#131722] border border-slate-100 dark:border-white/[0.05] overflow-hidden">
        {!imageError && (product.image_url || product.image || product.thumbnail) ? (
          <img
            src={product.image_url || product.image || product.thumbnail}
            alt={productName}
            loading="lazy"
            className="max-h-full max-w-full object-contain group-hover:scale-105 transition-transform duration-200"
            onError={() => setImageError(true)}
          />
        ) : (
          <div className="flex flex-col items-center justify-center p-4 text-center">
            <div className="w-12 h-12 rounded-2xl bg-slate-200/70 dark:bg-[#0D1017] border border-slate-300/60 dark:border-white/[0.08] flex items-center justify-center mb-2 text-indigo-600 dark:text-[#06B6D4] shadow-[0_0_16px_rgba(6,182,212,0.12)]">
              {(() => {
                const textHint = `${product.category || ''} ${productName}`.toLowerCase();
                if (textHint.includes('headphone') || textHint.includes('earbud') || textHint.includes('audio')) {
                  return <Headphones className="w-6 h-6" aria-hidden="true" />;
                }
                if (textHint.includes('laptop') || textHint.includes('macbook') || textHint.includes('notebook')) {
                  return <Laptop className="w-6 h-6" aria-hidden="true" />;
                }
                if (textHint.includes('phone') || textHint.includes('mobile') || textHint.includes('5g')) {
                  return <Smartphone className="w-6 h-6" aria-hidden="true" />;
                }
                if (textHint.includes('tv') || textHint.includes('television') || textHint.includes('monitor')) {
                  return <Tv className="w-6 h-6" aria-hidden="true" />;
                }
                if (textHint.includes('watch')) {
                  return <Watch className="w-6 h-6" aria-hidden="true" />;
                }
                return <Package className="w-6 h-6" aria-hidden="true" />;
              })()}
            </div>
            <span className="text-[11px] font-medium text-slate-600 dark:text-slate-400">
              {brandName || product.category || 'Catalog Item'}
            </span>
          </div>
        )}

        {/* Quick Actions (Wishlist, Compare, Price Alert) */}
        <div className="absolute top-2 right-2 flex items-center gap-1 opacity-95 sm:opacity-0 group-hover:opacity-100 transition-opacity">
          <button
            type="button"
            onClick={handleWishlistToggle}
            title={isInWishlist ? 'Remove from Wishlist' : 'Save to Wishlist'}
            aria-label={isInWishlist ? 'Remove from Wishlist' : 'Save to Wishlist'}
            className={`p-1.5 rounded-lg bg-white/95 dark:bg-[#0D1017]/90 border border-slate-200 dark:border-white/[0.12] transition-colors cursor-pointer ${
              isInWishlist ? 'text-rose-500' : 'text-slate-500 dark:text-slate-300 hover:text-rose-400'
            }`}
          >
            <Heart className={`w-3.5 h-3.5 ${isInWishlist ? 'fill-rose-500 text-rose-500' : ''}`} />
          </button>
          <button
            type="button"
            onClick={handleCompareToggle}
            title={isCompared ? 'Remove from Compare' : 'Add to Compare'}
            aria-label={isCompared ? 'Remove from Compare' : 'Add to Compare'}
            className={`p-1.5 rounded-lg bg-white/95 dark:bg-[#0D1017]/90 border transition-colors cursor-pointer ${
              isCompared
                ? 'text-[#06B6D4] border-[#06B6D4]/60'
                : 'text-slate-500 dark:text-slate-300 border-slate-200 dark:border-white/[0.12] hover:text-[#06B6D4]'
            }`}
          >
            <Scale className="w-3.5 h-3.5" />
          </button>
          <button
            type="button"
            onClick={handleAlertClick}
            title="Track Price Drop"
            aria-label="Track Price Drop"
            className="p-1.5 rounded-lg bg-white/95 dark:bg-[#0D1017]/90 border border-slate-200 dark:border-white/[0.12] text-slate-500 dark:text-slate-300 hover:text-[#8B5CF6] transition-colors cursor-pointer"
          >
            <Bell className="w-3.5 h-3.5" />
          </button>
        </div>

        {/* Store Badge */}
        {lowestStoreName && (
          <div className="absolute bottom-2 left-2 z-10">
            <StoreBadge storeName={lowestStoreName} size="icon-only" />
          </div>
        )}

        {/* Discount Badge */}
        {discountPercent > 0 && (
          <div className="absolute top-2 left-2">
            <span className="px-2 py-0.5 rounded-md bg-emerald-50 dark:bg-[#10B981]/15 border border-emerald-200 dark:border-[#10B981]/35 text-[10px] font-mono font-semibold text-emerald-700 dark:text-[#10B981]">
              -{discountPercent}%
            </span>
          </div>
        )}
      </div>

      {/* Card Body */}
      <div className="mt-3 flex-1 flex flex-col justify-between gap-2.5">
        <div className="space-y-1.5">
          {brandName && (
            <span className="inline-block text-[10px] font-mono uppercase tracking-wider text-slate-500 dark:text-[#06B6D4]">
              {brandName}
            </span>
          )}

          <h3
            className="text-xs sm:text-sm font-semibold text-slate-900 dark:text-slate-100 group-hover:text-indigo-600 dark:group-hover:text-[#06B6D4] transition-colors line-clamp-2 leading-snug min-h-[2.4rem]"
            title={productName}
          >
            {productName}
          </h3>

          {/* Rating Row (Honest) */}
          <div className="flex items-center gap-1.5 text-xs">
            {rating ? (
              <>
                <span className="font-mono font-semibold text-slate-800 dark:text-slate-200">
                  {rating}
                </span>
                <div className="flex items-center text-amber-400">
                  {[...Array(5)].map((_, i) => (
                    <Star
                      key={i}
                      className={`w-3 h-3 ${
                        i < Math.round(Number(rating))
                          ? 'fill-amber-400 text-amber-400'
                          : 'text-slate-300 dark:text-slate-600'
                      }`}
                    />
                  ))}
                </div>
                {reviewCountDisplay && (
                  <span className="text-[11px] text-slate-500 dark:text-slate-400 font-mono">
                    ({reviewCountDisplay})
                  </span>
                )}
              </>
            ) : (
              <span className="text-[11px] text-slate-500 dark:text-slate-500">
                No ratings yet
              </span>
            )}
          </div>

          {/* Price + Store Row */}
          <div className="pt-0.5">
            <div className="flex items-baseline gap-2 flex-wrap">
              <span className="text-base sm:text-lg font-bold text-slate-900 dark:text-white font-mono tabular-nums">
                {price !== null ? formatPrice(price, currency) : 'Price unavailable'}
              </span>
              {price !== null && originalPrice && originalPrice > price && (
                <span className="text-xs text-slate-400 dark:text-slate-500 line-through font-mono tabular-nums">
                  {formatPrice(originalPrice, currency)}
                </span>
              )}
            </div>
            <p className="text-[11px] text-slate-500 dark:text-slate-400 truncate mt-0.5">
              {lowestStoreName ? `Lowest at ${lowestStoreName}` : 'Store unavailable'}
              {product.store_count > 1 ? ` • ${product.store_count} stores` : ''}
            </p>
          </div>
        </div>

        {/* Actions */}
        <div className="pt-1 flex items-center gap-2">
          <button
            type="button"
            onClick={handleBuyClick}
            className="flex-1 py-2 px-3 rounded-xl bg-indigo-50 hover:bg-indigo-600 text-indigo-700 hover:text-white dark:bg-[#131722] dark:hover:bg-[#06B6D4] dark:text-[#06B6D4] dark:hover:text-[#050508] border border-indigo-200 dark:border-white/[0.08] dark:hover:border-[#06B6D4] font-semibold text-xs transition-all duration-150 flex items-center justify-center gap-1.5 cursor-pointer"
          >
            <span>{lowestStoreUrl ? 'View Deal' : 'Inspect'}</span>
            {lowestStoreUrl && <ExternalLink className="w-3 h-3" aria-hidden="true" />}
          </button>
        </div>
      </div>
    </article>
  );
}
