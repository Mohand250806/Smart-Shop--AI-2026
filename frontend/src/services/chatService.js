/**
 * SMARTSHOP AI Shopping Copilot — Frontend Chat Service Layer
 *
 * Sends messages and conversation history to POST `${API_BASE_URL}/chat`
 * (backed by FastAPI + Gemini + PostgreSQL + live store providers).
 *
 * Production mode NEVER silently falls back to mock products or prices.
 * Local mock preview is only permitted when explicitly enabled for dev/testing
 * via `options.allowMockFallback = true` or `VITE_ENABLE_CHAT_MOCK=true` in dev.
 */

import { API_BASE_URL, TOKEN_STORAGE_KEY } from './api';

const CHAT_ENDPOINT = `${API_BASE_URL}/chat`;
const CHAT_TIMEOUT_MS = 45000;

const MOCK_CATALOG = {
  headphones: [
    {
      id: -101,
      title: 'Sony WH-1000XM4 Wireless ANC Headphones',
      brand: 'Sony',
      category: 'Audio • Over-Ear',
      image_url:
        'https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=400&q=80',
      smart_score: 9.4,
      smart_score_label: '9.4 / 10',
      lowest_price: 19990,
      original_price: 29990,
      discount_percent: 33,
      currency: 'INR',
      best_store: 'Amazon',
      availability: 'In Stock',
      status_label: 'Best Deal',
      stores: [
        { store: 'Amazon', price: 19990, availability: 'In Stock', is_best: true },
        { store: 'Flipkart', price: 21490, availability: 'In Stock', is_best: false },
        { store: 'Croma', price: 22990, availability: 'In Stock', is_best: false },
      ],
      specs: {
        anc: 'Dual Noise Sensor + QN1',
        battery: '30 Hours',
        drivers: '40mm LCP',
        weight: '254 g',
      },
      is_mock: true,
    },
    {
      id: -102,
      title: 'Bose QuietComfort Wireless Noise Cancelling',
      brand: 'Bose',
      category: 'Audio • Over-Ear',
      image_url:
        'https://images.unsplash.com/photo-1546435770-a3e426bf472b?auto=format&fit=crop&w=400&q=80',
      smart_score: 9.1,
      smart_score_label: '9.1 / 10',
      lowest_price: 22900,
      original_price: 29900,
      discount_percent: 23,
      currency: 'INR',
      best_store: 'Flipkart',
      availability: 'In Stock',
      status_label: 'Fair Price',
      stores: [
        { store: 'Flipkart', price: 22900, availability: 'In Stock', is_best: true },
        { store: 'Amazon', price: 23990, availability: 'In Stock', is_best: false },
        { store: 'Croma', price: 24900, availability: 'In Stock', is_best: false },
      ],
      specs: {
        anc: 'Acoustic Noise Cancelling',
        battery: '24 Hours',
        drivers: 'TriPort Acoustic',
        weight: '240 g',
      },
      is_mock: true,
    },
  ],
  laptops: [
    {
      id: -201,
      title: 'Apple MacBook Air M2 (13.6", 16GB / 256GB)',
      brand: 'Apple',
      category: 'Laptops • Ultrabook',
      image_url:
        'https://images.unsplash.com/photo-1517336714731-489689fd1ca8?auto=format&fit=crop&w=400&q=80',
      smart_score: 9.5,
      smart_score_label: '9.5 / 10',
      lowest_price: 77990,
      original_price: 99900,
      discount_percent: 22,
      currency: 'INR',
      best_store: 'Flipkart',
      availability: 'In Stock',
      status_label: 'Best Deal',
      stores: [
        { store: 'Flipkart', price: 77990, availability: 'In Stock', is_best: true },
        { store: 'Amazon', price: 79990, availability: 'In Stock', is_best: false },
        { store: 'Croma', price: 82900, availability: 'In Stock', is_best: false },
      ],
      specs: {
        processor: 'Apple M2',
        ram: '16GB Unified',
        storage: '256GB SSD',
        battery: 'Up to 18 hrs',
      },
      is_mock: true,
    },
    {
      id: -202,
      title: 'ASUS Zenbook 14 OLED (Core Ultra 5, 16GB / 512GB)',
      brand: 'ASUS',
      category: 'Laptops • OLED',
      image_url:
        'https://images.unsplash.com/photo-1593642632823-8f785ba67e45?auto=format&fit=crop&w=400&q=80',
      smart_score: 9.2,
      smart_score_label: '9.2 / 10',
      lowest_price: 74990,
      original_price: 94990,
      discount_percent: 21,
      currency: 'INR',
      best_store: 'Amazon',
      availability: 'In Stock',
      status_label: 'Best Deal',
      stores: [
        { store: 'Amazon', price: 74990, availability: 'In Stock', is_best: true },
        { store: 'Flipkart', price: 76990, availability: 'In Stock', is_best: false },
        { store: 'Croma', price: 78990, availability: 'In Stock', is_best: false },
      ],
      specs: {
        processor: 'Intel Core Ultra 5 125H',
        ram: '16GB LPDDR5X',
        storage: '512GB NVMe SSD',
        battery: '75Wh (~13 hrs)',
      },
      is_mock: true,
    },
  ],
};

