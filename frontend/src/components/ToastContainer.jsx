import React from 'react';
import { CheckCircle2, Info, Sparkles, X } from 'lucide-react';
import { useShop } from '../context/ShopContext';

export default function ToastContainer() {
  const { toasts, removeToast } = useShop();

  if (!toasts || toasts.length === 0) return null;

  return (
    <div className="fixed bottom-6 right-6 z-50 flex flex-col gap-2.5 max-w-sm w-full pointer-events-none">
      {toasts.map((toast) => (
        <div
          key={toast.id}
          className="pointer-events-auto flex items-start gap-3 p-3.5 rounded-2xl bg-slate-900/95 dark:bg-zinc-800/95 text-white border border-slate-700/60 dark:border-zinc-700 shadow-xl backdrop-blur-md transition-all duration-300 animate-fade-in-up"
        >
          <div className="mt-0.5 flex-shrink-0">
            {toast.type === 'deal' ? (
              <div className="h-6 w-6 rounded-lg bg-emerald-500/20 text-emerald-400 flex items-center justify-center">
                <Sparkles className="w-3.5 h-3.5" />
              </div>
            ) : (
              <div className="h-6 w-6 rounded-lg bg-indigo-500/20 text-indigo-400 flex items-center justify-center">
                <CheckCircle2 className="w-3.5 h-3.5" />
              </div>
            )}
          </div>

          <div className="flex-1 min-w-0">
            <h5 className="text-xs font-bold text-white tracking-wide">
              {toast.title}
            </h5>
            <p className="text-[11px] text-slate-300 dark:text-zinc-300 mt-0.5 leading-snug">
              {toast.message}
            </p>
          </div>

          <button
            onClick={() => removeToast(toast.id)}
            className="text-slate-400 hover:text-white p-1 rounded-md transition-colors"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      ))}
    </div>
  );
}
