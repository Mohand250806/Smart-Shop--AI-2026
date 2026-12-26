import React, { useState, useEffect } from 'react';
import {
  BellPlus,
  BellRing,
  CheckCircle2,
  ExternalLink,
  Mail,
  Percent,
  Sparkles,
  TrendingDown,
  X,
  Zap,
} from 'lucide-react';
import Modal from './Modal';
import { formatPrice } from '../utils/formatters';
import StoreBadge from './StoreBadge';

export default function PriceAlertModal({
  open,
  onClose,
  product,
  onSubmit,
  currentPrice: propCurrentPrice,
}) {
  if (!product) return null;

  const currentPrice = Number(propCurrentPrice || product.lowest_price || 0);
  const currency = product.currency || 'INR';
  const storeName = product.lowest_store_name || product.store_name || 'Amazon';
  const productImage = product.image_url || product.image || product.thumbnail;

  const default10Pct = currentPrice ? Math.round(currentPrice * 0.9) : '';
  const [targetPrice, setTargetPrice] = useState(default10Pct ? String(default10Pct) : '');
  const [selectedPreset, setSelectedPreset] = useState(10);
  const [notifyInApp, setNotifyInApp] = useState(true);
  const [notifyEmail, setNotifyEmail] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  // Update default target price whenever modal opens or product changes
  useEffect(() => {
    if (open && currentPrice > 0) {
      const tenPct = Math.round(currentPrice * 0.9);
      setTargetPrice(String(tenPct));
      setSelectedPreset(10);
      setSubmitting(false);
    }
  }, [open, currentPrice]);

  const numericTarget = Number(targetPrice) || 0;
  const savings = currentPrice > numericTarget ? currentPrice - numericTarget : 0;
  const savingsPercent =
    currentPrice > 0 && numericTarget > 0 && numericTarget < currentPrice
      ? Math.round(((currentPrice - numericTarget) / currentPrice) * 100)
      : 0;

  const presets = [
    { percent: 5, label: '5% Drop', value: Math.round(currentPrice * 0.95) },
    { percent: 10, label: '10% Drop', value: Math.round(currentPrice * 0.9), recommended: true },
    { percent: 15, label: '15% Drop', value: Math.round(currentPrice * 0.85) },
    { percent: 20, label: '20% Drop', value: Math.round(currentPrice * 0.8) },
  ];

  const handleSelectPreset = (preset) => {
    setSelectedPreset(preset.percent);
    setTargetPrice(String(preset.value));
  };

  const handleInputChange = (e) => {
    const val = e.target.value;
    setTargetPrice(val);
    const num = Number(val);
    const matched = presets.find((p) => p.value === num);
    setSelectedPreset(matched ? matched.percent : null);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!numericTarget || numericTarget <= 0) return;

    setSubmitting(true);
    try {
      await onSubmit(numericTarget, {
        targetDropPercent: savingsPercent || null,
        notifyInApp,
        notifyEmail,
      });
      onClose();
    } catch {
      // error handled by caller
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose}>
      <div className="space-y-5">
        {/* Modal Header */}
        <div className="flex items-start gap-3.5 pb-1">
          <div className="w-10 h-10 rounded-2xl bg-gradient-to-tr from-amber-500 to-orange-500 flex items-center justify-center text-white shadow-md shadow-amber-500/25 shrink-0 mt-0.5">
            <BellRing className="w-5 h-5 animate-pulse" />
          </div>
          <div>
            <h2 className="text-lg font-bold text-slate-900 dark:text-white font-sans tracking-tight">
              Set Price-Drop Alert
            </h2>
            <p className="text-xs text-slate-500 dark:text-zinc-400 mt-0.5">
              We track this deal across retailers and notify you the moment the price drops.
            </p>
          </div>
        </div>

        {/* Product Preview Card */}
        <div className="p-3.5 rounded-2xl bg-slate-50 dark:bg-zinc-900/70 border border-slate-200/80 dark:border-zinc-800 flex items-center gap-3.5">
          {productImage ? (
            <div className="w-14 h-14 rounded-xl bg-white dark:bg-zinc-800 border border-slate-200/90 dark:border-zinc-700/80 p-1 flex items-center justify-center shrink-0 overflow-hidden shadow-2xs">
              <img
                src={productImage}
                alt={product.title}
                className="w-full h-full object-contain"
                onError={(e) => {
                  e.currentTarget.style.display = 'none';
                }}
              />
            </div>
          ) : null}

          <div className="min-w-0 flex-1 space-y-1">
            <h3 className="text-xs font-semibold text-slate-900 dark:text-white line-clamp-2 leading-snug">
              {product.title}
            </h3>
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <StoreBadge storeName={storeName} size="small" />
              <span className="text-slate-500 dark:text-zinc-400 text-[11px]">Current Lowest:</span>
              <span className="font-bold font-mono text-emerald-600 dark:text-emerald-400 text-xs">
                {formatPrice(currentPrice, currency)}
              </span>
            </div>
          </div>
        </div>

        {/* Form Body */}
        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Quick Target Presets */}
          <div className="space-y-2">
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold text-slate-700 dark:text-zinc-300 font-sans flex items-center gap-1">
                <Sparkles className="w-3.5 h-3.5 text-indigo-500" />
                <span>Quick Discount Presets</span>
              </span>
              <span className="text-[11px] text-slate-400 font-mono">1-click select</span>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              {presets.map((preset) => {
                const isSelected = selectedPreset === preset.percent;
                return (
                  <button
                    key={preset.percent}
                    type="button"
                    onClick={() => handleSelectPreset(preset)}
                    className={`relative p-2.5 rounded-xl border text-left transition-all cursor-pointer ${
                      isSelected
                        ? 'border-indigo-600 dark:border-indigo-500 bg-indigo-50/90 dark:bg-indigo-950/60 ring-2 ring-indigo-500/20 shadow-xs'
                        : 'border-slate-200 dark:border-zinc-800 bg-white dark:bg-zinc-900/50 hover:border-slate-300 dark:hover:border-zinc-700'
                    }`}
                  >
                    {preset.recommended && (
                      <span className="absolute -top-2 right-2 px-1.5 py-0.2 rounded-full text-[9px] font-bold bg-amber-500 text-white shadow-2xs font-mono">
                        BEST
                      </span>
                    )}
                    <span className="text-[11px] font-bold text-slate-600 dark:text-zinc-400 block font-sans">
                      {preset.label}
                    </span>
                    <span className="text-xs font-black font-mono text-slate-900 dark:text-white mt-0.5 block">
                      {formatPrice(preset.value, currency)}
                    </span>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Custom Target Price Input */}
          <div className="space-y-1.5">
            <label
              htmlFor="target-price-input"
              className="text-xs font-semibold text-slate-800 dark:text-zinc-200 block font-sans"
            >
              Custom Target Alert Price
            </label>
            <div className="relative rounded-xl shadow-2xs">
              <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3.5 text-slate-400 dark:text-zinc-500 font-mono font-bold text-sm">
                ₹
              </div>
              <input
                id="target-price-input"
                type="number"
                min="1"
                step="1"
                required
                autoFocus
                value={targetPrice}
                onChange={handleInputChange}
                className="w-full pl-8 pr-16 py-3 bg-white dark:bg-zinc-900 border border-slate-200 dark:border-zinc-700 rounded-xl text-base font-bold font-mono text-slate-900 dark:text-white placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition-all"
                placeholder="Enter alert target price"
              />
              <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center pr-3.5 text-slate-400 dark:text-zinc-500 font-mono text-xs font-semibold">
                {currency}
              </div>
            </div>
          </div>

          {/* Dynamic Savings Callout */}
          {numericTarget > 0 && (
            <div>
              {numericTarget < currentPrice ? (
                <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800/60 flex items-center gap-2.5 text-xs text-emerald-800 dark:text-emerald-300 font-sans shadow-2xs">
                  <TrendingDown className="w-4 h-4 text-emerald-600 dark:text-emerald-400 shrink-0" />
                  <span>
                    You will save <strong className="font-mono font-bold">{formatPrice(savings, currency)}</strong> ({savingsPercent}% drop) below today's deal.
                  </span>
                </div>
              ) : (
                <div className="p-3 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800/60 flex items-center gap-2.5 text-xs text-amber-800 dark:text-amber-300 font-sans shadow-2xs">
                  <Zap className="w-4 h-4 text-amber-600 dark:text-amber-400 shrink-0" />
                  <span>
                    Target price is at or above current price ({formatPrice(currentPrice, currency)}). Alert will trigger immediately!
                  </span>
                </div>
              )}
            </div>
          )}

          {/* Notification Preferences */}
          <div className="p-3 rounded-xl bg-slate-50 dark:bg-zinc-900/50 border border-slate-200/80 dark:border-zinc-800 space-y-2 text-xs">
            <span className="font-semibold text-slate-700 dark:text-zinc-300 block font-sans">
              Delivery Channels
            </span>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <label className="flex items-center gap-2 cursor-pointer text-slate-700 dark:text-zinc-300">
                <input
                  type="checkbox"
                  checked={notifyInApp}
                  onChange={(e) => setNotifyInApp(e.target.checked)}
                  className="rounded text-indigo-600 focus:ring-indigo-500 border-slate-300 dark:border-zinc-700"
                />
                <span className="text-[11px]">Instant In-App Alert</span>
              </label>

              <label className="flex items-center gap-2 cursor-pointer text-slate-700 dark:text-zinc-300">
                <input
                  type="checkbox"
                  checked={notifyEmail}
                  onChange={(e) => setNotifyEmail(e.target.checked)}
                  className="rounded text-indigo-600 focus:ring-indigo-500 border-slate-300 dark:border-zinc-700"
                />
                <span className="text-[11px]">Email Price Notification</span>
              </label>
            </div>
          </div>

          {/* Modal Footer Actions */}
          <div className="flex items-center justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={onClose}
              disabled={submitting}
              className="px-4 py-2.5 rounded-xl border border-slate-200 dark:border-zinc-700 hover:bg-slate-100 dark:hover:bg-zinc-800 text-slate-700 dark:text-zinc-300 font-semibold text-xs transition-colors cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting || !numericTarget || numericTarget <= 0}
              className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-indigo-600 to-indigo-700 hover:from-indigo-700 hover:to-indigo-800 text-white font-bold text-xs shadow-md shadow-indigo-600/25 flex items-center gap-2 transition-all active:scale-95 cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <BellPlus className="w-4 h-4" />
              <span>{submitting ? 'Creating Alert...' : 'Create Price Alert'}</span>
            </button>
          </div>
        </form>
      </div>
    </Modal>
  );
}
