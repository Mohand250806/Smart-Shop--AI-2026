import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { GitCompare, Sparkles } from 'lucide-react';
import Button from './Button';
import Dropdown from './Dropdown';
import ProductCard from './ProductCard';
import { ProductGridSkeleton } from './Loader';
import { EmptyState, ErrorState } from './StateViews';
import { useCompare } from '../context/CompareContext';
import { useToast } from '../context/ToastContext';
import { fetchRecommendations } from '../services/api';

const MODES = [
  { id: 'value', label: 'Best Value' },
  { id: 'budget', label: 'Budget Picks' },
  { id: 'programming', label: 'Programming Laptops' },
  { id: 'gaming', label: 'Gaming' },
  { id: 'student', label: 'Student' },
  { id: 'camera', label: 'Camera Phones' },
  { id: 'battery', label: 'Battery Phones' },
  { id: 'feature', label: 'Feature Picks' },
];

export default function RecommendationsSection() {
  const navigate = useNavigate();
  const { addToCompare } = useCompare();
  const { addToast } = useToast();

  const [mode, setMode] = useState('value');
  const [maxPrice, setMaxPrice] = useState('');
  const [featureQuery, setFeatureQuery] = useState('');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadRecommendations = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await fetchRecommendations({
        recommendation_type: mode,
        max_price: maxPrice ? Number(maxPrice) : undefined,
        query: mode === 'feature' && featureQuery.trim() ? featureQuery.trim() : undefined,
        limit: 4,
      });
      setData(res);
    } catch (err) {
      setError(err.message || 'Unable to load recommendations.');
    } finally {
      setLoading(false);
    }
  }, [mode, maxPrice, featureQuery]);

  useEffect(() => {
    loadRecommendations();
  }, [loadRecommendations]);

  const handleCompareTopPicks = () => {
    const ids = (data?.items || []).slice(0, 3).map((i) => i.product.id);
    if (ids.length < 2) {
      addToast('At least two recommended items are needed to compare.', 'amber');
      return;
    }
    ids.forEach((id) => addToCompare(id));
    addToast(`Added ${ids.length} recommended products to Compare.`, 'mint');
    navigate('/compare');
  };

  return (
    <section aria-labelledby="ai-recs-heading" className="oled-card oled-card--cyan" style={{ display: 'grid', gap: '1.15rem' }}>
      <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: '0.75rem' }}>
        <div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem', marginBlockEnd: '0.4rem' }}>
            <span className="badge badge--cyan">
              <Sparkles size={13} aria-hidden="true" />
              AI Product Recommendations
            </span>
            {data && (
              <span className={`badge ${data.ai_status === 'connected' ? 'badge--mint' : 'badge--amber'}`}>
                {data.ai_status === 'connected'
                  ? `Explained by ${data.provider_used} (${data.model_used})`
                  : 'Deterministic Catalog Ranking'}
              </span>
            )}
          </div>
          <h2 id="ai-recs-heading">Smart Recommendations by Use Case & Budget</h2>
        </div>

        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.65rem', alignItems: 'flex-end' }}>
          <div style={{ minInlineSize: '11rem' }}>
            <Dropdown
              label="Max Budget"
              value={maxPrice}
              onChange={setMaxPrice}
              options={[
                { value: '', label: 'Any Budget' },
                { value: '15000', label: 'Under ₹15,000' },
                { value: '30000', label: 'Under ₹30,000' },
                { value: '50000', label: 'Under ₹50,000' },
                { value: '100000', label: 'Under ₹1,00,000' },
              ]}
            />
          </div>
          {(data?.items || []).length >= 2 && (
            <Button variant="cyan" onClick={handleCompareTopPicks}>
              <GitCompare size={15} aria-hidden="true" />
              Compare Top Picks
            </Button>
          )}
        </div>
      </div>

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.45rem' }} role="group" aria-label="Recommendation focus">
        {MODES.map((m) => (
          <Button
            key={m.id}
            size="sm"
            variant={mode === m.id ? 'primary' : 'default'}
            onClick={() => setMode(m.id)}
          >
            {m.label}
          </Button>
        ))}
      </div>

      {mode === 'feature' && (
        <div style={{ display: 'flex', gap: '0.6rem', maxInlineSize: '28rem' }}>
          <label htmlFor="rec-feature-input" className="visually-hidden">
            Desired product feature
          </label>
          <input
            id="rec-feature-input"
            type="text"
            className="input"
            placeholder="Feature e.g. OLED, ANC, 5G, convertible..."
            value={featureQuery}
            onChange={(e) => setFeatureQuery(e.target.value)}
          />
        </div>
      )}

      {data?.summary && !loading && !error && (
        <p className="text-muted" style={{ fontSize: '0.93rem' }}>
          {data.summary}
        </p>
      )}

      {loading && <ProductGridSkeleton count={3} />}

      {!loading && error && (
        <ErrorState title="Could not load AI recommendations" message={error} onRetry={loadRecommendations} />
      )}

      {!loading && !error && data?.insufficient_data && (
        <EmptyState
          title="Insufficient catalog matches for that filter"
          description={data.summary}
          actionLabel="Clear Budget Limit"
          onAction={() => setMaxPrice('')}
        />
      )}

      {!loading && !error && (data?.items || []).length > 0 && (
        <div className="product-grid">
          {data.items.map((rec) => (
            <div key={rec.product.id} style={{ display: 'grid', gap: '0.6rem', alignContent: 'start' }}>
              <ProductCard product={rec.product} />
              <div className="oled-card" style={{ padding: '0.85rem', display: 'grid', gap: '0.4rem', fontSize: '0.84rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <strong className="text-mint">Why Recommended</strong>
                  <span className="mono badge badge--mint">Rank {rec.match_score}</span>
                </div>
                <ul style={{ display: 'grid', gap: '0.25rem', color: 'var(--text-secondary)' }}>
                  {rec.reasons.map((r, idx) => (
                    <li key={idx}>• {r}</li>
                  ))}
                </ul>
                {rec.limitations?.length > 0 && (
                  <div className="text-dim" style={{ fontSize: '0.8rem', marginBlockStart: '0.2rem' }}>
                    Note: {rec.limitations.join(' ')}
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
