import { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import {
  BellRing,
  Bot,
  Clock,
  ExternalLink,
  Flame,
  GitCompare,
  MessageSquare,
  MessageSquarePlus,
  RefreshCw,
  Search,
  Sparkles,
  Tag,
  Trash2,
  TrendingDown,
  X,
} from 'lucide-react';
import { useCompare } from '../context/CompareContext';
import { useWorkspace } from '../context/WorkspaceContext';
import { deleteConversation, fetchConversations } from '../services/api';
import { SHOPPING_CATEGORIES, formatPrice } from '../utils/formatters';

export default function ContextualDrawer({ isOpen, onClose }) {
  const location = useLocation();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const { compareIds, removeFromCompare, clearCompare } = useCompare();
  const { alerts, evaluateAlertsNow } = useWorkspace();

  // Copilot conversation sessions
  const [conversations, setConversations] = useState([]);
  const [loadingChats, setLoadingChats] = useState(false);
  const [evaluating, setEvaluating] = useState(false);

  const pathname = location.pathname;
  const isCopilot = pathname.startsWith('/assistant');
  const isSearch = pathname.startsWith('/products');
  const isPriceTracker = pathname.startsWith('/price-tracker');
  const isCompare = pathname.startsWith('/compare');
  const isOffers = pathname.startsWith('/offers');

  useEffect(() => {
    if (isCopilot) {
      setLoadingChats(true);
      fetchConversations()
        .then(setConversations)
        .catch(() => setConversations([]))
        .finally(() => setLoadingChats(false));
    }
  }, [isCopilot, pathname]);

  if (!isOpen) return null;

  const handleDeleteChat = async (e, id) => {
    e.stopPropagation();
    try {
      await deleteConversation(id);
      setConversations((prev) => prev.filter((c) => c.id !== id));
    } catch {
      // Ignored
    }
  };

  const handleEvaluate = async () => {
    setEvaluating(true);
    try {
      await evaluateAlertsNow();
    } finally {
      setEvaluating(false);
    }
  };

  return (
    <aside
      className="contextual-drawer hidden lg:flex flex-col border-r border-white/10 bg-slate-950/75 backdrop-blur-2xl text-slate-200"
      aria-label="Contextual Tool Drawer"
    >
      {/* Drawer Header */}
      <div className="flex items-center justify-between border-b border-white/10 p-4">
        <div className="flex items-center gap-2">
          {isCopilot && (
            <>
              <Bot className="h-4 w-4 text-violet-400" />
              <span className="text-xs font-semibold uppercase tracking-wider text-violet-300">
                AI Research Threads
              </span>
            </>
          )}
          {isSearch && (
            <>
              <Search className="h-4 w-4 text-cyan-400" />
              <span className="text-xs font-semibold uppercase tracking-wider text-cyan-300">
                Search Matrices
              </span>
            </>
          )}
          {isPriceTracker && (
            <>
              <TrendingDown className="h-4 w-4 text-amber-400" />
              <span className="text-xs font-semibold uppercase tracking-wider text-amber-300">
                Price-Drop Radar
              </span>
            </>
          )}
          {isCompare && (
            <>
              <GitCompare className="h-4 w-4 text-cyan-400" />
              <span className="text-xs font-semibold uppercase tracking-wider text-cyan-300">
                Comparison Tray
              </span>
            </>
          )}
          {isOffers && (
            <>
              <Flame className="h-4 w-4 text-amber-400" />
              <span className="text-xs font-semibold uppercase tracking-wider text-amber-300">
                Deal Categories
              </span>
            </>
          )}
        </div>

        <button
          type="button"
          onClick={onClose}
          className="rounded-md p-1 text-slate-400 hover:bg-white/5 hover:text-white transition-colors"
          title="Collapse Drawer"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* Drawer Content Body */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {/* ================= COPILOT CONTEXT ================= */}
        {isCopilot && (
          <div className="space-y-4">
            <Link
              to="/assistant"
              className="flex w-full items-center justify-center gap-2 rounded-xl border border-violet-500/40 bg-gradient-to-r from-violet-600/30 to-violet-500/20 py-2.5 text-xs font-semibold text-violet-200 hover:border-violet-400 hover:from-violet-600/40 hover:text-white transition-all shadow-sm shadow-violet-500/20"
            >
              <MessageSquarePlus className="h-4 w-4" />
              Start New Thread
            </Link>

            <div className="space-y-1.5">
              <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">
                Saved Sessions
              </span>
              {loadingChats ? (
                <div className="space-y-2 py-2">
                  <div className="h-8 rounded-lg bg-white/5 animate-pulse" />
                  <div className="h-8 rounded-lg bg-white/5 animate-pulse" />
                  <div className="h-8 rounded-lg bg-white/5 animate-pulse" />
                </div>
              ) : conversations.length === 0 ? (
                <p className="text-xs text-slate-500 py-3 text-center">
                  No previous research threads found.
                </p>
              ) : (
                <div className="space-y-1 max-h-[60vh] overflow-y-auto pr-1">
                  {conversations.map((c) => (
                    <div
                      key={c.id}
                      onClick={() => navigate(`/assistant?thread=${c.id}`)}
                      className="group flex items-center justify-between rounded-lg border border-white/5 bg-slate-900/60 px-3 py-2 text-xs text-slate-300 hover:border-violet-500/40 hover:bg-violet-950/20 hover:text-white cursor-pointer transition-colors"
                    >
                      <div className="flex items-center gap-2 overflow-hidden">
                        <MessageSquare className="h-3.5 w-3.5 flex-shrink-0 text-violet-400/70 group-hover:text-violet-400" />
                        <span className="truncate">{c.title || 'Untitled Session'}</span>
                      </div>
                      <button
                        type="button"
                        onClick={(e) => handleDeleteChat(e, c.id)}
                        className="opacity-0 group-hover:opacity-100 p-1 text-slate-500 hover:text-rose-400 transition-opacity"
                        title="Delete Thread"
                      >
                        <Trash2 className="h-3 w-3" />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="rounded-xl border border-white/10 bg-gradient-to-br from-slate-900/80 to-slate-950/90 p-3 text-xs space-y-2">
              <div className="flex items-center gap-1.5 font-medium text-cyan-300">
                <Sparkles className="h-3.5 w-3.5 text-cyan-400" />
                <span>Grounding Architecture</span>
              </div>
              <p className="text-[11px] text-slate-400 leading-relaxed">
                Queries are grounded dynamically against PostgreSQL catalog metrics, multi-store prices, and sentiment analysis.
              </p>
            </div>
          </div>
        )}

        {/* ================= SEARCH CONTEXT ================= */}
        {isSearch && (
          <div className="space-y-4">
            <div>
              <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider block mb-2">
                Catalog Categories
              </span>
              <div className="flex flex-col gap-1 max-h-[45vh] overflow-y-auto pr-1">
                <button
                  type="button"
                  onClick={() => {
                    const sp = new URLSearchParams(searchParams);
                    sp.delete('category');
                    setSearchParams(sp);
                  }}
                  className={`flex items-center justify-between rounded-lg px-2.5 py-1.5 text-xs text-left transition-colors ${
                    !searchParams.get('category') || searchParams.get('category') === 'all'
                      ? 'bg-cyan-500/20 border border-cyan-500/40 text-cyan-300 font-semibold'
                      : 'text-slate-300 hover:bg-white/5 hover:text-white'
                  }`}
                >
                  <span>All Categories</span>
                </button>
                {SHOPPING_CATEGORIES.map((cat) => {
                  const active = searchParams.get('category') === cat;
                  return (
                    <button
                      key={cat}
                      type="button"
                      onClick={() => {
                        const sp = new URLSearchParams(searchParams);
                        sp.set('category', cat);
                        setSearchParams(sp);
                      }}
                      className={`flex items-center justify-between rounded-lg px-2.5 py-1.5 text-xs text-left transition-colors ${
                        active
                          ? 'bg-cyan-500/20 border border-cyan-500/40 text-cyan-300 font-semibold'
                          : 'text-slate-300 hover:bg-white/5 hover:text-white'
                      }`}
                    >
                      <span className="truncate">{cat}</span>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Quick Price Ranges */}
            <div className="border-t border-white/10 pt-3">
              <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider block mb-2">
                Quick Price Filters
              </span>
              <div className="grid grid-cols-2 gap-1.5 text-xs">
                <button
                  type="button"
                  onClick={() => {
                    const sp = new URLSearchParams(searchParams);
                    sp.set('max_price', '15000');
                    setSearchParams(sp);
                  }}
                  className="rounded-lg border border-white/10 bg-slate-900/60 p-1.5 text-center text-slate-300 hover:border-cyan-500/40 hover:text-white"
                >
                  Under ₹15k
                </button>
                <button
                  type="button"
                  onClick={() => {
                    const sp = new URLSearchParams(searchParams);
                    sp.set('max_price', '30000');
                    setSearchParams(sp);
                  }}
                  className="rounded-lg border border-white/10 bg-slate-900/60 p-1.5 text-center text-slate-300 hover:border-cyan-500/40 hover:text-white"
                >
                  Under ₹30k
                </button>
                <button
                  type="button"
                  onClick={() => {
                    const sp = new URLSearchParams(searchParams);
                    sp.set('max_price', '60000');
                    setSearchParams(sp);
                  }}
                  className="rounded-lg border border-white/10 bg-slate-900/60 p-1.5 text-center text-slate-300 hover:border-cyan-500/40 hover:text-white"
                >
                  Under ₹60k
                </button>
                <button
                  type="button"
                  onClick={() => {
                    const sp = new URLSearchParams(searchParams);
                    sp.delete('max_price');
                    sp.delete('min_price');
                    setSearchParams(sp);
                  }}
                  className="rounded-lg border border-white/10 bg-slate-900/60 p-1.5 text-center text-slate-400 hover:text-white"
                >
                  Reset Price
                </button>
              </div>
            </div>
          </div>
        )}

        {/* ================= PRICE TRACKER CONTEXT ================= */}
        {isPriceTracker && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">
                Live Trackers ({alerts.length})
              </span>
              <button
                type="button"
                onClick={handleEvaluate}
                disabled={evaluating}
                className="flex items-center gap-1 text-[11px] text-amber-400 hover:text-amber-300 transition-colors disabled:opacity-50"
                title="Evaluate target prices against live retailer listings"
              >
                <RefreshCw className={`h-3 w-3 ${evaluating ? 'animate-spin' : ''}`} />
                <span>Evaluate</span>
              </button>
            </div>

            {alerts.length === 0 ? (
              <p className="text-xs text-slate-500 py-3 text-center">
                No active price trackers. Set a target price on any product to begin real-time monitoring.
              </p>
            ) : (
              <div className="space-y-2 max-h-[60vh] overflow-y-auto pr-1">
                {alerts.map((alert) => (
                  <div
                    key={alert.id}
                    className="rounded-xl border border-white/10 bg-slate-900/80 p-2.5 text-xs space-y-1.5"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-slate-200 truncate max-w-[140px]">
                        {alert.product_title || `Product #${alert.product_id}`}
                      </span>
                      <span
                        className={`text-[10px] font-mono px-1.5 py-0.5 rounded-full ${
                          alert.triggered
                            ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40'
                            : alert.is_active
                            ? 'bg-amber-500/20 text-amber-300 border border-amber-500/40'
                            : 'bg-slate-800 text-slate-400'
                        }`}
                      >
                        {alert.triggered ? 'Target Met!' : alert.is_active ? 'Watching' : 'Paused'}
                      </span>
                    </div>
                    <div className="flex items-center justify-between font-mono text-[11px] text-slate-400">
                      <span>Target: {formatPrice(alert.target_price, alert.currency)}</span>
                      {alert.last_evaluated_price && (
                        <span className="text-cyan-400">
                          Now: {formatPrice(alert.last_evaluated_price, alert.currency)}
                        </span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* ================= COMPARE TRAY CONTEXT ================= */}
        {isCompare && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">
                Compare Tray ({compareIds.length}/4)
              </span>
              {compareIds.length > 0 && (
                <button
                  type="button"
                  onClick={clearCompare}
                  className="text-[11px] text-rose-400 hover:text-rose-300 transition-colors"
                >
                  Clear All
                </button>
              )}
            </div>

            {compareIds.length === 0 ? (
              <p className="text-xs text-slate-500 py-3 text-center">
                Compare tray empty. Click the compare icon on any product card to inspect specifications side-by-side.
              </p>
            ) : (
              <div className="space-y-2">
                {compareIds.map((id) => (
                  <div
                    key={id}
                    className="flex items-center justify-between rounded-lg border border-white/10 bg-slate-900/70 p-2 text-xs"
                  >
                    <span className="font-mono text-cyan-300 truncate max-w-[150px]">
                      Product ID #{id}
                    </span>
                    <button
                      type="button"
                      onClick={() => removeFromCompare(id)}
                      className="p-1 text-slate-400 hover:text-rose-400 transition-colors"
                      title="Remove from Compare"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))}

                <Link
                  to="/compare"
                  className="block w-full text-center rounded-lg bg-cyan-500/20 border border-cyan-500/40 py-2 text-xs font-semibold text-cyan-300 hover:bg-cyan-500/30 hover:text-white transition-colors"
                >
                  View Side-by-Side Matrix
                </Link>
              </div>
            )}
          </div>
        )}

        {/* ================= OFFERS CONTEXT ================= */}
        {isOffers && (
          <div className="space-y-3">
            <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider block">
              Deal Intelligence Events
            </span>
            <div className="flex flex-col gap-1 text-xs">
              {[
                'Amazon Great Indian Festival',
                'Flipkart Big Billion Days',
                'Prime Day',
                'Diwali Mega Sale',
              ].map((ev) => (
                <div
                  key={ev}
                  className="rounded-lg border border-white/5 bg-slate-900/60 p-2 text-slate-300 hover:border-amber-500/30 hover:text-white transition-colors flex items-center gap-2"
                >
                  <Tag className="h-3.5 w-3.5 text-amber-400" />
                  <span>{ev}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </aside>
  );
}
