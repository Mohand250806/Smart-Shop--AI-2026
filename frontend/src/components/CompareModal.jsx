import React from 'react';
import {
  X,
  Scale,
  Sparkles,
  Trophy,
  ShoppingBag,
  TrendingDown,
  Star,
  CheckCircle2,
  AlertTriangle,
  Plus,
  Trash2
} from 'lucide-react';
import { useShop } from '../context/ShopContext';

export default function CompareModal() {
  const {
    isCompareOpen,
    setIsCompareOpen,
    comparisonList,
    removeFromCompare,
    clearCompare,
    products,
    addToCart,
    openInsights
  } = useShop();

  if (!isCompareOpen) return null;

  const compareProducts = products.filter(p => comparisonList.includes(p.id));

  // Calculate 🏆 AI Comparison Winner based on composite algorithm:
  // compositeScore = matchScore * 0.4 + discountPercent * 1.5 + sentimentScore * 0.4
  let winner = null;
  if (compareProducts.length >= 2) {
    let bestScore = -1;
    compareProducts.forEach(p => {
      const score = (p.matchScore * 0.4) + (p.discountPercent * 1.5) + (p.sentiment.positivePercent * 0.4);
      if (score > bestScore) {
        bestScore = score;
        winner = p;
      }
    });
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-md overflow-y-auto">
      <div className="relative w-full max-w-5xl my-8 rounded-3xl bg-white dark:bg-zinc-900 border border-slate-200 dark:border-zinc-800 shadow-2xl overflow-hidden animate-fade-in-up">
        {/* Modal Header */}
        <div className="p-5 sm:p-6 border-b border-slate-200 dark:border-zinc-800 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-xl bg-indigo-50 dark:bg-indigo-950/80 text-indigo-600 dark:text-indigo-400 flex items-center justify-center">
              <Scale className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-black text-slate-900 dark:text-white font-display">
                Side-by-Side AI Compare Matrix
              </h2>
              <p className="text-xs text-slate-500 dark:text-zinc-400">
                Comparing {compareProducts.length} of 3 selected products across specifications and value algorithms
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {compareProducts.length > 0 && (
              <button
                onClick={clearCompare}
                className="text-xs text-slate-500 hover:text-rose-600 dark:text-zinc-400 dark:hover:text-rose-400 px-3 py-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-zinc-800 transition-colors"
              >
                Clear All
              </button>
            )}
            <button
              onClick={() => setIsCompareOpen(false)}
              className="p-2 rounded-xl text-slate-400 hover:text-slate-700 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-zinc-800 transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Modal Content */}
        <div className="p-5 sm:p-6 max-h-[calc(85vh-90px)] overflow-y-auto space-y-6">
          {compareProducts.length < 2 ? (
            <div className="py-16 text-center">
              <Scale className="w-12 h-12 text-slate-300 dark:text-zinc-700 mx-auto mb-3" />
              <h3 className="text-base font-bold text-slate-800 dark:text-white">
                Select At Least 2 Products to Compare
              </h3>
              <p className="text-xs text-slate-500 max-w-sm mx-auto mt-1 mb-4">
                Click the compare icon (Scale) on any product card in the grid to add it to this matrix.
              </p>
              <div className="flex flex-wrap items-center justify-center gap-2">
                <button
                  onClick={() => {
                    clearCompare();
                    // Auto compare top 2 audio items
                    products.slice(0, 2).forEach(p => removeFromCompare(p.id));
                    // Add Sony XM5 and Bose QC Ultra
                    const p1 = products.find(p => p.id === 'prod-sony-xm5');
                    const p2 = products.find(p => p.id === 'prod-bose-qc-ultra');
                    if (p1 && p2) {
                      // context will set
                      removeFromCompare('prod-sony-xm5');
                      removeFromCompare('prod-bose-qc-ultra');
                    }
                  }}
                  className="px-4 py-2 rounded-xl text-xs font-bold bg-indigo-600 hover:bg-indigo-700 text-white transition-colors"
                >
                  Close & Explore Products
                </button>
              </div>
            </div>
          ) : (
            <>
              {/* 🏆 Automatically Calculated AI Comparison Winner Banner */}
              {winner && (
                <div className="p-4 sm:p-5 rounded-2xl bg-gradient-to-r from-amber-500/10 via-emerald-500/10 to-indigo-500/10 border border-amber-300/80 dark:border-amber-800/80 flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-xs">
                  <div className="flex items-center gap-3">
                    <div className="h-10 w-10 rounded-xl bg-amber-500 text-white flex items-center justify-center flex-shrink-0 shadow-md shadow-amber-500/20">
                      <Trophy className="w-5 h-5" />
                    </div>
                    <div>
                      <div className="text-[10px] font-mono font-bold uppercase tracking-widest text-amber-600 dark:text-amber-400">
                        🏆 AI Comparison Winner
                      </div>
                      <div className="text-sm sm:text-base font-black text-slate-900 dark:text-white mt-0.5">
                        {winner.name}
                      </div>
                      <div className="text-xs text-slate-600 dark:text-zinc-300 mt-0.5">
                        Superior value score: <strong>{winner.matchScore}% AI Match</strong>, <strong>-{winner.discountPercent}% price drop</strong>, and <strong>{winner.sentiment.positivePercent}% positive sentiment</strong>.
                      </div>
                    </div>
                  </div>

                  <button
                    onClick={() => addToCart(winner, 1)}
                    className="self-start sm:self-center flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-bold bg-emerald-600 hover:bg-emerald-700 text-white shadow-xs transition-colors flex-shrink-0"
                  >
                    <ShoppingBag className="w-3.5 h-3.5" />
                    <span>Add Winner to Bag</span>
                  </button>
                </div>
              )}

              {/* Side-by-Side Comparison Table */}
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr>
                      <th className="p-3 bg-slate-50 dark:bg-zinc-800/50 text-xs font-mono font-bold text-slate-400 uppercase w-1/4 rounded-l-xl">
                        Metric / Spec
                      </th>
                      {compareProducts.map(prod => (
                        <th key={prod.id} className="p-3 bg-slate-50 dark:bg-zinc-800/50 align-top">
                          <div className="flex flex-col items-start gap-2">
                            <div className="relative w-full aspect-16/10 rounded-xl overflow-hidden bg-slate-100 dark:bg-zinc-800">
                              <img
                                src={prod.image}
                                alt={prod.name}
                                className="w-full h-full object-cover"
                              />
                              <button
                                onClick={() => removeFromCompare(prod.id)}
                                className="absolute top-1.5 right-1.5 p-1 rounded-lg bg-black/60 text-white hover:bg-rose-600 transition-colors"
                                title="Remove from comparison"
                              >
                                <X className="w-3.5 h-3.5" />
                              </button>
                            </div>
                            <div className="text-[10px] font-mono uppercase text-slate-400 font-bold">{prod.brand}</div>
                            <h4
                              onClick={() => {
                                setIsCompareOpen(false);
                                openInsights(prod);
                              }}
                              className="text-xs font-bold text-slate-900 dark:text-white line-clamp-2 hover:text-indigo-600 cursor-pointer"
                            >
                              {prod.name}
                            </h4>
                            <button
                              onClick={() => addToCart(prod, 1)}
                              className="w-full flex items-center justify-center gap-1.5 py-1.5 px-3 rounded-lg text-xs font-bold bg-slate-900 dark:bg-white text-white dark:text-zinc-900 hover:bg-indigo-600 dark:hover:bg-indigo-500 hover:text-white transition-colors"
                            >
                              <ShoppingBag className="w-3 h-3" />
                              <span>Add to Bag</span>
                            </button>
                          </div>
                        </th>
                      ))}
                    </tr>
                  </thead>

                  <tbody className="divide-y divide-slate-100 dark:divide-zinc-800 text-xs">
                    {/* Price Row */}
                    <tr>
                      <td className="p-3 font-semibold text-slate-500 dark:text-zinc-400">Price & Discount</td>
                      {compareProducts.map(p => (
                        <td key={p.id} className="p-3">
                          <span className="font-mono text-base font-black text-slate-900 dark:text-white">
                            ${p.price}
                          </span>
                          {p.originalPrice > p.price && (
                            <span className="ml-2 font-mono text-xs text-slate-400 line-through">
                              ${p.originalPrice} (-{p.discountPercent}%)
                            </span>
                          )}
                        </td>
                      ))}
                    </tr>

                    {/* AI Match Score Row */}
                    <tr>
                      <td className="p-3 font-semibold text-slate-500 dark:text-zinc-400">AI Match Score</td>
                      {compareProducts.map(p => (
                        <td key={p.id} className="p-3">
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-bold bg-indigo-50 dark:bg-indigo-950 text-indigo-700 dark:text-indigo-300">
                            <Sparkles className="w-3 h-3 text-indigo-500" />
                            {p.matchScore}% Match
                          </span>
                        </td>
                      ))}
                    </tr>

                    {/* Buy Forecast Verdict */}
                    <tr>
                      <td className="p-3 font-semibold text-slate-500 dark:text-zinc-400">Buy Forecast</td>
                      {compareProducts.map(p => (
                        <td key={p.id} className="p-3">
                          <span
                            className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-bold ${
                              p.buyForecast.verdict === 'BUY NOW'
                                ? 'bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300'
                                : 'bg-amber-100 dark:bg-amber-950 text-amber-700 dark:text-amber-300'
                            }`}
                          >
                            {p.buyForecast.verdict} ({p.buyForecast.confidence}%)
                          </span>
                        </td>
                      ))}
                    </tr>

                    {/* Verified Sentiment */}
                    <tr>
                      <td className="p-3 font-semibold text-slate-500 dark:text-zinc-400">Buyer Sentiment</td>
                      {compareProducts.map(p => (
                        <td key={p.id} className="p-3">
                          <div className="flex items-center gap-1 text-slate-800 dark:text-zinc-200 font-semibold mb-1">
                            <Star className="w-3.5 h-3.5 text-amber-500 fill-amber-500" />
                            <span>{p.rating}</span>
                            <span className="text-slate-400 text-[10px]">({p.reviewCount} reviews)</span>
                          </div>
                          <span className="font-mono text-emerald-600 dark:text-emerald-400 font-bold">
                            {p.sentiment.positivePercent}% Positive
                          </span>
                        </td>
                      ))}
                    </tr>

                    {/* Top Advantage (Pro) */}
                    <tr>
                      <td className="p-3 font-semibold text-slate-500 dark:text-zinc-400">Top Pro</td>
                      {compareProducts.map(p => (
                        <td key={p.id} className="p-3 text-slate-700 dark:text-zinc-300">
                          <div className="flex items-start gap-1.5">
                            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500 flex-shrink-0 mt-0.5" />
                            <span>{p.sentiment.topPros[0]}</span>
                          </div>
                        </td>
                      ))}
                    </tr>

                    {/* Top Limitation (Con) */}
                    <tr>
                      <td className="p-3 font-semibold text-slate-500 dark:text-zinc-400">Top Con</td>
                      {compareProducts.map(p => (
                        <td key={p.id} className="p-3 text-slate-700 dark:text-zinc-300">
                          <div className="flex items-start gap-1.5">
                            <AlertTriangle className="w-3.5 h-3.5 text-amber-500 flex-shrink-0 mt-0.5" />
                            <span>{p.sentiment.topCons[0]}</span>
                          </div>
                        </td>
                      ))}
                    </tr>

                    {/* Specs Rows */}
                    {['Driver Unit', 'Chassis', 'Battery Life', 'Weight', 'Connectivity'].map(specKey => {
                      const hasAny = compareProducts.some(p => p.specs[specKey]);
                      if (!hasAny) return null;
                      return (
                        <tr key={specKey}>
                          <td className="p-3 font-semibold text-slate-500 dark:text-zinc-400">{specKey}</td>
                          {compareProducts.map(p => (
                            <td key={p.id} className="p-3 text-slate-700 dark:text-zinc-300 font-mono text-[11px]">
                              {p.specs[specKey] || '—'}
                            </td>
                          ))}
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
