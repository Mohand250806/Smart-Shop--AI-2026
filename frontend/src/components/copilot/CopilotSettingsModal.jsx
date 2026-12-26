import React from 'react';
import {
  CheckCircle2,
  Cpu,
  Moon,
  ShieldCheck,
  Sparkles,
  Sun,
  X,
  Zap,
} from 'lucide-react';

export default function CopilotSettingsModal({ isOpen, onClose }) {
  if (!isOpen) return null;

  const isDark = document.documentElement.classList.contains('dark');

  const toggleTheme = () => {
    if (isDark) {
      document.documentElement.classList.remove('dark');
      localStorage.setItem('smartshop_theme', 'light');
    } else {
      document.documentElement.classList.add('dark');
      localStorage.setItem('smartshop_theme', 'dark');
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-xs animate-in fade-in duration-150">
      <div className="w-full max-w-md rounded-2xl border border-slate-200 dark:border-zinc-800 bg-white dark:bg-[#18181B] p-5 sm:p-6 shadow-2xl space-y-5 text-slate-900 dark:text-white">
        {/* Modal Header */}
        <div className="flex items-center justify-between border-b border-slate-100 dark:border-zinc-800 pb-3">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400">
              <Sparkles className="h-4 w-4" />
            </div>
            <div>
              <h2 className="text-base font-bold font-display">Copilot Preferences</h2>
              <p className="text-xs text-slate-500 dark:text-zinc-400">
                AI Engine & Session Configuration
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 dark:hover:bg-zinc-800 hover:text-slate-700 dark:hover:text-zinc-200 transition-colors"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Settings Grid */}
        <div className="space-y-3.5 text-xs">
          {/* Active Copilot AI Engine */}
          <div className="p-3 rounded-xl border border-slate-200 dark:border-zinc-800 bg-slate-50 dark:bg-zinc-900/60 flex items-center justify-between">
            <div className="space-y-0.5">
              <div className="flex items-center gap-1.5 font-bold text-slate-800 dark:text-zinc-200">
                <Cpu className="h-3.5 w-3.5 text-indigo-600 dark:text-indigo-400" />
                <span>AI Copilot Engine</span>
              </div>
              <p className="text-[11px] text-slate-500 dark:text-zinc-400">
                Google Gemini Flash streaming model
              </p>
            </div>
            <span className="font-mono font-bold text-[11px] px-2.5 py-1 rounded-md bg-indigo-100 dark:bg-indigo-950 text-indigo-700 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800">
              Gemini
            </span>
          </div>

          {/* Streaming Transport */}
          <div className="p-3 rounded-xl border border-slate-200 dark:border-zinc-800 bg-slate-50 dark:bg-zinc-900/60 flex items-center justify-between">
            <div className="space-y-0.5">
              <div className="flex items-center gap-1.5 font-bold text-slate-800 dark:text-zinc-200">
                <Zap className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" />
                <span>Response Transport</span>
              </div>
              <p className="text-[11px] text-slate-500 dark:text-zinc-400">
                Server-Sent Events (SSE) token stream
              </p>
            </div>
            <span className="font-mono text-[11px] font-semibold text-emerald-600 dark:text-emerald-400 flex items-center gap-1">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse" />
              Real-time
            </span>
          </div>

          {/* Unified Architecture Guarantee */}
          <div className="p-3 rounded-xl border border-slate-200 dark:border-zinc-800 bg-slate-50 dark:bg-zinc-900/60 flex items-center justify-between">
            <div className="space-y-0.5">
              <div className="flex items-center gap-1.5 font-bold text-slate-800 dark:text-zinc-200">
                <ShieldCheck className="h-3.5 w-3.5 text-indigo-600 dark:text-indigo-400" />
                <span>Architecture</span>
              </div>
              <p className="text-[11px] text-slate-500 dark:text-zinc-400">
                Unified Google Gemini powers catalog intelligence & Copilot
              </p>
            </div>
            <span className="font-mono text-[11px] text-slate-600 dark:text-zinc-400">
              Native
            </span>
          </div>

          {/* Theme Switcher */}
          <div className="p-3 rounded-xl border border-slate-200 dark:border-zinc-800 bg-slate-50 dark:bg-zinc-900/60 flex items-center justify-between">
            <div className="space-y-0.5">
              <span className="font-bold text-slate-800 dark:text-zinc-200 block">
                Interface Appearance
              </span>
              <p className="text-[11px] text-slate-500 dark:text-zinc-400">
                Switch between Light and Dark canvas themes
              </p>
            </div>
            <button
              type="button"
              onClick={toggleTheme}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 dark:border-zinc-700 bg-white dark:bg-zinc-800 font-medium text-slate-700 dark:text-zinc-200 hover:border-indigo-400 transition-colors cursor-pointer"
            >
              {isDark ? (
                <>
                  <Moon className="h-3.5 w-3.5 text-indigo-400" />
                  <span>Dark</span>
                </>
              ) : (
                <>
                  <Sun className="h-3.5 w-3.5 text-amber-500" />
                  <span>Light</span>
                </>
              )}
            </button>
          </div>
        </div>

        {/* Footer */}
        <div className="pt-2 flex justify-end border-t border-slate-100 dark:border-zinc-800">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-xs shadow-xs transition-colors cursor-pointer"
          >
            Done
          </button>
        </div>
      </div>
    </div>
  );
}
