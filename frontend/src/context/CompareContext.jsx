import { createContext, useCallback, useContext, useEffect, useState } from 'react';

const STORAGE_KEY = 'smart_shop_compare_ids';
const MAX_COMPARE_ITEMS = 4;

const CompareContext = createContext(null);

export function CompareProvider({ children }) {
  const [compareIds, setCompareIds] = useState(() => {
    try {
      const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
      return Array.isArray(saved) ? saved.slice(0, MAX_COMPARE_ITEMS) : [];
    } catch {
      return [];
    }
  });

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(compareIds));
  }, [compareIds]);

  const toggleCompare = useCallback((productId) => {
    let status = 'added';
    setCompareIds((prev) => {
      if (prev.includes(productId)) {
        status = 'removed';
        return prev.filter((id) => id !== productId);
      }
      if (prev.length >= MAX_COMPARE_ITEMS) {
        status = 'limit';
        return prev;
      }
      status = 'added';
      return [...prev, productId];
    });
    return status;
  }, []);

  const addToCompare = useCallback((productId) => {
    setCompareIds((prev) => {
      if (prev.includes(productId) || prev.length >= MAX_COMPARE_ITEMS) return prev;
      return [...prev, productId];
    });
  }, []);

  const removeFromCompare = useCallback((productId) => {
    setCompareIds((prev) => prev.filter((id) => id !== productId));
  }, []);

  const clearCompare = useCallback(() => {
    setCompareIds([]);
  }, []);

  const isInCompare = useCallback((productId) => compareIds.includes(productId), [compareIds]);

  return (
    <CompareContext.Provider
      value={{
        compareIds,
        maxItems: MAX_COMPARE_ITEMS,
        toggleCompare,
        addToCompare,
        removeFromCompare,
        clearCompare,
        isInCompare,
      }}
    >
      {children}
    </CompareContext.Provider>
  );
}

export function useCompare() {
  const ctx = useContext(CompareContext);
  if (!ctx) throw new Error('useCompare must be used within CompareProvider');
  return ctx;
}
