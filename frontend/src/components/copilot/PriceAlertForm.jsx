import React, { useId, useState } from 'react';
import { Bell, Loader2, X } from 'lucide-react';
import { formatPrice } from '../../utils/formatters';

export default function PriceAlertForm({ product, onSubmit, onCancel }) {
  const lowestPrice = Number(product?.lowest_price || 0);
  const suggested = lowestPrice > 0 ? Math.max(1, Math.round(lowestPrice * 0.92)) : '';
  const [targetPrice, setTargetPrice] = useState(suggested ? String(suggested) : '');
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const inputId = useId();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setErrorMsg('');

    const parsed = Number(targetPrice);
    if (!Number.isFinite(parsed) || parsed <= 0) {
      setErrorMsg('Enter a valid target price greater than ₹0.');
      return;
    }

    if (product?.is_mock || !product?.id || product.id < 0) {
      setErrorMsg('Price alerts require a verified database product (unavailable in local mock preview).');
      return;
    }

    setSubmitting(true);
    try {
      await onSubmit(parsed);
    } catch (err) {
      setErrorMsg(err?.message || 'Failed to save price alert. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-xl bg-[#131722] border border-white/[0.08] p-3 space-y-2.5"
    >
      <div className="flex items-center justify-between gap-2">
        <label htmlFor={inputId} className="text-xs font-medium text-slate-200 flex items-center gap-1.5">
          <Bell className="w-3.5 h-3.5 text-[#8B5CF6]" aria-hidden="true" />
          <span>Target Alert Price (INR)</span>
        </label>
        <button
          type="button"
          onClick={onCancel}
          aria-label="Close price alert form"
          className="p-1 rounded-lg text-slate-400 hover:text-white hover:bg-white/[0.06] transition-colors cursor-pointer"
        >
          <X className="w-3.5 h-3.5" aria-hidden="true" />
        </button>
      </div>

      <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2">
        <div className="relative flex-1 flex items-center">
          <span className="absolute left-3 font-mono text-xs text-slate-400 pointer-events-none">
            ₹
          </span>
          <input
            id={inputId}
            type="number"
            min="1"
            step="1"
            required
            value={targetPrice}
            onChange={(e) => setTargetPrice(e.target.value)}
            disabled={submitting}
            placeholder="Target price"
            className="w-full h-9 pl-7 pr-3 rounded-lg bg-[#0D1017] border border-white/[0.1] focus:border-[#06B6D4] text-xs font-mono text-white placeholder:text-slate-500 outline-none"
          />
        </div>

        <button
          type="submit"
          disabled={submitting}
          className="inline-flex items-center justify-center gap-1.5 h-9 px-3.5 rounded-lg bg-[#8B5CF6] hover:bg-[#7C3AED] disabled:opacity-50 text-xs font-medium text-white transition-colors shrink-0 cursor-pointer"
        >
          {submitting && <Loader2 className="w-3.5 h-3.5 animate-spin" aria-hidden="true" />}
          <span>{submitting ? 'Saving...' : 'Save Alert'}</span>
        </button>
      </div>

      {lowestPrice > 0 && (
        <p className="text-[11px] text-slate-400">
          Current lowest:{' '}
          <span className="font-mono text-slate-200">{formatPrice(lowestPrice, 'INR')}</span>
        </p>
      )}

      {errorMsg && (
        <p role="alert" className="text-[11px] text-rose-400 leading-snug">
          {errorMsg}
        </p>
      )}
    </form>
  );
}
