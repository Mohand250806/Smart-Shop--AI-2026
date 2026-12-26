import React from 'react';
import {
  Sparkles,
  LayoutGrid,
  SplitSquareVertical,
  Sun,
  Moon,
  Flame,
  Camera,
  Scale,
  Bookmark,
  Bot,
  ShoppingBag,
  Percent
} from 'lucide-react';
import { useShop } from '../context/ShopContext';

export default function Navbar() {
  const {
    theme,
    toggleTheme,
    viewMode,
    setViewMode,
    priceDropOnly,
    setPriceDropOnly,
    comparisonList,
    wishlist,
    priceAlerts,
    cartTotalItems,
    isBundleDiscountUnlocked,
    setIsCompareOpen,
    setIsVisualSearchOpen,
    setIsWishlistOpen,
    setIsCopilotOpen,
    setIsCartOpen
  } = useShop();

  const totalSavedAndAlerts = wishlist.length + priceAlerts.filter(a => a.active).length;

  return (
    <header className="sticky top-0 z-40 w-full border-b border-slate-200/80 dark:border-zinc-800 bg-white/90 dark:bg-zinc-950/90 backdrop-blur-md transition-colors">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
        {/* Brand Logo & Version */}
        <div className="flex items-center gap-3">
          <button
            onClick={() => setViewMode('grid')}
            className="flex items-center gap-2.5 text-left group focus:outline-none"
          >
            <div className="relative flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-tr from-indigo-600 via-indigo-500 to-emerald-500 p-0.5 shadow-md shadow-indigo-500/20 group-hover:shadow-emerald-500/30 transition-all duration-300">
              <div className="h-full w-full bg-white dark:bg-zinc-900 rounded-[10px] flex items-center justify-center">
                <Sparkles className="h-4 w-4 text-indigo-600 dark:text-indigo-400 group-hover:scale-110 transition-transform" />
              </div>
            </div>
            <div>
              <div className="flex items-center gap-1.5">
                <span className="font-extrabold text-base tracking-tight text-slate-900 dark:text-white font-display">
                  SMARTSHOP <span className="bg-gradient-to-r from-indigo-600 to-emerald-600 dark:from-indigo-400 dark:to-emerald-400 bg-clip-text text-transparent">AI</span>
                </span>
                <span className="hidden sm:inline-flex items-center px-1.5 py-0.5 rounded-full text-[10px] font-mono font-medium bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 border border-indigo-200/60 dark:border-indigo-800/60">
                  v2.5 Hybrid
                </span>
              </div>
              <p className="text-[11px] text-slate-500 dark:text-zinc-400 hidden md:block">
                Flagship Shopping Intelligence
              </p>
            </div>
          </button>
        </div>

        {/* Center: Mode Switcher ("Shop Grid" vs "Plan with AI (Split Studio)") */}
        <div className="flex items-center bg-slate-100 dark:bg-zinc-900/90 p-1 rounded-xl border border-slate-200/90 dark:border-zinc-800">
          <button
            onClick={() => setViewMode('grid')}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all duration-200 ${
              viewMode === 'grid'
                ? 'bg-white dark:bg-zinc-800 text-slate-900 dark:text-white shadow-sm'
                : 'text-slate-600 dark:text-zinc-400 hover:text-slate-900 dark:hover:text-white'
            }`}
          >
            <LayoutGrid className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Shop Grid</span>
            <span className="sm:hidden">Grid</span>
          </button>

          <button
            onClick={() => setViewMode('studio')}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all duration-200 ${
              viewMode === 'studio'
                ? 'bg-gradient-to-r from-indigo-600 to-indigo-700 text-white shadow-sm shadow-indigo-500/25'
                : 'text-slate-600 dark:text-zinc-400 hover:text-slate-900 dark:hover:text-white'
            }`}
          >
            <SplitSquareVertical className="w-3.5 h-3.5 text-emerald-400" />
            <span className="hidden sm:inline">Plan with AI (Split Studio)</span>
            <span className="sm:hidden">AI Studio</span>
            <span className="flex h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse" />
          </button>
        </div>

        {/* Right Utility Pills */}
        <div className="flex items-center gap-1.5 sm:gap-2">
          {/* Price Drops Only Toggle Pill */}
          <button
            onClick={() => setPriceDropOnly(!priceDropOnly)}
            title="Filter by Price Drops Only"
            className={`hidden lg:flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
              priceDropOnly
                ? 'bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300 border-amber-300 dark:border-amber-800/80 shadow-xs'
                : 'bg-slate-50 dark:bg-zinc-900 text-slate-600 dark:text-zinc-300 border-slate-200 dark:border-zinc-800 hover:bg-slate-100 dark:hover:bg-zinc-800'
            }`}
          >
            <Flame className={`w-3.5 h-3.5 ${priceDropOnly ? 'text-amber-500 fill-amber-500' : 'text-slate-400 dark:text-zinc-500'}`} />
            <span>Price Drops</span>
          </button>

          {/* Visual Search Pill */}
          <button
            onClick={() => setIsVisualSearchOpen(true)}
            title="Visual / Photo Search"
            className="hidden sm:flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium bg-slate-50 dark:bg-zinc-900 text-slate-700 dark:text-zinc-300 border border-slate-200 dark:border-zinc-800 hover:bg-slate-100 dark:hover:bg-zinc-800 transition-colors"
          >
            <Camera className="w-3.5 h-3.5 text-indigo-500" />
            <span className="hidden md:inline">Visual Search</span>
          </button>

          {/* Compare Pill with Live Count */}
          <button
            onClick={() => setIsCompareOpen(true)}
            title="Open Side-by-Side Comparison Matrix"
            className={`relative flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
              comparisonList.length > 0
                ? 'bg-indigo-50 dark:bg-indigo-950/40 text-indigo-700 dark:text-indigo-300 border-indigo-200 dark:border-indigo-800'
                : 'bg-slate-50 dark:bg-zinc-900 text-slate-600 dark:text-zinc-400 border-slate-200 dark:border-zinc-800 hover:bg-slate-100 dark:hover:bg-zinc-800'
            }`}
          >
            <Scale className="w-3.5 h-3.5" />
            <span className="hidden md:inline">Compare</span>
            {comparisonList.length > 0 && (
              <span className="flex h-4 min-w-4 px-1 items-center justify-center rounded-full bg-indigo-600 text-[10px] font-bold text-white">
                {comparisonList.length}
              </span>
            )}
          </button>

          {/* Saved & Alerts Pill */}
          <button
            onClick={() => setIsWishlistOpen(true)}
            title="Saved Items & Price Alerts"
            className={`relative flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
              totalSavedAndAlerts > 0
                ? 'bg-rose-50 dark:bg-rose-950/30 text-rose-700 dark:text-rose-300 border-rose-200 dark:border-rose-900/60'
                : 'bg-slate-50 dark:bg-zinc-900 text-slate-600 dark:text-zinc-400 border-slate-200 dark:border-zinc-800 hover:bg-slate-100 dark:hover:bg-zinc-800'
            }`}
          >
            <Bookmark className="w-3.5 h-3.5" />
            <span className="hidden md:inline">Saved & Alerts</span>
            {totalSavedAndAlerts > 0 && (
              <span className="flex h-4 min-w-4 px-1 items-center justify-center rounded-full bg-rose-500 text-[10px] font-bold text-white">
                {totalSavedAndAlerts}
              </span>
            )}
          </button>

          {/* AI Copilot Drawer Pill */}
          <button
            onClick={() => setIsCopilotOpen(true)}
            title="Open AI Shopping Copilot"
            className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-indigo-600 hover:bg-indigo-700 text-white shadow-xs shadow-indigo-500/20 transition-all"
          >
            <Bot className="w-3.5 h-3.5 text-indigo-200" />
            <span className="hidden md:inline">Copilot</span>
            <span className="h-2 w-2 rounded-full bg-emerald-400 animate-ping" />
          </button>

          {/* Smart Bag Pill with Live Counter & 10% Bundle Indicator */}
          <button
            onClick={() => setIsCartOpen(true)}
            title="Open Smart Bag"
            className="relative flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-emerald-600 hover:bg-emerald-700 text-white shadow-xs shadow-emerald-600/20 transition-all"
          >
            <ShoppingBag className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Bag</span>
            <span className="flex h-4 min-w-4 px-1 items-center justify-center rounded-full bg-emerald-950/80 text-[10px] font-bold text-emerald-200">
              {cartTotalItems}
            </span>
            {isBundleDiscountUnlocked && (
              <span
                title="10% Smart Bundle Discount active!"
                className="hidden xl:inline-flex items-center gap-0.5 px-1 rounded bg-emerald-400/20 text-[10px] font-mono text-emerald-100"
              >
                <Percent className="w-2.5 h-2.5" />-10%
              </span>
            )}
          </button>

          {/* Theme Toggle (Light / Dark) */}
          <button
            onClick={toggleTheme}
            aria-label="Toggle theme"
            className="p-2 rounded-lg text-slate-500 dark:text-zinc-400 hover:text-slate-900 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-zinc-800 transition-colors"
          >
            {theme === 'dark' ? (
              <Sun className="w-4 h-4 text-amber-400" />
            ) : (
              <Moon className="w-4 h-4 text-slate-600" />
            )}
          </button>
        </div>
      </div>
    </header>
  );
}
