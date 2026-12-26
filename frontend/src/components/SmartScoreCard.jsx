import { AlertTriangle, CheckCircle2, Clock, ShieldAlert, TrendingDown, TrendingUp } from 'lucide-react';
import { formatDate, formatPrice } from '../utils/formatters';

function getScoreStrokeColor(score) {
  if (score >= 75) return '#00ffa3';
  if (score >= 60) return '#00e5ff';
  if (score >= 40) return '#ffb020';
  return '#ff4d6d';
}

export function SmartScoreGauge({ smartScore }) {
  if (!smartScore) return null;

  const score = Math.max(0, Math.min(100, smartScore.total_score || 0));
  const strokeColor = getScoreStrokeColor(score);
  const radius = 50;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (score / 100) * circumference;

  return (
    <section className="oled-card oled-card--mint" aria-labelledby="smart-score-heading" style={{ display: 'grid', gap: '1.15rem' }}>
      <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: '0.75rem' }}>
        <div>
          <span className="badge badge--mint" style={{ marginBlockEnd: '0.4rem' }}>
            Deterministic 0–100 Algorithm
          </span>
          <h2 id="smart-score-heading" style={{ fontSize: '1.3rem' }}>
            Smart Shopping Score
          </h2>
        </div>
        <div style={{ display: 'flex', gap: '0.45rem', flexWrap: 'wrap' }}>
          <span className="badge badge--cyan">Confidence: {smartScore.confidence}</span>
          <span className="badge">Coverage: {smartScore.data_coverage_percent}%</span>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'auto 1fr', gap: '1.35rem', alignItems: 'center' }} className="score-layout">
        {/* Circular SVG Score Ring */}
        <div style={{ display: 'grid', placeItems: 'center', gap: '0.5rem' }}>
          <div style={{ position: 'relative', inlineSize: '132px', blockSize: '132px', display: 'grid', placeItems: 'center' }}>
            <svg width="132" height="132" viewBox="0 0 120 120" role="img" aria-label={`Smart Shopping Score ${score} out of 100 (${smartScore.grade})`}>
              <circle cx="60" cy="60" r={radius} fill="none" stroke="rgba(255,255,255,0.09)" strokeWidth="10" />
              <circle
                cx="60"
                cy="60"
                r={radius}
                fill="none"
                stroke={strokeColor}
                strokeWidth="10"
                strokeLinecap="round"
                strokeDasharray={circumference}
                strokeDashoffset={offset}
                transform="rotate(-90 60 60)"
              />
            </svg>
            <div style={{ position: 'absolute', textAlign: 'center' }}>
              <div className="mono" style={{ fontSize: '1.75rem', fontWeight: 700, color: strokeColor }}>
                {Math.round(score)}
              </div>
              <div className="text-dim mono" style={{ fontSize: '0.72rem' }}>/ 100</div>
            </div>
          </div>
          <span className="badge badge--mint">{smartScore.grade}</span>
        </div>

        {/* 5 Weighted Component Bars */}
        <div style={{ display: 'grid', gap: '0.75rem' }}>
          {smartScore.components.map((comp) => {
            const pct = comp.max_score > 0 ? Math.min(100, (comp.score / comp.max_score) * 100) : 0;
            return (
              <div key={comp.name} style={{ display: 'grid', gap: '0.25rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.86rem' }}>
                  <strong>{comp.name}</strong>
                  <span className="mono" style={{ color: comp.data_available ? 'var(--color-mint)' : 'var(--text-muted)' }}>
                    {comp.score} / {comp.max_score}
                  </span>
                </div>
                <div
                  style={{
                    blockSize: '0.45rem',
                    borderRadius: 'var(--radius-pill)',
                    background: 'rgba(255,255,255,0.08)',
                    overflow: 'hidden',
                  }}
                >
                  <div
                    style={{
                      inlineSize: `${pct}%`,
                      blockSize: '100%',
                      background: comp.data_available ? 'linear-gradient(90deg, #00e5ff, #00ffa3)' : '#475569',
                    }}
                  />
                </div>
                <span className="text-dim" style={{ fontSize: '0.78rem' }}>
                  {comp.explanation}
                </span>
              </div>
            );
          })}
        </div>
      </div>

      {(smartScore.strengths?.length > 0 || smartScore.weaknesses?.length > 0) && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '0.85rem' }}>
          <div className="oled-card" style={{ padding: '0.85rem' }}>
            <strong className="text-mint" style={{ fontSize: '0.9rem' }}>Advantages</strong>
            <ul style={{ marginBlockStart: '0.35rem', display: 'grid', gap: '0.25rem', fontSize: '0.84rem' }}>
              {smartScore.strengths.map((s, i) => <li key={i}>• {s}</li>)}
            </ul>
          </div>
          <div className="oled-card" style={{ padding: '0.85rem' }}>
            <strong className="text-amber" style={{ fontSize: '0.9rem' }}>Disadvantages & Gaps</strong>
            <ul style={{ marginBlockStart: '0.35rem', display: 'grid', gap: '0.25rem', fontSize: '0.84rem' }}>
              {smartScore.weaknesses.map((w, i) => <li key={i}>• {w}</li>)}
            </ul>
          </div>
        </div>
      )}

      <style>{`
        @media (max-width: 640px) {
          .score-layout {
            grid-template-columns: 1fr !important;
          }
        }
      `}</style>
    </section>
  );
}

