/** Currency, date, and safe URL formatting utilities. */

export function formatPrice(amount, currency = 'INR') {
  if (amount === null || amount === undefined || Number.isNaN(Number(amount))) {
    return 'Unavailable';
  }
  const locale = currency === 'INR' ? 'en-IN' : 'en-US';
  return new Intl.NumberFormat(locale, {
    style: 'currency',
    currency,
    maximumFractionDigits: 0,
  }).format(Number(amount));
}

export const formatCurrency = formatPrice;

export function formatDate(isoString) {
  if (!isoString) return 'N/A';
  const parsed = new Date(isoString);
  if (Number.isNaN(parsed.getTime())) return 'N/A';
  return parsed.toLocaleDateString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  });
}

export function formatShortDate(isoString) {
  if (!isoString) return '';
  const parsed = new Date(isoString);
  if (Number.isNaN(parsed.getTime())) return '';
  return parsed.toLocaleDateString('en-IN', {
    day: '2-digit',
    month: 'short',
  });
}

export function getSafeExternalUrl(rawUrl) {
  if (!rawUrl || typeof rawUrl !== 'string') return null;
  try {
    const parsed = new URL(rawUrl.trim());
    return parsed.protocol === 'https:' || parsed.protocol === 'http:' ? parsed.toString() : null;
  } catch {
    return null;
  }
}

export function isImeComposing(event) {
  return Boolean(event.nativeEvent?.isComposing || event.isComposing || event.keyCode === 229);
}

export const SHOPPING_CATEGORIES = [
  'Smartphones',
  'Laptops',
  'Televisions',
  'Refrigerators',
  'Washing machines',
  'Headphones',
  'Fashion products',
  'Books',
  'Beauty products',
  'Furniture',
  'Grocery products',
  'Sports products',
  'Automotive products',
];
