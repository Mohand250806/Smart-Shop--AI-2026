import React, { useState, useEffect, useRef } from 'react';
import { Search, Camera, Mic, X, Sparkles, ArrowRight, CornerDownLeft } from 'lucide-react';
import { useShop } from '../context/ShopContext';

export default function CommandSearchBar() {
  const {
    searchQuery,
    setSearchQuery,
    selectedCategory,
    setSelectedCategory,
    products,
    setIsVisualSearchOpen,
    setIsVoiceOrbOpen,
    priceDropOnly,
    setPriceDropOnly,
    sortBy,
    setSortBy
  } = useShop();

  const [isFocused, setIsFocused] = useState(false);
  const inputRef = useRef(null);
  const containerRef = useRef(null);

  // Global shortcut (Cmd+K or Ctrl+K)
  useEffect(() => {
    const handleKeyDown = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        inputRef.current?.focus();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  // Close suggestions when clicking outside
  useEffect(() => {
    const handleClickOutside = (e) => {
      if (containerRef.current && !containerRef.current.contains(e.target)) {
        setIsFocused(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const samplePrompts = [
    { label: 'ANC headphones under $350', category: 'Audio' },
    { label: 'WFH setup under $400', category: 'Workspace' },
    { label: 'Cozy morning ritual', category: 'Home' },
    { label: 'Mechanical keyboard under $200', category: 'Workspace' },
    { label: 'Flight carry-on essentials', category: 'Apparel' }
  ];

  const categories = [
    { id: 'All', label: 'All Categories', count: products.length },
    { id: 'Audio', label: 'Audio', count: products.filter(p => p.category === 'Audio').length },
    { id: 'Workspace', label: 'Workspace', count: products.filter(p => p.category === 'Workspace').length },
    { id: 'Home', label: 'Home', count: products.filter(p => p.category === 'Home').length },
    { id: 'Apparel', label: 'Apparel', count: products.filter(p => p.category === 'Apparel').length }
  ];

  return (
    <div className="w-full max-w-4xl mx-auto px-4 pt-6 pb-2" ref={containerRef}>
      {/* Universal AI Command Bar */}
      <div className="relative group">
        <div
          className={`relative flex items-center w-full rounded-2xl bg-white dark:bg-zinc-900 border transition-all duration-300 shadow-sm ${
            isFocused
              ? 'border-indigo-500 dark:border-indigo-500 ring-4 ring-indigo-500/10 dark:ring-indigo-500/20 shadow-md shadow-indigo-500/5'
              : 'border-slate-200 dark:border-zinc-800 hover:border-slate-300 dark:hover:border-zinc-700'
          }`}
        >
          {/* AI Sparkle Icon / Search */}
          <div className="pl-4 pr-2 text-indigo-600 dark:text-indigo-400 flex items-center">
            <Search className="w-5 h-5 text-slate-400 dark:text-zinc-500 group-hover:text-indigo-500 transition-colors" />
          </div>

          {/* Search Input */}
          <input
            ref={inputRef}
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            onFocus={() => setIsFocused(true)}
            placeholder='Ask AI: "ANC headphones under $350", "WFH setup", "Morning ritual"...'
            className="w-full py-3.5 pr-2 bg-transparent text-sm sm:text-base font-medium text-slate-900 dark:text-zinc-100 placeholder:text-slate-400 dark:placeholder:text-zinc-500 focus:outline-none"
          />

          {/* Clear Button */}
          {searchQuery && (
            <button
              onClick={() => {
                setSearchQuery('');
                inputRef.current?.focus();
              }}
              className="p-1.5 mr-1 text-slate-400 hover:text-slate-600 dark:text-zinc-500 dark:hover:text-zinc-300 rounded-lg hover:bg-slate-100 dark:hover:bg-zinc-800 transition-colors"
              title="Clear search"
            >
              <X className="w-4 h-4" />
            </button>
          )}

          {/* Right Action Icons: Camera (Visual Search) & Mic (Voice Orb) */}
          <div className="flex items-center gap-1.5 pr-3 pl-1 border-l border-slate-200 dark:border-zinc-800">
            {/* Visual Search Camera Trigger */}
            <button
              onClick={() => setIsVisualSearchOpen(true)}
              type="button"
              className="p-2 text-slate-500 dark:text-zinc-400 hover:text-indigo-600 dark:hover:text-indigo-400 rounded-xl hover:bg-slate-100 dark:hover:bg-zinc-800 transition-colors relative group/btn"
              title="Visual / Photo Search"
            >
              <Camera className="w-4 h-4" />
              <span className="sr-only">Visual Search</span>
              <span className="hidden sm:group-hover/btn:block absolute -top-8 left-1/2 -translate-x-1/2 px-2 py-0.5 rounded text-[10px] font-medium bg-slate-900 text-white whitespace-nowrap shadow-xs">
                Visual Search
              </span>
            </button>

            {/* Voice Orb Microphone Trigger */}
            <button
              onClick={() => setIsVoiceOrbOpen(true)}
              type="button"
              className="p-2 text-indigo-600 dark:text-indigo-400 bg-indigo-50 dark:bg-indigo-950/50 hover:bg-indigo-100 dark:hover:bg-indigo-900/50 rounded-xl transition-all relative group/btn"
              title="Activate Voice Orb"
            >
              <Mic className="w-4 h-4" />
              <span className="sr-only">Voice Orb</span>
              <span className="hidden sm:group-hover/btn:block absolute -top-8 left-1/2 -translate-x-1/2 px-2 py-0.5 rounded text-[10px] font-medium bg-indigo-900 text-white whitespace-nowrap shadow-xs">
                Voice Assistant
              </span>
            </button>

            {/* Keyboard Shortcut Indicator */}
            <kbd className="hidden sm:inline-flex items-center gap-0.5 px-2 py-1 text-[11px] font-mono text-slate-400 dark:text-zinc-500 bg-slate-100 dark:bg-zinc-800/80 rounded-md border border-slate-200 dark:border-zinc-700">
              <span className="text-xs">⌘</span>K
            </kbd>
          </div>
        </div>

        {/* Instant Suggestions Popover */}
        {isFocused && (
          <div className="absolute top-full left-0 right-0 mt-2 p-3 bg-white dark:bg-zinc-900 rounded-2xl border border-slate-200 dark:border-zinc-800 shadow-xl z-30 animate-fade-in-up">
            <div className="flex items-center justify-between px-2 pb-2 mb-2 border-b border-slate-100 dark:border-zinc-800/80">
              <span className="text-xs font-semibold text-slate-500 dark:text-zinc-400 flex items-center gap-1.5">
                <Sparkles className="w-3.5 h-3.5 text-indigo-500" />
                Natural Language Suggestions
              </span>
              <span className="text-[11px] text-slate-400 dark:text-zinc-500">
                Press Esc to close
              </span>
            </div>

            <div className="space-y-1">
              {samplePrompts.map((prompt, idx) => (
                <button
                  key={idx}
                  onMouseDown={() => {
                    setSearchQuery(prompt.label);
                    setIsFocused(false);
                  }}
                  className="w-full flex items-center justify-between p-2 rounded-xl text-left hover:bg-slate-50 dark:hover:bg-zinc-800 text-slate-700 dark:text-zinc-200 text-xs sm:text-sm font-medium transition-colors group"
                >
                  <div className="flex items-center gap-2">
                    <Search className="w-3.5 h-3.5 text-slate-400 group-hover:text-indigo-500 transition-colors" />
                    <span>{prompt.label}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-[10px] px-2 py-0.5 rounded-full bg-slate-100 dark:bg-zinc-800 text-slate-500 dark:text-zinc-400 border border-slate-200/60 dark:border-zinc-700/60">
                      {prompt.category}
                    </span>
                    <ArrowRight className="w-3.5 h-3.5 text-slate-400 group-hover:text-indigo-500 group-hover:translate-x-0.5 transition-all" />
                  </div>
                </button>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Filter and Sort Pills Ribbon */}
      <div className="mt-4 flex flex-wrap items-center justify-between gap-3 pt-2">
        {/* Category Pills */}
        <div className="flex items-center gap-1.5 overflow-x-auto pb-1 sm:pb-0 scrollbar-none">
          {categories.map((cat) => {
            const isSelected = selectedCategory === cat.id;
            return (
              <button
                key={cat.id}
                onClick={() => setSelectedCategory(cat.id)}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-semibold whitespace-nowrap transition-all duration-200 ${
                  isSelected
                    ? 'bg-slate-900 text-white dark:bg-white dark:text-zinc-900 shadow-sm'
                    : 'bg-white dark:bg-zinc-900 text-slate-600 dark:text-zinc-400 border border-slate-200 dark:border-zinc-800 hover:border-slate-300 dark:hover:border-zinc-700'
                }`}
              >
                <span>{cat.label}</span>
                <span
                  className={`text-[10px] px-1.5 py-0.2 rounded-full ${
                    isSelected
                      ? 'bg-white/20 text-white dark:bg-zinc-900/20 dark:text-zinc-900'
                      : 'bg-slate-100 dark:bg-zinc-800 text-slate-500 dark:text-zinc-400'
                  }`}
                >
                  {cat.count}
                </span>
              </button>
            );
          })}
        </div>

        {/* Sort & Quick Filter Dropdown */}
        <div className="flex items-center gap-2 ml-auto">
          <label className="text-xs text-slate-500 dark:text-zinc-400 hidden sm:inline">Sort by:</label>
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            className="text-xs font-semibold bg-white dark:bg-zinc-900 text-slate-700 dark:text-zinc-300 border border-slate-200 dark:border-zinc-800 rounded-lg px-2.5 py-1.5 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
          >
            <option value="match">AI Match Score</option>
            <option value="discount">Biggest Price Drop</option>
            <option value="price-asc">Price: Low to High</option>
            <option value="price-desc">Price: High to Low</option>
            <option value="sentiment">Verified Sentiment</option>
          </select>
        </div>
      </div>
    </div>
  );
}
