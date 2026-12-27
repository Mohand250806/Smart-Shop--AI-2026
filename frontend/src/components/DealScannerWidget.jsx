import React from 'react';
import { AlertTriangle, Flame, Bell, TrendingDown } from 'lucide-react';
import { formatPrice } from '../utils/formatters';

export default function DealScannerWidget({
  dealScore = null,
  smartScore,
  buyAdvice,
  priceHistory = [],
  currentPrice = null,
  currency = 'INR',
  onOpenAlert,
}) {
  // Derive historical benchmarks strictly from actual stored price history
  const historyPrices = (priceHistory || [])
    .map((h) => Number(h?.price))
    .filter((v) => Number.isFinite(v) && v > 0);
  const hasHistory = historyPrices.length > 0;
  const hasCurrentPrice = currentPrice !== null && currentPrice !== undefined && Number(currentPrice) > 0;
  const curPriceNum = hasCurrentPrice ? Number(currentPrice) : null;

  const allTimeLow = hasHistory ? Math.min(...historyPrices) : null;
  const averagePrice = hasHistory
    ? Math.round(historyPrices.reduce((a, b) => a + b, 0) / historyPrices.length)
    : null;

  // Use the backend's actual calculated Smart Shopping Score (0-100)
  const rawScore =
    smartScore?.total_score !== undefined && smartScore?.total_score !== null
      ? Number(smartScore.total_score)
      : dealScore !== undefined && dealScore !== null
        ? Number(dealScore)
        : null;
  const hasScore = rawScore !== null && Number.isFinite(rawScore);
  const score = hasScore ? Math.max(0, Math.min(100, Math.round(rawScore * 10) / 10)) : null;

  const recommendation = buyAdvice?.recommendation || smartScore?.grade || null;
  const isLowerThanAverage = curPriceNum !== null && averagePrice !== null && curPriceNum <= averagePrice;
  const isHigherThanAverage = curPriceNum !== null && averagePrice !== null && curPriceNum > averagePrice * 1.05;
  const components = Array.isArray(smartScore?.components) ? smartScore.components : [];

  let verdictText = recommendation || 'Insufficient Data';
  let verdictColor =
    'text-slate-600 bg-slate-100 border-slate-300 dark:bg-zinc-800/70 dark:border-zinc-700 dark:text-zinc-300';
  let verdictIcon = 'ℹ️';

  if (recommendation === 'BUY NOW' || (hasScore && score >= 75)) {
    verdictText = recommendation || 'Very Good Deal';
    verdictColor =
      'text-emerald-700 bg-emerald-50 border-emerald-300 dark:bg-emerald-950/40 dark:border-emerald-700 dark:text-emerald-300';
    verdictIcon = '🔥';
  } else if (recommendation === 'GOOD DEAL' || (hasScore && score >= 55)) {
    verdictText = recommendation || 'Good Deal';
    verdictColor =
      'text-indigo-700 bg-indigo-50 border-indigo-300 dark:bg-indigo-950/40 dark:border-indigo-700 dark:text-indigo-300';
    verdictIcon = '⚖️';
  } else if (recommendation === 'WAIT' || (hasScore && score < 55)) {
    verdictText = recommendation || 'Wait';
    verdictColor =
      'text-amber-700 bg-amber-50 border-amber-300 dark:bg-amber-950/40 dark:border-amber-700 dark:text-amber-300';
    verdictIcon = '⏳';
  }

  // Needle angle for 180-deg speedometer arc: 0 -> -90 deg, 100 -> +90 deg
  const needleAngle = hasScore ? -90 + (score / 100) * 180 : -90;

  return (
    <div className="rounded-2xl bg-white dark:bg-[#18181B] border border-slate-200/90 dark:border-zinc-800 p-4 sm:p-5 shadow-xs space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between pb-2 border-b border-slate-100 dark:border-zinc-800">
        <div className="flex items-center gap-2">
          <Flame className="w-4 h-4 text-amber-500" />
          <h3 className="text-xs sm:text-sm font-bold text-slate-900 dark:text-white">Deal Scanner</h3>
        </div>
        <span className="text-[10px] sm:text-[11px] font-mono text-slate-400 dark:text-zinc-500 font-semibold tracking-wider uppercase">
          {smartScore?.confidence ? `${smartScore.confidence} Confidence` : 'Smart Score'}
        </span>
      </div>

      <div className="space-y-4">
        {/* Top Row: Verdict Pill & Speedometer Gauge */}
        <div className="flex items-center justify-between gap-3">
          <div className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border text-xs font-semibold ${verdictColor}`}>
            <span>{verdictIcon}</span>
            <span>{verdictText}</span>
          </div>

          <div className="flex flex-col items-center">
            <div className="relative w-28 h-14 overflow-hidden">
              <svg viewBox="0 0 100 50" className="w-full h-full">
                <path
                  d="M 10 50 A 40 40 0 0 1 90 50"
                  fill="none"
                  stroke="#E2E8F0"
                  strokeWidth="8"
                  strokeLinecap="round"
                  className="dark:stroke-zinc-800"
                />
                <path
                  d="M 10 50 A 40 40 0 0 1 35 18"
                  fill="none"
                  stroke="#EF4444"
                  strokeWidth="8"
                  strokeLinecap="round"
                />
                <path
                  d="M 35 18 A 40 40 0 0 1 65 18"
                  fill="none"
                  stroke="#F59E0B"
                  strokeWidth="8"
                  strokeLinecap="round"
                />
                <path
                  d="M 65 18 A 40 40 0 0 1 90 50"
                  fill="none"
                  stroke="#10B981"
                  strokeWidth="8"
                  strokeLinecap="round"
                />
                <circle cx="50" cy="50" r="5" fill="#334155" className="dark:fill-zinc-300" />
                {hasScore && (
                  <line
                    x1="50"
                    y1="50"
                    x2="50"
                    y2="16"
                    stroke="#1E293B"
                    strokeWidth="2.5"
                    strokeLinecap="round"
                    className="dark:stroke-white transition-transform duration-700 ease-out origin-[50px_50px]"
                    style={{
                      transform: `rotate(${needleAngle}deg)`,
                    }}
                  />
                )}
              </svg>
            </div>
            <span className="text-[11px] font-mono font-bold text-slate-700 dark:text-zinc-300 -mt-1">
              {hasScore ? (
                <>
                  Score <span className="text-indigo-600 dark:text-indigo-400">{score}/100</span>
                </>
              ) : (
                <span className="text-slate-400 dark:text-zinc-500">Score unavailable</span>
              )}
            </span>
          </div>
        </div>

        {/* Dynamic Context Banner */}
        {isLowerThanAverage ? (
          <div className="p-2.5 rounded-xl bg-emerald-50/80 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800/60 flex items-start gap-2 text-xs">
            <TrendingDown className="w-4 h-4 text-emerald-600 dark:text-emerald-400 shrink-0 mt-0.5" />
            <div>
              <span className="font-bold text-emerald-900 dark:text-emerald-200 block">
                At or Below Recorded Average ({formatPrice(averagePrice, currency)})
              </span>
              <span className="text-[11px] text-emerald-700 dark:text-emerald-300/90 leading-tight block">
                {allTimeLow !== null
                  ? `Lowest recorded price: ${formatPrice(allTimeLow, currency)}.`
                  : 'Based on recorded store history.'}
              </span>
            </div>
          </div>
        ) : isHigherThanAverage ? (
          <div className="p-2.5 rounded-xl bg-rose-50/80 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800/60 flex items-start gap-2 text-xs">
            <AlertTriangle className="w-4 h-4 text-rose-600 dark:text-rose-400 shrink-0 mt-0.5" />
            <div>
              <span className="font-bold text-rose-900 dark:text-rose-200 block">
                Above Recorded Average ({formatPrice(averagePrice, currency)})
              </span>
              <span className="text-[11px] text-rose-700 dark:text-rose-300/90 leading-tight block">
                {allTimeLow !== null
                  ? `Previously recorded as low as ${formatPrice(allTimeLow, currency)}.`
                  : 'Consider setting a price alert before buying.'}
              </span>
            </div>
          </div>
        ) : null}

        {/* Real Backend Smart Shopping Score Breakdown */}
        <div className="space-y-1.5 pt-1">
          <div className="flex items-center justify-between text-[11px] font-bold text-slate-500 dark:text-zinc-400 pb-1 border-b border-slate-100 dark:border-zinc-800">
            <span>Smart Score Breakdown</span>
            <span className="font-mono">Pts</span>
          </div>

          {components.length > 0 ? (
            <div className="space-y-1.5 text-xs font-mono">
              {components.map((comp) => (
                <div
                  key={comp.name}
                  className="flex items-center justify-between gap-2 text-slate-700 dark:text-zinc-300"
                  title={comp.explanation}
                >
                  <span className="text-[11px] truncate">{comp.name}</span>
                  <div className="flex items-center gap-1.5 shrink-0">
                    <span
                      className={`w-2 h-2 rounded-full ${
                        !comp.data_available
                          ? 'bg-slate-400'
                          : comp.score / (comp.max_score || 1) >= 0.65
                            ? 'bg-emerald-500'
                            : comp.score / (comp.max_score || 1) >= 0.35
                              ? 'bg-amber-500'
                              : 'bg-rose-500'
                      }`}
                    />
                    <span className="font-bold text-slate-900 dark:text-white">
                      {Number(comp.score).toFixed(1)}/{Number(comp.max_score).toFixed(0)}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-[11px] text-slate-500 dark:text-zinc-400 py-1">
              Score breakdown is unavailable until sufficient product data is collected.
            </p>
          )}

          <p className="text-[10px] text-slate-400 dark:text-zinc-500 italic pt-1">
            {smartScore?.data_coverage_percent !== undefined
              ? `Data coverage: ${smartScore.data_coverage_percent}% across stored catalog signals.`
              : 'Calculated deterministically from verified database signals.'}
          </p>
        </div>

        {/* Trigger Alert CTA Button */}
        <div className="pt-2">
          <button
            type="button"
            onClick={onOpenAlert}
            className="w-full py-2.5 px-3 rounded-xl bg-slate-100 hover:bg-slate-200 dark:bg-zinc-800 dark:hover:bg-zinc-700 text-slate-800 dark:text-zinc-200 text-xs font-semibold flex items-center justify-center gap-1.5 transition-colors cursor-pointer border border-slate-200 dark:border-zinc-700 shadow-2xs"
          >
            <Bell className="w-3.5 h-3.5 text-indigo-600 dark:text-indigo-400" />
            <span>Set price drop alert to buy later</span>
          </button>
        </div>
      </div>
    </div>
  );
}
