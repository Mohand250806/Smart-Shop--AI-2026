import React, { useState } from 'react';
import {
  X,
  ShoppingBag,
  Plus,
  Minus,
  Trash2,
  Percent,
  Sparkles,
  Tag,
  CheckCircle2,
  ArrowRight,
  ShieldCheck,
  Check
} from 'lucide-react';
import { useShop } from '../context/ShopContext';

export default function SmartCartDrawer() {
  const {
    isCartOpen,
    setIsCartOpen,
    cart,
    removeFromCart,
    updateCartQuantity,
    clearCart,
    cartSubtotal,
    cartTotalItems,
    isBundleDiscountUnlocked,
    bundleDiscountAmount,
    verifiedCouponCode,
    shippingCost,
    estimatedTax,
    cartGrandTotal,
    products,
    addToCart,
    addToast
  } = useShop();

  const [couponInput, setCouponInput] = useState(verifiedCouponCode);
  const [isCheckingOut, setIsCheckingOut] = useState(false);
  const [checkoutSuccess, setCheckoutSuccess] = useState(false);

  if (!isCartOpen) return null;

  // Find complementary synergy product not yet in cart
  const cartProductIds = cart.map(item => item.product.id);
  // Look for any synergy pair from current cart items
  let recommendedPair = null;
  for (const item of cart) {
    if (item.product.synergyPair && !cartProductIds.includes(item.product.synergyPair.id)) {
      const fullProd = products.find(p => p.id === item.product.synergyPair.id);
      recommendedPair = {
        ...item.product.synergyPair,
        parentName: item.product.brand,
        fullProduct: fullProd
      };
      break;
    }
  }

  // Fallback synergy pair if all are added or none found
  if (!recommendedPair) {
    const unadded = products.find(p => !cartProductIds.includes(p.id));
    if (unadded) {
      recommendedPair = {
        id: unadded.id,
        name: unadded.name,
        brand: unadded.brand,
        price: unadded.price,
        originalPrice: unadded.originalPrice,
        image: unadded.image,
        reason: 'Trending high-satisfaction companion pick to maximize bundle value.',
        parentName: 'your cart',
        fullProduct: unadded
      };
    }
  }

  const handleCheckout = () => {
    setIsCheckingOut(true);
    setTimeout(() => {
      setIsCheckingOut(false);
      setCheckoutSuccess(true);
      const orderRef = `ORD-${Math.floor(1000 + Math.random() * 9000)}-AI`;

      addToast({
        title: '🎉 Order Placed Successfully!',
        message: `Reference: ${orderRef}. $${cartGrandTotal} charged. Order receipt simulated!`,
        type: 'deal'
      });

      setTimeout(() => {
        clearCart();
        setCheckoutSuccess(false);
        setIsCartOpen(false);
      }, 1800);
    }, 1200);
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/60 backdrop-blur-xs transition-opacity animate-fade-in">
      <div className="relative w-full max-w-lg h-full bg-white dark:bg-zinc-900 border-l border-slate-200 dark:border-zinc-800 shadow-2xl flex flex-col">
        {/* Drawer Header */}
        <div className="p-4 sm:p-5 border-b border-slate-200 dark:border-zinc-800 flex items-center justify-between bg-slate-50 dark:bg-zinc-850">
          <div className="flex items-center gap-2.5">
            <div className="h-8 w-8 rounded-xl bg-emerald-600 text-white flex items-center justify-center">
              <ShoppingBag className="w-4 h-4" />
            </div>
            <div>
              <h2 className="text-sm sm:text-base font-bold text-slate-900 dark:text-white">
                Smart Bag ({cartTotalItems} items)
              </h2>
              <div className="text-[11px] text-slate-500 dark:text-zinc-400 font-mono">
                AI Optimization Active
              </div>
            </div>
          </div>

          <button
            onClick={() => setIsCartOpen(false)}
            className="p-2 rounded-xl text-slate-400 hover:text-slate-700 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-zinc-800 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Dynamic 10% Smart Bundle Discount Nudge / Celebration */}
        <div className="p-4 border-b border-slate-200 dark:border-zinc-800">
          {isBundleDiscountUnlocked ? (
            <div className="p-3.5 rounded-2xl bg-gradient-to-r from-emerald-600 to-indigo-600 text-white shadow-xs">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <div className="h-7 w-7 rounded-lg bg-white/20 flex items-center justify-center">
                    <Percent className="w-4 h-4 text-white" />
                  </div>
                  <div>
                    <div className="text-xs font-black tracking-wide">
                      🎉 10% Smart Bundle Discount Unlocked!
                    </div>
                    <div className="text-[11px] text-emerald-100 font-mono">
                      Saved ${bundleDiscountAmount} across {cartTotalItems} bundle items
                    </div>
                  </div>
                </div>
                <span className="text-xs font-mono font-bold bg-white/20 px-2 py-0.5 rounded-md">
                  -${bundleDiscountAmount}
                </span>
              </div>
            </div>
          ) : (
            <div className="p-3.5 rounded-2xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800/80">
              <div className="flex items-center justify-between text-xs font-bold text-amber-800 dark:text-amber-300 mb-1.5">
                <span className="flex items-center gap-1.5">
                  <Sparkles className="w-3.5 h-3.5 text-amber-600 animate-pulse" />
                  Add 1 more item to unlock 10% Smart Bundle!
                </span>
                <span className="font-mono text-[11px]">1 of 2 Items</span>
              </div>
              <div className="h-2 w-full bg-amber-200/60 dark:bg-zinc-800 rounded-full overflow-hidden">
                <div className="h-full bg-amber-500 rounded-full w-1/2 transition-all duration-300" />
              </div>
              <p className="text-[11px] text-amber-700 dark:text-amber-400 mt-1.5">
                Eligible savings estimated at ~${Math.round(cartSubtotal * 0.10) || 30} on this order.
              </p>
            </div>
          )}
        </div>

        {/* Cart Items List */}
        <div className="flex-1 p-4 overflow-y-auto space-y-3">
          {cart.length === 0 ? (
            <div className="py-16 text-center">
              <ShoppingBag className="w-12 h-12 text-slate-300 dark:text-zinc-700 mx-auto mb-3" />
              <h3 className="text-sm font-bold text-slate-700 dark:text-zinc-300">
                Your Smart Bag is Empty
              </h3>
              <p className="text-xs text-slate-400 mt-1 mb-4">
                Explore our AI-curated catalog to build your setup.
              </p>
              <button
                onClick={() => {
                  addToCart(products[0], 1);
                }}
                className="px-4 py-2 rounded-xl text-xs font-bold bg-indigo-600 text-white"
              >
                Add Sony WH-1000XM5 Deal ($328)
              </button>
            </div>
          ) : (
            cart.map((item) => (
              <div
                key={item.product.id}
                className="flex items-start justify-between gap-3 p-3 rounded-2xl bg-slate-50 dark:bg-zinc-800/50 border border-slate-200 dark:border-zinc-800"
              >
                <img
                  src={item.product.image}
                  alt={item.product.name}
                  className="h-16 w-16 rounded-xl object-cover flex-shrink-0"
                />

                <div className="flex-1 min-w-0">
                  <span className="text-[10px] font-mono uppercase font-bold text-slate-400">
                    {item.product.brand}
                  </span>
                  <h4 className="text-xs font-bold text-slate-900 dark:text-white line-clamp-1">
                    {item.product.name}
                  </h4>
                  <div className="flex items-baseline gap-2 mt-1">
                    <span className="font-mono text-sm font-black text-slate-900 dark:text-white">
                      ${item.product.price}
                    </span>
                    {item.product.originalPrice > item.product.price && (
                      <span className="font-mono text-xs text-slate-400 line-through">
                        ${item.product.originalPrice}
                      </span>
                    )}
                  </div>

                  {/* Quantity Stepper */}
                  <div className="flex items-center gap-3 mt-2">
                    <div className="flex items-center bg-white dark:bg-zinc-900 border border-slate-200 dark:border-zinc-700 rounded-lg p-0.5">
                      <button
                        onClick={() => updateCartQuantity(item.product.id, item.quantity - 1)}
                        className="p-1 hover:bg-slate-100 dark:hover:bg-zinc-800 rounded text-slate-600 dark:text-zinc-300"
                      >
                        <Minus className="w-3 h-3" />
                      </button>
                      <span className="px-2.5 text-xs font-mono font-bold text-slate-900 dark:text-white">
                        {item.quantity}
                      </span>
                      <button
                        onClick={() => updateCartQuantity(item.product.id, item.quantity + 1)}
                        className="p-1 hover:bg-slate-100 dark:hover:bg-zinc-800 rounded text-slate-600 dark:text-zinc-300"
                      >
                        <Plus className="w-3 h-3" />
                      </button>
                    </div>

                    <button
                      onClick={() => removeFromCart(item.product.id)}
                      className="text-slate-400 hover:text-rose-500 transition-colors p-1"
                      title="Remove item"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>

                <div className="text-right font-mono text-xs font-bold text-slate-900 dark:text-white">
                  ${item.product.price * item.quantity}
                </div>
              </div>
            ))
          )}

          {/* AI Synergy Pairing 1-Click Upsell Card */}
          {recommendedPair && (
            <div className="p-3.5 rounded-2xl bg-indigo-50/70 dark:bg-indigo-950/40 border border-indigo-200 dark:border-indigo-800/80">
              <div className="flex items-center justify-between text-[11px] font-bold text-indigo-700 dark:text-indigo-300 mb-2">
                <span className="flex items-center gap-1.5">
                  <Sparkles className="w-3.5 h-3.5 text-indigo-500" />
                  AI Synergy Recommendation
                </span>
                <span className="text-[10px] font-mono text-emerald-600 dark:text-emerald-400 font-bold">
                  Adds to Bundle
                </span>
              </div>

              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-2.5 min-w-0">
                  <img
                    src={recommendedPair.image}
                    alt={recommendedPair.name}
                    className="h-12 w-12 rounded-xl object-cover flex-shrink-0"
                  />
                  <div className="min-w-0">
                    <div className="text-xs font-bold text-slate-900 dark:text-white truncate">
                      {recommendedPair.name}
                    </div>
                    <div className="text-[11px] text-slate-500 dark:text-zinc-400 line-clamp-1">
                      {recommendedPair.reason}
                    </div>
                    <div className="font-mono text-xs font-bold text-slate-900 dark:text-white mt-0.5">
                      ${recommendedPair.price}{' '}
                      <span className="text-slate-400 line-through text-[10px]">
                        ${recommendedPair.originalPrice}
                      </span>
                    </div>
                  </div>
                </div>

                <button
                  onClick={() => {
                    const toAdd = recommendedPair.fullProduct || {
                      id: recommendedPair.id,
                      name: recommendedPair.name,
                      brand: recommendedPair.brand || 'Premium',
                      price: recommendedPair.price,
                      originalPrice: recommendedPair.originalPrice,
                      image: recommendedPair.image,
                      discountPercent: 15,
                      matchScore: 95,
                      priceHistory: [],
                      specs: {},
                      sentiment: { positivePercent: 95, topPros: [], topCons: [] },
                      buyForecast: { verdict: 'BUY NOW', confidence: 92, reason: '' }
                    };
                    addToCart(toAdd, 1);
                  }}
                  className="flex items-center gap-1 px-3 py-1.5 rounded-xl text-xs font-bold bg-indigo-600 hover:bg-indigo-700 text-white shadow-xs transition-colors flex-shrink-0"
                >
                  <Plus className="w-3.5 h-3.5" />
                  <span>+ Add</span>
                </button>
              </div>
            </div>
          )}

          {/* Auto-Applied Verified Coupon Code */}
          <div className="p-3 rounded-xl bg-slate-50 dark:bg-zinc-800/40 border border-slate-200 dark:border-zinc-800 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Tag className="w-4 h-4 text-emerald-500" />
              <div>
                <div className="text-xs font-mono font-bold text-slate-900 dark:text-white flex items-center gap-1.5">
                  <span>{verifiedCouponCode}</span>
                  <span className="text-[10px] px-1.5 rounded bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 font-bold">
                    VERIFIED
                  </span>
                </div>
                <div className="text-[10px] text-slate-500">Auto-applied 10% Smart Bundle perk</div>
              </div>
            </div>
            <CheckCircle2 className="w-4 h-4 text-emerald-500" />
          </div>
        </div>

        {/* Drawer Bottom: Financial Breakdown & Checkout Button */}
        {cart.length > 0 && (
          <div className="p-4 sm:p-5 border-t border-slate-200 dark:border-zinc-800 bg-slate-50/90 dark:bg-zinc-900/90 backdrop-blur-md space-y-3">
            {/* Price Calculations Breakdown */}
            <div className="space-y-1.5 text-xs">
              <div className="flex justify-between text-slate-600 dark:text-zinc-400">
                <span>Subtotal ({cartTotalItems} items)</span>
                <span className="font-mono">${cartSubtotal}</span>
              </div>

              {isBundleDiscountUnlocked && (
                <div className="flex justify-between text-emerald-600 dark:text-emerald-400 font-semibold">
                  <span className="flex items-center gap-1">
                    <Percent className="w-3 h-3" />
                    10% Smart Bundle Savings
                  </span>
                  <span className="font-mono">-${bundleDiscountAmount}</span>
                </div>
              )}

              <div className="flex justify-between text-slate-600 dark:text-zinc-400">
                <span>Shipping (SmartShop Member Perk)</span>
                <span className="font-mono text-emerald-600 dark:text-emerald-400 font-bold">FREE</span>
              </div>

              <div className="flex justify-between text-slate-600 dark:text-zinc-400">
                <span>Estimated Sales Tax (8%)</span>
                <span className="font-mono">${estimatedTax}</span>
              </div>

              <div className="pt-2 border-t border-slate-200 dark:border-zinc-800 flex justify-between text-base font-black text-slate-900 dark:text-white">
                <span>Final Order Total</span>
                <span className="font-mono text-lg text-emerald-600 dark:text-emerald-400">
                  ${cartGrandTotal}
                </span>
              </div>
            </div>

            {/* Simulated Checkout Button */}
            <button
              onClick={handleCheckout}
              disabled={isCheckingOut || checkoutSuccess}
              className={`w-full flex items-center justify-center gap-2 py-3.5 px-4 rounded-xl text-sm font-extrabold transition-all duration-300 shadow-md ${
                checkoutSuccess
                  ? 'bg-emerald-600 text-white'
                  : 'bg-gradient-to-r from-emerald-600 via-emerald-500 to-indigo-600 hover:from-emerald-500 hover:to-indigo-500 text-white shadow-emerald-600/25 hover:scale-[1.01]'
              }`}
            >
              {isCheckingOut ? (
                <>
                  <Sparkles className="w-4 h-4 animate-spin" />
                  <span>Reserving Lowest Prices & Encrypting...</span>
                </>
              ) : checkoutSuccess ? (
                <>
                  <Check className="w-4 h-4" />
                  <span>Order Confirmed (Ref: ORD-9821-AI)</span>
                </>
              ) : (
                <>
                  <ShieldCheck className="w-4 h-4" />
                  <span>Proceed to AI-Assisted Checkout (${cartGrandTotal})</span>
                  <ArrowRight className="w-4 h-4" />
                </>
              )}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
