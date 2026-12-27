import React from 'react';
import { Link } from 'react-router-dom';
import { Sparkles, ShieldCheck, Zap, ArrowRight, Bot, Store, Heart, Scale } from 'lucide-react';

export default function Footer() {
  return (
    <footer className="w-full bg-slate-900 text-slate-300 dark:bg-[#050508] dark:text-slate-400 border-t border-slate-800 dark:border-white/[0.08] transition-colors">
      {/* Upper Footer Grid */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 md:py-16">
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-8 lg:gap-12">
          {/* Column 1: Brand & Mission */}
          <div className="space-y-4 lg:col-span-2">
            <Link to="/" className="flex items-center gap-2.5 group">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-tr from-indigo-500 via-indigo-600 to-emerald-500 p-0.5 shadow-sm shadow-indigo-500/20">
                <div className="h-full w-full bg-slate-900 dark:bg-zinc-900 rounded-[10px] flex items-center justify-center">
                  <Sparkles className="h-4 w-4 text-indigo-400" />
                </div>
              </div>
              <span className="font-extrabold text-lg text-white font-display tracking-tight">
                SMARTSHOP <span className="bg-gradient-to-r from-indigo-400 to-emerald-400 bg-clip-text text-transparent">AI</span>
              </span>
            </Link>
            <p className="text-xs sm:text-sm text-slate-400 dark:text-zinc-400 leading-relaxed max-w-sm">
              SmartShop AI is India's premier AI-powered universal price comparison and shopping intelligence platform. We track real-time prices across Amazon, Flipkart, Croma, and more to save you time and money.
            </p>
            <div className="pt-2 flex items-center gap-3 text-xs text-slate-400">
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-950/60 border border-emerald-500/30 text-emerald-400 font-mono text-[11px]">
                <ShieldCheck className="w-3.5 h-3.5" /> 100% Verified Deals
              </span>
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-indigo-950/60 border border-indigo-500/30 text-indigo-300 font-mono text-[11px]">
                <Bot className="w-3.5 h-3.5" /> Gemini Powered
              </span>
            </div>
          </div>

          {/* Column 2: SmartShop AI */}
          <div className="space-y-3">
            <h4 className="text-xs font-bold uppercase tracking-wider text-white font-mono">
              SmartShop AI
            </h4>
            <ul className="space-y-2 text-xs sm:text-sm">
              <li>
                <Link to="/about" className="hover:text-white transition-colors">
                  About Us
                </Link>
              </li>
              <li>
                <Link to="/#how-it-works" className="hover:text-white transition-colors">
                  How It Works
                </Link>
              </li>
              <li>
                <Link to="/about" className="hover:text-white transition-colors">
                  Contact Us
                </Link>
              </li>
            </ul>
          </div>

          {/* Column 3: Shopping */}
          <div className="space-y-3">
            <h4 className="text-xs font-bold uppercase tracking-wider text-white font-mono">
              Shopping
            </h4>
            <ul className="space-y-2 text-xs sm:text-sm">
              <li>
                <Link to="/products" className="hover:text-white transition-colors">
                  Search Products
                </Link>
              </li>
              <li>
                <Link to="/#categories" className="hover:text-white transition-colors">
                  Categories
                </Link>
              </li>
              <li>
                <Link to="/wishlist" className="hover:text-white transition-colors">
                  Wishlist
                </Link>
              </li>
              <li>
                <Link to="/offers" className="hover:text-white transition-colors">
                  Offers
                </Link>
              </li>
            </ul>
          </div>

          {/* Column 4: AI Features */}
          <div className="space-y-3">
            <h4 className="text-xs font-bold uppercase tracking-wider text-white font-mono">
              AI Features
            </h4>
            <ul className="space-y-2 text-xs sm:text-sm">
              <li>
                <Link to="/assistant" className="hover:text-[#06B6D4] transition-colors flex items-center gap-1.5 font-medium text-[#06B6D4]">
                  <Bot className="w-3.5 h-3.5" />
                  <span>Shopping Copilot</span>
                </Link>
              </li>
              <li>
                <Link to="/dashboard#recommendations" className="hover:text-white transition-colors">
                  AI Recommendations
                </Link>
              </li>
              <li>
                <Link to="/price-tracker" className="hover:text-white transition-colors">
                  Price Intelligence
                </Link>
              </li>
              <li>
                <Link to="/reviews" className="hover:text-white transition-colors">
                  Review Analysis &amp; YouTube
                </Link>
              </li>
            </ul>
          </div>

          {/* Column 5: Legal */}
          <div className="space-y-3">
            <h4 className="text-xs font-bold uppercase tracking-wider text-white font-mono">
              Legal
            </h4>
            <ul className="space-y-2 text-xs sm:text-sm">
              <li>
                <Link to="/about" className="hover:text-white transition-colors">
                  Privacy Policy
                </Link>
              </li>
              <li>
                <Link to="/about" className="hover:text-white transition-colors">
                  Terms & Conditions
                </Link>
              </li>
            </ul>
          </div>
        </div>

        {/* Supported Stores Bar */}
        <div className="mt-12 pt-6 border-t border-slate-800/80 dark:border-zinc-800/80 flex flex-wrap items-center justify-between gap-4 text-xs">
          <div className="flex items-center gap-2 text-slate-400">
            <Store className="w-4 h-4 text-indigo-400" />
            <span className="font-semibold text-slate-300">Supported Stores:</span>
            <span className="text-slate-400">Amazon • Flipkart • Croma • Reliance Digital • Vijay Sales • Myntra • AJIO • Meesho • Nykaa • Tata CLiQ • JioMart • BigBasket • Zepto • Blinkit</span>
          </div>
          <div className="text-slate-500 font-mono text-[11px]">
            Real-Time SerpApi & DataBlue Feeds
          </div>
        </div>
      </div>

      {/* Bottom Copyright Bar */}
      <div className="bg-slate-950 dark:bg-black py-4 border-t border-slate-800 dark:border-zinc-900">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-slate-500 font-mono">
          <p>© 2026 SmartShop AI. All rights reserved.</p>
          <p>Universal Deal Intelligence Engine • v2.6</p>
        </div>
      </div>
    </footer>
  );
}
