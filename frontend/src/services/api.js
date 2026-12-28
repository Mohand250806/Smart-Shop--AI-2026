function resolveApiBaseUrl() {
  const configured = (import.meta.env.VITE_API_BASE_URL || '').trim().replace(/\/+$/, '');
  if (configured) {
    if (/\/api\/v1$/i.test(configured)) {
      return configured;
    }
    if (/\/api$/i.test(configured)) {
      return `${configured}/v1`;
    }
    return `${configured}/api/v1`;
  }
  return import.meta.env.DEV ? '/api/v1' : 'http://127.0.0.1:8000/api/v1';
}

export const API_BASE_URL = resolveApiBaseUrl();

export const TOKEN_STORAGE_KEY = 'smart_shop_token';

export function getStoredToken() {
  return localStorage.getItem(TOKEN_STORAGE_KEY) || sessionStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredToken(token, rememberMe = true) {
  localStorage.removeItem(TOKEN_STORAGE_KEY);
  sessionStorage.removeItem(TOKEN_STORAGE_KEY);
  if (!token) return;
  if (rememberMe) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    sessionStorage.setItem(TOKEN_STORAGE_KEY, token);
  }
}

export function clearStoredToken() {
  localStorage.removeItem(TOKEN_STORAGE_KEY);
  sessionStorage.removeItem(TOKEN_STORAGE_KEY);
}

export async function apiRequest(path, options = {}) {
  const token = getStoredToken();
  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  };

  const response = await fetch(`${API_BASE_URL}${path}`, {
    credentials: 'include',
    ...options,
    headers,
  });

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    if (typeof data.detail === 'string') {
      message = data.detail;
    } else if (Array.isArray(data.detail) && data.detail.length > 0) {
      message = data.detail.map((e) => e?.msg || String(e)).join(' ');
    } else if (data.message) {
      message = data.message;
    }
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }
  return data;
}

function buildQuery(params = {}) {
  const sp = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '' && value !== 'all') {
      sp.set(key, String(value));
    }
  });
  const qs = sp.toString();
  return qs ? `?${qs}` : '';
}

// System Health
export function fetchSystemHealth() {
  return apiRequest('/health');
}

// Authentication & User Profile
export function registerUser(payload) {
  return apiRequest('/auth/register', { method: 'POST', body: JSON.stringify(payload) });
}

export function loginUser(payload) {
  return apiRequest('/auth/login', { method: 'POST', body: JSON.stringify(payload) });
}

export function logoutUser() {
  return apiRequest('/auth/logout', { method: 'POST' });
}

export function fetchCurrentUser() {
  return apiRequest('/auth/me');
}

export function updateUserProfile(payload) {
  return apiRequest('/auth/me', { method: 'PUT', body: JSON.stringify(payload) });
}

// Catalog, Search, Price Comparison & Offers
export function searchProducts(params = {}) {
  return apiRequest(`/products${buildQuery(params)}`);
}

export function fetchProductDetail(productId) {
  return apiRequest(`/products/${productId}`);
}

export function fetchProductProviders() {
  return apiRequest('/products/providers');
}

export function fetchStoreComparison(productId, refresh = false) {
  return apiRequest(`/products/${productId}/prices${refresh ? '?refresh=true' : ''}`);
}

export function fetchProductSpecifications(productId) {
  return apiRequest(`/products/${productId}/specifications`);
}

