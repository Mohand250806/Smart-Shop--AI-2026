import { useState } from 'react';
import {
  ArrowUp,
  Flame,
  GitCompare,
  LineChart,
  MessageSquareText,
  Send,
  Sparkles,
  TrendingDown,
} from 'lucide-react';
import { isImeComposing } from '../utils/formatters';

const QUICK_ACTIONS = [
  { label: 'Track this item', icon: TrendingDown, prompt: 'Track this product and alert me when the price drops below average' },
  { label: 'Find cheaper alternatives', icon: Flame, prompt: 'Find cheaper certified alternatives or similar value models' },
  { label: 'Analyze reviews', icon: MessageSquareText, prompt: 'Analyze real customer reviews and summarize pros and cons' },
  { label: 'Compare prices', icon: GitCompare, prompt: 'Compare verified retailer prices across Amazon, Flipkart, and Croma' },
];

export default function CopilotCommandDock({ onSend, isTyping = false }) {
  const [text, setText] = useState('');

  const handleSubmit = (e) => {
    e?.preventDefault();
    const trimmed = text.trim();
    if (!trimmed || isTyping) return;
    onSend(trimmed);
    setText('');
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      if (isImeComposing(e)) return;
      e.preventDefault();
      handleSubmit();
    }
  };

  const handleChipClick = (prompt) => {
    if (isTyping) return;
    onSend(prompt);
  };

  return (
    <div className="sticky bottom-4 z-40 w-full max-w-4xl mx-auto px-3 sm:px-4 pointer-events-auto">
      {/* Quick-Action Chips */}
      <div className="flex items-center justify-center gap-1.5 sm:gap-2 mb-2.5 overflow-x-auto py-1 scrollbar-none">
        {QUICK_ACTIONS.map((action) => {
          const Icon = action.icon;
          return (
            <button
              key={action.label}
              type="button"
              onClick={() => handleChipClick(action.prompt)}
              disabled={isTyping}
              className="flex items-center gap-1.5 whitespace-nowrap rounded-full border border-slate-200 dark:border-zinc-800 bg-white dark:bg-zinc-850 px-3 py-1.5 text-xs font-semibold text-slate-700 dark:text-zinc-200 hover:border-indigo-400 hover:text-indigo-600 dark:hover:text-white transition-all shadow-xs disabled:opacity-50 cursor-pointer"
            >
              <Icon className="h-3.5 w-3.5 text-indigo-600 dark:text-indigo-400 shrink-0" />
              <span>{action.label}</span>
            </button>
          );
        })}
      </div>

      {/* Floating Glassmorphic Command Dock */}
      <div className="relative rounded-2xl bg-white/95 dark:bg-[#18181B]/95 p-2 border border-slate-200 dark:border-zinc-800 backdrop-blur-md shadow-lg dark:shadow-2xl transition-all focus-within:border-indigo-500 focus-within:ring-2 focus-within:ring-indigo-500/10">
        <form onSubmit={handleSubmit} className="flex items-center gap-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400 border border-indigo-200/80 dark:border-indigo-800 shrink-0 ml-1">
            <Sparkles className="h-4 w-4" />
          </div>

          <label htmlFor="copilot-input" className="sr-only">
            Ask SMARTSHOP AI anything
          </label>
          <input
            id="copilot-input"
            type="text"
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={isTyping}
            placeholder={
              isTyping
                ? 'AI Copilot is researching catalog & synthesizing...'
                : 'Ask SmartShop AI anything... (e.g. Which laptop is best for coding under ₹60,000?)'
            }
            className="flex-1 bg-transparent px-2 py-2 text-xs sm:text-sm text-slate-900 dark:text-white placeholder:text-slate-400 dark:placeholder:text-zinc-500 outline-none border-none focus:ring-0"
          />

          <button
            type="submit"
            disabled={!text.trim() || isTyping}
            className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white shadow-xs disabled:opacity-40 disabled:cursor-not-allowed transition-all shrink-0 mr-1 cursor-pointer active:scale-95"
            title="Send Message"
          >
            <ArrowUp className="h-4 w-4" />
          </button>
        </form>
      </div>
    </div>
  );
}
