import { useCallback, useEffect, useId, useMemo, useState } from 'react';
import {
  AlertTriangle,
  BarChart3,
  Bot,
  Calendar,
  CheckCircle2,
  ExternalLink,
  Eye,
  FileText,
  Info,
  Layers,
  MessageSquareText,
  RefreshCw,
  Search,
  ShieldAlert,
  Sparkles,
  Star,
  Store,
  ThumbsDown,
  ThumbsUp,
  Youtube,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import Button from './Button';
import { Spinner } from './Loader';
import { EmptyState } from './StateViews';
import { useToast } from '../context/ToastContext';
import {
  analyzeProductReviews,
  analyzeVideoTranscript,
  fetchProductReviews,
  fetchProductVideos,
  fetchReviewIntelligence,
  generateAIProductReviewInsights,
  refreshProductVideos,
} from '../services/api';
import { formatDate, getSafeExternalUrl } from '../utils/formatters';

function safeText(value, fallback = '') {
  if (value === null || value === undefined) return fallback;
  if (typeof value === 'string') return value;
  if (typeof value === 'number' || typeof value === 'boolean') return String(value);
  if (Array.isArray(value)) return value.map((v) => safeText(v)).filter(Boolean).join('. ');
  return fallback;
}

function getSentimentStyles(label) {
  const norm = safeText(label).toLowerCase();
  if (norm === 'positive') {
    return {
      badge: 'bg-emerald-50 dark:bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-200 dark:border-emerald-500/35',
      card: 'border-emerald-200/80 dark:border-emerald-500/25 bg-emerald-50/40 dark:bg-emerald-950/15',
      bar: '#10b981',
    };
  }
  if (norm === 'negative') {
    return {
      badge: 'bg-rose-50 dark:bg-rose-500/15 text-rose-700 dark:text-rose-300 border-rose-200 dark:border-rose-500/35',
      card: 'border-rose-200/80 dark:border-rose-500/25 bg-rose-50/40 dark:bg-rose-950/15',
      bar: '#fb7185',
    };
  }
  if (norm === 'mixed') {
    return {
      badge: 'bg-amber-50 dark:bg-amber-500/15 text-amber-700 dark:text-amber-300 border-amber-200 dark:border-amber-500/35',
      card: 'border-amber-200/80 dark:border-amber-500/25 bg-amber-50/40 dark:bg-amber-950/15',
      bar: '#f59e0b',
    };
  }
  if (norm === 'neutral') {
    return {
      badge: 'bg-cyan-50 dark:bg-[#06B6D4]/15 text-cyan-700 dark:text-[#22d3ee] border-cyan-200 dark:border-[#06B6D4]/35',
      card: 'border-cyan-200/80 dark:border-[#06B6D4]/25 bg-cyan-50/40 dark:bg-[#06B6D4]/10',
      bar: '#06b6d4',
    };
  }
  return {
    badge: 'bg-slate-100 dark:bg-slate-800/70 text-slate-600 dark:text-slate-300 border-slate-200 dark:border-slate-700',
    card: 'border-slate-200/80 dark:border-white/[0.08] bg-slate-50/60 dark:bg-[#131722]/60',
    bar: '#64748b',
  };
}

function formatCompactViews(views) {
  if (views === null || views === undefined || Number.isNaN(Number(views))) return null;
  return `${new Intl.NumberFormat('en-IN', { notation: 'compact', maximumFractionDigits: 1 }).format(Number(views))} views`;
}

function AspectCard({ aspect, showMentions = true }) {
  const styles = getSentimentStyles(aspect.sentiment);
  const hasCount = showMentions && aspect.mention_count !== null && aspect.mention_count !== undefined;
  return (
    <div className={`rounded-xl border p-4 space-y-2 transition-colors ${styles.card}`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h4 className="text-sm font-semibold text-slate-900 dark:text-white">
          {safeText(aspect.name, 'Aspect')}
        </h4>
        <div className="flex items-center gap-1.5">
          {hasCount && aspect.mention_count > 0 && (
            <span className="px-2 py-0.5 rounded-full text-[10px] font-mono bg-white/80 dark:bg-[#0D1017]/80 border border-slate-200 dark:border-white/10 text-slate-600 dark:text-slate-300">
              {aspect.mention_count} {aspect.mention_count === 1 ? 'review' : 'reviews'}
            </span>
          )}
          <span className={`px-2 py-0.5 rounded-full text-[10px] font-mono font-bold border ${styles.badge}`}>
            {safeText(aspect.sentiment, 'Not Mentioned')}
          </span>
        </div>
      </div>
      <p className="text-xs sm:text-[13px] leading-relaxed text-slate-700 dark:text-slate-200">
        {safeText(aspect.explanation, 'Available customer reviews do not discuss this aspect yet.')}
      </p>
    </div>
  );
}

export default function ReviewIntelligenceSection({ product }) {
  const filterSelectId = useId();
  const starSelectId = useId();
  const storeSelectId = useId();
  const sortSelectId = useId();
  const searchInputId = useId();
  const { addToast } = useToast();

  const [intel, setIntel] = useState(null);
  const [aiInsights, setAiInsights] = useState(null);
  const [reviewsPage, setReviewsPage] = useState(null);
  const [videosData, setVideosData] = useState(null);

  const [sentimentFilter, setSentimentFilter] = useState('all');
  const [starFilter, setStarFilter] = useState('all');
  const [storeFilter, setStoreFilter] = useState('all');
  const [sortBy, setSortBy] = useState('date_desc');
  const [searchInput, setSearchInput] = useState('');
  const [activeSearch, setActiveSearch] = useState('');
  const [page, setPage] = useState(1);

  const [loadingIntel, setLoadingIntel] = useState(true);
  const [loadingReviews, setLoadingReviews] = useState(true);
  const [loadingVideos, setLoadingVideos] = useState(true);
  const [generatingInsights, setGeneratingInsights] = useState(false);
  const [analyzingReviews, setAnalyzingReviews] = useState(false);
  const [refreshingVideos, setRefreshingVideos] = useState(false);
  const [transcriptBusyId, setTranscriptBusyId] = useState(null);
  const [transcriptFeedback, setTranscriptFeedback] = useState({});

  // Reset filters cleanly when switching products
  useEffect(() => {
    setSentimentFilter('all');
    setStarFilter('all');
    setStoreFilter('all');
    setSortBy('date_desc');
    setSearchInput('');
    setActiveSearch('');
    setPage(1);
  }, [product.id]);

  const loadIntelligenceAndVideos = useCallback(async () => {
    setLoadingIntel(true);
    setLoadingVideos(true);
    setAiInsights(null);
    try {
      const [intelRes, vidRes] = await Promise.all([
        fetchReviewIntelligence(product.id).catch(() => null),
        fetchProductVideos(product.id, { page: 1, page_size: 6 }).catch(() => null),
      ]);
      setIntel(intelRes);
      if (intelRes?.ai_product_insights?.ai_status === 'connected') {
        setAiInsights(intelRes.ai_product_insights);
      }
      setVideosData(vidRes);
    } finally {
      setLoadingIntel(false);
      setLoadingVideos(false);
    }
  }, [product.id]);

  const loadReviews = useCallback(async () => {
    setLoadingReviews(true);
    try {
      const params = {
        sentiment: sentimentFilter,
        sort_by: sortBy,
        page,
        page_size: 5,
      };
      if (starFilter !== 'all') params.star_rating = Number(starFilter);
      if (storeFilter !== 'all') params.store_id = Number(storeFilter);
      if (activeSearch.trim()) params.search = activeSearch.trim();
      const data = await fetchProductReviews(product.id, params);
      setReviewsPage(data);
    } catch {
      setReviewsPage(null);
    } finally {
      setLoadingReviews(false);
    }
  }, [product.id, sentimentFilter, starFilter, storeFilter, sortBy, activeSearch, page]);

  useEffect(() => {
    loadIntelligenceAndVideos();
  }, [loadIntelligenceAndVideos]);

  useEffect(() => {
    loadReviews();
  }, [loadReviews]);

  async function handleGenerateAiInsights(force = false) {
    setGeneratingInsights(true);
    try {
      const res = await generateAIProductReviewInsights(product.id, {
        force,
        preferred_provider: 'gemini',
      });
      setAiInsights(res);
      if (res.ai_status === 'connected') {
        addToast(
          res.cached
            ? 'Loaded cached AI-Generated Product Insights.'
            : `Generated AI Product Insights for ${product.title.slice(0, 32)}.`,
          'mint'
        );
      } else {
        addToast(res.notice || 'Gemini API is not configured for AI insights yet.', 'amber');
      }
    } catch (err) {
      addToast(err.message || 'Unable to generate AI Product Insights.', 'danger');
    } finally {
      setGeneratingInsights(false);
    }
  }

  async function handleAnalyzeReviews() {
    setAnalyzingReviews(true);
    try {
      const res = await analyzeProductReviews(product.id, { force: true, preferred_provider: 'gemini' });
      setIntel(res);
      if (res?.ai_product_insights?.ai_status === 'connected') {
        setAiInsights(res.ai_product_insights);
      }
      await loadReviews();
      addToast(
        res.total_reviews_analyzed === 0
          ? 'Insufficient Review Data — no genuine customer reviews are stored yet.'
          : res.cached
            ? 'Reviews unchanged — loaded cached review intelligence.'
            : `Analyzed ${res.total_reviews_analyzed} genuine customer review(s).`,
        res.total_reviews_analyzed === 0 ? 'amber' : 'mint'
      );
    } catch (err) {
      addToast(err.message || 'Review analysis failed.', 'danger');
    } finally {
      setAnalyzingReviews(false);
    }
  }

  async function handleRefreshVideos() {
    setRefreshingVideos(true);
    try {
      const res = await refreshProductVideos(product.id, { force: true, max_results: 6 });
      setVideosData(res);
      if (res.status === 'connected') {
        addToast(`Updated ${res.videos.length} YouTube review video(s).`, 'cyan');
      } else {
        addToast(res.notice || 'YouTube refresh completed with a notice.', 'amber');
      }
    } catch (err) {
      addToast(err.message || 'Unable to refresh YouTube videos.', 'danger');
    } finally {
      setRefreshingVideos(false);
    }
  }

  async function handleCheckTranscript(videoId) {
    setTranscriptBusyId(videoId);
    try {
      const res = await analyzeVideoTranscript(videoId, {});
      setVideosData((prev) =>
        prev
          ? {
              ...prev,
              videos: prev.videos.map((v) => (v.id === res.video.id ? res.video : v)),
            }
          : prev
      );
      setTranscriptFeedback((prev) => ({ ...prev, [videoId]: res }));
      addToast(
        res.status === 'completed'
          ? 'Video transcript analyzed.'
          : 'No authorized transcript available for this video.',
        res.status === 'completed' ? 'mint' : 'amber'
      );
    } catch (err) {
      addToast(err.message || 'Transcript check failed.', 'danger');
    } finally {
      setTranscriptBusyId(null);
    }
  }

  function handleSearchSubmit(e) {
    e.preventDefault();
    setActiveSearch(searchInput);
    setPage(1);
  }

  const chartData = useMemo(() => {
    if (!intel) return [];
    return [
      { name: 'Positive', count: intel.positive_count || 0, fill: '#10b981' },
      { name: 'Neutral', count: intel.neutral_count || 0, fill: '#06b6d4' },
      { name: 'Mixed', count: intel.mixed_count || 0, fill: '#f59e0b' },
      { name: 'Negative', count: intel.negative_count || 0, fill: '#fb7185' },
      { name: 'Unknown', count: intel.unknown_count || 0, fill: '#64748b' },
    ];
  }, [intel]);

  const starDistributionRows = useMemo(() => {
    const dist = intel?.rating_distribution || {};
    const totalRated = intel?.rated_reviews_count || 0;
    return [5, 4, 3, 2, 1].map((star) => {
      const count = Number(dist[String(star)] || 0);
      const pct = totalRated > 0 ? Math.round((count / totalRated) * 100) : 0;
      return { star, count, pct };
    });
  }, [intel]);

  const detectedCategory = safeText(intel?.category_detected || aiInsights?.category_detected || product.category, 'General');
  const hasRealReviews = Boolean(intel && intel.total_reviews_analyzed > 0);
  const storeComparison = intel?.store_comparison || [];
  const availableStores = reviewsPage?.available_stores || [];
  const overallStyles = getSentimentStyles(intel?.overall_sentiment);

  return (
    <div className="space-y-6">
      {/* =====================================================================
          1. GENUINE CUSTOMER REVIEW INTELLIGENCE DASHBOARD
      ===================================================================== */}
      <section
        aria-labelledby="review-intel-heading"
        className="rounded-2xl bg-white dark:bg-[#0D1017] border border-cyan-200/80 dark:border-[#06B6D4]/30 p-5 sm:p-6 space-y-6 shadow-sm"
      >
        {/* Header */}
        <div className="flex flex-wrap items-start justify-between gap-4 pb-4 border-b border-slate-100 dark:border-white/[0.06]">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-cyan-50 dark:bg-[#06B6D4]/15 border border-cyan-200 dark:border-[#06B6D4]/35 text-cyan-700 dark:text-[#22d3ee] text-[11px] font-mono font-bold">
                <MessageSquareText className="w-3 h-3" aria-hidden="true" />
                Customer Review Intelligence
              </span>
              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-slate-100 dark:bg-white/[0.06] border border-slate-200 dark:border-white/[0.1] text-slate-700 dark:text-slate-300 text-[10px] font-mono font-semibold">
                <Layers className="w-3 h-3" aria-hidden="true" />
                {detectedCategory}
              </span>
              {intel && (
                <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full border text-[10px] font-mono font-bold ${overallStyles.badge}`}>
                  Overall: {intel.overall_sentiment === 'Insufficient Data' ? 'Insufficient Review Data' : safeText(intel.overall_sentiment)}
                </span>
              )}
              {intel?.theme_extraction_source === 'ai_interpreted' && (
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-violet-50 dark:bg-[#8B5CF6]/15 border border-violet-200 dark:border-[#8B5CF6]/35 text-violet-700 dark:text-[#A78BFA] text-[10px] font-mono font-semibold">
                  <Sparkles className="w-3 h-3" aria-hidden="true" />
                  AI-Generated Analysis
                </span>
              )}
              {intel?.cached && (
                <span className="px-2 py-0.5 rounded-full bg-slate-100 dark:bg-white/[0.05] text-slate-500 dark:text-slate-400 text-[10px] font-mono">
                  Cached
                </span>
              )}
            </div>
            <h2
              id="review-intel-heading"
              className="text-lg sm:text-xl font-bold text-slate-900 dark:text-white font-display"
            >
              Customer Reviews &amp; Sentiment Dashboard
            </h2>
            <p className="text-xs text-slate-600 dark:text-slate-400">
              Ratings, counts, and sentiment percentages are calculated strictly from stored customer reviews. AI-generated summaries are clearly labeled and kept separate from original review text.
            </p>
          </div>

          <Button variant="cyan" size="sm" loading={analyzingReviews} onClick={handleAnalyzeReviews}>
            <Bot size={15} aria-hidden="true" />
            <span>{analyzingReviews ? 'Analyzing...' : 'Analyze Customer Reviews'}</span>
          </Button>
        </div>

        {loadingIntel ? (
          <div className="py-8 flex justify-center">
            <Spinner label="Loading customer review intelligence..." />
          </div>
        ) : !hasRealReviews ? (
          <div className="space-y-4">
            <div className="rounded-xl bg-slate-50 dark:bg-[#131722] border border-dashed border-slate-300 dark:border-white/[0.12] p-6 text-center space-y-3">
              <MessageSquareText className="w-8 h-8 text-cyan-600 dark:text-[#06B6D4] mx-auto" aria-hidden="true" />
              <div className="space-y-1">
                <h3 className="text-base font-bold text-slate-900 dark:text-white">
                  Insufficient Review Data — 0 Stored Customer Reviews
                </h3>
                <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-400 max-w-2xl mx-auto leading-relaxed">
                  {safeText(
                    intel?.overall_opinion,
                    `No genuine individual customer review records are currently stored for ${product.title}. SMARTSHOP AI never fabricates customer reviews, ratings, or counts.`
                  )}
                </p>
              </div>

              {(intel?.catalog_aggregate_rating || intel?.catalog_aggregate_review_count > 0) && (
                <div className="inline-flex flex-wrap items-center justify-center gap-3 px-4 py-2 rounded-xl bg-amber-50 dark:bg-amber-950/25 border border-amber-200 dark:border-amber-700/40 text-xs text-amber-800 dark:text-amber-300">
                  <Info className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
                  <span>
                    Store listing metadata reports{' '}
                    {intel.catalog_aggregate_rating ? <strong>{intel.catalog_aggregate_rating.toFixed(1)}★</strong> : 'rating unavailable'}
                    {intel.catalog_aggregate_review_count > 0
                      ? ` across ${new Intl.NumberFormat('en-IN').format(intel.catalog_aggregate_review_count)} listed review(s)`
                      : ''}
                    {' '}— individual review text is unavailable from the listing feed.
                  </span>
                </div>
              )}

              <div>
                <Button variant="primary" size="sm" onClick={() => handleGenerateAiInsights(false)}>
                  <Sparkles size={14} aria-hidden="true" />
                  <span>Generate AI Product Insights Below</span>
                </Button>
              </div>
            </div>
          </div>
        ) : (
          <div className="space-y-6">
            {/* Overall Review Summary Metrics */}
            <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
              <div className="rounded-xl bg-slate-50 dark:bg-[#131722] border border-slate-200/80 dark:border-white/[0.08] p-4">
                <div className="text-[11px] font-mono uppercase text-slate-500 dark:text-slate-400">Average Rating</div>
                <div className="mt-1 flex items-center gap-1.5">
                  <strong className="text-2xl font-mono text-slate-900 dark:text-white">
                    {intel.average_rating !== null && intel.average_rating !== undefined
                      ? intel.average_rating.toFixed(1)
                      : 'N/A'}
                  </strong>
                  {intel.average_rating !== null && intel.average_rating !== undefined && (
                    <Star className="w-5 h-5 fill-amber-400 text-amber-400" aria-hidden="true" />
                  )}
                </div>
                <div className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
                  {intel.rated_reviews_count > 0 ? `${intel.rated_reviews_count} rated review(s)` : 'No ratings in source'}
                </div>
              </div>

              <div className="rounded-xl bg-slate-50 dark:bg-[#131722] border border-slate-200/80 dark:border-white/[0.08] p-4">
                <div className="text-[11px] font-mono uppercase text-slate-500 dark:text-slate-400">Reviews Analyzed</div>
                <strong className="block text-2xl font-mono text-slate-900 dark:text-white mt-1">
                  {intel.total_reviews_analyzed}
                </strong>
                <div className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
                  {intel.data_availability === 'insufficient_reviews' ? 'Limited sample' : 'Actual stored records'}
                </div>
              </div>

              <div className="rounded-xl bg-emerald-50/70 dark:bg-emerald-950/20 border border-emerald-200 dark:border-emerald-500/30 p-4">
                <div className="text-[11px] font-mono uppercase text-emerald-700 dark:text-emerald-300">Positive</div>
                <strong className="block text-2xl font-mono text-emerald-700 dark:text-emerald-300 mt-1">
                  {intel.positive_sentiment_percentage}%
                </strong>
                <div className="text-[11px] text-emerald-700/80 dark:text-emerald-300/80 mt-0.5">
                  {intel.positive_count} review(s)
                </div>
              </div>

              <div className="rounded-xl bg-cyan-50/70 dark:bg-[#06B6D4]/10 border border-cyan-200 dark:border-[#06B6D4]/30 p-4">
                <div className="text-[11px] font-mono uppercase text-cyan-700 dark:text-[#22d3ee]">Neutral</div>
                <strong className="block text-2xl font-mono text-cyan-700 dark:text-[#22d3ee] mt-1">
                  {intel.neutral_sentiment_percentage}%
                </strong>
                <div className="text-[11px] text-cyan-700/80 dark:text-[#22d3ee]/80 mt-0.5">
                  {intel.neutral_count} neutral{intel.mixed_count > 0 ? ` • ${intel.mixed_count} mixed` : ''}
                </div>
              </div>

              <div className="rounded-xl bg-rose-50/70 dark:bg-rose-950/20 border border-rose-200 dark:border-rose-500/30 p-4 col-span-2 lg:col-span-1">
                <div className="text-[11px] font-mono uppercase text-rose-700 dark:text-rose-300">Negative</div>
                <strong className="block text-2xl font-mono text-rose-700 dark:text-rose-300 mt-1">
                  {intel.negative_sentiment_percentage}%
                </strong>
                <div className="text-[11px] text-rose-700/80 dark:text-rose-300/80 mt-0.5">
                  {intel.negative_count} review(s)
                </div>
              </div>
            </div>

            {/* Rating Distribution + Sentiment Chart */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              {/* 5★ - 1★ Distribution */}
              <div className="rounded-xl bg-slate-50 dark:bg-[#131722] border border-slate-200/80 dark:border-white/[0.08] p-4 space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <h3 className="text-sm font-semibold text-slate-900 dark:text-white flex items-center gap-1.5">
                    <Star className="w-4 h-4 text-amber-400 fill-amber-400" aria-hidden="true" />
                    Rating Distribution
                  </h3>
                  <span className="text-[11px] font-mono text-slate-500 dark:text-slate-400">
                    Click a bar to filter
                  </span>
                </div>
                {intel.rated_reviews_count === 0 ? (
                  <p className="text-xs text-slate-500 dark:text-slate-400 py-6 text-center">
                    No star ratings were supplied with the stored review records.
                  </p>
                ) : (
                  <div className="space-y-2.5">
                    {starDistributionRows.map((row) => {
                      const active = String(starFilter) === String(row.star);
                      return (
                        <button
                          key={row.star}
                          type="button"
                          onClick={() => {
                            setStarFilter((prev) => (String(prev) === String(row.star) ? 'all' : String(row.star)));
                            setPage(1);
                          }}
                          className={`w-full flex items-center gap-3 text-left rounded-lg px-2 py-1 transition-colors cursor-pointer ${
                            active
                              ? 'bg-amber-100/70 dark:bg-amber-500/15 ring-1 ring-amber-400/50'
                              : 'hover:bg-slate-200/50 dark:hover:bg-white/[0.04]'
                          }`}
                        >
                          <span className="w-10 text-xs font-mono font-semibold text-slate-700 dark:text-slate-200 flex items-center gap-1 shrink-0">
                            {row.star}
                            <Star className="w-3 h-3 fill-amber-400 text-amber-400" aria-hidden="true" />
                          </span>
                          <div className="flex-1 h-2.5 rounded-full bg-slate-200 dark:bg-white/[0.08] overflow-hidden">
                            <div
                              className="h-full rounded-full transition-all duration-300"
                              style={{
                                width: `${row.pct}%`,
                                backgroundColor: row.star >= 4 ? '#10b981' : row.star === 3 ? '#f59e0b' : '#fb7185',
                              }}
                            />
                          </div>
                          <span className="w-16 text-right text-xs font-mono text-slate-600 dark:text-slate-300 shrink-0">
                            {row.count} ({row.pct}%)
                          </span>
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>

              {/* Sentiment Chart */}
              <figure className="rounded-xl bg-slate-50 dark:bg-[#131722] border border-slate-200/80 dark:border-white/[0.08] p-4 m-0 space-y-2">
                <figcaption className="text-sm font-semibold text-slate-900 dark:text-white flex items-center gap-1.5">
                  <BarChart3 className="w-4 h-4 text-cyan-500 dark:text-[#06B6D4]" aria-hidden="true" />
                  Customer Sentiment Breakdown
                </figcaption>
                <div className="w-full h-[185px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chartData} margin={{ top: 8, right: 12, left: -16, bottom: 0 }}>
                      <CartesianGrid stroke="rgba(148,163,184,0.18)" strokeDasharray="3 3" />
                      <XAxis dataKey="name" stroke="#94a3b8" fontSize={12} />
                      <YAxis allowDecimals={false} stroke="#94a3b8" fontSize={12} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#0d1017',
                          border: '1px solid rgba(6,182,212,0.45)',
                          borderRadius: '0.6rem',
                          color: '#f8fafc',
                        }}
                      />
                      <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                        {chartData.map((entry) => (
                          <Cell key={entry.name} fill={entry.fill} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </figure>
            </div>

            {/* Natural Sentence-Based Overall Customer Opinion */}
            {intel.overall_opinion && (
              <div className="rounded-xl bg-gradient-to-br from-indigo-50/70 to-cyan-50/50 dark:from-[#131722] dark:to-[#0d1522] border border-indigo-200/80 dark:border-[#8B5CF6]/30 p-5 space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-xs font-mono font-bold uppercase tracking-wider text-indigo-700 dark:text-[#A78BFA] flex items-center gap-1.5">
                    <Sparkles className="w-3.5 h-3.5" aria-hidden="true" />
                    Overall Customer Opinion (AI-Generated Summary)
                  </h3>
                  {intel.analysis_timestamp && (
                    <span className="text-[11px] font-mono text-slate-500 dark:text-slate-400">
                      Updated {formatDate(intel.analysis_timestamp)}
                    </span>
                  )}
                </div>
                <p className="text-sm text-slate-800 dark:text-slate-100 leading-relaxed">
                  {safeText(intel.overall_opinion)}
                </p>
              </div>
            )}

            {/* Positive & Negative Feedback (Complete Natural Sentences) */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="rounded-xl border border-emerald-200 dark:border-emerald-500/30 bg-emerald-50/50 dark:bg-emerald-950/20 p-4 space-y-2.5">
                <div className="flex items-center gap-1.5 text-xs font-mono font-bold uppercase tracking-wider text-emerald-700 dark:text-emerald-300">
                  <ThumbsUp className="w-3.5 h-3.5" aria-hidden="true" />
                  <span>Positive Feedback &amp; Praised Features</span>
                </div>
                {(intel.positive_feedback?.length || intel.main_positive_themes?.length) > 0 ? (
                  <ul className="space-y-2 text-xs sm:text-sm text-slate-700 dark:text-slate-200 leading-relaxed">
                    {(intel.positive_feedback?.length ? intel.positive_feedback : intel.main_positive_themes).map((line, i) => (
                      <li key={i} className="flex items-start gap-2">
                        <span className="text-emerald-500 font-bold mt-0.5 shrink-0">•</span>
                        <span>{safeText(line)}</span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400">
                    No clear positive feedback sentences were found in the available reviews.
                  </p>
                )}
              </div>

              <div className="rounded-xl border border-rose-200 dark:border-rose-500/30 bg-rose-50/50 dark:bg-rose-950/20 p-4 space-y-2.5">
                <div className="flex items-center gap-1.5 text-xs font-mono font-bold uppercase tracking-wider text-rose-700 dark:text-rose-300">
                  <ThumbsDown className="w-3.5 h-3.5" aria-hidden="true" />
                  <span>Negative Feedback &amp; Common Complaints</span>
                </div>
                {(intel.negative_feedback?.length || intel.common_complaints?.length || intel.main_negative_themes?.length) > 0 ? (
                  <ul className="space-y-2 text-xs sm:text-sm text-slate-700 dark:text-slate-200 leading-relaxed">
                    {(intel.negative_feedback?.length
                      ? intel.negative_feedback
                      : intel.common_complaints?.length
                        ? intel.common_complaints
                        : intel.main_negative_themes
                    ).map((line, i) => (
                      <li key={i} className="flex items-start gap-2">
                        <span className="text-rose-500 font-bold mt-0.5 shrink-0">•</span>
                        <span>{safeText(line)}</span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400">
                    No recurring customer complaints were found in the available reviews.
                  </p>
                )}
              </div>
            </div>

            {/* Category-Specific Aspect-Based Analysis */}
            {intel.aspect_analyses?.length > 0 && (
              <div className="space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-base font-bold text-slate-900 dark:text-white">
                    Aspect-Based Review Analysis ({detectedCategory})
                  </h3>
                  <span className="text-[11px] font-mono text-slate-500 dark:text-slate-400">
                    Source:{' '}
                    {intel.theme_extraction_source === 'ai_interpreted'
                      ? `AI (${safeText(intel.ai_provider_used, 'gemini')})`
                      : 'Deterministic text analysis'}
                  </span>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                  {intel.aspect_analyses.map((aspect) => (
                    <AspectCard key={aspect.key || aspect.name} aspect={aspect} showMentions />
                  ))}
                </div>
              </div>
            )}

            {/* Value for Money + Final Review Verdict */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {intel.value_for_money_perception && (
                <div className="rounded-xl bg-slate-50 dark:bg-[#131722] border border-slate-200/80 dark:border-white/[0.08] p-4 space-y-1.5">
                  <h3 className="text-xs font-mono font-bold uppercase tracking-wider text-cyan-700 dark:text-[#22d3ee]">
                    Value-for-Money Perception
                  </h3>
                  <p className="text-xs sm:text-sm text-slate-700 dark:text-slate-200 leading-relaxed">
                    {safeText(intel.value_for_money_perception)}
                  </p>
                </div>
              )}
              {intel.final_verdict && (
                <div className="rounded-xl bg-slate-50 dark:bg-[#131722] border border-indigo-200/80 dark:border-[#8B5CF6]/30 p-4 space-y-1.5">
                  <h3 className="text-xs font-mono font-bold uppercase tracking-wider text-indigo-700 dark:text-[#A78BFA]">
                    Final Review Verdict (AI-Generated Summary)
                  </h3>
                  <p className="text-xs sm:text-sm text-slate-700 dark:text-slate-200 leading-relaxed">
                    {safeText(intel.final_verdict)}
                  </p>
                </div>
              )}
            </div>

            {/* Limitations & Transparency Notice */}
            {intel.important_limitations?.length > 0 && (
              <div className="flex gap-2.5 items-start p-3.5 rounded-xl bg-amber-50/70 dark:bg-amber-950/20 border border-amber-200 dark:border-amber-600/30">
                <AlertTriangle className="w-4 h-4 text-amber-500 shrink-0 mt-0.5" aria-hidden="true" />
                <p className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed">
                  <strong>Limitations &amp; Transparency:</strong> {intel.important_limitations.map((l) => safeText(l)).join(' ')}
                </p>
              </div>
            )}

            {/* Multi-Store Review Comparison (when multiple stores have legitimate reviews) */}
            {storeComparison.length >= 2 && (
              <div className="space-y-3">
                <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                  <Store className="w-4 h-4 text-cyan-500" aria-hidden="true" />
                  Store-by-Store Review Comparison
                </h3>
                <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-white/[0.08]">
                  <table className="w-full text-left text-xs sm:text-sm">
                    <thead className="bg-slate-100 dark:bg-[#131722] text-slate-600 dark:text-slate-300 font-mono text-[11px] uppercase">
                      <tr>
                        <th className="px-4 py-3">Store</th>
                        <th className="px-4 py-3">Reviews</th>
                        <th className="px-4 py-3">Avg Rating</th>
                        <th className="px-4 py-3">Sentiment</th>
                        <th className="px-4 py-3">Praised Aspects</th>
                        <th className="px-4 py-3">Criticized Aspects</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200 dark:divide-white/[0.06] bg-white dark:bg-[#0D1017]">
                      {storeComparison.map((s) => (
                        <tr key={`${s.store_id ?? 'src'}-${s.store_name}`}>
                          <td className="px-4 py-3 font-semibold text-slate-900 dark:text-white">{safeText(s.store_name)}</td>
                          <td className="px-4 py-3 font-mono">{s.review_count}</td>
                          <td className="px-4 py-3 font-mono">
                            {s.average_rating !== null && s.average_rating !== undefined ? `${s.average_rating.toFixed(1)} ★` : 'N/A'}
                          </td>
                          <td className="px-4 py-3">
                            <span className={`px-2 py-0.5 rounded-full border text-[10px] font-mono font-bold ${getSentimentStyles(s.overall_sentiment).badge}`}>
                              {safeText(s.overall_sentiment)} ({s.positive_percentage}%+)
                            </span>
                          </td>
                          <td className="px-4 py-3 text-slate-600 dark:text-slate-300">
                            {s.top_positive_aspects?.length ? s.top_positive_aspects.join(', ') : '—'}
                          </td>
                          <td className="px-4 py-3 text-slate-600 dark:text-slate-300">
                            {s.top_negative_aspects?.length ? s.top_negative_aspects.join(', ') : '—'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {/* Filterable, Searchable & Sortable Original Customer Reviews */}
            <div className="space-y-4 pt-2 border-t border-slate-100 dark:border-white/[0.06]">
              <div className="flex flex-col gap-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-base font-bold text-slate-900 dark:text-white">
                    Original Customer Reviews
                  </h3>
                  <span className="text-xs font-mono text-slate-500 dark:text-slate-400">
                    Unmodified review text with source attribution
                  </span>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2.5">
                  <form onSubmit={handleSearchSubmit} className="sm:col-span-2 lg:col-span-2 flex gap-2">
                    <div className="relative flex-1">
                      <label htmlFor={searchInputId} className="sr-only">Search review text</label>
                      <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
                      <input
                        id={searchInputId}
                        type="text"
                        value={searchInput}
                        onChange={(e) => setSearchInput(e.target.value)}
                        placeholder="Search review text..."
                        className="w-full h-9 pl-8 pr-3 rounded-lg bg-slate-50 dark:bg-[#131722] border border-slate-200 dark:border-white/[0.1] text-xs text-slate-900 dark:text-white outline-none focus:border-cyan-500"
                      />
                    </div>
                    <Button type="submit" size="sm" variant="cyan">Search</Button>
                  </form>

                  <div>
                    <label htmlFor={starSelectId} className="sr-only">Filter by star rating</label>
                    <select
                      id={starSelectId}
                      value={starFilter}
                      onChange={(e) => {
                        setStarFilter(e.target.value);
                        setPage(1);
                      }}
                      className="w-full h-9 px-2.5 rounded-lg bg-slate-50 dark:bg-[#131722] border border-slate-200 dark:border-white/[0.1] text-xs text-slate-900 dark:text-white outline-none focus:border-cyan-500"
                    >
                      <option value="all">All Ratings</option>
                      <option value="5">5 Stars</option>
                      <option value="4">4 Stars</option>
                      <option value="3">3 Stars</option>
                      <option value="2">2 Stars</option>
                      <option value="1">1 Star</option>
                    </select>
                  </div>

                  <div>
                    <label htmlFor={filterSelectId} className="sr-only">Filter by sentiment</label>
                    <select
                      id={filterSelectId}
                      value={sentimentFilter}
                      onChange={(e) => {
                        setSentimentFilter(e.target.value);
                        setPage(1);
                      }}
                      className="w-full h-9 px-2.5 rounded-lg bg-slate-50 dark:bg-[#131722] border border-slate-200 dark:border-white/[0.1] text-xs text-slate-900 dark:text-white outline-none focus:border-cyan-500"
                    >
                      <option value="all">All Sentiments</option>
                      <option value="Positive">Positive</option>
                      <option value="Negative">Negative</option>
                      <option value="Neutral">Neutral</option>
                      <option value="Mixed">Mixed</option>
                      <option value="Unknown">Unknown</option>
                    </select>
                  </div>

                  <div>
                    <label htmlFor={sortSelectId} className="sr-only">Sort reviews</label>
                    <select
                      id={sortSelectId}
                      value={sortBy}
                      onChange={(e) => {
                        setSortBy(e.target.value);
                        setPage(1);
                      }}
                      className="w-full h-9 px-2.5 rounded-lg bg-slate-50 dark:bg-[#131722] border border-slate-200 dark:border-white/[0.1] text-xs text-slate-900 dark:text-white outline-none focus:border-cyan-500"
                    >
                      <option value="date_desc">Newest First</option>
                      <option value="date_asc">Oldest First</option>
                      <option value="rating_desc">Highest Rating</option>
                      <option value="rating_asc">Lowest Rating</option>
                    </select>
                  </div>
                </div>

                {availableStores.length >= 2 && (
                  <div className="flex items-center gap-2">
                    <label htmlFor={storeSelectId} className="text-xs font-mono text-slate-500 dark:text-slate-400">
                      Store:
                    </label>
                    <select
                      id={storeSelectId}
                      value={storeFilter}
                      onChange={(e) => {
                        setStoreFilter(e.target.value);
                        setPage(1);
                      }}
                      className="h-8 px-2.5 rounded-lg bg-slate-50 dark:bg-[#131722] border border-slate-200 dark:border-white/[0.1] text-xs text-slate-900 dark:text-white outline-none focus:border-cyan-500"
                    >
                      <option value="all">All Stores</option>
                      {availableStores.map((st) => (
                        <option key={st.store_id} value={String(st.store_id)}>
                          {st.store_name} ({st.review_count})
                        </option>
                      ))}
                    </select>
                  </div>
                )}
              </div>

              {loadingReviews ? (
                <div className="py-6 flex justify-center">
                  <Spinner label="Loading customer reviews..." />
                </div>
              ) : !reviewsPage || reviewsPage.items.length === 0 ? (
                <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400 py-4 text-center">
                  No customer reviews match the selected filters.
                </p>
              ) : (
                <div className="space-y-3">
                  {reviewsPage.items.map((rev) => {
                    const safeUrl = getSafeExternalUrl(rev.source_url);
                    const sStyles = getSentimentStyles(rev.sentiment_label);
                    return (
                      <article
                        key={rev.id}
                        className="rounded-xl bg-slate-50/70 dark:bg-[#131722] border border-slate-200/80 dark:border-white/[0.08] p-4 space-y-2.5"
                      >
                        <header className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex flex-wrap items-center gap-2">
                            <strong className="text-sm text-slate-900 dark:text-white">
                              {safeText(rev.author_name, 'Reviewer undisclosed by source')}
                            </strong>
                            <span className={`px-2 py-0.5 rounded-full border text-[10px] font-mono font-bold ${sStyles.badge}`}>
                              {safeText(rev.sentiment_label, 'Unknown')}
                            </span>
                            {rev.rating !== null && rev.rating !== undefined && (
                              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-amber-50 dark:bg-amber-500/15 border border-amber-200 dark:border-amber-500/35 text-amber-700 dark:text-amber-300 text-[10px] font-mono font-bold">
                                <Star className="w-3 h-3 fill-amber-400 text-amber-400" aria-hidden="true" />
                                {Number(rev.rating).toFixed(1)}
                              </span>
                            )}
                            {rev.is_verified_purchase === true && (
                              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-emerald-50 dark:bg-emerald-500/15 border border-emerald-200 dark:border-emerald-500/35 text-emerald-700 dark:text-emerald-300 text-[10px] font-mono font-semibold">
                                <CheckCircle2 className="w-3 h-3" aria-hidden="true" />
                                Verified Purchase
                              </span>
                            )}
                            <span className="px-2 py-0.5 rounded-full bg-white dark:bg-[#0D1017] border border-slate-200 dark:border-white/[0.1] text-slate-600 dark:text-slate-300 text-[10px] font-mono">
                              {safeText(rev.store_name || rev.source_provider, 'Source')}
                            </span>
                          </div>
                          <span className="inline-flex items-center gap-1 text-[11px] font-mono text-slate-500 dark:text-slate-400">
                            <Calendar className="w-3 h-3" aria-hidden="true" />
                            {formatDate(rev.published_at || rev.collected_at)}
                          </span>
                        </header>

                        <div className="space-y-1">
                          {rev.title && (
                            <h4 className="text-sm font-semibold text-slate-900 dark:text-white">
                              {safeText(rev.title)}
                            </h4>
                          )}
                          <p className="text-xs sm:text-sm text-slate-700 dark:text-slate-200 leading-relaxed whitespace-pre-line">
                            {safeText(rev.content)}
                          </p>
                        </div>

                        {safeUrl && (
                          <footer>
                            <a
                              href={safeUrl}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="inline-flex items-center gap-1 text-xs font-semibold text-cyan-600 dark:text-[#22d3ee] hover:underline"
                            >
                              View Source Review
                              <ExternalLink className="w-3 h-3" aria-hidden="true" />
                            </a>
                          </footer>
                        )}
                      </article>
                    );
                  })}

                  {reviewsPage.total_pages > 1 && (
                    <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                      <span className="text-xs font-mono text-slate-500 dark:text-slate-400">
                        Page {reviewsPage.page} of {reviewsPage.total_pages} ({reviewsPage.total} matching)
                      </span>
                      <div className="flex gap-2">
                        <Button size="sm" disabled={page <= 1} onClick={() => setPage((p) => Math.max(1, p - 1))}>
                          Previous
                        </Button>
                        <Button
                          size="sm"
                          disabled={page >= reviewsPage.total_pages}
                          onClick={() => setPage((p) => p + 1)}
                        >
                          Next
                        </Button>
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        )}
      </section>

      {/* =====================================================================
          2. AI-GENERATED PRODUCT INSIGHTS (Clearly separate from real reviews)
      ===================================================================== */}
      <section
        aria-labelledby="ai-product-insights-heading"
        className="rounded-2xl bg-white dark:bg-[#0D1017] border border-indigo-200/80 dark:border-[#8B5CF6]/35 p-5 sm:p-6 space-y-5 shadow-sm"
      >
        <div className="flex flex-wrap items-start justify-between gap-4 pb-3 border-b border-slate-100 dark:border-white/[0.06]">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-violet-50 dark:bg-[#8B5CF6]/15 border border-violet-200 dark:border-[#8B5CF6]/35 text-violet-700 dark:text-[#A78BFA] text-[11px] font-mono font-bold">
                <Sparkles className="w-3 h-3" aria-hidden="true" />
                AI-Generated Product Insights
              </span>
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-slate-100 dark:bg-white/[0.06] border border-slate-200 dark:border-white/[0.1] text-slate-600 dark:text-slate-300 text-[10px] font-mono">
                {detectedCategory}
              </span>
              {aiInsights?.ai_status === 'connected' && (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-cyan-50 dark:bg-[#06B6D4]/15 border border-cyan-200 dark:border-[#06B6D4]/30 text-cyan-700 dark:text-[#06B6D4] text-[10px] font-mono font-semibold">
                  {safeText(aiInsights.provider_used)} • {safeText(aiInsights.model_used)}
                  {aiInsights.cached ? ' (cached)' : ''}
                </span>
              )}
            </div>
            <h2
              id="ai-product-insights-heading"
              className="text-lg sm:text-xl font-bold text-slate-900 dark:text-white font-display"
            >
              AI Model Analysis for {product.title}
            </h2>
            <p className="text-xs text-slate-600 dark:text-slate-400 flex items-center gap-1.5">
              <Info className="w-3.5 h-3.5 text-amber-500 shrink-0" aria-hidden="true" />
              <span>
                AI-generated analysis based on this model&apos;s specifications and category profile — <strong>NOT genuine customer reviews</strong>, and no customer counts or ratings are fabricated.
              </span>
            </p>
          </div>

          <Button
            variant="primary"
            size="sm"
            loading={generatingInsights}
            onClick={() => handleGenerateAiInsights(Boolean(aiInsights?.ai_status === 'connected'))}
          >
            <Bot size={15} aria-hidden="true" />
            <span>
              {generatingInsights
                ? 'Generating...'
                : aiInsights?.ai_status === 'connected'
                  ? 'Regenerate AI Insights'
                  : 'Generate AI Insights'}
            </span>
          </Button>
        </div>

        {generatingInsights && !aiInsights ? (
          <div className="py-8 flex justify-center">
            <Spinner label="Generating category-aware AI insights with Gemini..." />
          </div>
        ) : aiInsights?.ai_status === 'connected' ? (
          <div className="space-y-4">
            {/* Overall Opinion Paragraph */}
            {(aiInsights.overall_opinion || aiInsights.overall_summary?.overview) && (
              <div className="p-4 sm:p-5 rounded-xl bg-slate-50 dark:bg-[#131722] border border-slate-200 dark:border-white/[0.08] space-y-1.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-xs font-mono font-bold uppercase tracking-wider text-indigo-600 dark:text-[#A78BFA]">
                    Overall Assessment (AI-Generated)
                  </h3>
                  {aiInsights.generated_at && (
                    <span className="text-[11px] font-mono text-slate-400">
                      Generated {formatDate(aiInsights.generated_at)}
                    </span>
                  )}
                </div>
                <p className="text-xs sm:text-sm text-slate-800 dark:text-slate-100 leading-relaxed">
                  {safeText(aiInsights.overall_opinion || aiInsights.overall_summary?.overview)}
                </p>
              </div>
            )}

            {/* Positive / Negative / Neutral Sentence Cards */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="p-4 rounded-xl bg-emerald-50/70 dark:bg-emerald-950/25 border border-emerald-200 dark:border-emerald-800/50 space-y-2.5">
                <div className="flex items-center gap-1.5 text-xs font-mono font-bold uppercase tracking-wider text-emerald-700 dark:text-emerald-300">
                  <ThumbsUp className="w-3.5 h-3.5" aria-hidden="true" />
                  <span>Expected Strengths</span>
                </div>
                <ul className="space-y-2 text-xs sm:text-sm text-slate-700 dark:text-slate-200 leading-relaxed">
                  {(aiInsights.positive_insights || []).map((sentence, idx) => (
                    <li key={idx} className="flex items-start gap-2">
                      <span className="text-emerald-500 font-bold mt-0.5 shrink-0">•</span>
                      <span>{safeText(sentence)}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="p-4 rounded-xl bg-rose-50/70 dark:bg-rose-950/25 border border-rose-200 dark:border-rose-800/50 space-y-2.5">
                <div className="flex items-center gap-1.5 text-xs font-mono font-bold uppercase tracking-wider text-rose-700 dark:text-rose-300">
                  <ThumbsDown className="w-3.5 h-3.5" aria-hidden="true" />
                  <span>Potential Limitations</span>
                </div>
                <ul className="space-y-2 text-xs sm:text-sm text-slate-700 dark:text-slate-200 leading-relaxed">
                  {(aiInsights.negative_insights || []).map((sentence, idx) => (
                    <li key={idx} className="flex items-start gap-2">
                      <span className="text-rose-500 font-bold mt-0.5 shrink-0">•</span>
                      <span>{safeText(sentence)}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="p-4 rounded-xl bg-cyan-50/70 dark:bg-[#06B6D4]/10 border border-cyan-200 dark:border-[#06B6D4]/30 space-y-2.5">
                <div className="flex items-center gap-1.5 text-xs font-mono font-bold uppercase tracking-wider text-cyan-700 dark:text-[#06B6D4]">
                  <Info className="w-3.5 h-3.5" aria-hidden="true" />
                  <span>Buyer Considerations</span>
                </div>
                <ul className="space-y-2 text-xs sm:text-sm text-slate-700 dark:text-slate-200 leading-relaxed">
                  {(aiInsights.neutral_insights || []).map((sentence, idx) => (
                    <li key={idx} className="flex items-start gap-2">
                      <span className="text-cyan-500 font-bold mt-0.5 shrink-0">•</span>
                      <span>{safeText(sentence)}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>

            {/* Category-Specific AI Aspect Analysis */}
            {aiInsights.aspect_analyses?.length > 0 && (
              <div className="space-y-2.5">
                <h3 className="text-xs font-mono font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300">
                  Category Aspect Breakdown ({detectedCategory} — AI-Generated)
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                  {aiInsights.aspect_analyses.map((aspect) => (
                    <AspectCard key={aspect.key || aspect.name} aspect={aspect} showMentions={false} />
                  ))}
                </div>
              </div>
            )}

            {/* Structured Summary + Final Verdict */}
            <div className="p-4 sm:p-5 rounded-xl bg-slate-50 dark:bg-[#131722] border border-slate-200 dark:border-white/[0.08] space-y-3">
              <dl className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                {[
                  ['Product Strengths', aiInsights.overall_summary?.strengths],
                  ['Product Weaknesses', aiInsights.overall_summary?.weaknesses],
                  ['Performance', aiInsights.overall_summary?.performance],
                  ['Build Quality', aiInsights.overall_summary?.build_quality],
                  ['Value for Money', aiInsights.overall_summary?.value_for_money],
                ]
                  .filter(([, text]) => Boolean(safeText(text)))
                  .map(([label, text]) => (
                    <div
                      key={label}
                      className="p-3 rounded-lg bg-white dark:bg-[#0D1017] border border-slate-200/80 dark:border-white/[0.06]"
                    >
                      <dt className="text-[11px] font-mono font-bold uppercase text-slate-500 dark:text-slate-400">
                        {label}
                      </dt>
                      <dd className="text-xs text-slate-700 dark:text-slate-200 mt-1 leading-relaxed">
                        {safeText(text)}
                      </dd>
                    </div>
                  ))}
              </dl>

              {aiInsights.final_verdict && (
                <div className="pt-2 border-t border-slate-200/80 dark:border-white/[0.06]">
                  <h4 className="text-[11px] font-mono font-bold uppercase tracking-wider text-indigo-600 dark:text-[#A78BFA] mb-1">
                    AI Final Verdict
                  </h4>
                  <p className="text-xs sm:text-sm text-slate-800 dark:text-slate-200 leading-relaxed">
                    {safeText(aiInsights.final_verdict)}
                  </p>
                </div>
              )}
            </div>
          </div>
        ) : (
          <div className="p-6 rounded-xl bg-slate-50 dark:bg-[#131722] border border-dashed border-slate-300 dark:border-white/[0.12] text-center space-y-2.5">
            <Sparkles className="w-7 h-7 text-indigo-500 dark:text-[#06B6D4] mx-auto" aria-hidden="true" />
            <p className="text-xs sm:text-sm text-slate-700 dark:text-slate-300 max-w-xl mx-auto">
              {safeText(
                aiInsights?.notice,
                `Click "Generate AI Insights" to create category-aware, sentence-based Gemini insights specifically for ${product.title}.`
              )}
            </p>
            <p className="text-[11px] text-slate-500 dark:text-slate-400">
              Clearly labeled as AI-Generated Product Insights — kept strictly separate from genuine customer reviews.
            </p>
          </div>
        )}
      </section>

      {/* =====================================================================
          3. DEDICATED YOUTUBE VIDEO REVIEWS
      ===================================================================== */}
      <section className="oled-card" aria-labelledby="youtube-reviews-heading" style={{ display: 'grid', gap: '1.15rem' }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: '1rem' }}>
          <div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.45rem', alignItems: 'center', marginBlockEnd: '0.35rem' }}>
              <span className="badge badge--amber">
                <Youtube size={13} aria-hidden="true" />
                YouTube Creator Reviews
              </span>
              {videosData && <span className="badge badge--cyan">Status: {safeText(videosData.status).replace(/_/g, ' ')}</span>}
            </div>
            <h2 id="youtube-reviews-heading" style={{ fontSize: '1.35rem' }}>
              YouTube Video Reviews &amp; Transcript Insights
            </h2>
            <p className="text-muted" style={{ fontSize: '0.86rem' }}>
              Separate from verified store customer reviews: search results reflect YouTube Data API relevance and creator commentary.
            </p>
          </div>

          <Button variant="cyan" size="sm" loading={refreshingVideos} onClick={handleRefreshVideos}>
            <RefreshCw size={15} aria-hidden="true" />
            Refresh YouTube Reviews
          </Button>
        </div>

        {loadingVideos ? (
          <Spinner label="Loading YouTube review videos" />
        ) : (
          <>
            {videosData?.notice && (
              <div style={{ display: 'flex', gap: '0.55rem', alignItems: 'flex-start', padding: '0.75rem', borderRadius: 'var(--radius-md)', background: 'var(--bg-elevated)', border: '1px solid var(--border-subtle)' }}>
                <ShieldAlert size={16} color="#06b6d4" style={{ flexShrink: 0, marginTop: '0.15rem' }} aria-hidden="true" />
                <span className="text-muted" style={{ fontSize: '0.86rem' }}>{safeText(videosData.notice)}</span>
              </div>
            )}

            {!videosData || videosData.videos.length === 0 ? (
              <EmptyState
                icon={Youtube}
                title="No cached YouTube review videos yet"
                description={
                  videosData?.status === 'awaiting_api_configuration'
                    ? 'Set YOUTUBE_API_KEY in backend/.env to fetch real product review videos from YouTube.'
                    : 'Click Refresh YouTube Reviews when your YouTube API key is configured to fetch matching creator reviews.'
                }
              />
            ) : (
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(290px, 1fr))', gap: '1rem' }}>
                {videosData.videos.map((vid) => {
                  const safeWatchUrl = getSafeExternalUrl(vid.video_url);
                  const safeThumbUrl = getSafeExternalUrl(vid.thumbnail_url);
                  const viewsText = formatCompactViews(vid.view_count);
                  const txState = transcriptFeedback[vid.id];
                  const txAnalysis = vid.transcript_analysis;

                  return (
                    <article
                      key={vid.id}
                      className="oled-card"
                      style={{ padding: '0.95rem', display: 'grid', gap: '0.75rem', alignContent: 'space-between' }}
                    >
                      {safeThumbUrl && (
                        <img
                          src={safeThumbUrl}
                          alt={`YouTube review thumbnail: ${safeText(vid.title)}`}
                          loading="lazy"
                          style={{
                            inlineSize: '100%',
                            aspectRatio: '16 / 9',
                            objectFit: 'cover',
                            borderRadius: 'var(--radius-md)',
                          }}
                        />
                      )}

                      <header style={{ display: 'grid', gap: '0.35rem' }}>
                        <h3 style={{ fontSize: '1rem', lineHeight: 1.35 }}>{safeText(vid.title)}</h3>
                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.4rem', alignItems: 'center' }}>
                          <span className="badge">{safeText(vid.channel_name)}</span>
                          {vid.published_at && (
                            <span className="text-dim mono" style={{ fontSize: '0.75rem' }}>
                              {formatDate(vid.published_at)}
                            </span>
                          )}
                          {viewsText && (
                            <span className="text-dim mono" style={{ fontSize: '0.75rem', display: 'inline-flex', alignItems: 'center', gap: '0.25rem' }}>
                              <Eye size={12} aria-hidden="true" />
                              {viewsText}
                            </span>
                          )}
                        </div>
                      </header>

                      <div>
                        {vid.description && (
                          <p className="text-muted" style={{ fontSize: '0.84rem', lineHeight: 1.45 }}>
                            {vid.description.length > 155 ? `${vid.description.slice(0, 155)}...` : vid.description}
                          </p>
                        )}

                        {txAnalysis && (
                          <div style={{ marginBlockStart: '0.6rem', padding: '0.7rem', borderRadius: 'var(--radius-md)', background: 'var(--bg-elevated)', border: '1px solid var(--border-mint)', display: 'grid', gap: '0.35rem' }}>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                              <Sparkles size={13} color="#10b981" aria-hidden="true" />
                              <strong className="text-mint" style={{ fontSize: '0.82rem' }}>Transcript Summary</strong>
                            </div>
                            <p style={{ fontSize: '0.82rem' }}>{safeText(txAnalysis.final_opinion)}</p>
                            <p className="text-dim" style={{ fontSize: '0.74rem' }}>{safeText(txAnalysis.disclaimer)}</p>
                          </div>
                        )}

                        {!txAnalysis && txState?.status === 'transcript_unavailable' && (
                          <p className="text-amber" style={{ fontSize: '0.8rem', marginBlockStart: '0.5rem' }}>
                            {safeText(txState.message)}
                          </p>
                        )}
                      </div>

                      <footer style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
                        {safeWatchUrl && (
                          <a href={safeWatchUrl} target="_blank" rel="noopener noreferrer" className="btn btn--primary btn--sm">
                            Watch on YouTube
                            <ExternalLink size={13} aria-hidden="true" />
                          </a>
                        )}
                        <Button
                          size="sm"
                          variant="cyan"
                          loading={transcriptBusyId === vid.id}
                          onClick={() => handleCheckTranscript(vid.id)}
                        >
                          <FileText size={13} aria-hidden="true" />
                          {txAnalysis ? 'View Transcript Analysis' : 'Analyze Transcript'}
                        </Button>
                      </footer>
                    </article>
                  );
                })}
              </div>
            )}
          </>
        )}
      </section>
    </div>
  );
}
