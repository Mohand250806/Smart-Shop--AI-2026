import { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  Bot,
  Flame,
  GitCompare,
  Layers,
  Search,
  ShieldCheck,
  Sparkles,
  Tag,
  TrendingDown,
  Zap,
} from 'lucide-react';
import NeuralLaunchpad from '../components/NeuralLaunchpad';
import ProductCard from '../components/ProductCard';
import RecommendationsSection from '../components/RecommendationsSection';
import { NeuralGridSkeleton } from '../components/NeuralSkeletonLoader';
import { EmptyState, ErrorState } from '../components/StateViews';
import { useDocumentTitle } from '../hooks/useDocumentTitle';
import { fetchSystemHealth, searchProducts } from '../services/api';
import { SHOPPING_CATEGORIES } from '../utils/formatters';

export default function HomePage() {
  useDocumentTitle('Home — Futuristic AI Nexus');
  const navigate = useNavigate();
  const location = useLocation();
  const [health, setHealth] = useState(null);
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadDashboard = async () => {
    setLoading(true);
    setError('');
    try {
      const [healthRes, prodRes] = await Promise.all([
        fetchSystemHealth().catch(() => null),
        searchProducts({ page: 1, page_size: 8, sort_by: 'rating_desc' }),
      ]);
      setHealth(healthRes);
      setProducts(prodRes.items || []);
    } catch (err) {
      setError(err.message || 'Unable to connect to SMART SHOP API.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  useEffect(() => {
    if (location.hash === '#recommendations') {
      const el = document.getElementById('recommendations');
      if (el) {
        el.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    }
  }, [location.hash]);

  return (
    <div className="space-y-12 pb-16">
      {/* Cinematic AI Launchpad Hero with Omnibar & 3D Cards */}
      <NeuralLaunchpad
        products={products}
        health={health}
        onSearch={(query) => navigate(`/products?q=${encodeURIComponent(query)}`)}
      />

      <div className="container mx-auto px-4 space-y-12">
        {/* Core Intelligence Modules Grid */}
        <section aria-labelledby="nexus-modules-heading" className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 id="nexus-modules-heading" className="text-xl font-display font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <Zap className="h-5 w-5 text-indigo-600 dark:text-[#06B6D4]" />
              <span>Core Intelligence Modules</span>
            </h2>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <Link
              to="/products?sort_by=price_asc"
              className="group rounded-2xl border border-slate-200 dark:border-white/[0.08] bg-white dark:bg-[#0D1017] p-5 transition-all duration-300 hover:-translate-y-1 hover:border-[#06B6D4]/50 hover:shadow-[0_0_24px_rgba(6,182,212,0.14)]"
            >
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-cyan-50 dark:bg-[#06B6D4]/15 border border-cyan-200 dark:border-[#06B6D4]/30 text-cyan-700 dark:text-[#06B6D4] mb-3.5 group-hover:scale-110 transition-transform">
                <TrendingDown className="h-5 w-5" />
              </div>
              <h3 className="text-base font-semibold text-slate-900 dark:text-white mb-1 group-hover:text-indigo-600 dark:group-hover:text-[#06B6D4] transition-colors">
                Lowest Price Comparison
              </h3>
              <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                Scan verified store listings sorted lowest-to-highest with direct checkout links.
              </p>
            </Link>

            <Link
              to="/compare"
              className="group rounded-2xl border border-slate-200 dark:border-white/[0.08] bg-white dark:bg-[#0D1017] p-5 transition-all duration-300 hover:-translate-y-1 hover:border-[#8B5CF6]/50 hover:shadow-[0_0_24px_rgba(139,92,246,0.14)]"
            >
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-violet-50 dark:bg-[#8B5CF6]/15 border border-violet-200 dark:border-[#8B5CF6]/30 text-violet-700 dark:text-[#A78BFA] mb-3.5 group-hover:scale-110 transition-transform">
                <GitCompare className="h-5 w-5" />
              </div>
              <h3 className="text-base font-semibold text-slate-900 dark:text-white mb-1 group-hover:text-violet-600 dark:group-hover:text-[#A78BFA] transition-colors">
                Side-by-Side Specs Matrix
              </h3>
              <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                Evaluate processors, displays, battery life, and ratings in an adaptive matrix.
              </p>
            </Link>

            <Link
              to="/offers"
              className="group rounded-2xl border border-slate-200 dark:border-white/[0.08] bg-white dark:bg-[#0D1017] p-5 transition-all duration-300 hover:-translate-y-1 hover:border-amber-400/50 hover:shadow-[0_0_24px_rgba(245,158,11,0.14)]"
            >
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-amber-50 dark:bg-amber-500/15 border border-amber-200 dark:border-amber-500/30 text-amber-700 dark:text-amber-300 mb-3.5 group-hover:scale-110 transition-transform">
                <Flame className="h-5 w-5" />
              </div>
              <h3 className="text-base font-semibold text-slate-900 dark:text-white mb-1 group-hover:text-amber-600 dark:group-hover:text-amber-300 transition-colors">
                Deals &amp; Offers Hub
              </h3>
              <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                Track Great Indian Festival, Big Billion Days, and verified store discounts.
              </p>
            </Link>

            <Link
              to="/assistant"
              className="group rounded-2xl border border-slate-200 dark:border-white/[0.08] bg-white dark:bg-[#0D1017] p-5 transition-all duration-300 hover:-translate-y-1 hover:border-[#8B5CF6]/50 hover:shadow-[0_0_24px_rgba(139,92,246,0.14)]"
            >
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-tr from-[#8B5CF6]/20 to-[#06B6D4]/20 border border-[#8B5CF6]/30 text-violet-700 dark:text-[#A78BFA] mb-3.5 group-hover:scale-110 transition-transform">
                <Bot className="h-5 w-5" />
              </div>
              <h3 className="text-base font-semibold text-slate-900 dark:text-white mb-1 group-hover:text-violet-600 dark:group-hover:text-[#A78BFA] transition-colors">
                AI Shopping Copilot
              </h3>
              <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                Chat with an intelligent research copilot grounded in live database specifications.
              </p>
            </Link>
          </div>
        </section>

        {/* Universal Catalog Categories */}
        <section aria-labelledby="categories-heading" className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 id="categories-heading" className="text-xl font-display font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <Layers className="h-5 w-5 text-violet-600 dark:text-[#8B5CF6]" />
                <span>Universal Categories</span>
              </h2>
              <p className="text-xs text-slate-600 dark:text-slate-400 mt-0.5">
                Every category supported across the shopping catalog
              </p>
            </div>
            <Link
              to="/products"
              className="flex items-center gap-1.5 text-xs font-semibold text-indigo-600 dark:text-[#06B6D4] hover:underline"
            >
              <span>Explore All Catalog</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>

          <div className="flex flex-wrap gap-2">
            {SHOPPING_CATEGORIES.map((cat) => (
              <Link
                key={cat}
                to={`/products?category=${encodeURIComponent(cat)}`}
                className="rounded-xl border border-slate-200 dark:border-white/[0.08] bg-white dark:bg-[#0D1017] px-4 py-2 text-xs font-medium text-slate-700 dark:text-slate-300 hover:border-[#06B6D4]/50 hover:text-slate-900 dark:hover:text-white transition-all shadow-sm"
              >
                {cat}
              </Link>
            ))}
          </div>
        </section>

        {/* Catalog Spotlight Products */}
        <section aria-labelledby="featured-heading" className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 id="featured-heading" className="text-xl font-display font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <Sparkles className="h-5 w-5 text-indigo-600 dark:text-[#06B6D4]" />
                <span>Catalog Spotlight</span>
              </h2>
              <p className="text-xs text-slate-600 dark:text-slate-400 mt-0.5">
                Live records returned by your configured backend provider ({health?.integrations?.product_provider || 'database'}).
              </p>
            </div>
            <Link
              to="/products"
              className="rounded-xl border border-indigo-200 dark:border-[#06B6D4]/40 bg-indigo-50 dark:bg-[#06B6D4]/10 px-4 py-1.5 text-xs font-semibold text-indigo-700 dark:text-[#06B6D4] hover:bg-indigo-100 dark:hover:bg-[#06B6D4]/20 transition-colors"
            >
              Browse Complete Catalog
            </Link>
          </div>

          {loading && <NeuralGridSkeleton count={6} />}

          {!loading && error && (
            <ErrorState
              title="Backend catalog unavailable"
              message={`${error} Ensure the FastAPI server is running and PostgreSQL is configured in backend/.env.`}
              onRetry={loadDashboard}
            />
          )}

          {!loading && !error && products.length === 0 && (
            <EmptyState
              title="No products in the database yet"
              description="Run the Phase 2 development seed script or configure an external PRODUCT_DATA_API_KEY to populate products."
              actionLabel="Open System Architecture Guide"
              onAction={() => navigate('/about')}
            />
          )}

          {!loading && !error && products.length > 0 && (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              {products.map((product) => (
                <ProductCard key={product.id} product={product} />
              ))}
            </div>
          )}
        </section>

        {/* AI Recommendations Explorer */}
        <div id="recommendations">
          <RecommendationsSection />
        </div>
      </div>
    </div>
  );
}
