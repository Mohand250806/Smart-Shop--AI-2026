import React, { useState } from 'react';
import {
  X,
  Sparkles,
  TrendingDown,
  Clock,
  CheckCircle2,
  AlertTriangle,
  Bell,
  Scale,
  Heart,
  ShoppingBag,
  Star,
  Check,
  ShieldCheck,
  Sliders,
  DollarSign
} from 'lucide-react';
import { useShop } from '../context/ShopContext';

export default function InsightsModal() {
  const {
    isInsightsOpen,
    closeInsights,
    activeInsightProduct: product,
    addToCart,
    toggleWishlist,
    isWishlisted,
    togglePriceAlert,
    isAlertActive,
    getAlert,
    setAlertTargetPrice,
    toggleCompare,
    comparisonList
  } = useShop();

  const [hoveredPoint, setHoveredPoint] = useState(null);
  const [targetInput, setTargetInput] = useState('');
  const [addedRecently, setAddedRecently] = useState(false);

  if (!isInsightsOpen || !product) return null;

  const isInWishlist = isWishlisted(product.id);
  const isAlertOn = isAlertActive(product.id);
  const currentAlert = getAlert(product.id);
  const isCompared = comparisonList.includes(product.id);

  const defaultTarget = Math.round(product.price * 0.9);
  const alertTarget = currentAlert?.targetPrice || defaultTarget;

  const handleAddCart = () => {
    addToCart(product, 1);
    setAddedRecently(true);
    setTimeout(() => setAddedRecently(false), 1600);
  };

  const handleAlertToggle = () => {
    const custom = targetInput ? Number(targetInput) : alertTarget;
    togglePriceAlert(product.id, custom);
  };

  const handleUpdateTarget = (e) => {
    e.preventDefault();
    if (!targetInput) return;
    setAlertTargetPrice(product.id, Number(targetInput));
    setTargetInput('');
  };

  // 90-day price history SVG setup
  const history = product.priceHistory;
  const minPrice = Math.min(...history.map(h => h.price));
  const maxPrice = Math.max(...history.map(h => h.price));
  const priceRange = maxPrice - minPrice || 1;

  const svgWidth = 600;
  const svgHeight = 160;
  const padX = 30;
  const padY = 24;

  const chartPoints = history.map((pt, i) => {
    const x = padX + (i / (history.length - 1)) * (svgWidth - padX * 2);
    const y = svgHeight - padY - ((pt.price - minPrice) / priceRange) * (svgHeight - padY * 2);
    return { ...pt, x, y };
  });

  const polylineStr = chartPoints.map(p => `${p.x},${p.y}`).join(' ');
  const areaStr = `${chartPoints[0].x},${svgHeight - padY} ${polylineStr} ${chartPoints[chartPoints.length - 1].x},${svgHeight - padY}`;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-md overflow-y-auto">
      <div className="relative w-full max-w-4xl my-8 rounded-3xl bg-white dark:bg-zinc-900 border border-slate-200 dark:border-zinc-800 shadow-2xl overflow-hidden animate-fade-in-up">
        {/* Modal Top Bar */}
        <div className="p-5 sm:p-6 border-b border-slate-200 dark:border-zinc-800 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-xl bg-indigo-50 dark:bg-indigo-950/80 text-indigo-600 dark:text-indigo-400 flex items-center justify-center">
              <Sparkles className="w-5 h-5 animate-pulse" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-[11px] font-mono font-bold uppercase tracking-wider text-slate-400">
                  {product.brand}
                </span>
                <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-indigo-50 dark:bg-indigo-950 text-indigo-700 dark:text-indigo-300">
                  {product.matchScore}% AI Match
                </span>
              </div>
              <h2 className="text-base sm:text-xl font-bold text-slate-900 dark:text-white line-clamp-1 mt-0.5 font-display">
                {product.name}
              </h2>
            </div>
          </div>

          <button
            onClick={closeInsights}
            className="p-2 rounded-xl text-slate-400 hover:text-slate-700 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-zinc-800 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Modal Scrollable Body */}
        <div className="p-5 sm:p-6 space-y-6 max-h-[calc(85vh-90px)] overflow-y-auto">
          {/* Top Overview Bar */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-4 rounded-2xl bg-slate-50 dark:bg-zinc-800/50 border border-slate-200 dark:border-zinc-800">
            <div className="flex items-center gap-4">
              <img
                src={product.image}
                alt={product.name}
                className="h-16 w-16 sm:h-20 sm:w-20 rounded-xl object-cover border border-slate-200 dark:border-zinc-700"
              />
              <div>
                <div className="flex items-baseline gap-2">
                  <span className="font-mono text-2xl sm:text-3xl font-black text-slate-900 dark:text-white">
                    ${product.price}
                  </span>
                  {product.originalPrice > product.price && (
                    <span className="font-mono text-sm text-slate-400 line-through">
                      ${product.originalPrice}
                    </span>
                  )}
                  {product.discountPercent > 0 && (
                    <span className="text-xs font-mono font-bold px-2 py-0.5 rounded-md bg-rose-500/10 text-rose-600 dark:text-rose-400 border border-rose-200 dark:border-rose-900/40">
                      Save ${product.originalPrice - product.price} ({product.discountPercent}% OFF)
                    </span>
                  )}
                </div>
                <div className="mt-1 flex items-center gap-3 text-xs text-slate-500 dark:text-zinc-400 font-mono">
                  <span>90d Low: <strong className="text-emerald-600 dark:text-emerald-400">${product.historicalLow}</strong></span>
                  <span>•</span>
                  <span>90d High: ${maxPrice}</span>
                </div>
              </div>
            </div>

            {/* Quick Actions */}
            <div className="flex items-center gap-2 self-end sm:self-center">
              <button
                onClick={() => toggleWishlist(product.id)}
                className={`p-2.5 rounded-xl border transition-colors ${
                  isInWishlist
                    ? 'bg-rose-50 dark:bg-rose-950/60 border-rose-300 dark:border-rose-800 text-rose-600'
                    : 'border-slate-200 dark:border-zinc-700 text-slate-600 dark:text-zinc-300 hover:bg-slate-100'
                }`}
                title="Save Item"
              >
                <Heart className={`w-4 h-4 ${isInWishlist ? 'fill-rose-600' : ''}`} />
              </button>

              <button
                onClick={() => toggleCompare(product.id)}
                className={`p-2.5 rounded-xl border transition-colors ${
                  isCompared
                    ? 'bg-indigo-50 dark:bg-indigo-950/60 border-indigo-300 dark:border-indigo-800 text-indigo-600'
                    : 'border-slate-200 dark:border-zinc-700 text-slate-600 dark:text-zinc-300 hover:bg-slate-100'
                }`}
                title="Compare Matrix"
              >
                <Scale className="w-4 h-4" />
              </button>

              <button
                onClick={handleAddCart}
                className={`flex items-center gap-2 px-5 py-2.5 rounded-xl text-xs font-bold transition-all shadow-sm ${
                  addedRecently
                    ? 'bg-emerald-600 text-white'
                    : 'bg-slate-900 dark:bg-white text-white dark:text-zinc-900 hover:bg-emerald-600 dark:hover:bg-emerald-500 hover:text-white'
                }`}
              >
                {addedRecently ? (
                  <>
                    <Check className="w-4 h-4" />
                    <span>Added to Bag</span>
                  </>
                ) : (
                  <>
                    <ShoppingBag className="w-4 h-4" />
                    <span>Add to Bag</span>
                  </>
                )}
              </button>
            </div>
          </div>

          {/* AI Buy/Wait Verdict Card */}
          <div
            className={`p-4 sm:p-5 rounded-2xl border ${
              product.buyForecast.verdict === 'BUY NOW'
                ? 'bg-emerald-50/60 dark:bg-emerald-950/20 border-emerald-200 dark:border-emerald-800/80'
                : 'bg-amber-50/60 dark:bg-amber-950/20 border-amber-200 dark:border-amber-800/80'
            }`}
          >
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                {product.buyForecast.verdict === 'BUY NOW' ? (
                  <div className="px-3 py-1 rounded-xl bg-emerald-600 text-white text-xs font-black font-mono tracking-wider flex items-center gap-1.5 shadow-xs">
                    <TrendingDown className="w-3.5 h-3.5" />
                    <span>{product.buyForecast.verdict}</span>
                  </div>
                ) : (
                  <div className="px-3 py-1 rounded-xl bg-amber-500 text-white text-xs font-black font-mono tracking-wider flex items-center gap-1.5 shadow-xs">
                    <Clock className="w-3.5 h-3.5" />
                    <span>{product.buyForecast.verdict}</span>
                  </div>
                )}
                <span className="text-xs font-mono font-bold text-slate-700 dark:text-zinc-300">
                  AI Confidence: {product.buyForecast.confidence}%
                </span>
              </div>

              <span className="text-xs font-mono font-medium text-slate-500 dark:text-zinc-400">
                Algorithm: Volatility Decay Model v3
              </span>
            </div>

            <p className="mt-3 text-xs sm:text-sm text-slate-700 dark:text-zinc-300 leading-relaxed">
              {product.buyForecast.reason}
            </p>
          </div>

          {/* Expanded 90-Day Price History Chart */}
          <div className="p-4 sm:p-5 rounded-2xl bg-white dark:bg-zinc-850 border border-slate-200 dark:border-zinc-800">
            <div className="flex items-center justify-between mb-3">
              <div>
                <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-1.5">
                  <TrendingDown className="w-4 h-4 text-emerald-500" />
                  Expanded 90-Day Price Trajectory
                </h3>
                <p className="text-xs text-slate-500 dark:text-zinc-400">
                  Hourly verified price snapshots across major certified retailers
                </p>
              </div>

              {hoveredPoint && (
                <div className="px-2.5 py-1 rounded-lg bg-slate-900 text-white text-xs font-mono">
                  {hoveredPoint.date}: <strong className="text-emerald-400">${hoveredPoint.price}</strong>
                </div>
              )}
            </div>

            {/* SVG Interactive Chart */}
            <div className="w-full h-44 relative bg-slate-50/50 dark:bg-zinc-900/50 rounded-xl p-2 border border-slate-100 dark:border-zinc-800">
              <svg viewBox={`0 0 ${svgWidth} ${svgHeight}`} className="w-full h-full">
                <defs>
                  <linearGradient id="modalChartGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#059669" stopOpacity="0.25" />
                    <stop offset="100%" stopColor="#059669" stopOpacity="0.0" />
                  </linearGradient>
                </defs>

                {/* Horizontal Baseline Guides */}
                <line x1={padX} y1={padY} x2={svgWidth - padX} y2={padY} stroke="#94a3b8" strokeDasharray="3 3" strokeOpacity="0.25" />
                <line x1={padX} y1={svgHeight / 2} x2={svgWidth - padX} y2={svgHeight / 2} stroke="#94a3b8" strokeDasharray="3 3" strokeOpacity="0.25" />
                <line x1={padX} y1={svgHeight - padY} x2={svgWidth - padX} y2={svgHeight - padY} stroke="#94a3b8" strokeOpacity="0.3" />

                {/* Area Fill */}
                <polygon points={areaStr} fill="url(#modalChartGrad)" />

                {/* Trend Polyline */}
                <polyline
                  fill="none"
                  stroke="#059669"
                  strokeWidth="2.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  points={polylineStr}
                />

                {/* Interactive Points */}
                {chartPoints.map((pt, i) => (
                  <g key={i} className="cursor-pointer">
                    <circle
                      cx={pt.x}
                      cy={pt.y}
                      r="4"
                      fill="#ffffff"
                      stroke="#059669"
                      strokeWidth="2"
                      onMouseEnter={() => setHoveredPoint(pt)}
                      onMouseLeave={() => setHoveredPoint(null)}
                      className="hover:r-6 transition-all"
                    />
                    {/* Text Date Marker on every other point */}
                    {i % 2 === 0 && (
                      <text
                        x={pt.x}
                        y={svgHeight - 6}
                        fontSize="9"
                        fill="#94a3b8"
                        textAnchor="middle"
                        fontFamily="monospace"
                      >
                        {pt.date}
                      </text>
                    )}
                  </g>
                ))}
              </svg>
            </div>
          </div>

          {/* 1-Click Target Price-Drop Alert Toggle */}
          <div className="p-4 sm:p-5 rounded-2xl bg-indigo-50/50 dark:bg-indigo-950/20 border border-indigo-200/80 dark:border-indigo-900/50">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <div className={`p-2.5 rounded-xl ${isAlertOn ? 'bg-indigo-600 text-white' : 'bg-slate-200 dark:bg-zinc-800 text-slate-500'}`}>
                  <Bell className="w-5 h-5" />
                </div>
                <div>
                  <h4 className="text-sm font-bold text-slate-900 dark:text-white">
                    Target Price-Drop Alert
                  </h4>
                  <p className="text-xs text-slate-500 dark:text-zinc-400">
                    Notify me when price reaches <strong className="text-indigo-600 dark:text-indigo-400">${alertTarget}</strong> or lower.
                  </p>
                </div>
              </div>

              {/* Alert Toggle Button */}
              <button
                onClick={handleAlertToggle}
                className={`px-4 py-2 rounded-xl text-xs font-bold transition-all ${
                  isAlertOn
                    ? 'bg-indigo-600 text-white shadow-xs'
                    : 'bg-white dark:bg-zinc-800 text-slate-700 dark:text-zinc-200 border border-slate-300 dark:border-zinc-700 hover:border-indigo-500'
                }`}
              >
                {isAlertOn ? '✓ Alert Active' : 'Enable Alert'}
              </button>
            </div>

            {/* Custom Target Price Input */}
            <form onSubmit={handleUpdateTarget} className="mt-3 flex items-center gap-2 pt-3 border-t border-indigo-100 dark:border-indigo-900/40">
              <span className="text-xs text-slate-600 dark:text-zinc-400 font-medium">Custom Target: $</span>
              <input
                type="number"
                placeholder={String(alertTarget)}
                value={targetInput}
                onChange={(e) => setTargetInput(e.target.value)}
                className="w-24 py-1 px-2.5 rounded-lg text-xs font-mono bg-white dark:bg-zinc-900 border border-slate-300 dark:border-zinc-700 text-slate-900 dark:text-white focus:outline-none focus:ring-1 focus:ring-indigo-500"
              />
              <button
                type="submit"
                className="px-3 py-1 rounded-lg text-xs font-bold bg-slate-900 dark:bg-white text-white dark:text-zinc-900 hover:bg-indigo-600 transition-colors"
              >
                Set Target
              </button>
            </form>
          </div>

          {/* Verified Pros & Cons Digest */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Pros */}
            <div className="p-4 rounded-2xl bg-emerald-50/40 dark:bg-emerald-950/20 border border-emerald-200/80 dark:border-emerald-800/60">
              <div className="text-xs font-bold text-emerald-800 dark:text-emerald-300 flex items-center gap-1.5 mb-2.5">
                <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
                Verified Buyer Highlights (Pros)
              </div>
              <ul className="space-y-2">
                {product.sentiment.topPros.map((pro, idx) => (
                  <li key={idx} className="text-xs text-slate-700 dark:text-zinc-300 flex items-start gap-2">
                    <span className="text-emerald-500 font-bold">•</span>
                    <span>{pro}</span>
                  </li>
                ))}
              </ul>
            </div>

            {/* Cons */}
            <div className="p-4 rounded-2xl bg-amber-50/40 dark:bg-amber-950/20 border border-amber-200/80 dark:border-amber-800/60">
              <div className="text-xs font-bold text-amber-800 dark:text-amber-300 flex items-center gap-1.5 mb-2.5">
                <AlertTriangle className="w-4 h-4 text-amber-500" />
                Verified Limitations (Cons)
              </div>
              <ul className="space-y-2">
                {product.sentiment.topCons.map((con, idx) => (
                  <li key={idx} className="text-xs text-slate-700 dark:text-zinc-300 flex items-start gap-2">
                    <span className="text-amber-500 font-bold">•</span>
                    <span>{con}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>

          {/* Technical Specifications Grid */}
          <div className="p-4 sm:p-5 rounded-2xl bg-white dark:bg-zinc-850 border border-slate-200 dark:border-zinc-800">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white mb-3 flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-indigo-500" />
              Key Technical Specifications
            </h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
              {Object.entries(product.specs).map(([key, val]) => (
                <div key={key} className="p-2.5 rounded-xl bg-slate-50 dark:bg-zinc-900 border border-slate-100 dark:border-zinc-800">
                  <div className="text-[10px] font-mono uppercase tracking-wider text-slate-400">{key}</div>
                  <div className="text-xs font-semibold text-slate-900 dark:text-white mt-0.5">{val}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
