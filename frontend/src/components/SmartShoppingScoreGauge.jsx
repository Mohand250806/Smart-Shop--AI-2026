import { AlertTriangle, CheckCircle2, ShieldCheck, Sparkles, Zap } from 'lucide-react';

export default function SmartShoppingScoreGauge({ smartScore }) {
  if (!smartScore) return null;

  const score = Math.max(0, Math.min(100, Math.round(smartScore.total_score || 0)));
  const radius = 54;
  const circumference = 2 * Math.PI * radius;
  const strokeOffset = circumference - (score / 100) * circumference;

  // Grade color scheme
  const isHigh = score >= 75;
  const isMedium = score >= 50 && score < 75;

  return (
    <section
      aria-labelledby="smart-score-heading"
      className="rounded-3xl border border-violet-500/30 bg-gradient-to-br from-violet-950/20 via-slate-900/80 to-slate-950/90 p-6 backdrop-blur-2xl shadow-xl shadow-violet-950/20 space-y-6"
    >
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/10 pb-4">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="inline-flex items-center gap-1 rounded-full border border-violet-500/40 bg-violet-600/15 px-3 py-0.5 text-xs font-semibold text-violet-300">
              <Sparkles className="h-3 w-3 text-violet-400" />
              Deterministic 0–100 Algorithm
            </span>
          </div>
          <h2 id="smart-score-heading" className="text-xl font-display font-bold text-white">
            Smart Shopping Score
          </h2>
        </div>

        <div className="flex items-center gap-2 font-mono text-xs">
          <span className="rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-3 py-1 text-cyan-300">
            Confidence: {smartScore.confidence || 'High'}
          </span>
          <span className="rounded-lg border border-white/10 bg-slate-800/60 px-3 py-1 text-slate-300">
            Coverage: {smartScore.data_coverage_percent || 100}%
          </span>
        </div>
      </div>

      {/* Main Score & Component Breakdown */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
        {/* Left: Circular SVG Score Ring */}
        <div className="lg:col-span-4 flex flex-col items-center justify-center p-4 rounded-2xl bg-slate-950/60 border border-white/5">
          <div className="relative h-36 w-36 flex items-center justify-center">
            <svg className="h-full w-full -rotate-90 transform" viewBox="0 0 140 140">
              <circle
                cx="70"
                cy="70"
                r={radius}
                className="stroke-slate-800/80"
                strokeWidth="11"
                fill="transparent"
              />
              <circle
                cx="70"
                cy="70"
                r={radius}
                stroke="url(#gaugeGradient)"
                strokeWidth="11"
                fill="transparent"
                strokeDasharray={circumference}
                strokeDashoffset={strokeOffset}
                strokeLinecap="round"
                className="transition-all duration-1000 ease-out"
              />
              <defs>
                <linearGradient id="gaugeGradient" x1="0%" y1="0%" x2="100%" y2="100%">
                  <stop offset="0%" stopColor="#8b5cf6" />
                  <stop offset="100%" stopColor="#22d3ee" />
                </linearGradient>
              </defs>
            </svg>

            <div className="absolute text-center">
              <div className="font-mono text-3xl font-extrabold text-transparent bg-clip-text bg-gradient-to-r from-violet-300 to-cyan-300">
                {score}
              </div>
              <div className="font-mono text-[10px] text-slate-400">/ 100</div>
            </div>
          </div>

          <div className="mt-3 text-center">
            <span
              className={`inline-block rounded-full px-3.5 py-1 font-mono text-xs font-bold uppercase tracking-wide ${
                isHigh
                  ? 'border border-emerald-500/40 bg-emerald-500/20 text-emerald-300 shadow-sm shadow-emerald-500/20'
                  : isMedium
                  ? 'border border-amber-500/40 bg-amber-500/20 text-amber-300 shadow-sm shadow-amber-500/20'
                  : 'border border-rose-500/40 bg-rose-500/20 text-rose-300 shadow-sm shadow-rose-500/20'
              }`}
            >
              {smartScore.grade || 'BUY NOW'}
            </span>
          </div>
        </div>

        {/* Right: 5 Weighted Components */}
        <div className="lg:col-span-8 space-y-3">
          {(smartScore.components || []).map((comp) => {
            const pct = comp.max_score > 0 ? Math.min(100, (comp.score / comp.max_score) * 100) : 0;
            return (
              <div key={comp.name} className="space-y-1">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-medium text-slate-200">{comp.name}</span>
                  <span className="font-mono text-cyan-300">
                    {comp.score} / {comp.max_score}
                  </span>
                </div>
                <div className="h-2 w-full rounded-full bg-slate-800/80 overflow-hidden">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-violet-500 to-cyan-400 transition-all duration-700 ease-out"
                    style={{ width: `${pct}%` }}
                  />
                </div>
                {comp.explanation && (
                  <p className="text-[11px] text-slate-400 leading-snug">{comp.explanation}</p>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Strengths & Weaknesses Matrix */}
      {(smartScore.strengths?.length > 0 || smartScore.weaknesses?.length > 0) && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
          {smartScore.strengths?.length > 0 && (
            <div className="rounded-2xl border border-emerald-500/20 bg-emerald-950/15 p-4 space-y-2">
              <span className="flex items-center gap-1.5 text-xs font-semibold text-emerald-300 uppercase tracking-wide">
                <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                Key Advantages
              </span>
              <ul className="space-y-1.5 text-xs text-slate-300">
                {smartScore.strengths.map((s, i) => (
                  <li key={i} className="flex items-start gap-1.5">
                    <span className="text-emerald-400 leading-relaxed">•</span>
                    <span>{s}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {smartScore.weaknesses?.length > 0 && (
            <div className="rounded-2xl border border-amber-500/20 bg-amber-950/15 p-4 space-y-2">
              <span className="flex items-center gap-1.5 text-xs font-semibold text-amber-300 uppercase tracking-wide">
                <AlertTriangle className="h-4 w-4 text-amber-400" />
                Considerations & Gaps
              </span>
              <ul className="space-y-1.5 text-xs text-slate-300">
                {smartScore.weaknesses.map((w, i) => (
                  <li key={i} className="flex items-start gap-1.5">
                    <span className="text-amber-400 leading-relaxed">•</span>
                    <span>{w}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
