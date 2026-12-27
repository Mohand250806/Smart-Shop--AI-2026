import React, { useId, useMemo, useState } from 'react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  Activity,
  AlertCircle,
  BellPlus,
  Bot,
  CheckCircle2,
  Clock,
  Radio,
  ShieldCheck,
  Sparkles,
  TrendingDown,
  TrendingUp,
  Zap,
} from 'lucide-react';
import { formatDate, formatPrice, formatShortDate } from '../utils/formatters';

export default function PriceHistoryChart({
  history = [],
  currency = 'INR',
  product = null,
  buyAdvice = null,
  priceIntel = null,
  onOpenAlertModal = null,
}) {
  const [timeRange, setTimeRange] = useState('90D'); // '30D' | '90D' | '1Y'
  const filterId = useId();

  const currentPrice =
    product?.lowest_price !== null && product?.lowest_price !== undefined
      ? Number(product.lowest_price)
      : history.length
        ? Number(history[history.length - 1].price)
        : null;
  const originalPrice =
    product?.highest_price !== null && product?.highest_price !== undefined
      ? Number(product.highest_price)
      : null;

  // Build chart strictly from actual stored price history records (never fabricate points)
  const chartData = useMemo(() => {
    const days = timeRange === '30D' ? 30 : timeRange === '90D' ? 90 : 365;
    const now = new Date();
    const cutoff = new Date(now.getTime() - days * 24 * 60 * 60 * 1000);

    return (history || [])
      .filter((pt) => pt && pt.price !== null && pt.price !== undefined && Number(pt.price) > 0 && (!pt.recorded_at || new Date(pt.recorded_at) >= cutoff))
      .map((pt) => ({
        date: formatShortDate(pt.recorded_at),
        fullDate: formatDate(pt.recorded_at),
        price: Number(pt.price),
        store: pt.store_name || product?.lowest_store_name || 'Store',
        timestamp: new Date(pt.recorded_at || now).getTime(),
      }))
      .sort((a, b) => a.timestamp - b.timestamp);
  }, [history, timeRange, product]);

  const prices = chartData.map((d) => d.price);
  const hasChartData = chartData.length >= 2;
  const minPrice = prices.length ? Math.min(...prices) : (priceIntel?.historical_min_price ?? null);
  const maxPrice = prices.length ? Math.max(...prices) : (priceIntel?.historical_max_price ?? null);
  const avgPrice = prices.length
    ? Math.round(prices.reduce((a, b) => a + b, 0) / prices.length)
    : (priceIntel?.historical_avg_price ?? null);

  // Compute intelligent Y-Axis domain with 10% breathing room to prevent clipping
  const yDomain = useMemo(() => {
    if (!minPrice || !maxPrice) return ['auto', 'auto'];
    if (minPrice === maxPrice) {
      return [Math.round(minPrice * 0.9), Math.round(maxPrice * 1.1)];
    }
    const spread = maxPrice - minPrice;
    const padding = Math.max(spread * 0.18, 500);
    return [Math.max(0, Math.round(minPrice - padding)), Math.round(maxPrice + padding)];
  }, [minPrice, maxPrice]);

  // Modern Glass Tooltip
  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      const data = payload[0].payload;
      const isLowest = data.price <= minPrice;
      return (
        <div className="rounded-2xl border border-slate-200 dark:border-zinc-700 bg-white/95 dark:bg-[#18181B]/95 p-3.5 shadow-xl backdrop-blur-xl space-y-1.5 min-w-[170px]">
          <div className="flex items-center justify-between gap-2 text-[11px] text-slate-500 dark:text-zinc-400 font-mono">
            <span>{data.fullDate || label}</span>
            <span className="px-1.5 py-0.2 rounded bg-slate-100 dark:bg-zinc-800 font-sans font-semibold text-[10px] text-slate-700 dark:text-zinc-300">
              {data.store}
            </span>
          </div>

          <div className="flex items-baseline gap-2 pt-0.5">
            <span className="font-mono text-lg font-black text-slate-900 dark:text-white">
              {formatPrice(data.price, currency)}
            </span>
            {isLowest && (
              <span className="text-[10px] font-bold text-emerald-600 dark:text-emerald-400 font-mono uppercase bg-emerald-50 dark:bg-emerald-950/60 px-1.5 py-0.2 rounded">
                Period Low
              </span>
            )}
          </div>

          {originalPrice > data.price && (
            <p className="text-[10px] text-emerald-600 dark:text-emerald-400 font-mono">
              Save ₹{(originalPrice - data.price).toLocaleString('en-IN')} vs Peak
            </p>
          )}
        </div>
      );
    }
    return null;
  };

  const isBuyRecommended =
    buyAdvice?.recommendation?.toLowerCase().includes('buy') ||
    (currentPrice !== null && avgPrice !== null && currentPrice <= avgPrice);
  const adviceBadge =
    buyAdvice?.recommendation ||
    (currentPrice !== null && avgPrice !== null
      ? currentPrice <= avgPrice
        ? 'GOOD DEAL'
        : 'STABLE PRICE'
      : 'INSUFFICIENT DATA');

  return (
    <section aria-labelledby="price-history-heading" className="space-y-5">
      {/* Header & Controls Row */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-1">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-2xl bg-gradient-to-tr from-indigo-600 to-cyan-500 flex items-center justify-center text-white shadow-md shadow-indigo-500/20 shrink-0">
            <TrendingDown className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2
                id="price-history-heading"
                className="text-lg sm:text-xl font-bold text-slate-900 dark:text-white font-sans tracking-tight"
              >
                Historical Price Intelligence
              </h2>
              <span className="hidden sm:inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-mono font-bold bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
                Live Telemetry
              </span>
            </div>
            <p className="text-xs text-slate-500 dark:text-zinc-400 mt-0.5">
              Verified multi-store pricing telemetry across recording intervals
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3 flex-wrap sm:flex-nowrap">
          {/* Time Range Selector */}
          <div className="flex items-center bg-slate-100 dark:bg-zinc-800/90 p-1 rounded-xl border border-slate-200/80 dark:border-zinc-700/80 shadow-2xs">
            {['30D', '90D', '1Y'].map((range) => (
              <button
                key={range}
                type="button"
                onClick={() => setTimeRange(range)}
                className={`px-3 py-1.5 text-xs font-mono font-bold rounded-lg transition-all cursor-pointer ${
                  timeRange === range
                    ? 'bg-white dark:bg-zinc-900 text-indigo-600 dark:text-indigo-400 shadow-xs border border-slate-200/90 dark:border-zinc-700'
                    : 'text-slate-600 dark:text-zinc-400 hover:text-slate-900 dark:hover:text-white'
                }`}
              >
                {range}
              </button>
            ))}
          </div>

          {/* Price Alert Action Button */}
          {onOpenAlertModal && (
            <button
              type="button"
              onClick={onOpenAlertModal}
              className="flex items-center gap-2 rounded-xl bg-gradient-to-r from-amber-500 to-amber-600 hover:from-amber-600 hover:to-amber-700 text-white font-bold text-xs px-4 py-2 shadow-sm shadow-amber-500/25 active:scale-95 transition-all cursor-pointer shrink-0"
            >
              <BellPlus className="w-4 h-4" />
              <span>Set Price-Drop Alert</span>
            </button>
          )}
        </div>
      </div>

      {/* 4 Clean Telemetric Metric Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3.5">
        {/* Card 1: Current Lowest */}
        <div className="p-4 rounded-2xl bg-white dark:bg-[#18181B] border border-slate-200/90 dark:border-zinc-800 shadow-2xs hover:border-indigo-300 dark:hover:border-indigo-800 transition-all space-y-1.5">
          <div className="flex items-center justify-between text-slate-500 dark:text-zinc-400 text-xs">
            <span className="font-mono text-[11px] font-semibold uppercase tracking-wider">Current Lowest</span>
            <span className="p-1 rounded-lg bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400">
              <Sparkles className="w-3.5 h-3.5" />
            </span>
          </div>
          <div className="font-mono text-xl sm:text-2xl font-black text-slate-900 dark:text-white">
            {formatPrice(currentPrice, currency)}
          </div>
          <div className="text-[11px] text-indigo-600 dark:text-indigo-400 font-sans font-medium flex items-center gap-1">
            <CheckCircle2 className="w-3 h-3" />
            <span>Active Best Retail Deal</span>
          </div>
        </div>

        {/* Card 2: Lowest Recorded */}
        <div className="p-4 rounded-2xl bg-white dark:bg-[#18181B] border border-slate-200/90 dark:border-zinc-800 shadow-2xs hover:border-emerald-300 dark:hover:border-emerald-800 transition-all space-y-1.5">
          <div className="flex items-center justify-between text-slate-500 dark:text-zinc-400 text-xs">
            <span className="font-mono text-[11px] font-semibold uppercase tracking-wider">Lowest Recorded</span>
            <span className="p-1 rounded-lg bg-emerald-50 dark:bg-emerald-950/60 text-emerald-600 dark:text-emerald-400">
              <TrendingDown className="w-3.5 h-3.5" />
            </span>
          </div>
          <div className="font-mono text-xl sm:text-2xl font-black text-emerald-600 dark:text-emerald-400">
            {formatPrice(minPrice, currency)}
          </div>
          <div className="text-[11px] text-emerald-700 dark:text-emerald-300 font-sans font-medium">
            All-Time Lowest Benchmark
          </div>
        </div>

        {/* Card 3: Period Average */}
        <div className="p-4 rounded-2xl bg-white dark:bg-[#18181B] border border-slate-200/90 dark:border-zinc-800 shadow-2xs hover:border-slate-300 dark:hover:border-zinc-700 transition-all space-y-1.5">
          <div className="flex items-center justify-between text-slate-500 dark:text-zinc-400 text-xs">
            <span className="font-mono text-[11px] font-semibold uppercase tracking-wider">Period Average</span>
            <span className="p-1 rounded-lg bg-slate-100 dark:bg-zinc-800 text-slate-600 dark:text-zinc-400">
              <Clock className="w-3.5 h-3.5" />
            </span>
          </div>
          <div className="font-mono text-xl sm:text-2xl font-black text-slate-800 dark:text-zinc-200">
            {formatPrice(avgPrice, currency)}
          </div>
          <div className="text-[11px] text-slate-500 dark:text-zinc-400 font-sans font-medium">
            {timeRange} Market Mean
          </div>
        </div>

        {/* Card 4: Highest Peak */}
        <div className="p-4 rounded-2xl bg-white dark:bg-[#18181B] border border-slate-200/90 dark:border-zinc-800 shadow-2xs hover:border-rose-300 dark:hover:border-rose-800 transition-all space-y-1.5">
          <div className="flex items-center justify-between text-slate-500 dark:text-zinc-400 text-xs">
            <span className="font-mono text-[11px] font-semibold uppercase tracking-wider">Highest Peak</span>
            <span className="p-1 rounded-lg bg-rose-50 dark:bg-rose-950/60 text-rose-600 dark:text-rose-400">
              <TrendingUp className="w-3.5 h-3.5" />
            </span>
          </div>
          <div className="font-mono text-xl sm:text-2xl font-black text-rose-600 dark:text-rose-400">
            {formatPrice(maxPrice, currency)}
          </div>
          <div className="text-[11px] text-rose-600 dark:text-rose-400 font-sans font-medium">
            Historical Ceiling Price
          </div>
        </div>
      </div>

      {/* Interactive Responsive Chart Container */}
      <div className="rounded-3xl bg-white dark:bg-[#18181B] border border-slate-200/90 dark:border-zinc-800 p-5 sm:p-6 shadow-2xs space-y-4">
        <div className="flex items-center justify-between text-xs text-slate-500 dark:text-zinc-400 px-1">
          <span className="font-mono font-semibold flex items-center gap-1.5">
            <Activity className="w-3.5 h-3.5 text-indigo-500" />
            <span>Price Trendline ({timeRange})</span>
          </span>
          <span className="font-mono text-[11px]">
            Hover over chart for date & retailer telemetry
          </span>
        </div>

        <div className="h-64 sm:h-76 w-full flex items-center justify-center">
          {hasChartData ? (
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData} margin={{ top: 16, right: 24, left: 16, bottom: 8 }}>
                <defs>
                  <linearGradient id="priceGradientTheme" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#6366f1" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#06b6d4" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" strokeOpacity={0.6} />
                <XAxis
                  dataKey="date"
                  stroke="#64748b"
                  fontSize={11}
                  fontFamily="monospace"
                  tickLine={false}
                  axisLine={{ stroke: '#cbd5e1' }}
                  dy={6}
                />
                <YAxis
                  width={76}
                  stroke="#64748b"
                  fontSize={11}
                  fontFamily="monospace"
                  tickLine={false}
                  axisLine={{ stroke: '#cbd5e1' }}
                  domain={yDomain}
                  tickFormatter={(val) => `₹${Number(val).toLocaleString('en-IN')}`}
                />
                <Tooltip content={<CustomTooltip />} />
                <Area
                  type="monotone"
                  dataKey="price"
                  stroke="#4f46e5"
                  strokeWidth={3}
                  fillOpacity={1}
                  fill="url(#priceGradientTheme)"
                  activeDot={{
                    r: 6,
                    fill: '#4f46e5',
                    stroke: '#ffffff',
                    strokeWidth: 2.5,
                  }}
                />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <div className="text-center px-4 space-y-2">
              <AlertCircle className="w-8 h-8 text-slate-400 dark:text-zinc-500 mx-auto" />
              <p className="text-sm font-semibold text-slate-700 dark:text-zinc-200">
                Not enough recorded price history for {timeRange}
              </p>
              <p className="text-xs text-slate-500 dark:text-zinc-400 max-w-md">
                {chartData.length === 1
                  ? `Only 1 snapshot recorded so far (${formatPrice(chartData[0].price, currency)} on ${chartData[0].fullDate}). Additional snapshots will plot the trendline automatically.`
                  : 'No historical price snapshots have been recorded in this timeframe yet. Set a price-drop alert to start tracking.'}
              </p>
            </div>
          )}
        </div>
      </div>

      {/* AI Price Intelligence Synthesis Banner */}
      <div className="rounded-2xl border border-indigo-100 dark:border-indigo-950/60 bg-gradient-to-r from-indigo-50/80 via-white to-emerald-50/60 dark:from-indigo-950/20 dark:via-[#18181B] dark:to-emerald-950/20 p-5 flex flex-col md:flex-row items-start md:items-center justify-between gap-4 shadow-2xs">
        <div className="flex items-start gap-3">
          <div className="p-2.5 rounded-xl bg-indigo-100 dark:bg-indigo-900/50 text-indigo-700 dark:text-indigo-300 shrink-0 mt-0.5">
            <Bot className="w-5 h-5" />
          </div>
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <span
                className={`px-2.5 py-0.5 rounded-full text-[11px] font-mono font-bold border ${
                  isBuyRecommended
                    ? 'bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800'
                    : 'bg-amber-50 dark:bg-amber-950/60 text-amber-700 dark:text-amber-300 border-amber-200 dark:border-amber-800'
                }`}
              >
                {adviceBadge}
              </span>
              <h3 className="text-sm font-bold text-slate-900 dark:text-white font-sans">
                AI Price Intelligence Synthesis
              </h3>
            </div>
            <p className="text-xs text-slate-600 dark:text-zinc-300 leading-relaxed max-w-2xl">
              {buyAdvice?.ai_summary ||
                buyAdvice?.supporting_reasons?.[0] ||
                (currentPrice !== null && avgPrice !== null && currentPrice <= avgPrice
                  ? `Current lowest price of ${formatPrice(currentPrice, currency)} is at or below the recorded ${timeRange} average (${formatPrice(avgPrice, currency)}).`
                  : 'Not enough recorded historical snapshots yet to determine buy timing reliably. Set a price-drop alert to monitor future drops.')}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 font-mono text-xs text-slate-500 dark:text-zinc-400 shrink-0 self-end md:self-center bg-white/60 dark:bg-zinc-800/60 px-3 py-1.5 rounded-xl border border-slate-200/60 dark:border-zinc-700/60">
          <ShieldCheck className="w-4 h-4 text-emerald-500" />
          <span>Confidence: {buyAdvice?.data_confidence || 'Low'}</span>
        </div>
      </div>
    </section>
  );
}
