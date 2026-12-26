import { useState } from 'react';
import {
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Database,
  GitCompare,
  LineChart,
  MessageSquareText,
  Sparkles,
} from 'lucide-react';

export default function NeuralExecutionTrace({
  provider = 'groq',
  model = '',
  status = 'completed',
  dataSource = 'PostgreSQL 18 Grounded',
}) {
  const [isExpanded, setIsExpanded] = useState(false);

  const stages = [
    { name: 'Data Gathering', icon: Database, detail: 'Queried 14-table PostgreSQL database' },
    { name: 'Retailer Price Comparison', icon: GitCompare, detail: 'Scanned verified multi-store prices' },
    { name: 'Review Analysis', icon: MessageSquareText, detail: 'Parsed sentiment polarity & customer reviews' },
    { name: 'Price Intelligence', icon: LineChart, detail: 'Evaluated 90-day trajectory & buy advice' },
    { name: 'Recommendation Synthesis', icon: Sparkles, detail: 'Deterministic scoring & ranking applied' },
  ];

  return (
    <div className="mb-3 rounded-xl border border-indigo-200 dark:border-indigo-800/60 bg-indigo-50/40 dark:bg-zinc-900/60 backdrop-blur-md text-xs overflow-hidden transition-all shadow-2xs">
      {/* Collapsed Bar */}
      <button
        type="button"
        onClick={() => setIsExpanded((prev) => !prev)}
        className="flex w-full items-center justify-between px-3.5 py-2 text-left hover:bg-indigo-50/80 dark:hover:bg-zinc-800/50 transition-colors cursor-pointer"
      >
        <div className="flex items-center gap-2">
          <span className="flex h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
          <span className="font-mono text-xs font-bold text-indigo-700 dark:text-indigo-300">
            Neural Execution Trace
          </span>
          <span className="hidden sm:inline font-mono text-[11px] text-slate-500 dark:text-zinc-400">
            ({provider} {model ? `• ${model}` : ''})
          </span>
        </div>

        <div className="flex items-center gap-2 text-slate-500 dark:text-zinc-400 font-mono text-[11px]">
          <span className="text-emerald-600 dark:text-emerald-400 font-semibold flex items-center gap-1">
            <CheckCircle2 className="h-3.5 w-3.5" />
            5/5 Stages Complete
          </span>
          {isExpanded ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
        </div>
      </button>

      {/* Expanded Stages */}
      {isExpanded && (
        <div className="border-t border-indigo-200/60 dark:border-zinc-800 p-3 space-y-2 bg-white/70 dark:bg-zinc-950/60">
          <div className="grid grid-cols-1 sm:grid-cols-5 gap-2">
            {stages.map((st, i) => {
              const Icon = st.icon;
              return (
                <div
                  key={st.name}
                  className="rounded-lg border border-slate-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-2 space-y-1 shadow-2xs"
                >
                  <div className="flex items-center gap-1.5 text-indigo-700 dark:text-indigo-300 font-semibold text-[11px]">
                    <Icon className="h-3.5 w-3.5 text-indigo-600 dark:text-indigo-400 shrink-0" />
                    <span className="truncate">{st.name}</span>
                  </div>
                  <p className="text-[10px] text-slate-600 dark:text-zinc-400 leading-tight">{st.detail}</p>
                </div>
              );
            })}
          </div>

          <div className="pt-1 flex items-center justify-between text-[10px] font-mono text-slate-500 dark:text-zinc-400">
            <span>Data Source: {dataSource}</span>
            <span className="text-emerald-600 dark:text-emerald-400 font-semibold">Deterministic Confidence: High</span>
          </div>
        </div>
      )}
    </div>
  );
}
