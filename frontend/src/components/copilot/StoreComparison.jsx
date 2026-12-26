import React from 'react';
import { ExternalLink } from 'lucide-react';
import { formatPrice, getSafeExternalUrl } from '../../utils/formatters';

export default function StoreComparison({ stores = [], currency = 'INR', panelId }) {
  if (!Array.isArray(stores) || stores.length === 0) {
    return null;
  }

  const sortedStores = [...stores].sort((a, b) => Number(a.price) - Number(b.price));

  return (
    <div
      id={panelId}
      className="rounded-xl bg-[#131722] border border-white/[0.08] overflow-x-auto"
    >
      <table className="w-full text-left text-xs">
        <thead>
          <tr className="border-b border-white/[0.08] text-[11px] uppercase tracking-wider text-slate-400">
            <th scope="col" className="px-3 py-2 font-medium">
              Store
            </th>
            <th scope="col" className="px-3 py-2 font-medium">
              Price
            </th>
            <th scope="col" className="px-3 py-2 font-medium text-right">
              Availability
            </th>
          </tr>
        </thead>
        <tbody className="divide-y divide-white/[0.06]">
          {sortedStores.map((entry, idx) => {
            const isBest = Boolean(entry.is_best) || idx === 0;
            const safeUrl = getSafeExternalUrl(entry.url);

            return (
              <tr key={`${entry.store}-${idx}`} className="hover:bg-white/[0.02] transition-colors">
                <td className="px-3 py-2.5 font-medium text-slate-100 whitespace-nowrap">
                  <div className="flex items-center gap-2">
                    {safeUrl ? (
                      <a
                        href={safeUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 hover:text-[#06B6D4] transition-colors"
                      >
                        <span>{entry.store}</span>
                        <ExternalLink className="w-3 h-3 text-slate-500" aria-hidden="true" />
                      </a>
                    ) : (
                      <span>{entry.store}</span>
                    )}
                    {isBest && (
                      <span className="rounded-full bg-[#10B981]/15 border border-[#10B981]/30 px-2 py-0.5 text-[10px] font-semibold text-[#10B981]">
                        Best Deal
                      </span>
                    )}
                  </div>
                </td>
                <td
                  className={`px-3 py-2.5 font-mono font-semibold tabular-nums whitespace-nowrap ${
                    isBest ? 'text-[#10B981]' : 'text-slate-200'
                  }`}
                >
                  {formatPrice(entry.price, currency)}
                </td>
                <td className="px-3 py-2.5 text-right text-slate-300 whitespace-nowrap">
                  {entry.availability || 'Available'}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
