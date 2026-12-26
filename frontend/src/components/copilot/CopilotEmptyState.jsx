import React from 'react';
import { Sparkles } from 'lucide-react';

export default function CopilotEmptyState() {
  return (
    <div className="flex-1 flex flex-col items-center justify-center px-4 py-12 text-center select-none">
      {/* Minimal Glowing Neural Brand Mark */}
      <div className="relative mb-5">
        <div
          className="absolute -inset-3 rounded-full bg-gradient-to-tr from-[#8B5CF6]/30 to-[#06B6D4]/30 blur-xl opacity-80"
          aria-hidden="true"
        />
        <div className="relative flex h-14 w-14 items-center justify-center rounded-2xl bg-[#0D1017] border border-white/[0.1] shadow-[0_0_28px_rgba(139,92,246,0.22)]">
          <Sparkles className="h-6 w-6 text-[#06B6D4]" aria-hidden="true" />
        </div>
      </div>

      <h1 className="text-xl sm:text-2xl font-semibold tracking-tight text-white mb-2">
        SMARTSHOP <span className="text-[#06B6D4]">AI</span>
      </h1>
      <p className="text-sm text-slate-400 max-w-md leading-relaxed">
        Ask anything about products, prices, or store comparisons.
      </p>
    </div>
  );
}
