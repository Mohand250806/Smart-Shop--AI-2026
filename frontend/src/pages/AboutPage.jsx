import { useEffect, useState } from 'react';
import { Cpu, Database, Layers, Server, ShieldCheck } from 'lucide-react';
import { useDocumentTitle } from '../hooks/useDocumentTitle';
import { fetchSystemHealth } from '../services/api';

const ROADMAP = [
  { phase: 'Phase 1', title: 'Project Architecture & Environment Setup', status: 'Complete' },
  { phase: 'Phase 2', title: '14-Table PostgreSQL 18 Schema, Alembic & Auth API', status: 'Complete' },
  { phase: 'Phase 3', title: 'React + Vite Cyber Neon OLED UI (11 Core Pages)', status: 'Complete' },
  { phase: 'Phase 4', title: 'NL Universal Search & Product Provider Adapters (SerpApi / RapidAPI)', status: 'Complete' },
  { phase: 'Phase 5', title: 'Groq Primary + Google Gemini Fallback AI Integration', status: 'Complete' },
  { phase: 'Phase 6', title: 'Full-Page AI Shopping Chatbot & Recommendation Engine', status: 'Complete' },
  { phase: 'Phase 7', title: 'Price Intelligence, Buy Now/Wait Advisor & Smart Shopping Score', status: 'Complete' },
  { phase: 'Phase 8', title: 'AI Review Sentiment Intelligence & YouTube Review Integration', status: 'Complete' },
  { phase: 'Phase 9', title: 'Persistent Wishlist, Price Alerts, Notifications & Smart Offers Hub', status: 'Complete' },
  { phase: 'Phase 10', title: 'Security Hardening, Comprehensive Test Suite & Full Documentation', status: 'Complete' },
];

export default function AboutPage() {
  useDocumentTitle('Project Architecture');
  const [health, setHealth] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    fetchSystemHealth()
      .then(setHealth)
      .catch((err) => setError(err.message));
  }, []);

  return (
    <div className="container" style={{ paddingBlock: '2rem', display: 'grid', gap: '2rem' }}>
      <header>
        <span className="badge badge--mint" style={{ marginBlockEnd: '0.5rem' }}>
          Final-Year BCA AI & ML Architecture
        </span>
        <h1>SMART SHOP System Architecture</h1>
        <p className="text-muted" style={{ maxInlineSize: '68ch' }}>
          A modular, production-oriented shopping intelligence platform combining React + Vite,
          FastAPI, PostgreSQL 18, Groq, Google Gemini (`google-genai`), and YouTube Data API.
        </p>
      </header>

      {/* Live Diagnostics Card */}
      <section className="oled-card oled-card--cyan" style={{ display: 'grid', gap: '1rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
          <Server size={20} color="#00e5ff" aria-hidden="true" />
          <h2>Live Backend Telemetry (`/api/v1/health`)</h2>
        </div>

        {error && <p className="text-amber">Backend unreachable: {error}</p>}

        {health && (
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))',
              gap: '0.85rem',
            }}
          >
            <div className="oled-card">
              <div className="text-dim mono" style={{ fontSize: '0.76rem' }}>POSTGRESQL 18</div>
              <strong className={health.database?.connected ? 'text-mint' : 'text-amber'}>
                {health.database?.connected ? health.database.engine : 'Awaiting backend/.env'}
              </strong>
            </div>
            <div className="oled-card">
              <div className="text-dim mono" style={{ fontSize: '0.76rem' }}>AI ORCHESTRATION</div>
              <strong>
                {health.integrations?.ai_provider?.toUpperCase()} (
                {health.integrations?.groq_configured ? 'Groq Ready' : 'Groq Key Unset'} /{' '}
                {health.integrations?.gemini_configured ? 'Gemini Ready' : 'Gemini Key Unset'})
              </strong>
            </div>
            <div className="oled-card">
              <div className="text-dim mono" style={{ fontSize: '0.76rem' }}>PRODUCT PROVIDER</div>
              <strong>
                {health.integrations?.product_provider} (
                {health.integrations?.product_api_configured ? 'API Key Set' : 'Database Mode'})
              </strong>
            </div>
            <div className="oled-card">
              <div className="text-dim mono" style={{ fontSize: '0.76rem' }}>YOUTUBE REVIEWS</div>
              <strong>
                {health.integrations?.youtube_configured ? 'API Key Configured' : 'Awaiting Key'}
              </strong>
            </div>
          </div>
        )}
      </section>

      {/* Architecture Layers */}
      <section
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))',
          gap: '1rem',
        }}
      >
        <div className="oled-card">
          <Layers size={20} color="#00ffa3" aria-hidden="true" />
          <h3 style={{ marginBlock: '0.6rem 0.35rem' }}>Presentation Layer</h3>
          <p className="text-muted" style={{ fontSize: '0.9rem' }}>
            React 18 + Vite + Recharts with layered CSS tokens, native `&lt;dialog&gt;`, accessible
            comparison tables, and Cyber Neon OLED contrast.
          </p>
        </div>

        <div className="oled-card">
          <Cpu size={20} color="#00e5ff" aria-hidden="true" />
          <h3 style={{ marginBlock: '0.6rem 0.35rem' }}>FastAPI & AI Layer</h3>
          <p className="text-muted" style={{ fontSize: '0.9rem' }}>
            Modular route/service boundaries, Pydantic validation, JWT + bcrypt auth, Groq primary
            inference, Gemini secondary fallback, and deterministic scoring.
          </p>
        </div>

        <div className="oled-card">
          <Database size={20} color="#ffb020" aria-hidden="true" />
          <h3 style={{ marginBlock: '0.6rem 0.35rem' }}>PostgreSQL 18 Storage</h3>
          <p className="text-muted" style={{ fontSize: '0.9rem' }}>
            14 normalized tables managed via SQLAlchemy 2.0 + Alembic with JSONB specs, composite
            indexes, foreign-key cascades, and price-history time series.
          </p>
        </div>

        <div className="oled-card">
          <ShieldCheck size={20} color="#00ffa3" aria-hidden="true" />
          <h3 style={{ marginBlock: '0.6rem 0.35rem' }}>Security & Honesty</h3>
          <p className="text-muted" style={{ fontSize: '0.9rem' }}>
            Zero hardcoded secrets, zero synthetic live store claims, and transparent status indicators
            whenever an external API key or database credential is unset.
          </p>
        </div>
      </section>

      {/* Phase Roadmap */}
      <section className="oled-card" style={{ display: 'grid', gap: '0.9rem' }}>
        <h2>Development Phase Progress</h2>
        <div style={{ display: 'grid', gap: '0.55rem' }}>
          {ROADMAP.map((row) => (
            <div
              key={row.phase}
              style={{
                display: 'flex',
                flexWrap: 'wrap',
                justifyContent: 'space-between',
                alignItems: 'center',
                gap: '0.75rem',
                padding: '0.65rem 0.85rem',
                borderRadius: 'var(--radius-md)',
                background: 'var(--bg-elevated)',
                border: '1px solid var(--border-subtle)',
              }}
            >
              <div>
                <span className="mono text-cyan" style={{ marginInlineEnd: '0.65rem' }}>
                  {row.phase}
                </span>
                <strong>{row.title}</strong>
              </div>
              <span
                className={`badge ${
                  row.status === 'Complete'
                    ? 'badge--mint'
                    : row.status === 'Next'
                    ? 'badge--amber'
                    : ''
                }`}
              >
                {row.status}
              </span>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
