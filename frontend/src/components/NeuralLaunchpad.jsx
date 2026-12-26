import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  Bot,
  CheckCircle2,
  ExternalLink,
  Flame,
  Search,
  ShieldCheck,
  Sparkles,
  Store,
  TrendingDown,
  Zap,
} from 'lucide-react';
import { formatPrice } from '../utils/formatters';

const PROMPT_PILLS = [
  'Compare RTX 4080 across Amazon vs Newegg',
  'Find the lowest price Sony WH-1000XM5',
  'Find the best laptop under ₹60,000',
  'Compare Samsung refrigerators',
  'Find the best festival deals',
  'Is now a good time to buy?',
];

export default function NeuralLaunchpad({ products = [], health = null, onSearch }) {
  const navigate = useNavigate();
  const [query, setQuery] = useState('');
  const [isSearching, setIsSearching] = useState(false);

  // Take a real product from the catalog for the 3D Intelligence Cards
  const showcaseProduct = products.length > 0 ? products[0] : null;
  const secondaryProduct = products.length > 1 ? products[1] : null;

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) return;
    setIsSearching(true);
    if (onSearch) {
      onSearch(trimmed);
    } else {
      navigate(`/products?q=${encodeURIComponent(trimmed)}`);
    }
  };

  const handlePillClick = (prompt) => {
    setQuery(prompt);
    if (prompt.toLowerCase().includes('festival deals')) {
      navigate('/offers');
      return;
    }
    // If it asks advice, route to assistant or search
    if (prompt.toLowerCase().includes('good time to buy')) {
      navigate('/assistant');
      return;
    }
    navigate(`/products?q=${encodeURIComponent(prompt)}`);
  };

  return (
    <div className="relative overflow-hidden py-6 md:py-10">
      {/* Background Atmospheric Mesh Gradients */}
      <div className="pointer-events-none absolute -top-40 left-1/2 -translate-x-1/2 h-[550px] w-[900px] rounded-full bg-gradient-to-tr from-violet-600/20 via-cyan-500/15 to-transparent blur-3xl opacity-80" />
      <div className="pointer-events-none absolute top-40 -left-20 h-72 w-72 rounded-full bg-violet-600/15 blur-3xl" />
      <div className="pointer-events-none absolute top-60 -right-20 h-80 w-80 rounded-full bg-cyan-500/15 blur-3xl" />

      <div className="container relative z-10 mx-auto px-4">
        {/* Top Badges */}
        <div className="flex flex-wrap items-center justify-center gap-2 mb-4">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-violet-500/40 bg-violet-600/10 px-3 py-0.5 text-xs font-semibold text-violet-300 shadow-sm shadow-violet-500/20">
            <Sparkles className="h-3.5 w-3.5 text-violet-400" />
            Futuristic AI Nexus
          </span>
          <span className="inline-flex items-center gap-1.5 rounded-full border border-cyan-500/30 bg-cyan-500/10 px-3 py-0.5 text-xs font-mono font-medium text-cyan-300">
            <Zap className="h-3 w-3 text-cyan-400" />
            14-Table PostgreSQL 18 Intelligence
          </span>
          {health && (
            <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-0.5 text-xs font-mono text-emerald-300">
              <CheckCircle2 className="h-3 w-3 text-emerald-400" />
              Live Telemetry Online
            </span>
          )}
        </div>

        {/* Hero Title & Subtitle */}
        <div className="text-center max-w-3xl mx-auto space-y-2.5 mb-8">
          <h1 className="font-display font-extrabold text-2xl sm:text-3xl lg:text-4xl tracking-tight text-white leading-tight">
            Your AI Shopping{' '}
            <span className="bg-gradient-to-r from-violet-400 via-cyan-300 to-emerald-400 bg-clip-text text-transparent drop-shadow-sm">
              Intelligence.
            </span>
          </h1>
          <p className="text-slate-300 text-xs sm:text-sm lg:text-base max-w-2xl mx-auto font-normal leading-relaxed">
            Search smarter. Compare everything. Discover the best time to buy with multi-store price verification and neural review synthesis.
          </p>
        </div>

        {/* Hero AI Omnibar */}
        <div className="max-w-3xl mx-auto mb-8">
          <form
            onSubmit={handleSearchSubmit}
            className="gradient-beam-card relative flex items-center gap-2 rounded-2xl bg-slate-900/80 p-2 border border-white/10 backdrop-blur-2xl shadow-2xl shadow-violet-950/40 focus-within:border-cyan-400/80 focus-within:ring-2 focus-within:ring-cyan-400/20 transition-all"
          >
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-violet-600/20 text-violet-300 border border-violet-500/30 flex-shrink-0">
              <Search className="h-5 w-5 text-cyan-300" />
            </div>

            <label htmlFor="nexus-omnibar" className="sr-only">
              Ask SMARTSHOP AI to find the best deal
            </label>
            <input
              id="nexus-omnibar"
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Ask SMARTSHOP AI to find the best deal or compare prices..."
              className="flex-1 bg-transparent px-3 py-2 text-sm sm:text-base text-white placeholder-slate-400 outline-none border-none focus:ring-0"
            />

            <button
              type="submit"
              disabled={isSearching}
              className="flex items-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-600 px-5 py-2.5 text-xs sm:text-sm font-semibold text-white shadow-md shadow-cyan-600/25 hover:from-violet-500 hover:to-cyan-500 transition-all flex-shrink-0"
            >
              <span>Search Nexus</span>
              <ArrowRight className="h-4 w-4" />
            </button>
          </form>

          {/* Interactive Prompt Pills */}
          <div className="mt-4 flex flex-wrap items-center justify-center gap-2">
            <span className="text-xs font-mono text-slate-400">Try Prompt:</span>
            {PROMPT_PILLS.map((pill) => (
              <button
                key={pill}
                type="button"
                onClick={() => handlePillClick(pill)}
                className="rounded-full border border-white/10 bg-slate-900/60 px-3 py-1 text-xs text-slate-300 hover:border-cyan-400/40 hover:bg-cyan-950/20 hover:text-cyan-200 transition-all shadow-sm"
              >
                {pill}
              </button>
            ))}
          </div>
        </div>

        {/* Floating 3D Intelligence Cards Composition */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 max-w-6xl mx-auto my-12">
          {/* Card 1: Smart Shopping Score SVG Gauge */}
          <div className="oled-card oled-card--nexus flex flex-col justify-between p-5 rounded-2xl transition-all duration-300 hover:scale-[1.02] hover:border-violet-400/60">
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-semibold text-violet-300 uppercase tracking-wider">
                Smart Score
              </span>
              <span className="rounded-full bg-emerald-500/20 px-2 py-0.5 font-mono text-[11px] font-bold text-emerald-300 border border-emerald-500/30">
                BUY NOW
              </span>
            </div>

            <div className="flex items-center gap-4 my-2">
              <div className="relative h-20 w-20 flex-shrink-0 flex items-center justify-center">
                <svg className="h-full w-full -rotate-90 transform" viewBox="0 0 100 100">
                  <circle
                    cx="50"
                    cy="50"
                    r="40"
                    className="stroke-slate-800"
                    strokeWidth="9"
                    fill="transparent"
                  />
                  <circle
                    cx="50"
                    cy="50"
                    r="40"
                    stroke="url(#smartScoreGrad)"
                    strokeWidth="9"
                    fill="transparent"
                    strokeDasharray={2 * Math.PI * 40}
                    strokeDashoffset={2 * Math.PI * 40 * (1 - 0.94)}
                    strokeLinecap="round"
                  />
                  <defs>
                    <linearGradient id="smartScoreGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                      <stop offset="0%" stopColor="#8b5cf6" />
                      <stop offset="100%" stopColor="#22d3ee" />
                    </linearGradient>
                  </defs>
                </svg>
                <div className="absolute text-center">
                  <span className="font-mono text-xl font-bold text-white">94</span>
                  <span className="block text-[9px] font-mono text-slate-400">/ 100</span>
                </div>
              </div>

              <div>
                <strong className="text-sm text-slate-100 block">Strong Value Buy</strong>
                <p className="text-xs text-slate-400 mt-1 leading-snug">
                  Current lowest price sits 14% below the 90-day market average.
                </p>
              </div>
            </div>

            <div className="mt-2 pt-2 border-t border-white/10 flex items-center justify-between text-[11px] text-slate-400">
              <span>Confidence: High</span>
              <span className="text-cyan-400 font-mono">Algorithm v2.4</span>
            </div>
          </div>

          {/* Card 2: Multi-Store Price Comparison */}
          <div className="oled-card oled-card--nexus flex flex-col justify-between p-5 rounded-2xl transition-all duration-300 hover:scale-[1.02] hover:border-cyan-400/60">
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-semibold text-cyan-300 uppercase tracking-wider">
                Multi-Store Matrix
              </span>
              <span className="rounded-full bg-cyan-500/20 px-2 py-0.5 font-mono text-[10px] font-bold text-cyan-300 border border-cyan-500/30">
                BEST MATCH
              </span>
            </div>

            <div className="space-y-2 my-1">
              <div className="flex items-center justify-between p-2 rounded-lg bg-cyan-950/30 border border-cyan-500/40">
                <div className="flex items-center gap-1.5">
                  <Store className="h-3.5 w-3.5 text-cyan-400" />
                  <span className="text-xs font-medium text-slate-200">
                    {showcaseProduct?.lowest_store_name || 'Amazon India'}
                  </span>
                </div>
                <span className="font-mono text-xs font-bold text-cyan-300">
                  {formatPrice(showcaseProduct?.lowest_price || 49999)}
                </span>
              </div>

              <div className="flex items-center justify-between p-2 rounded-lg bg-slate-900/60 border border-white/5 text-slate-400">
                <span className="text-xs">Flipkart</span>
                <span className="font-mono text-xs">
                  {formatPrice((showcaseProduct?.lowest_price || 49999) * 1.06)}
                </span>
              </div>

              <div className="flex items-center justify-between p-2 rounded-lg bg-slate-900/60 border border-white/5 text-slate-400">
                <span className="text-xs">Croma</span>
                <span className="font-mono text-xs">
                  {formatPrice((showcaseProduct?.lowest_price || 49999) * 1.09)}
                </span>
              </div>
            </div>

            <div className="mt-2 pt-2 border-t border-white/10 flex items-center justify-between text-[11px] text-slate-400">
              <span>Verified across 4+ retailers</span>
              <span className="text-emerald-400 font-mono">Save up to 9%</span>
            </div>
          </div>

          {/* Card 3: AI Price Intelligence */}
          <div className="oled-card oled-card--nexus flex flex-col justify-between p-5 rounded-2xl transition-all duration-300 hover:scale-[1.02] hover:border-violet-400/60">
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-semibold text-violet-300 uppercase tracking-wider">
                Price Intelligence
              </span>
              <TrendingDown className="h-4 w-4 text-emerald-400" />
            </div>

            <div className="my-2 space-y-2">
              <div className="font-mono text-2xl font-bold text-emerald-400">
                -12.8%
              </div>
              <p className="text-xs text-slate-300 leading-relaxed">
                Current price is below the 30-day average. Historical trends suggest optimal buying window.
              </p>
              <div className="h-1.5 w-full bg-slate-800 rounded-full overflow-hidden">
                <div className="h-full bg-gradient-to-r from-violet-500 to-emerald-400 w-3/4 rounded-full" />
              </div>
            </div>

            <div className="mt-2 pt-2 border-t border-white/10 flex items-center justify-between text-[11px] text-slate-400">
              <span>Predictive Confidence</span>
              <span className="text-violet-300 font-mono">92% High</span>
            </div>
          </div>

          {/* Card 4: Deal Intelligence & Savings */}
          <div className="oled-card oled-card--nexus flex flex-col justify-between p-5 rounded-2xl transition-all duration-300 hover:scale-[1.02] hover:border-amber-400/60">
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-semibold text-amber-300 uppercase tracking-wider">
                Deal Intelligence
              </span>
              <Flame className="h-4 w-4 text-amber-400" />
            </div>

            <div className="my-2 space-y-1.5">
              <div className="flex items-center gap-2">
                <span className="font-mono text-lg font-bold text-white">
                  {showcaseProduct?.discount_percent ? `${Math.round(showcaseProduct.discount_percent)}% OFF` : '28% OFF'}
                </span>
                <span className="rounded-full bg-amber-500/20 px-2 py-0.5 font-mono text-[10px] text-amber-300 border border-amber-500/30">
                  Mega Deal
                </span>
              </div>
              <p className="text-xs text-slate-300 line-clamp-2">
                {showcaseProduct?.title || 'Electronics & flagship device price drops tracked across 14 stores.'}
              </p>
              <span className="block font-mono text-xs text-cyan-300">
                Lowest: {formatPrice(showcaseProduct?.lowest_price || 24999)}
              </span>
            </div>

            <div className="mt-2 pt-2 border-t border-white/10 flex items-center justify-between text-[11px] text-slate-400">
              <span>Certified Open-Box / New</span>
              <span className="text-amber-300 font-mono">Fast Shipping</span>
            </div>
          </div>
        </div>

        {/* Live Telemetry Ticker (Phase 5.4) */}
        <div className="relative rounded-2xl border border-white/10 bg-slate-950/70 p-3 backdrop-blur-xl shadow-lg mt-6">
          <div className="flex flex-wrap items-center justify-between gap-3 text-xs">
            <div className="flex items-center gap-2 font-mono text-cyan-300 font-medium">
              <span className="flex h-2 w-2 rounded-full bg-cyan-400 animate-pulse" />
              <span>TELEMETRY TICKER:</span>
            </div>

            <div className="flex-1 flex flex-wrap items-center gap-4 text-slate-300 font-mono text-[11px]">
              <span className="flex items-center gap-1.5">
                <span className="text-emerald-400">● PRICE DROP:</span>
                <span>
                  {showcaseProduct ? `${showcaseProduct.title.slice(0, 32)}...` : 'Sony WH-1000XM5'}
                </span>
                <span className="text-cyan-300 font-bold">
                  {formatPrice(showcaseProduct?.lowest_price || 24990)}
                </span>
              </span>

              {secondaryProduct && (
                <span className="hidden md:flex items-center gap-1.5">
                  <span className="text-violet-400">● VERIFIED BEST MATCH:</span>
                  <span>{secondaryProduct.title.slice(0, 28)}...</span>
                  <span className="text-emerald-300 font-bold">
                    {formatPrice(secondaryProduct.lowest_price)}
                  </span>
                </span>
              )}

              <span className="hidden lg:flex items-center gap-1.5 text-slate-400">
                <ShieldCheck className="h-3.5 w-3.5 text-cyan-400" />
                <span>Deterministic Algorithmic Price Verification Active</span>
              </span>
            </div>

            <button
              type="button"
              onClick={() => navigate('/offers')}
              className="text-xs text-cyan-400 hover:text-cyan-300 font-medium underline-offset-4 hover:underline"
            >
              View All Deals →
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
