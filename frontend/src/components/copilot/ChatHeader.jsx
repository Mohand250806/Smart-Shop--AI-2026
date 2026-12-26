import React from 'react';
import { Link } from 'react-router-dom';
import { RotateCcw, Sparkles } from 'lucide-react';

export default function ChatHeader({ onNewChat }) {
  return (
    <header className="relative z-10 h-14 sm:h-16 shrink-0 border-b border-white/[0.08] bg-[#050508]/85 backdrop-blur-xl">
      <div className="h-full max-w-[820px] mx-auto px-3 sm:px-4 flex items-center justify-between gap-2.5">
        {/* Left: Glowing Neural Icon + SMARTSHOP AI + Shopping Copilot Badge */}
        <div className="flex items-center gap-2 sm:gap-2.5 min-w-0">
          <Link
            to="/"
            className="flex items-center gap-2 sm:gap-2.5 group rounded-lg focus-visible:outline-2 focus-visible:outline-[#06B6D4] min-w-0"
          >
            <div className="relative flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-[#0D1017] border border-white/[0.1] shadow-[0_0_18px_rgba(6,182,212,0.28)] group-hover:border-[#06B6D4]/50 transition-colors">
              <Sparkles className="h-4 w-4 text-[#06B6D4]" aria-hidden="true" />
            </div>
            <span className="font-semibold text-sm sm:text-base tracking-tight text-white truncate">
              SMARTSHOP <span className="text-[#06B6D4]">AI</span>
            </span>
          </Link>

          <span className="inline-flex items-center rounded-full bg-[#131722] border border-white/[0.08] px-2 sm:px-2.5 py-0.5 text-[10px] sm:text-[11px] font-medium text-slate-300 shrink-0">
            Shopping Copilot
          </span>
        </div>

        {/* Right: Online Status Indicator + New Chat Button */}
        <div className="flex items-center gap-2 sm:gap-2.5 shrink-0">
          <div
            className="hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[#0D1017] border border-white/[0.08] text-[11px] font-mono text-slate-300"
            title="Copilot Online"
          >
            <span className="relative flex h-2 w-2" aria-hidden="true">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[#06B6D4] opacity-60" />
              <span className="relative inline-flex rounded-full h-2 w-2 bg-[#06B6D4]" />
            </span>
            <span>Online</span>
          </div>

          <span
            className="sm:hidden relative flex h-2.5 w-2.5"
            title="Online"
            aria-label="Online"
          >
            <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-[#06B6D4]" />
          </span>

          <button
            type="button"
            onClick={onNewChat}
            aria-label="New Chat"
            title="New Chat"
            className="inline-flex items-center justify-center gap-1.5 min-h-[36px] min-w-[36px] px-2.5 py-1.5 rounded-xl bg-[#0D1017] hover:bg-[#131722] border border-white/[0.08] hover:border-[#8B5CF6]/50 text-xs font-medium text-slate-200 transition-colors cursor-pointer"
          >
            <RotateCcw className="h-3.5 w-3.5 text-[#8B5CF6]" aria-hidden="true" />
            <span className="hidden sm:inline">New Chat</span>
          </button>
        </div>
      </div>
    </header>
  );
}
