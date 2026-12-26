import React, { useState } from 'react';
import {
  Sparkles,
  Bot,
  Send,
  Pin,
  PinOff,
  ShoppingBag,
  Trash2,
  DollarSign,
  TrendingDown,
  AlertCircle,
  CheckCircle2,
  ArrowRight,
  Plus,
  Percent,
  Sliders
} from 'lucide-react';
import { useShop } from '../context/ShopContext';

export default function SplitCanvasStudio() {
  const {
    products,
    maxBudget,
    setMaxBudget,
    pinnedProductIds,
    togglePinProduct,
    isPinned,
    addEntireBoardToCart,
    studioMessages,
    sendStudioChatMessage,
    addToCart,
    openInsights,
    setIsVoiceOrbOpen
  } = useShop();

  const [inputMessage, setInputMessage] = useState('');

  const quickPrompts = [
    { label: 'WFH setup under $400', query: 'WFH setup under $400' },
    { label: 'Compare ANC headphones', query: 'Compare ANC headphones' },
    { label: 'Cozy morning ritual', query: 'Cozy morning ritual' },
    { label: 'Budget desk essentials', query: 'Budget desk essentials under $250' }
  ];

  const handleSend = (e) => {
    e.preventDefault();
    if (!inputMessage.trim()) return;
    sendStudioChatMessage(inputMessage);
    setInputMessage('');
  };

  // Pinned products objects
  const pinnedProducts = products.filter(p => pinnedProductIds.includes(p.id));
  const pinnedTotal = pinnedProducts.reduce((sum, p) => sum + p.price, 0);
  const isOverBudget = pinnedTotal > maxBudget;
  const budgetDifference = Math.abs(maxBudget - pinnedTotal);
  const budgetPercent = Math.min(100, Math.round((pinnedTotal / maxBudget) * 100));

  // 10% Bundle Price calculation
  const bundleDiscountedTotal = Math.round(pinnedTotal * 0.9);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
      {/* Studio Header Banner */}
      <div className="mb-6 p-4 rounded-2xl bg-gradient-to-r from-indigo-900/10 via-emerald-900/10 to-transparent border border-indigo-200/60 dark:border-indigo-900/40 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="flex h-2.5 w-2.5 rounded-full bg-emerald-500 animate-ping" />
            <h1 className="text-xl sm:text-2xl font-black text-slate-900 dark:text-white font-display">
              SmartShop AI Split Studio
            </h1>
          </div>
          <p className="text-xs sm:text-sm text-slate-600 dark:text-zinc-400 mt-1">
            Collaborate with your AI shopping copilot in real time. Items recommended in chat pin directly to your dynamic workspace board.
          </p>
        </div>

        {/* Quick Board Summary Stats */}
        <div className="flex items-center gap-3">
          <div className="px-3.5 py-1.5 rounded-xl bg-white dark:bg-zinc-900 border border-slate-200 dark:border-zinc-800 text-right">
            <div className="text-[10px] uppercase font-mono tracking-wider text-slate-400">Pinned Board Total</div>
            <div className="text-sm font-black font-mono text-slate-900 dark:text-white">
              ${pinnedTotal} <span className="text-xs text-emerald-600 font-semibold">(${bundleDiscountedTotal} w/ -10%)</span>
            </div>
          </div>
        </div>
      </div>

      {/* 50/50 Split Grid (Left: 45% AI Chat, Right: 55% Pinned Board) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* ==================== LEFT PANE (45%): Conversational AI Shopping Thread ==================== */}
        <div className="lg:col-span-5 flex flex-col rounded-2xl bg-white dark:bg-zinc-900 border border-slate-200 dark:border-zinc-800 shadow-sm overflow-hidden min-h-[680px] max-h-[850px]">
          {/* Thread Header */}
          <div className="p-4 border-b border-slate-200 dark:border-zinc-800 bg-slate-50/70 dark:bg-zinc-900/80 backdrop-blur-xs flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-indigo-600 text-white shadow-xs">
                <Bot className="w-4 h-4" />
              </div>
              <div>
                <h2 className="text-sm font-bold text-slate-900 dark:text-white">
                  Conversational Copilot
                </h2>
                <div className="flex items-center gap-1.5 text-[11px] text-emerald-600 dark:text-emerald-400 font-medium">
                  <span className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse" />
                  Active Intent Reasoning
                </div>
              </div>
            </div>

            <button
              onClick={() => setIsVoiceOrbOpen(true)}
              className="px-2.5 py-1 rounded-lg text-xs font-semibold bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 border border-indigo-200/80 dark:border-indigo-800/80 hover:bg-indigo-100 transition-colors"
            >
              Voice Mode
            </button>
          </div>

          {/* Interactive Max Budget Slider */}
          <div className="p-4 bg-slate-50/50 dark:bg-zinc-800/30 border-b border-slate-200/80 dark:border-zinc-800">
            <div className="flex items-center justify-between text-xs font-semibold mb-2">
              <span className="text-slate-700 dark:text-zinc-300 flex items-center gap-1.5">
                <Sliders className="w-3.5 h-3.5 text-indigo-500" />
                Live Max Budget Cap
              </span>
              <span className="font-mono text-sm font-black text-indigo-600 dark:text-indigo-400">
                ${maxBudget}
              </span>
            </div>
            <input
              type="range"
              min="150"
              max="1500"
              step="25"
              value={maxBudget}
              onChange={(e) => setMaxBudget(Number(e.target.value))}
              className="w-full h-2 bg-slate-200 dark:bg-zinc-700 rounded-lg appearance-none cursor-pointer accent-indigo-600"
            />
            <div className="flex justify-between text-[10px] font-mono text-slate-400 dark:text-zinc-500 mt-1">
              <span>$150</span>
              <span>$500</span>
              <span>$1,000</span>
              <span>$1,500</span>
            </div>
          </div>

          {/* Quick Prompt Chips */}
          <div className="px-4 py-2.5 border-b border-slate-100 dark:border-zinc-800/80 flex items-center gap-1.5 overflow-x-auto scrollbar-none">
            {quickPrompts.map((chip, idx) => (
              <button
                key={idx}
                onClick={() => sendStudioChatMessage(chip.query)}
                className="px-2.5 py-1 rounded-lg text-[11px] font-semibold whitespace-nowrap bg-slate-100 dark:bg-zinc-800 hover:bg-indigo-50 dark:hover:bg-indigo-950/50 text-slate-700 dark:text-zinc-300 hover:text-indigo-600 dark:hover:text-indigo-300 border border-slate-200/60 dark:border-zinc-700/60 transition-colors"
              >
                {chip.label}
              </button>
            ))}
          </div>

          {/* Chat Messages Feed */}
          <div className="flex-1 p-4 overflow-y-auto space-y-4">
            {studioMessages.map((msg) => (
              <div
                key={msg.id}
                className={`flex gap-3 ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                {msg.sender === 'ai' && (
                  <div className="flex-shrink-0 h-7 w-7 rounded-lg bg-indigo-600 text-white flex items-center justify-center text-xs font-bold shadow-xs">
                    <Sparkles className="w-3.5 h-3.5" />
                  </div>
                )}

                <div
                  className={`max-w-[85%] rounded-2xl p-3.5 text-xs sm:text-sm leading-relaxed ${
                    msg.sender === 'user'
                      ? 'bg-indigo-600 text-white rounded-br-xs'
                      : 'bg-slate-100 dark:bg-zinc-800/80 text-slate-800 dark:text-zinc-200 rounded-bl-xs border border-slate-200/60 dark:border-zinc-700/60'
                  }`}
                >
                  <p className="whitespace-pre-line">{msg.text}</p>

                  {/* Inline Recommended Product Cards in AI Message */}
                  {msg.recommendedProductIds && msg.recommendedProductIds.length > 0 && (
                    <div className="mt-3 pt-3 border-t border-slate-200/60 dark:border-zinc-700/60 space-y-2">
                      <span className="text-[10px] font-mono uppercase tracking-wider text-slate-500 dark:text-zinc-400 font-bold block mb-1">
                        Recommended Items
                      </span>
                      {msg.recommendedProductIds.map(prodId => {
                        const prod = products.find(p => p.id === prodId);
                        if (!prod) return null;
                        const pinned = isPinned(prod.id);
                        return (
                          <div
                            key={prod.id}
                            className="flex items-center justify-between gap-2 p-2 rounded-xl bg-white dark:bg-zinc-900 border border-slate-200/80 dark:border-zinc-800 shadow-xs"
                          >
                            <div className="flex items-center gap-2 min-w-0">
                              <img
                                src={prod.image}
                                alt={prod.name}
                                className="h-9 w-9 rounded-lg object-cover flex-shrink-0"
                              />
                              <div className="min-w-0">
                                <div className="text-xs font-bold text-slate-900 dark:text-white truncate">
                                  {prod.name}
                                </div>
                                <div className="text-[11px] font-mono text-emerald-600 dark:text-emerald-400 font-bold">
                                  ${prod.price}
                                </div>
                              </div>
                            </div>

                            <div className="flex items-center gap-1 flex-shrink-0">
                              <button
                                onClick={() => togglePinProduct(prod.id)}
                                title={pinned ? 'Unpin from Board' : 'Pin to Board'}
                                className={`p-1.5 rounded-lg text-xs font-semibold transition-colors ${
                                  pinned
                                    ? 'bg-indigo-100 dark:bg-indigo-950 text-indigo-700 dark:text-indigo-300'
                                    : 'bg-slate-100 dark:bg-zinc-800 text-slate-600 dark:text-zinc-300 hover:bg-slate-200'
                                }`}
                              >
                                {pinned ? <PinOff className="w-3.5 h-3.5" /> : <Pin className="w-3.5 h-3.5" />}
                              </button>

                              <button
                                onClick={() => addToCart(prod, 1)}
                                className="p-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white transition-colors"
                                title="Add to Bag"
                              >
                                <Plus className="w-3.5 h-3.5" />
                              </button>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  )}

                  <span className="block text-[10px] text-right mt-1 opacity-70">
                    {msg.timestamp}
                  </span>
                </div>
              </div>
            ))}
          </div>

          {/* Chat Input Bar */}
          <form onSubmit={handleSend} className="p-3 border-t border-slate-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 flex items-center gap-2">
            <input
              type="text"
              value={inputMessage}
              onChange={(e) => setInputMessage(e.target.value)}
              placeholder="Ask Copilot (e.g., 'Make this under $300', 'Swap chair')..."
              className="flex-1 py-2 px-3 rounded-xl bg-slate-100 dark:bg-zinc-800 text-xs sm:text-sm text-slate-900 dark:text-white placeholder:text-slate-400 dark:placeholder:text-zinc-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            />
            <button
              type="submit"
              disabled={!inputMessage.trim()}
              className="p-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-40 text-white transition-all shadow-xs"
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
        </div>

        {/* ==================== RIGHT PANE (55%): Dynamic Pinned Shopping Board ==================== */}
        <div className="lg:col-span-7 flex flex-col rounded-2xl bg-white dark:bg-zinc-900 border border-slate-200 dark:border-zinc-800 shadow-sm overflow-hidden min-h-[680px]">
          {/* Board Header & Live Budget Indicator */}
          <div className="p-4 sm:p-5 border-b border-slate-200 dark:border-zinc-800 bg-slate-50/70 dark:bg-zinc-900/80">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <Pin className="w-4 h-4 text-indigo-600 dark:text-indigo-400 fill-indigo-600" />
                  <h2 className="text-base sm:text-lg font-black text-slate-900 dark:text-white font-display">
                    Dynamic Pinned Workspace Board
                  </h2>
                </div>
                <p className="text-xs text-slate-500 dark:text-zinc-400 mt-0.5">
                  {pinnedProducts.length} items curated • Live synchronization with chat
                </p>
              </div>

              {/* Budget Verdict Badge */}
              <div>
                {isOverBudget ? (
                  <div className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-amber-50 dark:bg-amber-950/60 border border-amber-300 dark:border-amber-800 text-amber-700 dark:text-amber-300 text-xs font-bold">
                    <AlertCircle className="w-3.5 h-3.5" />
                    <span>⚠️ ${budgetDifference} Over Budget</span>
                  </div>
                ) : (
                  <div className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-300 dark:border-emerald-800 text-emerald-700 dark:text-emerald-300 text-xs font-bold">
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    <span>✓ ${budgetDifference} Under Budget</span>
                  </div>
                )}
              </div>
            </div>

            {/* Budget Utilization Meter */}
            <div className="mt-4">
              <div className="flex justify-between text-xs font-mono font-semibold text-slate-600 dark:text-zinc-400 mb-1.5">
                <span>Budget Spent: ${pinnedTotal}</span>
                <span>Cap: ${maxBudget} ({budgetPercent}%)</span>
              </div>
              <div className="h-2.5 w-full bg-slate-200 dark:bg-zinc-800 rounded-full overflow-hidden">
                <div
                  className={`h-full rounded-full transition-all duration-500 ${
                    isOverBudget
                      ? 'bg-amber-500'
                      : 'bg-gradient-to-r from-indigo-500 to-emerald-500'
                  }`}
                  style={{ width: `${Math.min(100, budgetPercent)}%` }}
                />
              </div>
            </div>
          </div>

          {/* Pinned Items List */}
          <div className="flex-1 p-4 sm:p-5 overflow-y-auto space-y-3">
            {pinnedProducts.length === 0 ? (
              <div className="py-16 text-center">
                <Pin className="w-10 h-10 text-slate-300 dark:text-zinc-700 mx-auto mb-3" />
                <h3 className="text-sm font-bold text-slate-700 dark:text-zinc-300">
                  Your Pinned Board is Empty
                </h3>
                <p className="text-xs text-slate-400 mt-1 max-w-sm mx-auto">
                  Click the quick prompts on the left or browse products in the Grid to pin items here.
                </p>
                <button
                  onClick={() => {
                    togglePinProduct('prod-keychron-q1');
                    togglePinProduct('prod-logi-mx');
                    togglePinProduct('prod-desk-mat');
                  }}
                  className="mt-4 px-4 py-2 rounded-xl text-xs font-bold bg-indigo-600 hover:bg-indigo-700 text-white transition-colors"
                >
                  Pin Starter WFH Trio ($335)
                </button>
              </div>
            ) : (
              pinnedProducts.map((product) => {
                const itemOverCap = product.price > maxBudget;
                return (
                  <div
                    key={product.id}
                    className={`flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 p-3.5 rounded-2xl bg-white dark:bg-zinc-850 border transition-all duration-200 hover:shadow-md ${
                      itemOverCap
                        ? 'border-amber-300 dark:border-amber-800/80 bg-amber-50/20'
                        : 'border-slate-200 dark:border-zinc-800 hover:border-indigo-300 dark:hover:border-indigo-700'
                    }`}
                  >
                    {/* Thumbnail & Title */}
                    <div
                      onClick={() => openInsights(product)}
                      className="flex items-center gap-3.5 min-w-0 cursor-pointer group flex-1"
                    >
                      <img
                        src={product.image}
                        alt={product.name}
                        className="h-16 w-16 sm:h-18 sm:w-18 rounded-xl object-cover flex-shrink-0 group-hover:scale-105 transition-transform"
                      />
                      <div className="min-w-0">
                        <div className="flex items-center gap-1.5 mb-1">
                          <span className="text-[10px] font-mono uppercase tracking-wider font-semibold text-slate-400">
                            {product.brand}
                          </span>
                          <span className="text-[10px] px-1.5 py-0.2 rounded-full bg-indigo-50 dark:bg-indigo-950 text-indigo-600 dark:text-indigo-400 font-bold">
                            {product.matchScore}% Match
                          </span>
                        </div>
                        <h4 className="text-xs sm:text-sm font-bold text-slate-900 dark:text-white line-clamp-1 group-hover:text-indigo-600 transition-colors">
                          {product.name}
                        </h4>
                        <div className="mt-1 flex items-baseline gap-2">
                          <span className="font-mono text-base font-black text-slate-900 dark:text-white">
                            ${product.price}
                          </span>
                          {product.originalPrice > product.price && (
                            <span className="font-mono text-xs text-slate-400 line-through">
                              ${product.originalPrice}
                            </span>
                          )}
                          <span className="text-[10px] text-emerald-600 dark:text-emerald-400 font-bold">
                            90d Low: ${product.historicalLow}
                          </span>
                        </div>
                      </div>
                    </div>

                    {/* Actions: Unpin & Add to Bag */}
                    <div className="flex items-center gap-2 self-end sm:self-center">
                      <button
                        onClick={() => addToCart(product, 1)}
                        className="flex items-center gap-1 px-3 py-1.5 rounded-xl text-xs font-bold bg-slate-900 dark:bg-white text-white dark:text-zinc-900 hover:bg-emerald-600 dark:hover:bg-emerald-500 hover:text-white transition-colors"
                      >
                        <Plus className="w-3.5 h-3.5" />
                        <span>Add</span>
                      </button>

                      <button
                        onClick={() => togglePinProduct(product.id)}
                        title="Unpin from board"
                        className="p-2 rounded-xl text-slate-400 hover:text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/40 transition-colors"
                      >
                        <PinOff className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                );
              })
            )}
          </div>

          {/* Sticky Bottom Action Bar: "Add Entire Board to Bag (-10%)" */}
          {pinnedProducts.length > 0 && (
            <div className="p-4 sm:p-5 border-t border-slate-200 dark:border-zinc-800 bg-slate-50/90 dark:bg-zinc-900/90 backdrop-blur-md">
              <div className="flex flex-col sm:flex-row items-center justify-between gap-4">
                <div>
                  <div className="text-xs text-slate-500 dark:text-zinc-400 flex items-center gap-1.5">
                    <Percent className="w-3.5 h-3.5 text-emerald-500" />
                    <span>Auto-Applied 10% Smart Bundle Discount:</span>
                    <span className="font-mono font-bold text-emerald-600 dark:text-emerald-400">
                      -${Math.round(pinnedTotal * 0.10)}
                    </span>
                  </div>
                  <div className="text-lg font-black font-mono text-slate-900 dark:text-white mt-0.5">
                    Bundle Total: ${bundleDiscountedTotal}{' '}
                    <span className="text-xs text-slate-400 line-through">${pinnedTotal}</span>
                  </div>
                </div>

                <button
                  onClick={addEntireBoardToCart}
                  className="w-full sm:w-auto flex items-center justify-center gap-2 px-6 py-3 rounded-xl text-sm font-extrabold bg-gradient-to-r from-emerald-600 via-emerald-500 to-indigo-600 hover:from-emerald-500 hover:to-indigo-500 text-white shadow-lg shadow-emerald-600/25 transition-all duration-300 hover:scale-[1.02] active:scale-95"
                >
                  <ShoppingBag className="w-4 h-4" />
                  <span>Add Entire Board to Bag (−10%)</span>
                  <ArrowRight className="w-4 h-4" />
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
