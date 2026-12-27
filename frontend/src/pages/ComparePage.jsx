import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Award, GitCompare, Package, Plus, Trash2 } from 'lucide-react';
import Button from '../components/Button';
import Dropdown from '../components/Dropdown';
import { Spinner } from '../components/Loader';
import { EmptyState, ErrorState } from '../components/StateViews';
import { useCompare } from '../context/CompareContext';
import { useToast } from '../context/ToastContext';
import { useDocumentTitle } from '../hooks/useDocumentTitle';
import { compareProducts, fetchSmartScore, searchProducts } from '../services/api';
import { formatPrice } from '../utils/formatters';

const INTERNAL_SPEC_KEYS = new Set([
  'variant_key',
  'source_engine',
  'raw_specs',
  'product_id',
  'external_id',
  'serpapi_product_id',
  'source_provider',
  'provider',
  'source_store',
]);

function isVisibleSpec(specsJson, key) {
  if (!key || INTERNAL_SPEC_KEYS.has(key.toLowerCase())) return false;
  const val = specsJson?.[key];
  if (val === null || val === undefined || val === '') return false;
  if (Array.isArray(val) && val.length === 0) return false;
  if (typeof val === 'object' && !Array.isArray(val) && Object.keys(val).length === 0) return false;
  return true;
}

