import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Search, Youtube } from 'lucide-react';
import ReviewIntelligenceSection from '../components/ReviewIntelligenceSection';
import { Spinner } from '../components/Loader';
import { EmptyState, ErrorState } from '../components/StateViews';
import { useDocumentTitle } from '../hooks/useDocumentTitle';
import { fetchProductDetail, searchProducts } from '../services/api';
import { formatPrice } from '../utils/formatters';

export default function ReviewsPage() {
  useDocumentTitle('Review Intelligence & YouTube Reviews — SMARTSHOP AI');

  const [query, setQuery] = useState('');
  const [catalog, setCatalog] = useState([]);
  const [selectedId, setSelectedId] = useState('');
  const [selectedProduct, setSelectedProduct] = useState(null);
  const [loadingCatalog, setLoadingCatalog] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [error, setError] = useState('');

  const loadCatalog = async (searchText = '') => {
    setLoadingCatalog(true);
    setError('');
    try {
      const res = await searchProducts({
        q: searchText.trim() || undefined,
        page: 1,
        page_size: 20,
        sort_by: 'rating_desc',
      });
      const items = res.items || [];
      setCatalog(items);
      if (items.length > 0) {
        setSelectedId((prev) =>
          prev && items.some((i) => String(i.id) === String(prev))
            ? prev
            : String(items[0].id)
        );
      } else {
        setSelectedId('');
        setSelectedProduct(null);
      }
    } catch (err) {
      setError(err?.message || 'Unable to load products for review analysis.');
    } finally {
      setLoadingCatalog(false);
    }
  };

  useEffect(() => {
    loadCatalog();
  }, []);

  useEffect(() => {
    if (!selectedId) {
      setSelectedProduct(null);
      return;
    }
    setLoadingDetail(true);
    fetchProductDetail(selectedId)
      .then(setSelectedProduct)
      .catch(() => setSelectedProduct(null))
      .finally(() => setLoadingDetail(false));
  }, [selectedId]);

  const handleSearch = (e) => {
    e.preventDefault();
    loadCatalog(query);
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800/60 text-rose-600 dark:text-rose-400 text-xs font-semibold mb-2">
            <Youtube className="w-3.5 h-3.5" />
            <span>AI Review Intelligence &amp; YouTube Reviews</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white font-display">
            Product Reviews &amp; Video Insights
          </h1>
          <p className="text-sm text-slate-600 dark:text-zinc-400 mt-1">
            Inspect customer sentiment analysis, verified pros &amp; cons, and curated YouTube video reviews for any product.
          </p>
        </div>

        <form onSubmit={handleSearch} className="flex items-center gap-2 w-full md:w-auto">
          <div className="relative flex-1 md:w-72">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search product for reviews..."
              className="w-full h-10 pl-9 pr-3 rounded-xl bg-white dark:bg-zinc-900 border border-slate-200 dark:border-zinc-700 text-sm text-slate-900 dark:text-white outline-none focus:border-indigo-500"
            />
          </div>
          <button
            type="submit"
            className="h-10 px-4 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-bold cursor-pointer transition-colors"
          >
            Find
          </button>
        </form>
      </div>

      {/* Product Selector */}
      <div className="p-4 rounded-2xl bg-white dark:bg-[#18181B] border border-slate-200 dark:border-zinc-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex-1 min-w-0">
          <label
            htmlFor="reviews-product-select"
            className="block text-xs font-semibold text-slate-600 dark:text-zinc-400 mb-1"
          >
            Select Product
          </label>
          <select
            id="reviews-product-select"
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            disabled={loadingCatalog || catalog.length === 0}
            className="w-full h-10 px-3 rounded-xl bg-slate-50 dark:bg-zinc-900 border border-slate-200 dark:border-zinc-700 text-sm text-slate-900 dark:text-white outline-none focus:border-indigo-500"
          >
            {catalog.length > 0 ? (
              catalog.map((item) => (
                <option key={item.id} value={String(item.id)}>
                  {item.title} — {formatPrice(item.lowest_price, item.currency)}
                </option>
              ))
            ) : (
              <option value="">No products found</option>
            )}
          </select>
        </div>

        {selectedProduct && (
          <Link
            to={`/products/${selectedProduct.id}`}
            className="shrink-0 inline-flex items-center justify-center h-10 px-4 rounded-xl bg-slate-100 dark:bg-zinc-800 hover:bg-slate-200 dark:hover:bg-zinc-700 text-xs font-bold text-slate-800 dark:text-zinc-200 transition-colors"
          >
            Open Full Product Page
          </Link>
        )}
      </div>

      {loadingCatalog || loadingDetail ? (
        <div className="py-12 flex justify-center">
          <Spinner />
        </div>
      ) : error ? (
        <ErrorState title="Unable to load reviews" message={error} onRetry={() => loadCatalog(query)} />
      ) : !selectedProduct ? (
        <EmptyState
          title="No matching products"
          description="Try searching with a broader product name or category."
          actionLabel="Browse All Products"
          onAction={() => loadCatalog('')}
        />
      ) : (
        <ReviewIntelligenceSection product={selectedProduct} />
      )}
    </div>
  );
}
