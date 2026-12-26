import React, { useState } from 'react';
import {
  X,
  Bookmark,
  Bell,
  Heart,
  ShoppingBag,
  Trash2,
  TrendingDown,
  ArrowRight,
  Sliders
} from 'lucide-react';
import { useShop } from '../context/ShopContext';

export default function WishlistModal() {
  const {
    isWishlistOpen,
    setIsWishlistOpen,
    wishlist,
    toggleWishlist,
    priceAlerts,
    togglePriceAlert,
    products,
    addToCart,
    openInsights
  } = useShop();

  const [activeTab, setActiveTab] = useState('saved'); // 'saved' | 'alerts'

  if (!isWishlistOpen) return null;

  const savedProducts = products.filter(p => wishlist.includes(p.id));
  const alertItems = priceAlerts.map(alert => {
    const prod = products.find(p => p.id === alert.productId);
    return { ...alert, product: prod };
  }).filter(item => Boolean(item.product));

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-md overflow-y-auto">
      <div className="relative w-full max-w-3xl my-8 rounded-3xl bg-white dark:bg-zinc-900 border border-slate-200 dark:border-zinc-800 shadow-2xl overflow-hidden animate-fade-in-up">
        {/* Header with Tabs */}
        <div className="p-5 sm:p-6 border-b border-slate-200 dark:border-zinc-800 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="h-9 w-9 rounded-xl bg-rose-50 dark:bg-rose-950/80 text-rose-600 dark:text-rose-400 flex items-center justify-center">
              <Bookmark className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-black text-slate-900 dark:text-white font-display">
                Saved Items & Price Alerts
              </h2>
              <p className="text-xs text-slate-500 dark:text-zinc-400">
                Track personal wishlists and algorithmic price drops
              </p>
            </div>
          </div>

          <button
            onClick={() => setIsWishlistOpen(false)}
            className="p-2 rounded-xl text-slate-400 hover:text-slate-700 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-zinc-800 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Tab Navigation Ribbon */}
        <div className="px-6 pt-3 flex items-center gap-2 border-b border-slate-100 dark:border-zinc-800">
          <button
            onClick={() => setActiveTab('saved')}
            className={`flex items-center gap-2 pb-3 px-1 border-b-2 text-xs sm:text-sm font-bold transition-all ${
              activeTab === 'saved'
                ? 'border-indigo-600 text-indigo-600 dark:text-indigo-400'
                : 'border-transparent text-slate-500 dark:text-zinc-400 hover:text-slate-900'
            }`}
          >
            <Heart className="w-4 h-4" />
            <span>Saved Items ({savedProducts.length})</span>
          </button>

          <button
            onClick={() => setActiveTab('alerts')}
            className={`flex items-center gap-2 pb-3 px-1 border-b-2 text-xs sm:text-sm font-bold transition-all ${
              activeTab === 'alerts'
                ? 'border-amber-500 text-amber-600 dark:text-amber-400'
                : 'border-transparent text-slate-500 dark:text-zinc-400 hover:text-slate-900'
            }`}
          >
            <Bell className="w-4 h-4" />
            <span>Active Price-Drop Alerts ({alertItems.length})</span>
          </button>
        </div>

        {/* Tab Body */}
        <div className="p-5 sm:p-6 max-h-[calc(75vh-100px)] overflow-y-auto">
          {/* TAB 1: Saved Items */}
          {activeTab === 'saved' && (
            <div className="space-y-3">
              {savedProducts.length === 0 ? (
                <div className="py-12 text-center">
                  <Heart className="w-10 h-10 text-slate-300 dark:text-zinc-700 mx-auto mb-2" />
                  <h4 className="text-sm font-bold text-slate-800 dark:text-zinc-200">
                    No Saved Items Yet
                  </h4>
                  <p className="text-xs text-slate-400 mt-1">
                    Click the heart icon on any product to save it here for later.
                  </p>
                </div>
              ) : (
                savedProducts.map((product) => (
                  <div
                    key={product.id}
                    className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 p-3.5 rounded-2xl bg-slate-50 dark:bg-zinc-800/50 border border-slate-200 dark:border-zinc-800 hover:border-slate-300 transition-colors"
                  >
                    <div
                      onClick={() => {
                        setIsWishlistOpen(false);
                        openInsights(product);
                      }}
                      className="flex items-center gap-3 min-w-0 cursor-pointer flex-1"
                    >
                      <img
                        src={product.image}
                        alt={product.name}
                        className="h-14 w-14 rounded-xl object-cover flex-shrink-0"
                      />
                      <div className="min-w-0">
                        <span className="text-[10px] font-mono uppercase font-bold text-slate-400">
                          {product.brand}
                        </span>
                        <h4 className="text-xs sm:text-sm font-bold text-slate-900 dark:text-white truncate">
                          {product.name}
                        </h4>
                        <div className="flex items-baseline gap-2 mt-0.5">
                          <span className="font-mono text-sm font-black text-slate-900 dark:text-white">
                            ${product.price}
                          </span>
                          {product.originalPrice > product.price && (
                            <span className="font-mono text-xs text-slate-400 line-through">
                              ${product.originalPrice}
                            </span>
                          )}
                          <span className="text-[10px] text-emerald-600 font-bold">
                            90d Low: ${product.historicalLow}
                          </span>
                        </div>
                      </div>
                    </div>

                    <div className="flex items-center gap-2 self-end sm:self-center">
                      <button
                        onClick={() => addToCart(product, 1)}
                        className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-bold bg-slate-900 dark:bg-white text-white dark:text-zinc-900 hover:bg-emerald-600 dark:hover:bg-emerald-500 hover:text-white transition-colors"
                      >
                        <ShoppingBag className="w-3.5 h-3.5" />
                        <span>+ Bag</span>
                      </button>

                      <button
                        onClick={() => toggleWishlist(product.id)}
                        className="p-2 rounded-xl text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/40 transition-colors"
                        title="Remove from saved"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                ))
              )}
            </div>
          )}

          {/* TAB 2: Active Price Alerts */}
          {activeTab === 'alerts' && (
            <div className="space-y-3">
              {alertItems.length === 0 ? (
                <div className="py-12 text-center">
                  <Bell className="w-10 h-10 text-slate-300 dark:text-zinc-700 mx-auto mb-2" />
                  <h4 className="text-sm font-bold text-slate-800 dark:text-zinc-200">
                    No Price-Drop Alerts Set
                  </h4>
                  <p className="text-xs text-slate-400 mt-1">
                    Click the bell icon on any product to let AI monitor price dips for you.
                  </p>
                </div>
              ) : (
                alertItems.map((item) => {
                  const product = item.product;
                  const priceDiff = product.price - item.targetPrice;
                  return (
                    <div
                      key={item.productId}
                      className={`flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 p-4 rounded-2xl border transition-all ${
                        item.active
                          ? 'bg-amber-50/30 dark:bg-amber-950/20 border-amber-200 dark:border-amber-800/80'
                          : 'bg-slate-50 dark:bg-zinc-800/40 border-slate-200 dark:border-zinc-800 opacity-60'
                      }`}
                    >
                      <div
                        onClick={() => {
                          setIsWishlistOpen(false);
                          openInsights(product);
                        }}
                        className="flex items-center gap-3 min-w-0 cursor-pointer flex-1"
                      >
                        <img
                          src={product.image}
                          alt={product.name}
                          className="h-14 w-14 rounded-xl object-cover flex-shrink-0"
                        />
                        <div className="min-w-0">
                          <h4 className="text-xs sm:text-sm font-bold text-slate-900 dark:text-white truncate">
                            {product.name}
                          </h4>
                          <div className="flex flex-wrap items-baseline gap-2 mt-1 text-xs">
                            <span className="text-slate-500">Current:</span>
                            <span className="font-mono font-bold text-slate-900 dark:text-white">
                              ${product.price}
                            </span>
                            <span>→</span>
                            <span className="text-amber-600 dark:text-amber-400 font-semibold">Target Alert:</span>
                            <span className="font-mono font-black text-amber-600 dark:text-amber-400">
                              ${item.targetPrice}
                            </span>
                            {priceDiff > 0 && (
                              <span className="text-[11px] text-emerald-600 font-bold">
                                (Save ${priceDiff} at trigger)
                              </span>
                            )}
                          </div>
                        </div>
                      </div>

                      {/* Alert Controls */}
                      <div className="flex items-center gap-3 self-end sm:self-center">
                        <button
                          onClick={() => togglePriceAlert(product.id, item.targetPrice)}
                          className={`px-3 py-1.5 rounded-xl text-xs font-bold transition-all ${
                            item.active
                              ? 'bg-amber-500 hover:bg-amber-600 text-white'
                              : 'bg-slate-200 dark:bg-zinc-700 text-slate-700 dark:text-zinc-200'
                          }`}
                        >
                          {item.active ? 'Alert ON' : 'Alert OFF'}
                        </button>

                        <button
                          onClick={() => addToCart(product, 1)}
                          className="p-2 rounded-xl bg-slate-900 dark:bg-white text-white dark:text-zinc-900 hover:bg-emerald-600 transition-colors"
                          title="Add to Bag"
                        >
                          <ShoppingBag className="w-4 h-4" />
                        </button>
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
