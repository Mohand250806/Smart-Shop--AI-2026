import React, { createContext, useContext, useState, useEffect, useMemo, useCallback } from 'react';
import { MOCK_PRODUCTS } from '../data/mockProducts';

const ShopContext = createContext(null);

export function ShopProvider({ children }) {
  // Theme state: 'light' | 'dark'
  const [theme, setTheme] = useState(() => {
    if (typeof window !== 'undefined') {
      const stored = localStorage.getItem('smartshop_theme');
      if (stored) return stored;
      return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
    }
    return 'light';
  });

  useEffect(() => {
    const root = document.documentElement;
    if (theme === 'dark') {
      root.classList.add('dark');
      root.style.colorScheme = 'dark';
    } else {
      root.classList.remove('dark');
      root.style.colorScheme = 'light';
    }
    localStorage.setItem('smartshop_theme', theme);
  }, [theme]);

  const toggleTheme = useCallback(() => {
    setTheme(prev => (prev === 'light' ? 'dark' : 'light'));
  }, []);

  // View Mode: 'grid' (Deal-Hunter Marketplace Grid) vs 'studio' (Plan with AI 50/50 Split Studio)
  const [viewMode, setViewMode] = useState('grid');

  // Products catalog
  const products = MOCK_PRODUCTS;

  // Cart state: [{ product, quantity }]
  const [cart, setCart] = useState(() => {
    if (typeof window !== 'undefined') {
      try {
        const saved = localStorage.getItem('smartshop_cart');
        if (saved) return JSON.parse(saved);
      } catch (e) {
        console.error('Error loading cart', e);
      }
    }
    // Default pre-populated cart with 1 high-trust product so users immediately see bundle nudge!
    return [
      { product: MOCK_PRODUCTS[0], quantity: 1 } // Sony XM5
    ];
  });

  useEffect(() => {
    localStorage.setItem('smartshop_cart', JSON.stringify(cart));
  }, [cart]);

  // Wishlist state: array of product IDs
  const [wishlist, setWishlist] = useState(() => {
    if (typeof window !== 'undefined') {
      try {
        const saved = localStorage.getItem('smartshop_wishlist');
        if (saved) return JSON.parse(saved);
      } catch (e) {
        console.error('Error loading wishlist', e);
      }
    }
    return ['prod-fellow-stagg', 'prod-bose-qc-ultra'];
  });

  useEffect(() => {
    localStorage.setItem('smartshop_wishlist', JSON.stringify(wishlist));
  }, [wishlist]);

  // Price Drop Alerts state: [{ productId, targetPrice, active: boolean, createdDate: string }]
  const [priceAlerts, setPriceAlerts] = useState(() => {
    if (typeof window !== 'undefined') {
      try {
        const saved = localStorage.getItem('smartshop_alerts');
        if (saved) return JSON.parse(saved);
      } catch (e) {
        console.error('Error loading alerts', e);
      }
    }
    return [
      { productId: 'prod-benq-lightbar', targetPrice: 149, active: true, createdDate: '2 days ago' },
      { productId: 'prod-loro-overshirt', targetPrice: 310, active: true, createdDate: '4 days ago' }
    ];
  });

  useEffect(() => {
    localStorage.setItem('smartshop_alerts', JSON.stringify(priceAlerts));
  }, [priceAlerts]);

  // Comparison list: array of product IDs (limit 3)
  const [comparisonList, setComparisonList] = useState(['prod-sony-xm5', 'prod-bose-qc-ultra']);

  // Filters state
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [priceDropOnly, setPriceDropOnly] = useState(false);
  const [sortBy, setSortBy] = useState('match'); // match, price-asc, price-desc, discount, sentiment

  // Modals & Drawers visibility state
  const [isInsightsOpen, setIsInsightsOpen] = useState(false);
  const [activeInsightProduct, setActiveInsightProduct] = useState(null);
  const [isCompareOpen, setIsCompareOpen] = useState(false);
  const [isVisualSearchOpen, setIsVisualSearchOpen] = useState(false);
  const [isVoiceOrbOpen, setIsVoiceOrbOpen] = useState(false);
  const [isWishlistOpen, setIsWishlistOpen] = useState(false);
  const [isCopilotOpen, setIsCopilotOpen] = useState(false);
  const [isCartOpen, setIsCartOpen] = useState(false);

  // Split Studio state
  const [maxBudget, setMaxBudget] = useState(400);
  const [pinnedProductIds, setPinnedProductIds] = useState([
    'prod-keychron-q1',
    'prod-logi-mx',
    'prod-desk-mat'
  ]); // $198 + $99 + $38 = $335, under $400 budget!

  // Studio Chat Messages
  const [studioMessages, setStudioMessages] = useState([
    {
      id: 'msg-1',
      sender: 'ai',
      text: "👋 Welcome to your AI Studio! I'm your dedicated shopping copilot. Ask me to assemble setups under your budget, compare products side-by-side, or curate themes. Your Pinned Board on the right dynamically reflects our plan.",
      timestamp: 'Just now',
      recommendedProductIds: ['prod-keychron-q1', 'prod-logi-mx', 'prod-desk-mat']
    }
  ]);

  // Toast notification state
  const [toasts, setToasts] = useState([]);

  const addToast = useCallback((toast) => {
    const id = Date.now() + Math.random().toString(36).substring(2, 9);
    const newToast = { id, type: 'info', duration: 4000, ...toast };
    setToasts(prev => [...prev, newToast]);
    setTimeout(() => {
      setToasts(prev => prev.filter(t => t.id !== id));
    }, newToast.duration);
  }, []);

  const removeToast = useCallback((id) => {
    setToasts(prev => prev.filter(t => t.id !== id));
  }, []);

  // Cart operations
  const addToCart = useCallback((product, quantity = 1) => {
    setCart(prev => {
      const existing = prev.find(item => item.product.id === product.id);
      if (existing) {
        return prev.map(item =>
          item.product.id === product.id
            ? { ...item, quantity: item.quantity + quantity }
            : item
        );
      }
      return [...prev, { product, quantity }];
    });
    addToast({
      title: 'Added to Smart Bag',
      message: `${product.name.slice(0, 36)}... added to your bag.`,
      type: 'deal'
    });
  }, [addToast]);

  const removeFromCart = useCallback((productId) => {
    setCart(prev => prev.filter(item => item.product.id !== productId));
    addToast({
      title: 'Item Removed',
      message: 'Item removed from your bag.',
      type: 'info'
    });
  }, [addToast]);

  const updateCartQuantity = useCallback((productId, quantity) => {
    if (quantity <= 0) {
      removeFromCart(productId);
      return;
    }
    setCart(prev =>
      prev.map(item =>
        item.product.id === productId ? { ...item, quantity } : item
      )
    );
  }, [removeFromCart]);

  const clearCart = useCallback(() => {
    setCart([]);
  }, []);

  // Cart Calculations (Automatic 10% Smart Bundle Discount for 2+ items)
  const cartSubtotal = useMemo(() => {
    return cart.reduce((sum, item) => sum + item.product.price * item.quantity, 0);
  }, [cart]);

  const cartTotalItems = useMemo(() => {
    return cart.reduce((sum, item) => sum + item.quantity, 0);
  }, [cart]);

  const isBundleDiscountUnlocked = cartTotalItems >= 2;
  const bundleDiscountAmount = isBundleDiscountUnlocked ? Math.round(cartSubtotal * 0.10) : 0;
  const verifiedCouponCode = 'SMARTSHOP10';
  const shippingCost = 0; // Free AI Deal perk
  const estimatedTax = Math.round((cartSubtotal - bundleDiscountAmount) * 0.08 * 100) / 100;
  const cartGrandTotal = Math.max(0, cartSubtotal - bundleDiscountAmount + estimatedTax);

  // Wishlist operations
  const toggleWishlist = useCallback((productId) => {
    setWishlist(prev => {
      const exists = prev.includes(productId);
      if (exists) {
        addToast({
          title: 'Removed from Saved',
          message: 'Item removed from your saved list.',
          type: 'info'
        });
        return prev.filter(id => id !== productId);
      } else {
        const prod = MOCK_PRODUCTS.find(p => p.id === productId);
        addToast({
          title: 'Saved to Wishlist',
          message: `${prod ? prod.name.slice(0, 32) : 'Item'} saved.`,
          type: 'deal'
        });
        return [...prev, productId];
      }
    });
  }, [addToast]);

  const isWishlisted = useCallback((productId) => {
    return wishlist.includes(productId);
  }, [wishlist]);

  // Price Alert operations
  const togglePriceAlert = useCallback((productId, customTarget = null) => {
    setPriceAlerts(prev => {
      const existing = prev.find(a => a.productId === productId);
      const prod = MOCK_PRODUCTS.find(p => p.id === productId);
      const target = customTarget || (prod ? Math.round(prod.price * 0.9) : 100);

      if (existing) {
        const updated = prev.map(a =>
          a.productId === productId ? { ...a, active: !a.active } : a
        );
        addToast({
          title: existing.active ? 'Alert Paused' : 'Price Alert Active',
          message: existing.active
            ? `Price drop alert paused for ${prod?.brand || 'item'}.`
            : `AI will alert you when price drops below $${existing.targetPrice}.`,
          type: 'deal'
        });
        return updated;
      } else {
        addToast({
          title: 'Price Alert Set',
          message: `AI is watching for drops below $${target} on ${prod?.name?.slice(0, 24) || 'item'}.`,
          type: 'deal'
        });
        return [...prev, { productId, targetPrice: target, active: true, createdDate: 'Today' }];
      }
    });
  }, [addToast]);

  const setAlertTargetPrice = useCallback((productId, newPrice) => {
    setPriceAlerts(prev =>
      prev.map(a => a.productId === productId ? { ...a, targetPrice: newPrice } : a)
    );
    addToast({
      title: 'Target Price Updated',
      message: `Alert target set to $${newPrice}.`,
      type: 'info'
    });
  }, [addToast]);

  const isAlertActive = useCallback((productId) => {
    const alert = priceAlerts.find(a => a.productId === productId);
    return alert ? alert.active : false;
  }, [priceAlerts]);

  const getAlert = useCallback((productId) => {
    return priceAlerts.find(a => a.productId === productId);
  }, [priceAlerts]);

  // Comparison operations (max 3 items)
  const toggleCompare = useCallback((productId) => {
    setComparisonList(prev => {
      if (prev.includes(productId)) {
        addToast({
          title: 'Removed from Compare',
          message: 'Item removed from comparison matrix.',
          type: 'info'
        });
        return prev.filter(id => id !== productId);
      }
      if (prev.length >= 3) {
        addToast({
          title: 'Comparison Limit (3 Max)',
          message: 'You can compare up to 3 products at once. Remove one to add this.',
          type: 'info'
        });
        return prev;
      }
      addToast({
        title: 'Added to Compare Matrix',
        message: 'Item added. Click the Compare pill to view the side-by-side matrix.',
        type: 'deal'
      });
      return [...prev, productId];
    });
  }, [addToast]);

  const removeFromCompare = useCallback((productId) => {
    setComparisonList(prev => prev.filter(id => id !== productId));
  }, []);

  const clearCompare = useCallback(() => {
    setComparisonList([]);
  }, []);

  // Pinned Studio Board operations
  const togglePinProduct = useCallback((productId) => {
    setPinnedProductIds(prev => {
      const exists = prev.includes(productId);
      const prod = MOCK_PRODUCTS.find(p => p.id === productId);
      if (exists) {
        addToast({
          title: 'Unpinned from Studio Board',
          message: `${prod?.name?.slice(0, 28) || 'Item'} unpinned.`,
          type: 'info'
        });
        return prev.filter(id => id !== productId);
      } else {
        addToast({
          title: 'Pinned to Studio Board',
          message: `${prod?.name?.slice(0, 28) || 'Item'} pinned to your workspace board.`,
          type: 'deal'
        });
        return [...prev, productId];
      }
    });
  }, [addToast]);

  const isPinned = useCallback((productId) => {
    return pinnedProductIds.includes(productId);
  }, [pinnedProductIds]);

  // Add Entire Board to Bag with 10% Bundle Discount
  const addEntireBoardToCart = useCallback(() => {
    const pinnedProducts = MOCK_PRODUCTS.filter(p => pinnedProductIds.includes(p.id));
    if (pinnedProducts.length === 0) return;

    pinnedProducts.forEach(prod => {
      setCart(prev => {
        const existing = prev.find(item => item.product.id === prod.id);
        if (existing) {
          return prev.map(item =>
            item.product.id === prod.id ? { ...item, quantity: item.quantity + 1 } : item
          );
        }
        return [...prev, { product: prod, quantity: 1 }];
      });
    });

    addToast({
      title: '🎉 Board Added to Bag with -10% Discount!',
      message: `Added ${pinnedProducts.length} items to your bag. 10% Smart Bundle Discount applied!`,
      type: 'deal'
    });
    setIsCartOpen(true);
  }, [pinnedProductIds, addToast]);

  // AI Chat Handler in Split Studio
  const sendStudioChatMessage = useCallback((userText) => {
    const userMsg = {
      id: `usr-${Date.now()}`,
      sender: 'user',
      text: userText,
      timestamp: 'Just now'
    };

    setStudioMessages(prev => [...prev, userMsg]);

    // Intelligent AI processing based on intent
    setTimeout(() => {
      const lower = userText.toLowerCase();
      let replyText = '';
      let recommendedIds = [];

      if (lower.includes('wfh') || lower.includes('desk') || lower.includes('400')) {
        replyText = "Here's an optimal WFH ergonomic trio tailored precisely under your $400 budget:\n• Keychron Q1 Pro ($198)\n• Logitech MX Master 3S ($99)\n• Grovemade Desk Mat ($38)\nTotal: $335 (Under budget by $65!). I've updated your Pinned Board with this high-productivity stack.";
        recommendedIds = ['prod-keychron-q1', 'prod-logi-mx', 'prod-desk-mat'];
        setPinnedProductIds(recommendedIds);
        setMaxBudget(400);
      } else if (lower.includes('compare') || lower.includes('anc') || lower.includes('headphone')) {
        replyText = "Analyzing top ANC contenders: Sony WH-1000XM5 ($328, 98% Match, 30h battery) vs. Bose QC Ultra ($249, 94% Match, spatial immersion). The Sony leads in raw noise suppression and microphone clarity, while Bose excels in compact pocketability. Both are added to your Compare Matrix.";
        recommendedIds = ['prod-sony-xm5', 'prod-bose-qc-ultra'];
        setComparisonList(['prod-sony-xm5', 'prod-bose-qc-ultra']);
      } else if (lower.includes('cozy') || lower.includes('morning') || lower.includes('ritual') || lower.includes('coffee')) {
        replyText = "Curated the ultimate 'Cozy Morning Sanctuary' stack:\n• Fellow Stagg EKG Gooseneck Kettle ($165)\n• Scandinavian Merino Waffle Throw ($115)\n• Philips Hue Iris Ambient Lamp ($89)\nTotal: $369 with exquisite acoustic warmth and slow-living ambiance.";
        recommendedIds = ['prod-fellow-stagg', 'prod-scandi-throw', 'prod-hue-iris'];
        setPinnedProductIds(recommendedIds);
      } else {
        // General query match
        const matches = MOCK_PRODUCTS.filter(p =>
          p.name.toLowerCase().includes(lower) ||
          p.category.toLowerCase().includes(lower) ||
          p.tags.some(t => lower.includes(t))
        );
        if (matches.length > 0) {
          replyText = `Found ${matches.length} matching products based on your criteria. Here are the top AI-recommended picks with verified seller reliability:`;
          recommendedIds = matches.slice(0, 3).map(m => m.id);
        } else {
          replyText = `I analyzed your request "${userText}". Here are our top high-value deal-hunter recommendations featuring historical low pricing:`;
          recommendedIds = ['prod-sony-xm5', 'prod-keychron-q1', 'prod-fellow-stagg'];
        }
      }

      setStudioMessages(prev => [
        ...prev,
        {
          id: `ai-${Date.now()}`,
          sender: 'ai',
          text: replyText,
          timestamp: 'Just now',
          recommendedProductIds: recommendedIds
        }
      ]);
    }, 600);
  }, []);

  // Voice Command Execution Engine
  const executeVoiceCommand = useCallback((commandText) => {
    const lower = commandText.toLowerCase();

    if (lower.includes('headphones') || lower.includes('350')) {
      setSearchQuery('ANC headphones under $350');
      setSelectedCategory('Audio');
      setViewMode('grid');
      addToast({
        title: 'Voice Filter Applied',
        message: 'Filtered Audio category for ANC headphones under $350.',
        type: 'deal'
      });
    } else if (lower.includes('ergonomic') || lower.includes('workspace')) {
      setSelectedCategory('Workspace');
      setPriceDropOnly(true);
      setViewMode('grid');
      addToast({
        title: 'Voice Filter Applied',
        message: 'Showing active deals on ergonomic workspace gear.',
        type: 'deal'
      });
    } else if (lower.includes('add sony') || lower.includes('wh-1000xm5')) {
      const sony = MOCK_PRODUCTS.find(p => p.id === 'prod-sony-xm5');
      if (sony) {
        addToCart(sony, 1);
        setIsCartOpen(true);
      }
    } else if (lower.includes('compare keychron') || lower.includes('mx master')) {
      setComparisonList(['prod-keychron-q1', 'prod-logi-mx']);
      setIsCompareOpen(true);
      addToast({
        title: 'Voice Action Executed',
        message: 'Opened Compare Matrix for Keychron Q1 & Logitech MX Master.',
        type: 'deal'
      });
    } else if (lower.includes('price drop') || lower.includes('deals')) {
      setPriceDropOnly(true);
      setViewMode('grid');
      addToast({
        title: 'Deals Filter Active',
        message: 'Filtered by Price Drops Only.',
        type: 'deal'
      });
    } else {
      setSearchQuery(commandText);
      setViewMode('grid');
      addToast({
        title: 'Voice Search',
        message: `Searching for "${commandText}"`,
        type: 'info'
      });
    }
  }, [addToCart, addToast]);

  // Open modal helpers
  const openInsights = useCallback((product) => {
    setActiveInsightProduct(product);
    setIsInsightsOpen(true);
  }, []);

  const closeInsights = useCallback(() => {
    setIsInsightsOpen(false);
  }, []);

  // Filtered & Sorted Products
  const filteredProducts = useMemo(() => {
    return products
      .filter(product => {
        // Category filter
        if (selectedCategory !== 'All' && product.category !== selectedCategory) {
          return false;
        }
        // Price drop only filter
        if (priceDropOnly && !product.isPriceDrop) {
          return false;
        }
        // Search query filter (supports natural language e.g. "under $350", "anc", "desk")
        if (searchQuery.trim()) {
          const q = searchQuery.toLowerCase();
          const underMatch = q.match(/under\s*\$?(\d+)/);
          if (underMatch) {
            const budgetCap = parseInt(underMatch[1], 10);
            if (product.price > budgetCap) return false;
          }
          const cleanQ = q.replace(/under\s*\$?\d+/, '').trim();
          if (cleanQ) {
            const inName = product.name.toLowerCase().includes(cleanQ);
            const inBrand = product.brand.toLowerCase().includes(cleanQ);
            const inCategory = product.category.toLowerCase().includes(cleanQ);
            const inTags = product.tags.some(tag => tag.toLowerCase().includes(cleanQ));
            if (!inName && !inBrand && !inCategory && !inTags) {
              return false;
            }
          }
        }
        return true;
      })
      .sort((a, b) => {
        if (sortBy === 'match') return b.matchScore - a.matchScore;
        if (sortBy === 'price-asc') return a.price - b.price;
        if (sortBy === 'price-desc') return b.price - a.price;
        if (sortBy === 'discount') return b.discountPercent - a.discountPercent;
        if (sortBy === 'sentiment') return b.sentiment.positivePercent - a.sentiment.positivePercent;
        return 0;
      });
  }, [products, selectedCategory, priceDropOnly, searchQuery, sortBy]);

  const value = {
    // Theme
    theme,
    toggleTheme,
    // View mode
    viewMode,
    setViewMode,
    // Products
    products,
    filteredProducts,
    // Filters
    searchQuery,
    setSearchQuery,
    selectedCategory,
    setSelectedCategory,
    priceDropOnly,
    setPriceDropOnly,
    sortBy,
    setSortBy,
    // Cart
    cart,
    addToCart,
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
    // Wishlist
    wishlist,
    toggleWishlist,
    isWishlisted,
    // Price Alerts
    priceAlerts,
    togglePriceAlert,
    setAlertTargetPrice,
    isAlertActive,
    getAlert,
    // Compare
    comparisonList,
    toggleCompare,
    removeFromCompare,
    clearCompare,
    // Studio
    maxBudget,
    setMaxBudget,
    pinnedProductIds,
    togglePinProduct,
    isPinned,
    addEntireBoardToCart,
    studioMessages,
    sendStudioChatMessage,
    // Voice
    executeVoiceCommand,
    // Modals
    isInsightsOpen,
    activeInsightProduct,
    openInsights,
    closeInsights,
    isCompareOpen,
    setIsCompareOpen,
    isVisualSearchOpen,
    setIsVisualSearchOpen,
    isVoiceOrbOpen,
    setIsVoiceOrbOpen,
    isWishlistOpen,
    setIsWishlistOpen,
    isCopilotOpen,
    setIsCopilotOpen,
    isCartOpen,
    setIsCartOpen,
    // Toasts
    toasts,
    addToast,
    removeToast
  };

  return <ShopContext.Provider value={value}>{children}</ShopContext.Provider>;
}

export function useShop() {
  const context = useContext(ShopContext);
  if (!context) {
    throw new Error('useShop must be used within a ShopProvider');
  }
  return context;
}