function formatINR(amount) {
  if (amount === null || amount === undefined || Number.isNaN(Number(amount))) {
    return 'Unavailable';
  }
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(Number(amount));
}

function normalizeProduct(raw = {}) {
  const lowestPrice = raw.lowest_price ?? raw.lowestPrice ?? null;
  const storesRaw = Array.isArray(raw.stores) ? raw.stores : [];
  const stores = [...storesRaw]
    .map((s) => ({
      store: s.store || s.store_name || 'Store',
      price: Number(s.price ?? s.current_price ?? 0),
      availability: s.availability || 'Available',
      url: s.url || s.product_url || null,
      is_best: Boolean(s.is_best ?? s.isBest),
      original_price: s.original_price ?? null,
      discount_percent: s.discount_percent ?? null,
    }))
    .sort((a, b) => a.price - b.price);

  const smartScore =
    raw.smart_score !== undefined && raw.smart_score !== null
      ? Number(raw.smart_score)
      : raw.smartScore !== undefined && raw.smartScore !== null
        ? Number(raw.smartScore)
        : null;

  return {
    id: raw.id,
    title: raw.title || 'Unnamed Product',
    brand: raw.brand || '',
    category: raw.category || 'Product',
    image_url: raw.image_url || raw.thumbnail || null,
    smart_score: smartScore,
    smart_score_label:
      raw.smart_score_label ||
      (smartScore !== null ? `${smartScore.toFixed(1)} / 10` : 'Score unavailable'),
    lowest_price: lowestPrice !== null ? Number(lowestPrice) : null,
    original_price: raw.original_price ?? raw.mrp ?? null,
    discount_percent: raw.discount_percent ?? raw.discountPercent ?? null,
    currency: raw.currency || 'INR',
    best_store: raw.best_store || raw.bestStore || (stores[0]?.store ?? null),
    availability: raw.availability || (stores[0]?.availability ?? 'Available'),
    status_label: raw.status_label ?? raw.status ?? null,
    product_url: raw.product_url || (stores[0]?.url ?? null),
    stores,
    specs: raw.specs || {},
    price_insight: raw.price_insight || null,
    condition: raw.condition || null,
    warranty_info: raw.warranty_info || null,
    is_mock: Boolean(raw.is_mock),
  };
}

function buildMockComparison(products) {
  if (!products || products.length < 2) return null;
  const lowestVal = Math.min(...products.map((p) => p.lowest_price ?? Infinity));
  const bestScore = Math.max(...products.map((p) => p.smart_score ?? -1));
  const specKeys = Array.from(
    new Set(products.flatMap((p) => Object.keys(p.specs || {})))
  ).slice(0, 4);

  const columns = [
    'Product',
    'Price',
    'Best Store',
    ...specKeys.map((k) => k.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())),
    'Smart Shopping Score',
  ];

  const rows = products.map((p) => ({
    label: p.title,
    values: [
      { text: p.title, is_mono: false, highlight: false },
      {
        text: formatINR(p.lowest_price),
        is_mono: true,
        highlight: p.lowest_price === lowestVal,
      },
      { text: p.best_store || 'Unavailable', is_mono: false, highlight: false },
      ...specKeys.map((k) => ({
        text: p.specs?.[k] ? String(p.specs[k]) : '—',
        is_mono: false,
        highlight: false,
      })),
      {
        text: p.smart_score_label,
        is_mono: true,
        highlight: p.smart_score !== null && p.smart_score === bestScore,
      },
    ],
  }));

  return {
    title: 'Sample Product Comparison (Local Mock Preview)',
    columns,
    rows,
  };
}

