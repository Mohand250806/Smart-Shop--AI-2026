import React from 'react';

export default function TypingIndicator() {
  return (
    <div
      role="status"
      aria-label="SMARTSHOP AI is processing"
      className="flex items-center gap-2.5 py-1 text-xs text-slate-400"
    >
      <span className="inline-flex items-center gap-1" aria-hidden="true">
        <span className="w-1.5 h-1.5 rounded-full bg-[#06B6D4] animate-bounce [animation-delay:-0.3s]" />
        <span className="w-1.5 h-1.5 rounded-full bg-[#38BDF8] animate-bounce [animation-delay:-0.15s]" />
        <span className="w-1.5 h-1.5 rounded-full bg-[#8B5CF6] animate-bounce" />
      </span>
      <span className="font-mono text-[11px] tracking-wide text-[#06B6D4]">
        Analyzing stores &amp; prices...
      </span>
    </div>
  );
}
