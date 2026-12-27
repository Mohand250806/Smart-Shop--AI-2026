import React, { useEffect, useRef, useState } from 'react';
import { useLocation, useNavigate, Link } from 'react-router-dom';
import {
  Search,
  ArrowRight,
  Bot,
  Sparkles,
  Smartphone,
  Tv,
  Laptop,
  Shirt,
  Refrigerator,
  Armchair,
  BookOpen,
  Dumbbell,
  ShoppingBasket,
  Baby,
  Car,
  Scale,
  TrendingDown,
  BarChart3,
  CheckCircle2,
  PlayCircle,
  Tag,
  ChevronRight,
} from 'lucide-react';
import EcommerceHeader from '../components/EcommerceHeader';
import Footer from '../components/Footer';

export default function LandingPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const heroSearchInputRef = useRef(null);
  const [heroSearchQuery, setHeroSearchQuery] = useState('');

  useEffect(() => {
    if (location.hash) {
      const target = document.getElementById(location.hash.slice(1));
      if (target) {
        target.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    }
  }, [location.hash]);

  const handleHeroSearchSubmit = (e) => {
    e.preventDefault();
    if (!heroSearchQuery.trim()) return;
    navigate(`/products?q=${encodeURIComponent(heroSearchQuery.trim())}`);
  };

  const categories = [
    {
      id: 'mobiles',
      name: 'Mobiles',
      categoryParam: 'Mobiles',
      icon: Smartphone,
      accent: 'text-[#06B6D4] bg-[#06B6D4]/10 border-[#06B6D4]/25',
      count: 'Smartphones & 5G',
    },
    {
      id: 'electronics',
      name: 'Electronics',
      categoryParam: 'Electronics',
      icon: Tv,
      accent: 'text-[#8B5CF6] bg-[#8B5CF6]/10 border-[#8B5CF6]/25',
      count: 'Audio, TVs & Gadgets',
    },
    {
      id: 'laptops',
      name: 'Laptops',
      categoryParam: 'Laptops',
      icon: Laptop,
      accent: 'text-[#06B6D4] bg-[#06B6D4]/10 border-[#06B6D4]/25',
      count: 'MacBooks & Ultrabooks',
    },
    {
      id: 'fashion',
      name: 'Fashion',
      categoryParam: 'Fashion',
      icon: Shirt,
      accent: 'text-rose-400 bg-rose-500/10 border-rose-500/25',
      count: 'Apparel & Footwear',
    },
    {
      id: 'home-appliances',
      name: 'Home Appliances',
      categoryParam: 'Home Appliances',
      icon: Refrigerator,
      accent: 'text-[#10B981] bg-[#10B981]/10 border-[#10B981]/25',
      count: 'Refrigerators & Washers',
    },
    {
      id: 'furniture',
      name: 'Furniture',
      categoryParam: 'Furniture',
      icon: Armchair,
      accent: 'text-amber-400 bg-amber-500/10 border-amber-500/25',
      count: 'Living & Office',
    },
    {
      id: 'beauty',
      name: 'Beauty',
      categoryParam: 'Beauty',
      icon: Sparkles,
      accent: 'text-[#A78BFA] bg-[#8B5CF6]/10 border-[#8B5CF6]/25',
      count: 'Skincare & Personal Care',
    },
    {
      id: 'books',
      name: 'Books',
      categoryParam: 'Books',
      icon: BookOpen,
      accent: 'text-[#06B6D4] bg-[#06B6D4]/10 border-[#06B6D4]/25',
      count: 'Fiction & Academic',
    },
    {
      id: 'sports',
      name: 'Sports',
      categoryParam: 'Sports',
      icon: Dumbbell,
      accent: 'text-[#10B981] bg-[#10B981]/10 border-[#10B981]/25',
      count: 'Fitness & Outdoors',
    },
    {
      id: 'grocery',
      name: 'Grocery',
      categoryParam: 'Grocery',
      icon: ShoppingBasket,
      accent: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/25',
      count: 'Daily Staples & Pantry',
    },
    {
      id: 'toys-baby',
      name: 'Toys & Baby',
      categoryParam: 'Toys & Baby',
      icon: Baby,
      accent: 'text-amber-400 bg-amber-500/10 border-amber-500/25',
      count: 'Toys & Infant Care',
    },
    {
      id: 'automotive',
      name: 'Automotive',
      categoryParam: 'Automotive',
      icon: Car,
      accent: 'text-rose-400 bg-rose-500/10 border-rose-500/25',
      count: 'Car & Bike Accessories',
    },
  ];

  const whyChooseFeatures = [
    {
      icon: Scale,
      title: 'Multi-Store Price Comparison',
      description:
        'Compare verified prices across Amazon, Flipkart, Croma, Reliance Digital, and 14 approved Indian retailers on one screen.',
      badge: 'Live Feeds',
      to: '/compare',
      accent: 'text-[#06B6D4] bg-[#06B6D4]/10 border-[#06B6D4]/25',
    },
    {
      icon: Bot,
      title: 'AI Shopping Copilot',
      description:
        'Get tailored shopping advice, budget breakdowns, and grounded product recommendations powered by Google Gemini.',
      badge: 'Gemini Powered',
      to: '/assistant',
      accent: 'text-[#8B5CF6] bg-[#8B5CF6]/10 border-[#8B5CF6]/25',
    },
    {
      icon: TrendingDown,
      title: 'Price History & Alerts',
      description:
        'Inspect recorded historical trends and set target price-drop alerts backed by PostgreSQL.',
      badge: 'Smart Alerts',
      to: '/price-tracker',
      accent: 'text-[#10B981] bg-[#10B981]/10 border-[#10B981]/25',
    },
    {
      icon: CheckCircle2,
      title: 'AI Review Intelligence',
      description:
        'Synthesize genuine pros, cons, and sentiment distributions from stored buyer reviews.',
      badge: 'Verified Insights',
      to: '/reviews',
      accent: 'text-rose-400 bg-rose-500/10 border-rose-500/25',
    },
    {
      icon: BarChart3,
      title: 'Smart Shopping Score',
      description:
        'Transparent 0–100 scoring across price competitiveness, customer ratings, review sentiment, and historical position.',
      badge: '0-100 Score',
      to: '/dashboard#recommendations',
      accent: 'text-amber-400 bg-amber-500/10 border-amber-500/25',
    },
    {
      icon: PlayCircle,
      title: 'YouTube Product Reviews',
      description:
        'Watch curated creator reviews and analyze video transcripts alongside product specifications.',
      badge: 'Video Curated',
      to: '/reviews',
      accent: 'text-[#06B6D4] bg-[#06B6D4]/10 border-[#06B6D4]/25',
    },
  ];

  const steps = [
    {
      step: '01',
      title: 'Search',
      subtitle: 'Enter the product or budget you need.',
      desc: 'Search smartphones, laptops, appliances, or fashion to fetch verified pricing across approved Indian stores.',
      icon: Search,
    },
    {
      step: '02',
      title: 'Compare',
      subtitle: 'Inspect store prices and specifications.',
      desc: 'Compare retailers lowest-to-highest, review Smart Shopping Scores, and check price history trends side-by-side.',
      icon: Scale,
    },
    {
      step: '03',
      title: 'Save',
      subtitle: 'Buy at the lowest price or set an alert.',
      desc: 'Open the lowest-priced retailer directly or save a target price alert to get notified on drops.',
      icon: TrendingDown,
    },
  ];

  return (
    <div className="min-h-screen bg-[#F8FAFC] dark:bg-[#050508] text-slate-900 dark:text-slate-100 flex flex-col font-sans transition-colors duration-200">
      <EcommerceHeader />

      <main className="flex-1 w-full flex flex-col">
        {/* HERO SECTION */}
        <section className="relative w-full overflow-hidden border-b border-slate-200/80 dark:border-white/[0.08] py-12 md:py-16">
          <div className="absolute inset-0 pointer-events-none overflow-hidden" aria-hidden="true">
            <div className="absolute -top-28 left-1/2 -translate-x-1/2 w-[720px] h-[360px] rounded-full bg-[radial-gradient(circle,rgba(139,92,246,0.14)_0%,transparent_68%)]" />
            <div className="absolute -bottom-24 left-1/3 w-[580px] h-[300px] rounded-full bg-[radial-gradient(circle,rgba(6,182,212,0.1)_0%,transparent_70%)]" />
          </div>

          <div className="relative max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 text-center flex flex-col items-center">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white dark:bg-[#0D1017] border border-slate-200 dark:border-white/[0.08] mb-5">
              <span className="flex h-2 w-2 rounded-full bg-[#10B981]" />
              <span className="text-xs font-medium text-slate-700 dark:text-slate-300">
                Multi-Store Price Comparison &amp; AI Deal Intelligence
              </span>
            </div>

            <h1 className="text-3xl sm:text-4xl md:text-5xl font-extrabold tracking-tight text-slate-900 dark:text-white font-display leading-[1.15] max-w-3xl">
              Smarter Shopping Starts Here.
            </h1>

            <p className="mt-3.5 text-sm sm:text-base md:text-lg text-slate-600 dark:text-slate-400 max-w-2xl leading-relaxed">
              Search across multiple shopping platforms, compare verified prices, and discover the best deals with AI.
            </p>

            {/* Hero Search Bar */}
            <div className="mt-7 w-full max-w-2xl">
              <form onSubmit={handleHeroSearchSubmit} className="relative flex items-center rounded-2xl group">
                <div className="absolute left-4 text-slate-400 dark:text-slate-500 pointer-events-none">
                  <Search className="w-5 h-5 group-focus-within:text-[#06B6D4] transition-colors" />
                </div>
                <input
                  ref={heroSearchInputRef}
                  type="text"
                  value={heroSearchQuery}
                  onChange={(e) => setHeroSearchQuery(e.target.value)}
                  placeholder="Search products, brands..."
                  className="w-full h-12 sm:h-14 pl-11 sm:pl-12 pr-24 sm:pr-32 rounded-2xl bg-white dark:bg-[#0D1017] border border-slate-200 dark:border-white/[0.12] text-sm sm:text-base font-medium text-slate-900 dark:text-white placeholder:text-slate-400 dark:placeholder:text-slate-500 text-ellipsis focus:outline-none focus:border-[#06B6D4] focus:shadow-[0_0_24px_rgba(6,182,212,0.16)] transition-all"
                />
                <button
                  type="submit"
                  className="absolute right-2 h-9 sm:h-10 px-3.5 sm:px-5 rounded-xl bg-gradient-to-r from-[#8B5CF6] to-[#06B6D4] hover:opacity-95 text-white text-xs sm:text-sm font-semibold flex items-center gap-1.5 transition-all active:scale-95 cursor-pointer"
                >
                  <span>Search</span>
                  <ArrowRight className="w-4 h-4 hidden sm:inline" />
                </button>
              </form>
            </div>
          </div>
        </section>

        {/* SHOP BY CATEGORY */}
        <section id="categories" className="w-full max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 md:py-14">
          <div className="flex flex-col sm:flex-row sm:items-end justify-between mb-7 gap-2">
            <div>
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-indigo-600 dark:text-[#06B6D4] font-mono">
                <Tag className="w-3.5 h-3.5" />
                <span>Department Navigator</span>
              </div>
              <h2 className="text-xl sm:text-2xl md:text-3xl font-bold text-slate-900 dark:text-white font-display mt-1">
                Shop by Category
              </h2>
              <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-400 mt-1">
                Explore verified listings across every supported department.
              </p>
            </div>

            <Link
              to="/products"
              className="inline-flex items-center gap-1 text-xs sm:text-sm font-semibold text-indigo-600 dark:text-[#06B6D4] hover:underline"
            >
              <span>View All Products</span>
              <ChevronRight className="w-4 h-4" />
            </Link>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-3.5">
            {categories.map((cat) => {
              const IconComponent = cat.icon;
              return (
                <button
                  key={cat.id}
                  type="button"
                  onClick={() => navigate(`/products?category=${encodeURIComponent(cat.categoryParam)}`)}
                  className="group flex flex-col items-center justify-center p-4 rounded-2xl bg-white dark:bg-[#0D1017] border border-slate-200 dark:border-white/[0.08] hover:border-[#06B6D4]/45 hover:bg-slate-50 dark:hover:bg-[#131722] transition-all duration-200 text-center cursor-pointer min-h-[120px]"
                >
                  <div
                    className={`h-10 w-10 rounded-xl border flex items-center justify-center mb-2.5 transition-transform group-hover:scale-110 ${cat.accent}`}
                  >
                    <IconComponent className="w-5 h-5" />
                  </div>
                  <span className="font-semibold text-xs sm:text-sm text-slate-900 dark:text-white group-hover:text-indigo-600 dark:group-hover:text-[#06B6D4] transition-colors">
                    {cat.name}
                  </span>
                  <span className="text-[11px] text-slate-500 dark:text-slate-400 line-clamp-1 mt-0.5">
                    {cat.count}
                  </span>
                </button>
              );
            })}
          </div>
        </section>

        {/* WHY CHOOSE SMARTSHOP AI */}
        <section className="w-full bg-slate-100/70 dark:bg-[#0D1017]/60 border-y border-slate-200/80 dark:border-white/[0.08] py-12 md:py-14">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="text-center max-w-2xl mx-auto mb-9">
              <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-indigo-50 dark:bg-[#131722] border border-indigo-200 dark:border-white/[0.08] text-indigo-700 dark:text-[#A78BFA] font-mono text-xs font-semibold mb-2.5">
                <Sparkles className="w-3.5 h-3.5 text-indigo-600 dark:text-[#8B5CF6]" />
                <span>Intelligence Suite</span>
              </div>
              <h2 className="text-xl sm:text-2xl md:text-3xl font-bold text-slate-900 dark:text-white font-display">
                Why Choose SmartShop AI?
              </h2>
              <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-400 mt-2">
                Multi-store price intelligence paired with transparent scoring and review analysis.
              </p>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {whyChooseFeatures.map((feat, idx) => {
                const IconComp = feat.icon;
                return (
                  <Link
                    key={idx}
                    to={feat.to}
                    className="group p-5 rounded-2xl bg-white dark:bg-[#0D1017] border border-slate-200 dark:border-white/[0.08] hover:border-[#06B6D4]/45 transition-all space-y-3"
                  >
                    <div className="flex items-center justify-between">
                      <div className={`p-2.5 rounded-xl border ${feat.accent}`}>
                        <IconComp className="w-5 h-5" />
                      </div>
                      <span className="text-[10px] font-mono font-semibold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-slate-100 dark:bg-[#131722] text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-white/[0.08]">
                        {feat.badge}
                      </span>
                    </div>
                    <h3 className="font-semibold text-sm sm:text-base text-slate-900 dark:text-white group-hover:text-[#06B6D4] transition-colors">
                      {feat.title}
                    </h3>
                    <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                      {feat.description}
                    </p>
                  </Link>
                );
              })}
            </div>
          </div>
        </section>

        {/* HOW IT WORKS */}
        <section id="how-it-works" className="w-full max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 md:py-14">
          <div className="text-center max-w-2xl mx-auto mb-9">
            <span className="text-xs font-mono font-semibold uppercase tracking-wider text-emerald-600 dark:text-[#10B981]">
              Simple 3-Step Workflow
            </span>
            <h2 className="text-xl sm:text-2xl md:text-3xl font-bold text-slate-900 dark:text-white font-display mt-1">
              Shop Smarter in Three Simple Steps
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-5 relative">
            {steps.map((st, i) => {
              const StepIcon = st.icon;
              return (
                <div
                  key={st.step}
                  className="relative p-6 rounded-2xl bg-white dark:bg-[#0D1017] border border-slate-200 dark:border-white/[0.08] flex flex-col justify-between"
                >
                  <div className="flex items-center justify-between mb-4">
                    <span className="font-mono text-2xl font-bold text-indigo-600 dark:text-[#06B6D4]">
                      {st.step}
                    </span>
                    <div className="p-2 rounded-xl bg-slate-100 dark:bg-[#131722] border border-slate-200 dark:border-white/[0.08] text-slate-700 dark:text-slate-300">
                      <StepIcon className="w-5 h-5" />
                    </div>
                  </div>

                  <div className="space-y-1.5">
                    <h3 className="font-bold text-base sm:text-lg text-slate-900 dark:text-white">
                      {st.title}
                    </h3>
                    <p className="text-xs font-semibold text-indigo-600 dark:text-[#A78BFA]">
                      {st.subtitle}
                    </p>
                    <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed pt-1">
                      {st.desc}
                    </p>
                  </div>

                  {i < steps.length - 1 && (
                    <div className="hidden md:block absolute -right-3 top-1/2 -translate-y-1/2 z-10 p-1 bg-white dark:bg-[#131722] rounded-full border border-slate-200 dark:border-white/[0.1] text-slate-400">
                      <ChevronRight className="w-4 h-4" />
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </section>

        {/* CTA BANNER */}
        <section className="w-full max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-12">
          <div className="relative overflow-hidden rounded-3xl bg-[#0D1017] border border-white/[0.1] p-6 sm:p-8 md:p-10 text-white flex flex-col md:flex-row items-center justify-between gap-6">
            <div className="absolute -right-16 -top-16 w-64 h-64 bg-[#8B5CF6]/15 rounded-full blur-3xl pointer-events-none" />
            <div className="absolute left-1/4 -bottom-16 w-64 h-64 bg-[#06B6D4]/12 rounded-full blur-3xl pointer-events-none" />

            <div className="relative z-10 max-w-xl text-center md:text-left space-y-2">
              <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-[#131722] border border-white/[0.1] text-[#06B6D4] text-xs font-mono">
                <Sparkles className="w-3.5 h-3.5" />
                <span>SMARTSHOP AI Copilot</span>
              </div>
              <h2 className="text-xl sm:text-2xl md:text-3xl font-bold font-display leading-tight">
                Don&apos;t Just Shop. Shop Smarter.
              </h2>
              <p className="text-xs sm:text-sm text-slate-400 leading-relaxed">
                Ask the Shopping Copilot to shortlist products by budget, compare stores, or evaluate price timing.
              </p>
            </div>

            <div className="relative z-10 flex flex-wrap items-center gap-3 shrink-0">
              <button
                type="button"
                onClick={() => navigate('/dashboard')}
                className="px-5 py-3 rounded-xl bg-[#131722] hover:bg-[#191F2E] border border-white/[0.12] text-slate-200 font-semibold text-xs sm:text-sm transition-colors cursor-pointer"
              >
                Open Dashboard
              </button>
              <button
                type="button"
                onClick={() => navigate('/assistant')}
                className="px-5 py-3 rounded-xl bg-gradient-to-r from-[#8B5CF6] to-[#06B6D4] hover:opacity-95 text-white font-semibold text-xs sm:text-sm transition-all flex items-center gap-2 cursor-pointer"
              >
                <Bot className="w-4 h-4" />
                <span>Open Shopping Copilot</span>
                <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        </section>
      </main>

      {/* Floating Compact Shopping Copilot Button */}
      <div className="fixed bottom-5 right-5 z-40">
        <button
          type="button"
          onClick={() => navigate('/assistant')}
          className="group flex items-center gap-2 px-4 py-2.5 rounded-full bg-[#0D1017]/95 hover:bg-[#131722] text-white shadow-[0_0_24px_rgba(6,182,212,0.28)] hover:shadow-[0_0_28px_rgba(139,92,246,0.4)] transition-all duration-200 active:scale-95 cursor-pointer border border-[#06B6D4]/40 backdrop-blur-xl"
          aria-label="Open Shopping Copilot"
        >
          <div className="relative flex items-center justify-center">
            <Bot className="w-4 h-4 text-[#06B6D4] group-hover:scale-110 transition-transform" />
            <span className="absolute -top-1 -right-1 flex h-2 w-2 rounded-full bg-[#10B981]" />
          </div>
          <span className="text-xs font-semibold tracking-tight">Shopping Copilot</span>
        </button>
      </div>

      <Footer />
    </div>
  );
}