function normalizeComparison(raw) {
  if (!raw || !Array.isArray(raw.columns) || !Array.isArray(raw.rows)) {
    return null;
  }
  return {
    title: raw.title || 'Product Comparison',
    columns: raw.columns,
    rows: raw.rows.map((row) => ({
      label: row.label || '',
      values: Array.isArray(row.values)
        ? row.values.map((cell) => ({
            text: cell?.text ?? '—',
            is_mono: Boolean(cell?.is_mono ?? cell?.isMono),
            highlight: Boolean(cell?.highlight),
          }))
        : [],
    })),
  };
}

export function generateMockChatResponse(message, conversationHistory = []) {
  const lower = (message || '').toLowerCase();

  let recentProducts = null;
  for (let i = conversationHistory.length - 1; i >= 0; i -= 1) {
    const turn = conversationHistory[i];
    if (turn?.role === 'assistant' && Array.isArray(turn.products) && turn.products.length >= 2) {
      recentProducts = turn.products;
      break;
    }
  }

  if (lower.includes('compare') || lower.includes(' vs ') || lower.includes('which one')) {
    const items = (recentProducts || MOCK_CATALOG.headphones).map(normalizeProduct);
    return {
      reply:
        '*(Local Mock Preview — backend unavailable)* Here is a sample comparison across the shortlisted products:',
      products: [],
      comparison: buildMockComparison(items),
      provider_used: 'local-mock',
      model_used: null,
      data_source: 'Local Mock Fallback',
      is_mock: true,
    };
  }

  if (lower.includes('laptop') || lower.includes('macbook') || lower.includes('80k') || lower.includes('80,000')) {
    return {
      reply:
        '*(Local Mock Preview — backend unavailable)* Sample laptop options under ₹80,000 (not live verified store prices):',
      products: MOCK_CATALOG.laptops.map(normalizeProduct),
      comparison: null,
      provider_used: 'local-mock',
      model_used: null,
      data_source: 'Local Mock Fallback',
      is_mock: true,
    };
  }

  if (lower.includes('price drop') || lower.includes('price good') || lower.includes('wait')) {
    const items = (recentProducts || [MOCK_CATALOG.headphones[0]]).slice(0, 2).map(normalizeProduct);
    return {
      reply:
        '*(Local Mock Preview — backend unavailable)* Price timing analysis requires live PostgreSQL history; showing sample preview cards:',
      products: items,
      comparison: null,
      provider_used: 'local-mock',
      model_used: null,
      data_source: 'Local Mock Fallback',
      is_mock: true,
    };
  }

  return {
    reply:
      '*(Local Mock Preview — backend unavailable)* Sample ANC headphone picks under ₹25,000 (not live verified store prices):',
    products: MOCK_CATALOG.headphones.map(normalizeProduct),
    comparison: null,
    provider_used: 'local-mock',
    model_used: null,
    data_source: 'Local Mock Fallback',
    is_mock: true,
  };
}

/**
 * Send a chat message + conversation history to POST `${API_BASE_URL}/chat`.
 * Accepts either `(message, conversationHistory, options)` or
 * `({ message, conversationHistory, history, signal, allowMockFallback, timeoutMs })`.
 */
