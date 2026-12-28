import React, { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Filter,
  RotateCcw,
  Search,
  SlidersHorizontal,
  Star,
  X,
  Check,
  ChevronDown,
  ThumbsUp,
  ThumbsDown,
} from 'lucide-react';
import ProductCard from '../components/ProductCard';
import StoreBadge, { getStoreDetails } from '../components/StoreBadge';
import { ProductGridSkeleton } from '../components/Loader';
import { EmptyState, ErrorState } from '../components/StateViews';
import { useDocumentTitle } from '../hooks/useDocumentTitle';
import { fetchBrands, fetchCategories, fetchRelatedRecommendations, searchProducts } from '../services/api';
import { SHOPPING_CATEGORIES } from '../utils/formatters';

const PLATFORMS = [
  { id: 'amazon', name: 'Amazon' },
  { id: 'flipkart', name: 'Flipkart' },
  { id: 'croma', name: 'Croma' },
  { id: 'reliancedigital', name: 'Reliance Digital' },
  { id: 'vijaysales', name: 'Vijay Sales' },
  { id: 'myntra', name: 'Myntra' },
  { id: 'ajio', name: 'AJIO' },
  { id: 'meesho', name: 'Meesho' },
  { id: 'nykaa', name: 'Nykaa' },
  { id: 'tatacliq', name: 'Tata CLiQ' },
  { id: 'jiomart', name: 'JioMart' },
  { id: 'bigbasket', name: 'BigBasket' },
  { id: 'zepto', name: 'Zepto' },
  { id: 'blinkit', name: 'Blinkit' },
];