export function completeProductSpecifications(productId, payload = {}) {
  return apiRequest(`/products/${productId}/specifications/complete`, {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export function compareProducts(ids = []) {
  return apiRequest(`/products/compare?ids=${ids.join(',')}`);
}

export function fetchCategories() {
  return apiRequest('/products/categories');
}

export function fetchBrands(category) {
  return apiRequest(`/products/brands${buildQuery({ category })}`);
}

export function fetchStores() {
  return apiRequest('/stores');
}

export function fetchOffers(params = {}) {
  return apiRequest(`/offers${buildQuery(params)}`);
}

export function fetchOfferCategories() {
  return apiRequest('/offers/categories');
}

export function refreshOffersFromProvider(query = '') {
  return apiRequest(`/offers/refresh${buildQuery({ query })}`, { method: 'POST' });
}

// AI Chatbot, Provider Status & Recommendations (Phases 5-6)
export function fetchAIStatus() {
  return apiRequest('/ai/status');
}

// Gemini AI Copilot Integration (Dedicated Streaming & Multi-Conversation API)
export async function streamCopilotChat({
  message,
  conversation_id,
  context,
  onMeta,
  onChunk,
  onDone,
  onError,
  signal,
}) {
  const token = getStoredToken();
  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };

  try {
    const response = await fetch(`${API_BASE_URL}/copilot/chat`, {
      method: 'POST',
      headers,
      credentials: 'include',
      body: JSON.stringify({
        message,
        conversation_id: conversation_id || undefined,
        context,
      }),
      signal,
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      const err = new Error(errorData.detail || errorData.message || `Request failed (${response.status})`);
      err.status = response.status;
      if (onError) onError(err);
      throw err;
    }

    if (!response.body) {
      throw new Error('ReadableStream not supported by browser or empty response.');
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';

      for (const line of lines) {
        const trimmed = line.trim();
        if (trimmed.startsWith('data:')) {
          const jsonStr = trimmed.replace(/^data:\s*/, '');
          if (!jsonStr) continue;
          try {
            const data = JSON.parse(jsonStr);
            if (data.type === 'meta' && onMeta) {
              onMeta(data);
            } else if (data.type === 'chunk' && onChunk) {
              onChunk(data.text);
            } else if (data.type === 'done' && onDone) {
              onDone(data);
            } else if (data.type === 'error' && onError) {
              onError(new Error(data.error));
            }
          } catch (parseErr) {
            console.error('Failed to parse SSE JSON payload:', jsonStr, parseErr);
          }
        }
      }
    }

    if (buffer.trim().startsWith('data:')) {
      const jsonStr = buffer.trim().replace(/^data:\s*/, '');
      try {
        const data = JSON.parse(jsonStr);
        if (data.type === 'done' && onDone) onDone(data);
      } catch {}
    }
  } catch (err) {
    if (err.name === 'AbortError') {
      return;
    }
    if (onError) onError(err);
    throw err;
  }
}

export function fetchCopilotConversations() {
  return apiRequest('/copilot/conversations');
}

export function fetchCopilotConversationDetail(conversationId) {
  return apiRequest(`/copilot/conversations/${conversationId}`);
}

export function createCopilotConversation(title = 'New Chat') {
  return apiRequest('/copilot/conversations', {
    method: 'POST',
    body: JSON.stringify({ title }),
  });
}

export function renameCopilotConversation(conversationId, title) {
  return apiRequest(`/copilot/conversations/${conversationId}`, {
    method: 'PATCH',
    body: JSON.stringify({ title }),
  });
}

export function deleteCopilotConversation(conversationId) {
  return apiRequest(`/copilot/conversations/${conversationId}`, {
    method: 'DELETE',
  });
}

export function explainProductWithAI(payload) {
  return apiRequest('/ai/explain-product', { method: 'POST', body: JSON.stringify(payload) });
}

export function sendChatMessage(payload) {
  return apiRequest('/ai/chat', { method: 'POST', body: JSON.stringify(payload) });
}

export function fetchConversations() {
  return apiRequest('/ai/conversations');
}

export function fetchConversationDetail(conversationId) {
  return apiRequest(`/ai/conversations/${conversationId}`);
}

export function deleteConversation(conversationId) {
  return apiRequest(`/ai/conversations/${conversationId}`, { method: 'DELETE' });
}

export function fetchRecommendations(payload) {
  return apiRequest('/ai/recommendations', { method: 'POST', body: JSON.stringify(payload) });
}

export function fetchRelatedRecommendations(productId, limit = 4) {
  return apiRequest(`/ai/recommendations/product/${productId}?limit=${limit}`);
}

// Phase 7: Price Intelligence, Smart Shopping Score, Buy Advice & Snapshots
export function fetchPriceIntelligence(productId, includeAi = false) {
  return apiRequest(`/products/${productId}/price-intelligence${includeAi ? '?include_ai=true' : ''}`);
}

export function fetchPriceHistoryDetail(productId) {
  return apiRequest(`/products/${productId}/price-history`);
}

export function fetchSmartScore(productId) {
  return apiRequest(`/products/${productId}/smart-score`);
}

export function fetchBuyAdvice(productId, includeAi = false) {
  return apiRequest(`/products/${productId}/buy-advice${includeAi ? '?include_ai=true' : ''}`);
}

export function triggerPriceSnapshot(payload = {}) {
  return apiRequest('/prices/snapshot', { method: 'POST', body: JSON.stringify(payload) });
}

// Phase 8: Review Intelligence, Sentiment Analysis & YouTube Reviews
export function fetchReviewIntelligence(productId) {
  return apiRequest(`/products/${productId}/review-intelligence`);
}

export function fetchProductReviews(productId, params = {}) {
  return apiRequest(`/products/${productId}/reviews${buildQuery(params)}`);
}

export function analyzeProductReviews(productId, payload = {}) {
  return apiRequest(`/products/${productId}/analyze-reviews`, {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export function generateAIProductReviewInsights(productId, payload = {}) {
  return apiRequest(`/products/${productId}/ai-review-insights`, {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export function fetchSingleReviewAnalysis(reviewId, force = false) {
  return apiRequest(`/reviews/${reviewId}/analysis${force ? '?force=true' : ''}`);
}

export function fetchProductVideos(productId, params = {}) {
  return apiRequest(`/products/${productId}/videos${buildQuery(params)}`);
}

export function refreshProductVideos(productId, payload = {}) {
  return apiRequest(`/products/${productId}/videos/refresh`, {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export function analyzeVideoTranscript(videoId, payload = {}) {
  return apiRequest(`/videos/${videoId}/analyze-transcript`, {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

// Phase 9: Persistent Wishlist, Price Alerts, Notifications & Scheduler Status
export function fetchWishlist() {
  return apiRequest('/wishlist');
}

export function addWishlistItemApi(payload) {
  return apiRequest('/wishlist', { method: 'POST', body: JSON.stringify(payload) });
}

export function deleteWishlistItemApi(wishlistId) {
  return apiRequest(`/wishlist/${wishlistId}`, { method: 'DELETE' });
}

export function fetchPriceAlerts() {
  return apiRequest('/price-alerts');
}

export function createPriceAlertApi(payload) {
  return apiRequest('/price-alerts', { method: 'POST', body: JSON.stringify(payload) });
}

export function updatePriceAlertApi(alertId, payload) {
  return apiRequest(`/price-alerts/${alertId}`, { method: 'PATCH', body: JSON.stringify(payload) });
}

export function deletePriceAlertApi(alertId) {
  return apiRequest(`/price-alerts/${alertId}`, { method: 'DELETE' });
}

export function evaluatePriceAlertsApi(productId = null) {
  return apiRequest(`/price-alerts/evaluate${buildQuery({ product_id: productId })}`, {
    method: 'POST',
  });
}

export function fetchNotificationsApi(params = {}) {
  return apiRequest(`/notifications${buildQuery(params)}`);
}

export function fetchUnreadNotificationsCount() {
  return apiRequest('/notifications/unread-count');
}

export function markNotificationReadApi(notificationId) {
  return apiRequest(`/notifications/${notificationId}/read`, { method: 'PATCH' });
}

export function markAllNotificationsReadApi() {
  return apiRequest('/notifications/mark-all-read', { method: 'POST' });
}

export function deleteNotificationApi(notificationId) {
  return apiRequest(`/notifications/${notificationId}`, { method: 'DELETE' });
}

export function fetchSchedulerStatus() {
  return apiRequest('/scheduler/status');
}