export function BuyAdviceCard({ advice }) {
  if (!advice) return null;

  const badgeStyle =
    advice.recommendation === 'BUY NOW'
      ? { cardClass: 'oled-card--mint', badgeClass: 'badge--mint', Icon: CheckCircle2 }
      : advice.recommendation === 'GOOD DEAL'
      ? { cardClass: 'oled-card--cyan', badgeClass: 'badge--cyan', Icon: TrendingDown }
      : advice.recommendation === 'WAIT'
      ? { cardClass: 'oled-card--amber', badgeClass: 'badge--amber', Icon: Clock }
      : { cardClass: '', badgeClass: 'badge--danger', Icon: ShieldAlert };

  const { cardClass, badgeClass, Icon } = badgeStyle;

  return (
    <section className={`oled-card ${cardClass}`} aria-labelledby="buy-advice-heading" style={{ display: 'grid', gap: '1rem' }}>
      <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: '0.75rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', flexWrap: 'wrap' }}>
          <span className={`badge ${badgeClass}`} style={{ fontSize: '0.88rem', padding: '0.35rem 0.85rem' }}>
            <Icon size={15} aria-hidden="true" />
            {advice.recommendation}
          </span>
          <h2 id="buy-advice-heading" style={{ fontSize: '1.25rem' }}>
            Buy Now or Wait Advisor
          </h2>
        </div>
        <span className="badge badge--cyan">Confidence: {advice.data_confidence}</span>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: '0.75rem' }}>
        <div className="oled-card" style={{ padding: '0.75rem' }}>
          <div className="text-dim mono" style={{ fontSize: '0.72rem' }}>CURRENT LOWEST</div>
          <strong className="mono text-mint">{formatPrice(advice.current_price, advice.currency)}</strong>
        </div>
        <div className="oled-card" style={{ padding: '0.75rem' }}>
          <div className="text-dim mono" style={{ fontSize: '0.72rem' }}>HISTORICAL AVG</div>
          <strong className="mono text-cyan">{formatPrice(advice.historical_average, advice.currency)}</strong>
        </div>
        <div className="oled-card" style={{ padding: '0.75rem' }}>
          <div className="text-dim mono" style={{ fontSize: '0.72rem' }}>LOWEST RECORDED</div>
          <strong className="mono">{formatPrice(advice.lowest_recorded_price, advice.currency)}</strong>
          {advice.lowest_recorded_date && (
            <div className="text-dim" style={{ fontSize: '0.74rem' }}>on {formatDate(advice.lowest_recorded_date)}</div>
          )}
        </div>
        <div className="oled-card" style={{ padding: '0.75rem' }}>
          <div className="text-dim mono" style={{ fontSize: '0.72rem' }}>VS AVERAGE</div>
          <strong
            className="mono"
            style={{
              color:
                advice.percentage_diff_from_average === null
                  ? 'var(--text-muted)'
                  : advice.percentage_diff_from_average <= 0
                  ? 'var(--color-mint)'
                  : 'var(--color-amber)',
            }}
          >
            {advice.percentage_diff_from_average !== null
              ? `${advice.percentage_diff_from_average > 0 ? '+' : ''}${advice.percentage_diff_from_average}%`
              : 'N/A'}
          </strong>
        </div>
      </div>

      {advice.ai_summary && (
        <p style={{ padding: '0.75rem', borderRadius: 'var(--radius-md)', background: 'var(--bg-elevated)', border: '1px solid var(--border-subtle)' }}>
          {advice.ai_summary}
        </p>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(230px, 1fr))', gap: '0.85rem' }}>
        <div style={{ display: 'grid', gap: '0.3rem', alignContent: 'start' }}>
          <strong className="text-mint" style={{ fontSize: '0.88rem' }}>Supporting Reasons</strong>
          <ul style={{ display: 'grid', gap: '0.25rem', fontSize: '0.86rem', color: 'var(--text-secondary)' }}>
            {advice.supporting_reasons.map((r, idx) => <li key={idx}>• {r}</li>)}
          </ul>
        </div>
        <div style={{ display: 'grid', gap: '0.3rem', alignContent: 'start' }}>
          <strong className="text-amber" style={{ fontSize: '0.88rem', display: 'inline-flex', alignItems: 'center', gap: '0.35rem' }}>
            <AlertTriangle size={14} aria-hidden="true" />
            Risks & Uncertainty
          </strong>
          <ul style={{ display: 'grid', gap: '0.25rem', fontSize: '0.86rem', color: 'var(--text-secondary)' }}>
            {advice.potential_risks.map((r, idx) => <li key={idx}>• {r}</li>)}
          </ul>
        </div>
      </div>

      <div className="text-dim mono" style={{ fontSize: '0.76rem' }}>
        Last updated: {formatDate(advice.last_updated_at)}
        {advice.contains_reference_seed_data && ' • Includes development reference history'}
      </div>
    </section>
  );
}

export function PriceTrendBadge({ trend }) {
  if (!trend) return null;
  const isDown = trend.includes('Decreasing');
  const isUp = trend.includes('Increasing');
  const cls = isDown ? 'badge--mint' : isUp ? 'badge--amber' : trend === 'Stable' ? 'badge--cyan' : '';
  return (
    <span className={`badge ${cls}`}>
      {isDown && <TrendingDown size={13} aria-hidden="true" />}
      {isUp && <TrendingUp size={13} aria-hidden="true" />}
      Trend: {trend}
    </span>
  );
}