export async function sendMessage(messageOrConfig, conversationHistory = [], options = {}) {
  let messageText = '';
  let history = conversationHistory;
  let signal = options?.signal;
  let timeoutMs = options?.timeoutMs ?? CHAT_TIMEOUT_MS;
  let allowMockFallback = Boolean(
    options?.allowMockFallback ??
      (import.meta.env.DEV && import.meta.env.VITE_ENABLE_CHAT_MOCK === 'true')
  );

  if (typeof messageOrConfig === 'object' && messageOrConfig !== null) {
    messageText = messageOrConfig.message || '';
    history = messageOrConfig.conversationHistory || messageOrConfig.history || [];
    signal = messageOrConfig.signal;
    if (messageOrConfig.timeoutMs !== undefined) {
      timeoutMs = messageOrConfig.timeoutMs;
    }
    if (messageOrConfig.allowMockFallback !== undefined) {
      allowMockFallback = Boolean(messageOrConfig.allowMockFallback);
    }
  } else {
    messageText = messageOrConfig || '';
  }

  const trimmed = messageText.trim();
  if (!trimmed) {
    throw new Error('Message cannot be empty.');
  }

  const serializedHistory = (history || [])
    .filter((m) => m && (m.role === 'user' || m.role === 'assistant') && !m.isError)
    .map((m) => ({
      role: m.role,
      content: String(m.content || ''),
      product_ids: Array.isArray(m.products)
        ? m.products
            .map((p) => p?.id)
            .filter((id) => typeof id === 'number' && id > 0)
        : [],
    }));

  const requestController = new AbortController();
  let timedOut = false;
  const timeoutId = setTimeout(() => {
    timedOut = true;
    requestController.abort();
  }, timeoutMs);

  const forwardAbort = () => requestController.abort();
  if (signal) {
    if (signal.aborted) {
      clearTimeout(timeoutId);
      throw new DOMException('Aborted', 'AbortError');
    }
    signal.addEventListener('abort', forwardAbort, { once: true });
  }

  try {
    const token =
      typeof window !== 'undefined' ? localStorage.getItem(TOKEN_STORAGE_KEY) : null;
    const response = await fetch(CHAT_ENDPOINT, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      credentials: 'include',
      body: JSON.stringify({
        message: trimmed,
        conversation_history: serializedHistory,
      }),
      signal: requestController.signal,
    });

    if (response.ok) {
      let data;
      try {
        data = await response.json();
      } catch {
        throw new Error('Received an invalid response format from the AI Assistant service.');
      }
      if (!data || typeof data.reply !== 'string' || !data.reply.trim()) {
        throw new Error('The AI Assistant returned an empty response. Please try again.');
      }
      return {
        reply: data.reply,
        products: Array.isArray(data.products) ? data.products.map(normalizeProduct) : [],
        comparison: normalizeComparison(data.comparison),
        provider_used: data.provider_used || 'gemini',
        model_used: data.model_used || null,
        data_source: data.data_source || 'PostgreSQL & Live Store Providers',
        is_mock: Boolean(data.is_mock),
      };
    }

    const errData = await response.json().catch(() => null);
    const serverDetail = errData?.detail || errData?.message;
    const apiErr = new Error(
      serverDetail ||
        (response.status === 404
          ? 'AI Assistant endpoint not found on the backend service (HTTP 404).'
          : response.status === 429
            ? 'Too many requests. Please wait a moment and try again.'
            : response.status >= 500
              ? `AI Assistant backend encountered a server error (HTTP ${response.status}). Please retry.`
              : `AI Assistant request failed (HTTP ${response.status}).`)
    );
    apiErr.status = response.status;
    throw apiErr;
  } catch (err) {
    if (timedOut) {
      if (!allowMockFallback) {
        throw new Error(
          'The AI Assistant request timed out. The backend may be waking up or busy — please retry.'
        );
      }
    } else if (err?.name === 'AbortError') {
      throw err;
    } else if (!allowMockFallback) {
      if (err?.status) {
        throw err;
      }
      if (err?.message && !/failed to fetch|networkerror|load failed/i.test(err.message)) {
        throw err;
      }
      throw new Error(
        'Unable to reach the SMARTSHOP AI backend service. Please check your connection and try again.'
      );
    }
  } finally {
    clearTimeout(timeoutId);
    if (signal) {
      signal.removeEventListener('abort', forwardAbort);
    }
  }

  // Intentional dev/testing fallback ONLY (never active in production)
  await new Promise((resolve, reject) => {
    if (signal?.aborted) {
      reject(new DOMException('Aborted', 'AbortError'));
      return;
    }
    const timer = setTimeout(resolve, 450);
    signal?.addEventListener(
      'abort',
      () => {
        clearTimeout(timer);
        reject(new DOMException('Aborted', 'AbortError'));
      },
      { once: true }
    );
  });

  return generateMockChatResponse(trimmed, history);
}