export default function ProductsPage() {
  useDocumentTitle('Search Products — SMARTSHOP AI');
  const [searchParams, setSearchParams] = useSearchParams();

  const [queryInput, setQueryInput] = useState(searchParams.get('q') || '');
  const [categories, setCategories] = useState(SHOPPING_CATEGORIES);
  const [brands, setBrands] = useState([]);
  const [result, setResult] = useState({ items: [], total: 0, provider_used: 'database', notice: '' });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [queryRecs, setQueryRecs] = useState(null);
  const [mobileFilterOpen, setMobileFilterOpen] = useState(false);
  const [feedbackSent, setFeedbackSent] = useState(false);

  const q = searchParams.get('q') || '';
  const category = searchParams.get('category') || 'all';
  const brand = searchParams.get('brand') || 'all';
  const minPrice = searchParams.get('min_price') || '';
  const maxPrice = searchParams.get('max_price') || '';
  const minRating = searchParams.get('min_rating') || '';
  const store = searchParams.get('store') || 'all';
  const availability = searchParams.get('availability') || 'all';
  const minDiscount = searchParams.get('min_discount') || '';
  const sortBy = searchParams.get('sort_by') || 'relevance';
  const page = Number(searchParams.get('page') || 1);

  useEffect(() => {
    setQueryInput(q);
  }, [q]);

  const updateFilter = (key, value) => {
    const next = new URLSearchParams(searchParams);
    if (!value || value === 'all') {
      next.delete(key);
    } else {
      next.set(key, value);
    }
    if (key !== 'page') {
      next.delete('page');
    }
    setSearchParams(next);
  };

  const updatePriceRange = (min, max) => {
    const next = new URLSearchParams(searchParams);
    if (min !== undefined && min !== '') next.set('min_price', min);
    else next.delete('min_price');

    if (max !== undefined && max !== '') next.set('max_price', max);
    else next.delete('max_price');

    next.delete('page');
    setSearchParams(next);
  };

  const resetFilters = () => {
    setQueryInput('');
    setSearchParams({});
  };

  const loadMeta = useCallback(async () => {
    try {
      const [catList, brandList] = await Promise.all([
        fetchCategories(),
        fetchBrands(category === 'all' ? undefined : category),
      ]);
      const mergedCategories = Array.from(new Set([...catList, ...SHOPPING_CATEGORIES])).sort();
      setCategories(mergedCategories);
      setBrands(brandList);
    } catch {
      // Keep fallback categories if metadata fetch fails
    }
  }, [category]);

  const loadProducts = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await searchProducts({
        q,
        category,
        brand,
        store,
        min_price: minPrice,
        max_price: maxPrice,
        min_rating: minRating,
        sort_by: sortBy,
        page,
        page_size: 20,
      });
      setResult(data);
      const topItem = (data?.items || [])[0];
      if ((q.trim() || category !== 'all') && topItem?.id) {
        fetchRelatedRecommendations(topItem.id, 4)
          .then(setQueryRecs)
          .catch(() => setQueryRecs(null));
      } else {
        setQueryRecs(null);
      }
    } catch (err) {
      setError(err.message || 'Failed to load products.');
    } finally {
      setLoading(false);
    }
  }, [q, category, brand, store, minPrice, maxPrice, minRating, sortBy, page]);

  useEffect(() => {
    loadMeta();
  }, [loadMeta]);

  useEffect(() => {
    loadProducts();
  }, [loadProducts]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    updateFilter('q', queryInput.trim());
  };

  const displayedItems = (result.items || []).filter((item) => {
    if (availability === 'in_stock') {
      if (item.in_stock === false) return false;
    }
    if (minDiscount) {
      const disc = item.discount_percent || 0;
      if (disc < Number(minDiscount)) return false;
    }
    return true;
  });

  const totalPages = Math.max(1, Math.ceil((result.total || 0) / 20));
  const hasActiveFilters =
    category !== 'all' ||
    brand !== 'all' ||
    store !== 'all' ||
    availability !== 'all' ||
    minDiscount ||
    minPrice ||
    maxPrice ||
    minRating ||
    q;

  // Dynamic price range label
  const calculatedMinPrice = minPrice ? `₹${Number(minPrice).toLocaleString('en-IN')}` : 'Any';
  const calculatedMaxPrice = maxPrice ? `₹${Number(maxPrice).toLocaleString('en-IN')}` : 'Any';

  return (
    <div className="w-full max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-5 space-y-5">
      {/* Search Header Row (Clean, Buyhatke & Amazon Inspired) */}
      <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
        <form onSubmit={handleSearchSubmit} className="relative flex-1 max-w-xl">
          <div className="relative flex items-center">
            <Search className="absolute left-3.5 w-4 h-4 text-slate-400 dark:text-zinc-500" />
            <input
              type="search"
              placeholder="Search products across stores (e.g. galaxy s25, iPhone 16, HP laptop)..."
              value={queryInput}
              onChange={(e) => setQueryInput(e.target.value)}
              className="w-full h-10 pl-10 pr-20 text-xs sm:text-sm bg-white dark:bg-zinc-900 border border-slate-200 dark:border-zinc-700 focus:border-indigo-600 dark:focus:border-indigo-500 focus:outline-none rounded-xl text-slate-900 dark:text-white placeholder:text-slate-400 dark:placeholder:text-zinc-500 transition-colors shadow-2xs"
            />
            <button
              type="submit"
              className="absolute right-1 h-8 px-3.5 bg-indigo-600 hover:bg-indigo-700 text-white font-medium text-xs rounded-lg transition-colors cursor-pointer"
            >
              Search
            </button>
          </div>
        </form>

        {/* Sort by Dropdown */}
        <div className="flex items-center justify-between sm:justify-end gap-3">
          <button
            type="button"
            onClick={() => setMobileFilterOpen(!mobileFilterOpen)}
            className="md:hidden flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-200 dark:border-zinc-700 bg-white dark:bg-zinc-800 text-slate-700 dark:text-zinc-200 font-semibold text-xs"
          >
            <SlidersHorizontal className="w-3.5 h-3.5 text-indigo-600 dark:text-indigo-400" />
            <span>Filters</span>
            {hasActiveFilters && <span className="w-2 h-2 rounded-full bg-indigo-600" />}
          </button>

          <div className="flex items-center gap-2 text-xs">
            <span className="text-slate-500 dark:text-zinc-400 font-medium">Sort by:</span>
            <select
              value={sortBy}
              onChange={(e) => updateFilter('sort_by', e.target.value)}
              className="bg-white dark:bg-zinc-800 border border-slate-200 dark:border-zinc-700 text-slate-900 dark:text-white text-xs font-medium rounded-lg px-3 py-1.5 focus:outline-none focus:border-indigo-600 cursor-pointer shadow-2xs"
            >
              <option value="relevance">Popularity</option>
              <option value="price_asc">Price: Low to High</option>
              <option value="price_desc">Price: High to Low</option>
              <option value="discount_desc">Highest Discount</option>
              <option value="rating_desc">Highest Rating</option>
            </select>
          </div>
        </div>
      </div>

      {/* Main 2-Column E-Commerce Layout */}
      <div className="flex flex-col md:flex-row items-start gap-6">
        {/* Left Sidebar: Filters */}
        <aside
          className={`w-full md:w-60 shrink-0 bg-white dark:bg-[#18181B] border border-slate-200/90 dark:border-zinc-800 rounded-2xl p-4 sm:p-5 space-y-5 shadow-2xs ${
            mobileFilterOpen ? 'block' : 'hidden md:block'
          }`}
        >
          {/* Header & Reset */}
          <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-zinc-800">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white font-sans">
              Filters
            </h3>
            {hasActiveFilters && (
              <button
                type="button"
                onClick={resetFilters}
                className="text-xs text-indigo-600 dark:text-indigo-400 hover:underline flex items-center gap-1 cursor-pointer font-medium"
              >
                <RotateCcw className="w-3 h-3" /> Clear All
              </button>
            )}
          </div>

          {/* 1. Price Range Filter */}
          <div className="space-y-2.5">
            <span className="text-xs font-bold text-slate-900 dark:text-white block">
              Price Range
            </span>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="text-[10px] text-slate-400 block mb-0.5">Min Price</label>
                <input
                  type="number"
                  placeholder="1420"
                  value={minPrice}
                  onChange={(e) => updateFilter('min_price', e.target.value)}
                  className="w-full h-8 px-2 bg-slate-50 dark:bg-zinc-900 border border-slate-200 dark:border-zinc-700 rounded-lg text-xs font-mono text-slate-900 dark:text-white focus:outline-none focus:border-indigo-600"
                />
              </div>
              <div>
                <label className="text-[10px] text-slate-400 block mb-0.5">Max Price</label>
                <input
                  type="number"
                  placeholder="165999"
                  value={maxPrice}
                  onChange={(e) => updateFilter('max_price', e.target.value)}
                  className="w-full h-8 px-2 bg-slate-50 dark:bg-zinc-900 border border-slate-200 dark:border-zinc-700 rounded-lg text-xs font-mono text-slate-900 dark:text-white focus:outline-none focus:border-indigo-600"
                />
              </div>
            </div>
            <p className="text-[11px] text-slate-500 dark:text-zinc-400 font-mono">
              Range: {calculatedMinPrice} - {calculatedMaxPrice}
            </p>
          </div>

          {/* 2. Brands Checkboxes */}
          <div className="space-y-2 pt-3 border-t border-slate-100 dark:border-zinc-800">
            <span className="text-xs font-bold text-slate-900 dark:text-white block">
              Brands
            </span>
            <div className="space-y-1.5 max-h-40 overflow-y-auto pr-1 text-xs">
              {(brands.length > 0 ? brands : ['Samsung', 'Apple', 'OnePlus', 'Xiaomi', 'Sony', 'HP', 'Dell']).map((b) => {
                const isChecked = brand.toLowerCase() === b.toLowerCase();
                return (
                  <label
                    key={b}
                    className="flex items-center gap-2 text-slate-700 dark:text-zinc-300 hover:text-slate-900 dark:hover:text-white cursor-pointer select-none"
                  >
                    <input
                      type="checkbox"
                      checked={isChecked}
                      onChange={() => updateFilter('brand', isChecked ? 'all' : b)}
                      className="rounded border-slate-300 dark:border-zinc-600 text-indigo-600 focus:ring-indigo-500 w-3.5 h-3.5 cursor-pointer"
                    />
                    <span className="truncate">{b}</span>
                  </label>
                );
              })}
            </div>
          </div>

          {/* 3. Categories Checkboxes */}
          <div className="space-y-2 pt-3 border-t border-slate-100 dark:border-zinc-800">
            <span className="text-xs font-bold text-slate-900 dark:text-white block">
              Categories
            </span>
            <div className="space-y-1.5 max-h-40 overflow-y-auto pr-1 text-xs">
              {(categories.length > 0 ? categories : ['Electronics', 'Smartphones', 'Laptops', 'Fashion']).map((c) => {
                const isChecked = category.toLowerCase() === c.toLowerCase();
                return (
                  <label
                    key={c}
                    className="flex items-center gap-2 text-slate-700 dark:text-zinc-300 hover:text-slate-900 dark:hover:text-white cursor-pointer select-none"
                  >
                    <input
                      type="checkbox"
                      checked={isChecked}
                      onChange={() => updateFilter('category', isChecked ? 'all' : c)}
                      className="rounded border-slate-300 dark:border-zinc-600 text-indigo-600 focus:ring-indigo-500 w-3.5 h-3.5 cursor-pointer"
                    />
                    <span className="truncate">{c}</span>
                  </label>
                );
              })}
            </div>
          </div>

          {/* 4. Platforms Checkboxes with Store Logos */}
          <div className="space-y-2 pt-3 border-t border-slate-100 dark:border-zinc-800">
            <span className="text-xs font-bold text-slate-900 dark:text-white block">
              Platforms
            </span>
            <div className="space-y-2 text-xs">
              {PLATFORMS.map((p) => {
                const isChecked = store === p.id;
                return (
                  <label
                    key={p.id}
                    className="flex items-center gap-2 text-slate-700 dark:text-zinc-300 hover:text-slate-900 dark:hover:text-white cursor-pointer select-none"
                  >
                    <input
                      type="checkbox"
                      checked={isChecked}
                      onChange={() => updateFilter('store', isChecked ? 'all' : p.id)}
                      className="rounded border-slate-300 dark:border-zinc-600 text-indigo-600 focus:ring-indigo-500 w-3.5 h-3.5 cursor-pointer"
                    />
                    <StoreBadge storeName={p.name} size="icon-only" />
                    <span>{p.name}</span>
                  </label>
                );
              })}
            </div>
          </div>

          {/* 5. Customer Ratings */}
          <div className="space-y-2 pt-3 border-t border-slate-100 dark:border-zinc-800">
            <span className="text-xs font-bold text-slate-900 dark:text-white block">
              Customer Ratings
            </span>
            <div className="space-y-1.5 text-xs">
              {[
                { val: '4.5', label: '4.5★ & above' },
                { val: '4.0', label: '4.0★ & above' },
                { val: '3.0', label: '3.0★ & above' },
              ].map(({ val, label }) => {
                const isChecked = minRating === val;
                return (
                  <label
                    key={val}
                    className="flex items-center gap-2 text-slate-700 dark:text-zinc-300 hover:text-slate-900 dark:hover:text-white cursor-pointer select-none"
                  >
                    <input
                      type="checkbox"
                      checked={isChecked}
                      onChange={() => updateFilter('min_rating', isChecked ? 'all' : val)}
                      className="rounded border-slate-300 dark:border-zinc-600 text-indigo-600 focus:ring-indigo-500 w-3.5 h-3.5 cursor-pointer"
                    />
                    <span className="flex items-center gap-1">
                      <Star className="w-3.5 h-3.5 fill-amber-400 text-amber-400" />
                      <span>{label}</span>
                    </span>
                  </label>
                );
              })}
            </div>
          </div>
        </aside>

        {/* Right Main Column: Results Header + Product Cards Grid */}
        <section aria-label="Search Results" className="flex-1 min-w-0 space-y-4">
          {/* Results Heading */}
          <div className="flex flex-wrap items-center justify-between gap-2 pb-1">
            <div>
              <h1 className="text-base sm:text-lg font-bold text-slate-900 dark:text-white">
                {q ? `Search Results for "${q}"` : category !== 'all' ? `Products in "${category}"` : 'All Catalog Products'}
              </h1>
              {result.notice && (
                <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
                  {result.notice}
                </p>
              )}
            </div>
            <span className="text-xs text-slate-500 dark:text-[#06B6D4] font-mono">
              {result.total ?? displayedItems.length} product(s) found
            </span>
          </div>

          {/* Loading, Error or Empty States */}
          {loading && <ProductGridSkeleton count={10} />}

          {!loading && error && (
            <ErrorState
              title="Could not fetch catalog products"
              message={error}
              onRetry={loadProducts}
            />
          )}

          {!loading && !error && displayedItems.length === 0 && (
            <EmptyState
              icon={Filter}
              title="No matching products found"
              description={result.notice || 'Try clearing some filters or searching for another keyword.'}
              actionLabel="Clear All Filters"
              onAction={resetFilters}
            />
          )}

          {/* Product Grid: 5 columns on desktop, exactly like Buyhatke */}
          {!loading && !error && displayedItems.length > 0 && (
            <>
              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-3.5 sm:gap-4">
                {displayedItems.map((item) => (
                  <ProductCard key={item.id} product={item} />
                ))}
              </div>

              {/* Dynamic Query-Based Product Recommendations */}
              {queryRecs && (queryRecs.recommended_products?.length > 0 || queryRecs.alternative_brands?.length > 0) && (
                <section
                  aria-label="Recommended Alternatives"
                  className="mt-8 p-5 rounded-2xl bg-white dark:bg-[#0D1017] border border-slate-200 dark:border-white/[0.08] space-y-4"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <h2 className="text-base font-bold text-slate-900 dark:text-white">
                        Recommended &amp; Alternative {queryRecs.category || 'Products'}
                      </h2>
                      <p className="text-xs text-slate-500 dark:text-slate-400">
                        Dynamically matched for &ldquo;{queryRecs.product_title}&rdquo;
                      </p>
                    </div>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
                    {(queryRecs.alternative_brands?.length > 0
                      ? queryRecs.alternative_brands
                      : queryRecs.recommended_products
                    ).slice(0, 4).map((rec) => (
                      <ProductCard key={rec.product.id} product={rec.product} />
                    ))}
                  </div>
                </section>
              )}

              {/* Bottom Feedback Banner (As seen in Buyhatke screenshot) */}
              <div className="mt-8 p-4 rounded-2xl bg-indigo-50/60 dark:bg-zinc-800/60 border border-indigo-100 dark:border-zinc-700/80 flex flex-col sm:flex-row items-center justify-between gap-3 text-center sm:text-left">
                <span className="text-xs sm:text-sm font-medium text-slate-800 dark:text-zinc-200">
                  Did you find what you were looking for?
                </span>
                {feedbackSent ? (
                  <span className="text-xs font-semibold text-emerald-600 dark:text-emerald-400 font-mono">
                    ✓ Thanks for your feedback!
                  </span>
                ) : (
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setFeedbackSent(true)}
                      className="px-4 py-1.5 rounded-xl bg-white dark:bg-zinc-700 text-slate-800 dark:text-zinc-200 border border-slate-200 dark:border-zinc-600 text-xs font-semibold hover:bg-slate-50 dark:hover:bg-zinc-600 transition-colors shadow-2xs cursor-pointer"
                    >
                      Yes
                    </button>
                    <button
                      type="button"
                      onClick={() => setFeedbackSent(true)}
                      className="px-4 py-1.5 rounded-xl bg-white dark:bg-zinc-700 text-slate-800 dark:text-zinc-200 border border-slate-200 dark:border-zinc-600 text-xs font-semibold hover:bg-slate-50 dark:hover:bg-zinc-600 transition-colors shadow-2xs cursor-pointer"
                    >
                      No
                    </button>
                  </div>
                )}
              </div>

              {/* Pagination */}
              {totalPages > 1 && (
                <nav
                  aria-label="Pagination"
                  className="flex items-center justify-center gap-2 pt-6 pb-2 text-xs font-mono"
                >
                  <button
                    disabled={page <= 1}
                    onClick={() => updateFilter('page', String(page - 1))}
                    className="px-4 py-2 rounded-xl border border-slate-200 dark:border-zinc-700 bg-white dark:bg-zinc-800 text-slate-700 dark:text-zinc-200 disabled:opacity-40 disabled:cursor-not-allowed hover:bg-slate-50 dark:hover:bg-zinc-700 font-semibold cursor-pointer"
                  >
                    Previous
                  </button>

                  <span className="px-3 py-1 text-slate-500 dark:text-zinc-400">
                    Page <strong className="text-slate-900 dark:text-white">{page}</strong> of {totalPages}
                  </span>

                  <button
                    disabled={page >= totalPages}
                    onClick={() => updateFilter('page', String(page + 1))}
                    className="px-4 py-2 rounded-xl border border-slate-200 dark:border-zinc-700 bg-white dark:bg-zinc-800 text-slate-700 dark:text-zinc-200 disabled:opacity-40 disabled:cursor-not-allowed hover:bg-slate-50 dark:hover:bg-zinc-700 font-semibold cursor-pointer"
                  >
                    Next
                  </button>
                </nav>
              )}
            </>
          )}
        </section>
      </div>
    </div>
  );
}
