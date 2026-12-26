import React, { useId, useState } from 'react';
import {
  Bell,
  BellRing,
  Check,
  ChevronDown,
  ExternalLink,
  Package,
  Store,
  TrendingDown,
} from 'lucide-react';
import { useWorkspace } from '../../context/WorkspaceContext';
import { formatPrice, getSafeExternalUrl } from '../../utils/formatters';
import PriceAlertForm from './PriceAlertForm';
import StoreComparison from './StoreComparison';

export default function InlineProductCard({ product }) {
  const { alerts, createPriceAlert } = useWorkspace();
  const [showStores, setShowStores] = useState(false);
  const [showAlertForm, setShowAlertForm] = useState(false);
  const [justCreatedAlert, setJustCreatedAlert] = useState(false);
  const [imgError, setImgError] = useState(false);
  const storesPanelId = useId();

  const existingActiveAlert = Array.isArray(alerts)
    ? alerts.some((a) => a.product_id === product?.id && a.is_active)
    : false;
  const alertActive = justCreatedAlert || existingActiveAlert;

  const smartScore =
    product?.smart_score !== null && product?.smart_score !== undefined
      ? Number(product.smart_score)
      : null;
  const isHighScore = smartScore !== null && !Number.isNaN(smartScore) && smartScore >= 8.0;
  const scoreDisplay =
    smartScore !== null && !Number.isNaN(smartScore)
      ? product.smart_score_label || `${smartScore.toFixed(1)} / 10`
      : 'Score unavailable';

  const statusLabel = product?.status_label || null;
  const isEmeraldStatus = statusLabel === 'Best Deal' || statusLabel === '30-Day Low';
  const storeList = Array.isArray(product?.stores) ? product.stores : [];
  const safeProductUrl = getSafeExternalUrl(product?.product_url);
  const lowestPrice = product?.lowest_price ?? null;
  const originalPrice = product?.original_price ?? null;
  const discountPct = product?.discount_percent ?? null;
  const currency = product?.currency || 'INR';

  const handleCreateAlert = async (targetPrice) => {
    await createPriceAlert(product, targetPrice);
    setJustCreatedAlert(true);
    setShowAlertForm(false);
  };

  return (
    <article className="rounded-2xl bg-[#0D1017] border border-white/[0.08] hover:border-[#06B6D4]/30 transition-colors overflow-hidden">
      <div className="p-3.5 sm:p-4 flex flex-col gap-3.5">
        {/* Top Row: Thumbnail + Title/Category + Smart Shopping Score */}
        <div className="flex items-start gap-3 sm:gap-3.5">
          {/* Product Thumbnail */}
          <div className="w-16 h-16 sm:w-[72px] sm:h-[72px] shrink-0 aspect-square rounded-xl bg-[#131722] border border-white/[0.08] overflow-hidden flex items-center justify-center">
            {product?.image_url && !imgError ? (
              <img
                src={product.image_url}
                alt={product.title}
                onError={() => setImgError(true)}
                className="w-full h-full object-cover"
                loading="lazy"
              />
            ) : (
              <Package className="w-6 h-6 text-slate-500" aria-hidden="true" />
            )}
          </div>

          {/* Info Column */}
          <div className="flex-1 min-w-0">
            <div className="flex flex-wrap sm:flex-nowrap items-start justify-between gap-2">
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-1.5 mb-1">
                  <span className="inline-block text-[11px] font-medium tracking-wide uppercase text-[#06B6D4]">
                    {product?.category || 'Product'}
                  </span>
                  {product?.is_mock && (
                    <span className="inline-flex items-center rounded-md bg-[#8B5CF6]/15 border border-[#8B5CF6]/30 px-1.5 py-0.5 text-[10px] font-medium text-[#A78BFA]">
                      Mock Preview
                    </span>
                  )}
                </div>

                <h3 className="text-sm sm:text-[15px] font-semibold text-slate-100 leading-snug break-words">
                  {safeProductUrl ? (
                    <a
                      href={safeProductUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="hover:text-[#06B6D4] transition-colors inline-flex items-baseline gap-1.5"
                    >
                      <span>{product?.title}</span>
                      <ExternalLink className="w-3 h-3 shrink-0 text-slate-500" aria-hidden="true" />
                    </a>
                  ) : (
                    product?.title
                  )}
                </h3>
              </div>

              {/* Smart Shopping Score Badge */}
              <div
                className={`shrink-0 inline-flex items-center gap-1 rounded-lg px-2 py-1 border font-mono text-xs font-semibold tabular-nums ${
                  smartScore === null
                    ? 'bg-[#131722] text-slate-400 border-white/[0.08]'
                    : isHighScore
                      ? 'bg-[#10B981]/12 text-[#10B981] border-[#10B981]/30'
                      : 'bg-[#06B6D4]/12 text-[#06B6D4] border-[#06B6D4]/30'
                }`}
                title="Smart Shopping Score"
              >
                <span>{scoreDisplay}</span>
              </div>
            </div>

            {/* Price + Store + Availability + Status Pill Row */}
            <div className="mt-2.5 flex flex-wrap items-center gap-x-2.5 gap-y-1.5">
              <span className="font-mono text-base sm:text-lg font-bold text-white tabular-nums">
                {formatPrice(lowestPrice, currency)}
              </span>

              {originalPrice && lowestPrice && originalPrice > lowestPrice && (
                <span className="font-mono text-xs text-slate-500 line-through tabular-nums">
                  {formatPrice(originalPrice, currency)}
                </span>
              )}

              {discountPct > 0 && (
                <span className="font-mono text-xs font-medium text-[#06B6D4] tabular-nums">
                  -{Math.round(discountPct)}%
                </span>
              )}

              {product?.best_store && (
                <span className="text-xs text-slate-400">
                  Lowest price at{' '}
                  <span className="text-slate-200 font-medium">{product.best_store}</span>
                </span>
              )}

              {product?.availability && (
                <span className="inline-flex items-center rounded-md bg-[#131722] border border-white/[0.08] px-2 py-0.5 text-[11px] text-slate-300">
                  {product.availability}
                </span>
              )}

              {statusLabel && (
                <span
                  className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium border ${
                    isEmeraldStatus
                      ? 'bg-[#10B981]/12 text-[#10B981] border-[#10B981]/30'
                      : 'bg-white/[0.04] text-slate-300 border-white/[0.08]'
                  }`}
                >
                  {isEmeraldStatus && <TrendingDown className="w-3 h-3" aria-hidden="true" />}
                  <span>{statusLabel}</span>
                </span>
              )}
            </div>

            {product?.warranty_info && (
              <p className="mt-1.5 text-[11px] text-slate-400">{product.warranty_info}</p>
            )}
          </div>
        </div>

        {/* Action Bar: Compare Stores & Set Price Alert */}
        <div className="flex flex-wrap items-center justify-between gap-2 pt-2.5 border-t border-white/[0.06]">
          {storeList.length > 0 ? (
            <button
              type="button"
              onClick={() => setShowStores((prev) => !prev)}
              aria-expanded={showStores}
              aria-controls={storesPanelId}
              className="inline-flex items-center gap-1.5 min-h-[36px] px-3 py-1.5 rounded-lg bg-[#131722] hover:bg-[#191F2E] border border-white/[0.08] hover:border-[#06B6D4]/40 text-xs font-medium text-slate-200 transition-colors cursor-pointer"
            >
              <Store className="w-3.5 h-3.5 text-[#06B6D4]" aria-hidden="true" />
              <span>Compare Stores ({storeList.length})</span>
              <ChevronDown
                className={`w-3.5 h-3.5 text-slate-400 transition-transform duration-200 ${
                  showStores ? 'rotate-180' : ''
                }`}
                aria-hidden="true"
              />
            </button>
          ) : (
            <span />
          )}

          <button
            type="button"
            onClick={() => {
              if (!alertActive) {
                setShowAlertForm((prev) => !prev);
              }
            }}
            aria-expanded={showAlertForm}
            aria-pressed={alertActive}
            className={`inline-flex items-center gap-1.5 min-h-[36px] px-3 py-1.5 rounded-lg border text-xs font-medium transition-all ${
              alertActive
                ? 'bg-[#10B981]/15 border-[#10B981]/50 text-[#10B981] shadow-[0_0_16px_rgba(16,185,129,0.18)] cursor-default'
                : 'bg-[#131722] hover:bg-[#191F2E] border-white/[0.08] hover:border-[#8B5CF6]/50 text-slate-200 cursor-pointer'
            }`}
          >
            {alertActive ? (
              <>
                <BellRing className="w-3.5 h-3.5" aria-hidden="true" />
                <span>Alert Active</span>
                <Check className="w-3 h-3" aria-hidden="true" />
              </>
            ) : (
              <>
                <Bell className="w-3.5 h-3.5 text-[#8B5CF6]" aria-hidden="true" />
                <span>Set Price Alert</span>
              </>
            )}
          </button>
        </div>

        {/* Inline Price Alert Form */}
        {showAlertForm && !alertActive && (
          <PriceAlertForm
            product={product}
            onSubmit={handleCreateAlert}
            onCancel={() => setShowAlertForm(false)}
          />
        )}

        {/* Expandable Multi-Store Breakdown */}
        {showStores && storeList.length > 0 && (
          <StoreComparison
            stores={storeList}
            currency={currency}
            panelId={storesPanelId}
          />
        )}
      </div>
    </article>
  );
}
