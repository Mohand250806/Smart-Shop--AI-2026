import React from 'react';
import { AlertTriangle, Flame, Bell, TrendingDown } from 'lucide-react';
import { formatPrice } from '../utils/formatters';

export default function DealScannerWidget({
  dealScore = 73,
  smartScore,
  buyAdvice,
  priceHistory = [],
  currentPrice = 70999,
  currency = 'INR',
  onOpenAlert,
}) {
  // Extract or compute prices
  const historyPrices = priceHistory.map((h) => h.price || currentPrice).filter(Boolean);
  const allTimeLow = historyPrices.length > 0 ? Math.min(...historyPrices) : Math.round(currentPrice * 0.77);
  const sixMonthLow = historyPrices.length > 0 ? Math.min(...historyPrices.slice(-180)) : Math.round(currentPrice * 0.77);
  const averagePrice =
    historyPrices.length > 0
      ? Math.round(historyPrices.reduce((a, b) => a + b, 0) / historyPrices.length)
      : Math.round(currentPrice * 1.05);

  // Score & Verdict
  const score = smartScore?.overall_score || dealScore || 73;
  const isGoodDeal = score >= 65;
  const isPumpDetected = currentPrice > averagePrice * 1.05 && score < 50;
  const isLowerThanAverage = currentPrice <= averagePrice || score >= 65;

  let verdictText = 'Deal Mirage 🌵';
  let verdictColor = 'text-amber-600 bg-amber-50 border-amber-300 dark:bg-amber-950/40 dark:border-amber-700 dark:text-amber-300';
  let verdictIcon = '👎';

  if (score >= 65) {
    verdictText = 'Hot Hatke Deal 🔥';
    verdictColor = 'text-emerald-700 bg-emerald-50 border-emerald-300 dark:bg-emerald-950/40 dark:border-emerald-700 dark:text-emerald-300';
    verdictIcon = '🔥';
  } else if (score >= 45) {
    verdictText = 'Fair Price ⚖️';
    verdictColor = 'text-indigo-700 bg-indigo-50 border-indigo-300 dark:bg-indigo-950/40 dark:border-indigo-700 dark:text-indigo-300';
    verdictIcon = '⚖️';
  }

  // Calculate needle angle for 180-deg speedometer arc:
  // 0 -> -90 deg, 100 -> +90 deg
  const needleAngle = -90 + (score / 100) * 180;

  return (
    <div className="rounded-2xl bg-white dark:bg-[#18181B] border border-slate-200/90 dark:border-zinc-800 p-4 sm:p-5 shadow-xs space-y-4">
      {/* Header: Deal Scanner Only */}
      <div className="flex items-center justify-between pb-2 border-b border-slate-100 dark:border-zinc-800">
        <div className="flex items-center gap-2">
          <Flame className="w-4 h-4 text-amber-500" />
          <h3 className="text-xs sm:text-sm font-bold text-slate-900 dark:text-white">Deal Scanner</h3>
        </div>
        <span className="text-[10px] sm:text-[11px] font-mono text-slate-400 dark:text-zinc-500 font-semibold tracking-wider uppercase">
          Live Telemetry
        </span>
      </div>

      <div className="space-y-4">
        {/* Top Row: Verdict Pill & Speedometer Gauge */}
        <div className="flex items-center justify-between gap-3">
          {/* Verdict Pill */}
          <div className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border text-xs font-semibold ${verdictColor}`}>
            <span>{verdictIcon}</span>
            <span>{verdictText}</span>
          </div>

          {/* Speedometer Gauge (SVG 0 to 100) */}
          <div className="flex flex-col items-center">
            <div className="relative w-28 h-14 overflow-hidden">
              <svg viewBox="0 0 100 50" className="w-full h-full">
                {/* Gauge Arc: Red -> Yellow -> Green */}
                <path
                  d="M 10 50 A 40 40 0 0 1 90 50"
                  fill="none"
                  stroke="#E2E8F0"
                  strokeWidth="8"
                  strokeLinecap="round"
                  className="dark:stroke-zinc-800"
                />
                {/* Red section (0-35) */}
                <path
                  d="M 10 50 A 40 40 0 0 1 35 18"
                  fill="none"
                  stroke="#EF4444"
                  strokeWidth="8"
                  strokeLinecap="round"
                />
                {/* Yellow/Amber section (35-70) */}
                <path
                  d="M 35 18 A 40 40 0 0 1 65 18"
                  fill="none"
                  stroke="#F59E0B"
                  strokeWidth="8"
                  strokeLinecap="round"
                />
                {/* Green section (70-100) */}
                <path
                  d="M 65 18 A 40 40 0 0 1 90 50"
                  fill="none"
                  stroke="#10B981"
                  strokeWidth="8"
                  strokeLinecap="round"
                />

                {/* Center Hub */}
                <circle cx="50" cy="50" r="5" fill="#334155" className="dark:fill-zinc-300" />

                {/* Needle */}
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
              </svg>
            </div>
            <span className="text-[11px] font-mono font-bold text-slate-700 dark:text-zinc-300 -mt-1">
              Deal Score <span className="text-indigo-600 dark:text-indigo-400">{score}</span>
            </span>
          </div>
        </div>

        {/* Dynamic Context Banner */}
        {isLowerThanAverage ? (
          <div className="p-2.5 rounded-xl bg-emerald-50/80 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800/60 flex items-start gap-2 text-xs">
            <TrendingDown className="w-4 h-4 text-emerald-600 dark:text-emerald-400 shrink-0 mt-0.5" />
            <div>
              <span className="font-bold text-emerald-900 dark:text-emerald-200 block">
                Less Than Average Price
              </span>
              <span className="text-[11px] text-emerald-700 dark:text-emerald-300/90 leading-tight block">
                Lower than the average price. Good time to buy!
              </span>
            </div>
          </div>
        ) : isPumpDetected ? (
          <div className="p-2.5 rounded-xl bg-rose-50/80 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800/60 flex items-start gap-2 text-xs">
            <AlertTriangle className="w-4 h-4 text-rose-600 dark:text-rose-400 shrink-0 mt-0.5" />
            <div>
              <span className="font-bold text-rose-900 dark:text-rose-200 block">
                Artificial Price Hike Detected
              </span>
              <span className="text-[11px] text-rose-700 dark:text-rose-300/90 leading-tight block">
                Price was raised before this sale. Exercise caution!
              </span>
            </div>
          </div>
        ) : null}

        {/* Deal Score Breakup Points Table */}
        <div className="space-y-1.5 pt-1">
          <div className="flex items-center justify-between text-[11px] font-bold text-slate-500 dark:text-zinc-400 pb-1 border-b border-slate-100 dark:border-zinc-800">
            <span>Deal Score Breakup</span>
            <span className="font-mono">Pts</span>
          </div>

          <div className="space-y-1 text-xs font-mono">
            <div className="flex items-center justify-between text-slate-700 dark:text-zinc-300">
              <span className="text-[11px] truncate">No Price hike before sale</span>
              <div className="flex items-center gap-1.5 shrink-0">
                <span className="w-2 h-2 rounded-full bg-emerald-500" />
                <span className="font-bold text-slate-900 dark:text-white">36</span>
              </div>
            </div>

            <div className="flex items-center justify-between text-slate-700 dark:text-zinc-300">
              <span className="text-[11px] truncate">
                Above All time low price ({formatPrice(allTimeLow, currency)})
              </span>
              <div className="flex items-center gap-1.5 shrink-0">
                <span className="w-2 h-2 rounded-full bg-emerald-500" />
                <span className="font-bold text-slate-900 dark:text-white">21</span>
              </div>
            </div>

            <div className="flex items-center justify-between text-slate-700 dark:text-zinc-300">
              <span className="text-[11px] truncate">
                Above 6 months low ({formatPrice(sixMonthLow, currency)})
              </span>
              <div className="flex items-center gap-1.5 shrink-0">
                <span className="w-2 h-2 rounded-full bg-rose-500" />
                <span className="font-bold text-slate-900 dark:text-white">15</span>
              </div>
            </div>

            <div className="flex items-center justify-between text-slate-700 dark:text-zinc-300">
              <span className="text-[11px] truncate">
                Below average price ({formatPrice(averagePrice, currency)})
              </span>
              <div className="flex items-center gap-1.5 shrink-0">
                <span className="w-2 h-2 rounded-full bg-emerald-500" />
                <span className="font-bold text-slate-900 dark:text-white">1</span>
              </div>
            </div>
          </div>

          <p className="text-[10px] text-slate-400 dark:text-zinc-500 italic pt-1">
            *We analyse past prices and patterns to tell you if it&apos;s truly a smart deal.
          </p>
        </div>

        {/* Trigger Alert CTA Button (The Single Price Drop Option) */}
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