export default function ComparePage() {
  useDocumentTitle('Compare Products — SMARTSHOP AI');
  const navigate = useNavigate();
  const { compareIds, addToCompare, removeFromCompare, clearCompare, maxItems } = useCompare();
  const { addToast } = useToast();

  const [products, setProducts] = useState([]);
  const [scoresById, setScoresById] = useState({});
  const [bestPriceId, setBestPriceId] = useState(null);
  const [bestRatingId, setBestRatingId] = useState(null);
  const [specKeys, setSpecKeys] = useState([]);
  const [catalogOptions, setCatalogOptions] = useState([]);
  const [selectedAddId, setSelectedAddId] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const loadComparison = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [catalogRes, compareRes] = await Promise.all([
        searchProducts({ page: 1, page_size: 30 }).catch(() => ({ items: [] })),
        compareIds.length > 0
          ? compareProducts(compareIds)
          : Promise.resolve({
              products: [],
              spec_keys: [],
              best_price_product_id: null,
              best_rating_product_id: null,
            }),
      ]);
      const cmpProducts = compareRes.products || [];
      setCatalogOptions(catalogRes.items || []);
      setProducts(cmpProducts);
      setSpecKeys(compareRes.spec_keys || []);
      setBestPriceId(compareRes.best_price_product_id ?? null);
      setBestRatingId(compareRes.best_rating_product_id ?? null);

      if (cmpProducts.length > 0) {
        const scoreResults = await Promise.all(
          cmpProducts.map((p) =>
            fetchSmartScore(p.id)
              .then((sc) => ({ id: p.id, score: sc }))
              .catch(() => ({ id: p.id, score: null }))
          )
        );
        const scoreMap = {};
        scoreResults.forEach(({ id, score }) => {
          if (score && score.data_coverage_percent >= 40 && score.total_score > 0) {
            scoreMap[id] = Number(Number(score.total_score).toFixed(1));
          } else {
            scoreMap[id] = null;
          }
        });
        setScoresById(scoreMap);
      } else {
        setScoresById({});
      }
    } catch (err) {
      setError(err.message || 'Failed to load products for comparison.');
    } finally {
      setLoading(false);
    }
  }, [compareIds]);

  useEffect(() => {
    loadComparison();
  }, [loadComparison]);

  const handleAddSelected = () => {
    const idNum = Number(selectedAddId);
    if (!idNum) return;
    if (compareIds.length >= maxItems) {
      addToast(`You can compare up to ${maxItems} products simultaneously.`, 'amber');
      return;
    }
    addToCompare(idNum);
    setSelectedAddId('');
    addToast('Added product to comparison table.', 'mint');
  };

  const availableToAdd = catalogOptions.filter((item) => !compareIds.includes(item.id));
  const rawSpecKeys =
    specKeys.length > 0
      ? specKeys
      : Array.from(new Set(products.flatMap((p) => Object.keys(p.specs_json || {}))));
  const resolvedSpecKeys = rawSpecKeys.filter((k) =>
    products.some((p) => isVisibleSpec(p.specs_json, k))
  );

  const validPrices = products.map((p) => p.lowest_price).filter((v) => v !== null && v !== undefined);
  const minPrice = validPrices.length > 0 ? Math.min(...validPrices) : null;

  const validScores = Object.values(scoresById).filter((v) => v !== null && v !== undefined);
  const topScore = validScores.length > 0 ? Math.max(...validScores) : null;

  return (
    <div className="container" style={{ paddingBlock: '2rem', display: 'grid', gap: '1.5rem' }}>
      <header
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          justifyContent: 'space-between',
          alignItems: 'flex-end',
          gap: '1rem',
        }}
      >
        <div>
          <span className="badge badge--cyan" style={{ marginBlockEnd: '0.5rem' }}>
            {compareIds.length} / {maxItems} Selected
          </span>
          <h1>Side-by-Side Product Comparison</h1>
          <p className="text-muted">
            Compare live store pricing, price differences, Smart Shopping Scores, and verified specifications.
          </p>
        </div>

        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.65rem', alignItems: 'flex-end' }}>
          {availableToAdd.length > 0 && compareIds.length < maxItems && (
            <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'flex-end', flexWrap: 'wrap' }}>
              <div style={{ minInlineSize: '15rem' }}>
                <Dropdown
                  label="Add catalog product"
                  value={selectedAddId}
                  onChange={setSelectedAddId}
                  options={[
                    { value: '', label: 'Select a product...' },
                    ...availableToAdd.map((p) => ({
                      value: String(p.id),
                      label: `${p.title.slice(0, 38)} (${formatPrice(p.lowest_price, p.currency)})`,
                    })),
                  ]}
                />
              </div>
              <Button variant="cyan" onClick={handleAddSelected} disabled={!selectedAddId}>
                <Plus size={15} aria-hidden="true" />
                Add
              </Button>
            </div>
          )}

          {compareIds.length > 0 && (
            <Button variant="danger" onClick={clearCompare}>
              <Trash2 size={15} aria-hidden="true" />
              Clear All
            </Button>
          )}
        </div>
      </header>

      {loading && <Spinner label="Loading comparison matrix" />}

      {!loading && error && (
        <ErrorState title="Could not build comparison table" message={error} onRetry={loadComparison} />
      )}

      {!loading && !error && products.length === 0 && (
        <EmptyState
          icon={GitCompare}
          title="No products selected to compare"
          description="Select up to 4 products from the catalog or use the dropdown above to compare specs and prices side-by-side."
          actionLabel="Browse Products"
          onAction={() => navigate('/products')}
        />
      )}

      {!loading && !error && products.length > 0 && (
        <div
          className="rounded-2xl bg-[#0D1017] border border-white/[0.08] overflow-x-auto"
          tabIndex={0}
          role="region"
          aria-labelledby="compare-table-caption"
        >
          <table className="w-full text-left text-xs sm:text-sm border-collapse">
            <caption
              id="compare-table-caption"
              className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider text-[#06B6D4] bg-[#131722] border-b border-white/[0.08]"
            >
              Side-by-side comparison of {products.length} selected product(s)
            </caption>
            <thead>
              <tr className="bg-[#131722] border-b border-white/[0.08]">
                <th scope="col" className="px-4 py-3 font-semibold text-slate-400 min-w-[140px]">
                  Attribute
                </th>
                {products.map((p) => (
                  <th key={p.id} scope="col" className="px-4 py-3 min-w-[210px] align-top">
                    <div className="flex flex-col gap-2.5">
                      <div className="h-24 w-full rounded-xl bg-[#0D1017] border border-white/[0.08] flex items-center justify-center p-2 overflow-hidden">
                        {p.image_url ? (
                          <img
                            src={p.image_url}
                            alt={p.title}
                            className="max-h-full max-w-full object-contain"
                          />
                        ) : (
                          <Package className="w-6 h-6 text-slate-500" />
                        )}
                      </div>
                      <Link
                        to={`/products/${p.id}`}
                        className="font-semibold text-white hover:text-[#06B6D4] transition-colors line-clamp-2 leading-snug"
                      >
                        {p.title}
                      </Link>
                      <div className="flex items-center justify-between gap-2">
                        <span className="badge">{p.brand}</span>
                        <button
                          type="button"
                          className="text-xs text-slate-400 hover:text-rose-400 transition-colors cursor-pointer"
                          onClick={() => removeFromCompare(p.id)}
                          aria-label={`Remove ${p.title} from comparison`}
                        >
                          Remove
                        </button>
                      </div>
                    </div>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-white/[0.06]">
              <tr>
                <th scope="row" className="px-4 py-3 font-medium text-slate-400 bg-[#0D1017]">
                  Lowest Price
                </th>
                {products.map((p) => {
                  const isBest = bestPriceId === p.id;
                  const diff =
                    minPrice !== null && p.lowest_price !== null && p.lowest_price > minPrice
                      ? p.lowest_price - minPrice
                      : 0;
                  return (
                    <td key={p.id} className="px-4 py-3">
                      <div className="flex flex-wrap items-center gap-2">
                        <span
                          className={`font-mono text-base font-bold tabular-nums ${
                            isBest ? 'text-[#10B981]' : 'text-white'
                          }`}
                        >
                          {formatPrice(p.lowest_price, p.currency)}
                        </span>
                        {isBest && (
                          <span className="badge badge--mint">Best Price</span>
                        )}
                      </div>
                      {diff > 0 && (
                        <div className="text-[11px] font-mono text-slate-400 mt-0.5">
                          +{formatPrice(diff, p.currency)} vs lowest
                        </div>
                      )}
                    </td>
                  );
                })}
              </tr>

              <tr>
                <th scope="row" className="px-4 py-3 font-medium text-slate-400 bg-[#0D1017]">
                  Best Store
                </th>
                {products.map((p) => (
                  <td key={p.id} className="px-4 py-3 text-slate-200">
                    {p.lowest_store_name || 'Unavailable'}
                    {p.prices?.length > 1 && (
                      <span className="ml-1.5 text-[11px] font-mono text-slate-400">
                        ({p.prices.length} stores)
                      </span>
                    )}
                  </td>
                ))}
              </tr>

              <tr>
                <th scope="row" className="px-4 py-3 font-medium text-slate-400 bg-[#0D1017]">
                  Smart Shopping Score
                </th>
                {products.map((p) => {
                  const sc = scoresById[p.id];
                  const isTop = topScore !== null && sc !== null && sc === topScore;
                  return (
                    <td key={p.id} className="px-4 py-3">
                      {sc !== null && sc !== undefined ? (
                        <div className="flex items-center gap-2">
                          <span
                            className={`font-mono font-bold tabular-nums ${
                              isTop ? 'text-[#10B981]' : 'text-[#06B6D4]'
                            }`}
                          >
                            {sc.toFixed(1)} / 100
                          </span>
                          {isTop && (
                            <span className="badge badge--mint">
                              <Award size={11} aria-hidden="true" />
                              Best Value
                            </span>
                          )}
                        </div>
                      ) : (
                        <span className="text-slate-500 font-mono text-xs">Score unavailable</span>
                      )}
                    </td>
                  );
                })}
              </tr>

              <tr>
                <th scope="row" className="px-4 py-3 font-medium text-slate-400 bg-[#0D1017]">
                  Rating
                </th>
                {products.map((p) => {
                  const isTop = bestRatingId === p.id;
                  return (
                    <td key={p.id} className="px-4 py-3 text-slate-200">
                      <span className="font-mono">
                        {p.rating ? `${p.rating.toFixed(1)} / 5 (${p.review_count || 0})` : 'Unrated'}
                      </span>
                      {isTop && <span className="badge badge--cyan ml-2">Top Rated</span>}
                    </td>
                  );
                })}
              </tr>

              <tr>
                <th scope="row" className="px-4 py-3 font-medium text-slate-400 bg-[#0D1017]">
                  Category
                </th>
                {products.map((p) => (
                  <td key={p.id} className="px-4 py-3 text-slate-300">
                    {p.category}
                  </td>
                ))}
              </tr>

              {resolvedSpecKeys.map((specKey) => (
                <tr key={specKey}>
                  <th
                    scope="row"
                    className="px-4 py-3 font-medium text-slate-400 capitalize bg-[#0D1017]"
                  >
                    {specKey.replace(/_/g, ' ')}
                  </th>
                  {products.map((p) => {
                    const val = p.specs_json?.[specKey];
                    const text = Array.isArray(val) ? val.join(', ') : val ? String(val) : '—';
                    return (
                      <td key={p.id} className="px-4 py-3 text-slate-200">
                        {text}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
