import { useCallback, useEffect, useId, useState } from 'react';
import {
  AlertTriangle,
  Bot,
  Calendar,
  CheckCircle2,
  ExternalLink,
  Eye,
  FileText,
  MessageSquareText,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  Star,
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
  refreshProductVideos,
} from '../services/api';
import { formatDate, getSafeExternalUrl } from '../utils/formatters';

function getSentimentBadgeClass(label) {
  const norm = (label || '').toLowerCase();
  if (norm === 'positive') return 'badge--mint';
  if (norm === 'negative') return 'badge--danger';
  if (norm === 'mixed') return 'badge--amber';
  if (norm === 'neutral') return 'badge--cyan';
  return '';
}

function formatCompactViews(views) {
  if (views === null || views === undefined || Number.isNaN(Number(views))) return null;
  return `${new Intl.NumberFormat('en-IN', { notation: 'compact', maximumFractionDigits: 1 }).format(Number(views))} views`;
}

export default function ReviewIntelligenceSection({ product }) {
  const filterSelectId = useId();
  const sortSelectId = useId();
  const { addToast } = useToast();

  const [intel, setIntel] = useState(null);
  const [reviewsPage, setReviewsPage] = useState(null);
  const [videosData, setVideosData] = useState(null);

  const [sentimentFilter, setSentimentFilter] = useState('all');
  const [sortBy, setSortBy] = useState('date_desc');
  const [page, setPage] = useState(1);

  const [loadingIntel, setLoadingIntel] = useState(true);
  const [loadingReviews, setLoadingReviews] = useState(true);
  const [loadingVideos, setLoadingVideos] = useState(true);
  const [analyzingReviews, setAnalyzingReviews] = useState(false);
  const [refreshingVideos, setRefreshingVideos] = useState(false);
  const [transcriptBusyId, setTranscriptBusyId] = useState(null);
  const [transcriptFeedback, setTranscriptFeedback] = useState({});

  const loadIntelligenceAndVideos = useCallback(async () => {
    setLoadingIntel(true);
    setLoadingVideos(true);
    try {
      const [intelRes, vidRes] = await Promise.all([
        fetchReviewIntelligence(product.id).catch(() => null),
        fetchProductVideos(product.id, { page: 1, page_size: 6 }).catch(() => null),
      ]);
      setIntel(intelRes);
      setVideosData(vidRes);
    } finally {
      setLoadingIntel(false);
      setLoadingVideos(false);
    }
  }, [product.id]);

  const loadReviews = useCallback(async () => {
    setLoadingReviews(true);
    try {
      const data = await fetchProductReviews(product.id, {
        sentiment: sentimentFilter,
        sort_by: sortBy,
        page,
        page_size: 5,
      });
      setReviewsPage(data);
    } catch {
      setReviewsPage(null);
    } finally {
      setLoadingReviews(false);
    }
  }, [product.id, sentimentFilter, sortBy, page]);

  useEffect(() => {
    loadIntelligenceAndVideos();
  }, [loadIntelligenceAndVideos]);

  useEffect(() => {
    loadReviews();
  }, [loadReviews]);

  async function handleAnalyzeReviews() {
    setAnalyzingReviews(true);
    try {
      const res = await analyzeProductReviews(product.id, { force: true, preferred_provider: 'gemini' });
      setIntel(res);
      await loadReviews();
      addToast(
        res.cached
          ? 'Reviews unchanged — loaded cached review intelligence.'
          : `Analyzed ${res.total_reviews_analyzed} customer review(s) with Gemini AI.`,
        'mint'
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

  const chartData = intel
    ? [
        { name: 'Positive', count: intel.positive_count, fill: '#00ffa3' },
        { name: 'Neutral', count: intel.neutral_count, fill: '#00e5ff' },
        { name: 'Mixed', count: intel.mixed_count, fill: '#ffb020' },
        { name: 'Negative', count: intel.negative_count, fill: '#ff4d6d' },
        { name: 'Unknown', count: intel.unknown_count, fill: '#7f8ca0' },
      ]
    : [];

  return (
    <div style={{ display: 'grid', gap: '1.75rem' }}>
      {/* PART B–D & H: CUSTOMER REVIEW INTELLIGENCE */}
      <section className="oled-card oled-card--cyan" aria-labelledby="review-intel-heading" style={{ display: 'grid', gap: '1.25rem' }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: '1rem' }}>
          <div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.45rem', alignItems: 'center', marginBlockEnd: '0.35rem' }}>
              <span className="badge badge--cyan">
                <MessageSquareText size={13} aria-hidden="true" />
                Customer Review Intelligence
              </span>
              {intel && (
                <span className={`badge ${getSentimentBadgeClass(intel.overall_sentiment)}`}>
                  Overall: {intel.overall_sentiment}
                </span>
              )}
              {intel?.cached && <span className="badge">Cached Result</span>}
            </div>
            <h2 id="review-intel-heading" style={{ fontSize: '1.35rem' }}>
              Customer Sentiment & AI Theme Extraction
            </h2>
            <p className="text-muted" style={{ fontSize: '0.86rem' }}>
              Counts and percentages are computed deterministically from stored reviews; qualitative themes note AI or text extraction provenance.
            </p>
          </div>

          <Button variant="primary" size="sm" loading={analyzingReviews} onClick={handleAnalyzeReviews}>
            <Bot size={15} aria-hidden="true" />
            Analyze Reviews
          </Button>
        </div>

        {loadingIntel ? (
          <Spinner label="Loading customer review intelligence" />
        ) : !intel || intel.total_reviews_analyzed === 0 ? (
          <EmptyState
            icon={MessageSquareText}
            title="No customer reviews analyzed yet"
            description="Run Gemini AI customer sentiment analysis to extract themes, pros/cons, and aspect feedback."
            actionLabel="Analyze Reviews with Gemini AI"
            onAction={handleAnalyzeReviews}
          />
        ) : (
          <div style={{ display: 'grid', gap: '1.25rem' }}>
            {/* Top Deterministic Metrics Strip */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: '0.75rem' }}>
              <div className="oled-card" style={{ padding: '0.8rem' }}>
                <div className="text-dim mono" style={{ fontSize: '0.72rem' }}>REVIEWS ANALYZED</div>
                <strong className="mono" style={{ fontSize: '1.35rem' }}>{intel.total_reviews_analyzed}</strong>
              </div>
              <div className="oled-card" style={{ padding: '0.8rem' }}>
                <div className="text-dim mono" style={{ fontSize: '0.72rem' }}>POSITIVE</div>
                <strong className="mono text-mint" style={{ fontSize: '1.35rem' }}>
                  {intel.positive_sentiment_percentage}%
                </strong>
                <div className="text-dim" style={{ fontSize: '0.76rem' }}>{intel.positive_count} review(s)</div>
              </div>
              <div className="oled-card" style={{ padding: '0.8rem' }}>
                <div className="text-dim mono" style={{ fontSize: '0.72rem' }}>NEGATIVE</div>
                <strong className="mono" style={{ fontSize: '1.35rem', color: 'var(--color-danger)' }}>
                  {intel.negative_sentiment_percentage}%
                </strong>
                <div className="text-dim" style={{ fontSize: '0.76rem' }}>{intel.negative_count} review(s)</div>
              </div>
              <div className="oled-card" style={{ padding: '0.8rem' }}>
                <div className="text-dim mono" style={{ fontSize: '0.72rem' }}>NEUTRAL</div>
                <strong className="mono text-cyan" style={{ fontSize: '1.35rem' }}>
                  {intel.neutral_sentiment_percentage}%
                </strong>
                <div className="text-dim" style={{ fontSize: '0.76rem' }}>
                  {intel.neutral_count} neutral{intel.mixed_count > 0 ? ` • ${intel.mixed_count} mixed` : ''}
                </div>
              </div>
            </div>

            {/* Sentiment Chart + Themes */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '1rem', alignItems: 'start' }}>
              <figure className="oled-card" style={{ margin: 0, padding: '1rem', display: 'grid', gap: '0.6rem' }}>
                <figcaption className="text-muted" style={{ fontSize: '0.84rem', fontWeight: 600 }}>
                  Sentiment Distribution Across {intel.total_reviews_analyzed} Review(s)
                </figcaption>
                <div style={{ inlineSize: '100%', blockSize: '210px' }}>
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chartData} margin={{ top: 8, right: 12, left: -14, bottom: 0 }}>
                      <CartesianGrid stroke="rgba(255,255,255,0.08)" strokeDasharray="3 3" />
                      <XAxis dataKey="name" stroke="#8b9ab0" fontSize={12} />
                      <YAxis allowDecimals={false} stroke="#8b9ab0" fontSize={12} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#0e121a',
                          border: '1px solid rgba(0,229,255,0.45)',
                          borderRadius: '0.6rem',
                          color: '#f4f7fb',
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

              <div style={{ display: 'grid', gap: '0.85rem' }}>
                <div className="oled-card" style={{ padding: '0.9rem' }}>
                  <strong className="text-mint" style={{ fontSize: '0.9rem' }}>Positive Feedback Themes</strong>
                  {intel.main_positive_themes?.length > 0 ? (
                    <ul style={{ marginBlockStart: '0.4rem', display: 'grid', gap: '0.25rem', fontSize: '0.86rem' }}>
                      {intel.main_positive_themes.map((item, i) => <li key={i}>• {item}</li>)}
                    </ul>
                  ) : (
                    <p className="text-dim" style={{ fontSize: '0.84rem', marginBlockStart: '0.35rem' }}>
                      No clear positive themes identified yet.
                    </p>
                  )}
                </div>

                <div className="oled-card" style={{ padding: '0.9rem' }}>
                  <strong className="text-amber" style={{ fontSize: '0.9rem' }}>Negative Themes & Common Complaints</strong>
                  {intel.common_complaints?.length > 0 || intel.main_negative_themes?.length > 0 ? (
                    <ul style={{ marginBlockStart: '0.4rem', display: 'grid', gap: '0.25rem', fontSize: '0.86rem' }}>
                      {(intel.common_complaints?.length ? intel.common_complaints : intel.main_negative_themes).map((item, i) => (
                        <li key={i}>• {item}</li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-dim" style={{ fontSize: '0.84rem', marginBlockStart: '0.35rem' }}>
                      No recurring customer complaints found in current reviews.
                    </p>
                  )}
                </div>
              </div>
            </div>

            {/* Aspect-Level Feedback Grid */}
            <div className="oled-card" style={{ padding: '1rem', display: 'grid', gap: '0.75rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem' }}>
                <h3 style={{ fontSize: '1.05rem' }}>Product Quality & Aspect Observations</h3>
                <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap' }}>
                  <span className="badge badge--cyan">
                    Themes: {intel.theme_extraction_source === 'ai_interpreted' ? `AI (${intel.ai_provider_used})` : intel.theme_extraction_source.replace(/_/g, ' ')}
                  </span>
                  {intel.analysis_timestamp && (
                    <span className="badge">Analyzed {formatDate(intel.analysis_timestamp)}</span>
                  )}
                </div>
              </div>

              <dl style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '0.75rem', margin: 0 }}>
                {[
                  ['Durability', intel.aspect_feedback?.durability],
                  ['Performance', intel.aspect_feedback?.performance],
                  ['Battery', intel.aspect_feedback?.battery],
                  ['Build Quality', intel.aspect_feedback?.build_quality],
                  ['Value for Money', intel.aspect_feedback?.value_for_money],
                  ['Reliability', intel.aspect_feedback?.reliability],
                ].map(([label, text]) => (
                  <div key={label} style={{ padding: '0.75rem', borderRadius: 'var(--radius-md)', background: 'var(--bg-elevated)', border: '1px solid var(--border-subtle)' }}>
                    <dt className="mono text-dim" style={{ fontSize: '0.74rem', textTransform: 'uppercase' }}>{label}</dt>
                    <dd style={{ margin: '0.25rem 0 0', fontSize: '0.86rem' }}>{text || 'Not mentioned in available reviews.'}</dd>
                  </div>
                ))}
              </dl>

              {intel.important_limitations?.length > 0 && (
                <div style={{ display: 'flex', gap: '0.55rem', alignItems: 'flex-start', padding: '0.7rem', borderRadius: 'var(--radius-md)', background: 'rgba(255, 176, 32, 0.08)', border: '1px solid rgba(255, 176, 32, 0.25)' }}>
                  <AlertTriangle size={16} color="#ffb020" style={{ flexShrink: 0, marginTop: '0.15rem' }} aria-hidden="true" />
                  <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                    <strong>Limitations & Scope:</strong> {intel.important_limitations.join(' ')}
                  </div>
                </div>
              )}
            </div>

            {/* Filterable, Sortable Customer Reviews List */}
            <div style={{ display: 'grid', gap: '0.9rem' }}>
              <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'flex-end', gap: '0.75rem' }}>
                <h3 style={{ fontSize: '1.1rem' }}>Stored Customer Reviews</h3>

                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.75rem' }}>
                  <div className="field-group" style={{ minInlineSize: '165px' }}>
                    <label htmlFor={filterSelectId} className="field-label" style={{ fontSize: '0.76rem' }}>
                      Filter by Sentiment
                    </label>
                    <select
                      id={filterSelectId}
                      className="input"
                      value={sentimentFilter}
                      onChange={(e) => {
                        setSentimentFilter(e.target.value);
                        setPage(1);
                      }}
                    >
                      <option value="all">All Sentiments</option>
                      <option value="Positive">Positive</option>
                      <option value="Negative">Negative</option>
                      <option value="Neutral">Neutral</option>
                      <option value="Mixed">Mixed</option>
                      <option value="Unknown">Unknown</option>
                    </select>
                  </div>

                  <div className="field-group" style={{ minInlineSize: '175px' }}>
                    <label htmlFor={sortSelectId} className="field-label" style={{ fontSize: '0.76rem' }}>
                      Sort Reviews
                    </label>
                    <select
                      id={sortSelectId}
                      className="input"
                      value={sortBy}
                      onChange={(e) => {
                        setSortBy(e.target.value);
                        setPage(1);
                      }}
                    >
                      <option value="date_desc">Newest First</option>
                      <option value="date_asc">Oldest First</option>
                      <option value="rating_desc">Highest Rating</option>
                      <option value="rating_asc">Lowest Rating</option>
                    </select>
                  </div>
                </div>
              </div>

              {loadingReviews ? (
                <Spinner label="Loading customer reviews" />
              ) : !reviewsPage || reviewsPage.items.length === 0 ? (
                <p className="text-muted">No reviews match the selected filter.</p>
              ) : (
                <div style={{ display: 'grid', gap: '0.75rem' }}>
                  {reviewsPage.items.map((rev) => {
                    const safeUrl = getSafeExternalUrl(rev.source_url);
                    return (
                      <article key={rev.id} className="oled-card" style={{ display: 'grid', gap: '0.55rem', padding: '1rem 1.2rem' }}>
                        <header style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', gap: '0.5rem', alignItems: 'center' }}>
                          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.45rem', alignItems: 'center' }}>
                            <strong>{rev.author_name || 'Reviewer undisclosed by source'}</strong>
                            <span className={`badge ${getSentimentBadgeClass(rev.sentiment_label)}`}>
                              {rev.sentiment_label}
                            </span>
                            {rev.rating !== null && rev.rating !== undefined && (
                              <span className="badge badge--amber">
                                <Star size={12} fill="#ffb020" color="#ffb020" aria-hidden="true" />
                                {rev.rating.toFixed(1)}
                              </span>
                            )}
                            {rev.is_verified_purchase === true && (
                              <span className="badge badge--mint">
                                <CheckCircle2 size={12} aria-hidden="true" />
                                Verified Purchase
                              </span>
                            )}
                            <span className="badge">{rev.store_name || rev.source_provider}</span>
                          </div>
                          <span className="text-dim mono" style={{ fontSize: '0.76rem', display: 'inline-flex', alignItems: 'center', gap: '0.3rem' }}>
                            <Calendar size={12} aria-hidden="true" />
                            {formatDate(rev.published_at || rev.collected_at)}
                          </span>
                        </header>

                        <div>
                          {rev.title && <h4 style={{ fontSize: '0.98rem', marginBlockEnd: '0.25rem' }}>{rev.title}</h4>}
                          <p className="text-muted" style={{ fontSize: '0.9rem', lineHeight: 1.55 }}>{rev.content}</p>
                        </div>

                        {safeUrl && (
                          <footer>
                            <a href={safeUrl} target="_blank" rel="noopener noreferrer" className="btn btn--sm">
                              View Source Review
                              <ExternalLink size={13} aria-hidden="true" />
                            </a>
                          </footer>
                        )}
                      </article>
                    );
                  })}

                  {reviewsPage.total_pages > 1 && (
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem' }}>
                      <span className="text-dim mono" style={{ fontSize: '0.82rem' }}>
                        Page {reviewsPage.page} of {reviewsPage.total_pages} ({reviewsPage.total} total)
                      </span>
                      <div style={{ display: 'flex', gap: '0.5rem' }}>
                        <Button size="sm" disabled={page <= 1} onClick={() => setPage((p) => Math.max(1, p - 1))}>
                          Previous
                        </Button>
                        <Button size="sm" disabled={page >= reviewsPage.total_pages} onClick={() => setPage((p) => p + 1)}>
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

      {/* PART E–H: DEDICATED YOUTUBE VIDEO REVIEWS */}
      <section className="oled-card" aria-labelledby="youtube-reviews-heading" style={{ display: 'grid', gap: '1.15rem' }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: '1rem' }}>
          <div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.45rem', alignItems: 'center', marginBlockEnd: '0.35rem' }}>
              <span className="badge badge--amber">
                <Youtube size={13} aria-hidden="true" />
                YouTube Creator Reviews
              </span>
              {videosData && <span className="badge badge--cyan">Status: {videosData.status.replace(/_/g, ' ')}</span>}
            </div>
            <h2 id="youtube-reviews-heading" style={{ fontSize: '1.35rem' }}>
              YouTube Video Reviews & Transcript Insights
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
                <ShieldAlert size={16} color="#00e5ff" style={{ flexShrink: 0, marginTop: '0.15rem' }} aria-hidden="true" />
                <span className="text-muted" style={{ fontSize: '0.86rem' }}>{videosData.notice}</span>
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
                          alt={`YouTube review thumbnail: ${vid.title}`}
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
                        <h3 style={{ fontSize: '1rem', lineHeight: 1.35 }}>{vid.title}</h3>
                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.4rem', alignItems: 'center' }}>
                          <span className="badge">{vid.channel_name}</span>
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
                              <Sparkles size={13} color="#00ffa3" aria-hidden="true" />
                              <strong className="text-mint" style={{ fontSize: '0.82rem' }}>Transcript Summary</strong>
                            </div>
                            <p style={{ fontSize: '0.82rem' }}>{txAnalysis.final_opinion}</p>
                            <p className="text-dim" style={{ fontSize: '0.74rem' }}>{txAnalysis.disclaimer}</p>
                          </div>
                        )}

                        {!txAnalysis && txState?.status === 'transcript_unavailable' && (
                          <p className="text-amber" style={{ fontSize: '0.8rem', marginBlockStart: '0.5rem' }}>
                            {txState.message}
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
