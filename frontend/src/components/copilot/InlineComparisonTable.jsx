import React, { useId } from 'react';
import { ExternalLink } from 'lucide-react';

export default function InlineComparisonTable({ comparison }) {
  const captionId = useId();

  if (!comparison || !Array.isArray(comparison.columns) || !Array.isArray(comparison.rows)) {
    return null;
  }

  const { title = 'Product Comparison', columns, rows } = comparison;

  return (
    <div
      tabIndex={0}
      role="region"
      aria-labelledby={captionId}
      className="copilot-comparison-wrapper rounded-2xl bg-[#0D1017] border border-white/[0.08] overflow-x-auto"
    >
      <table className="copilot-comparison-table w-full text-left text-xs sm:text-[13px]">
        <caption
          id={captionId}
          className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider text-[#06B6D4] bg-[#131722] border-b border-white/[0.08]"
        >
          {title}
        </caption>
        <thead>
          <tr className="bg-[#131722] border-b border-white/[0.08]">
            {columns.map((col, idx) => (
              <th
                key={`${col}-${idx}`}
                scope="col"
                className={`px-4 py-2.5 font-semibold whitespace-nowrap bg-[#131722] ${
                  idx === 0 ? 'text-slate-200 min-w-[200px]' : 'text-slate-300 min-w-[115px]'
                }`}
              >
                {col}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-white/[0.06]">
          {rows.map((row, rIdx) => {
            const hasImage = Boolean(row?.image_url);
            const productUrl = row?.product_url;

            return (
              <tr key={`${row.label}-${rIdx}`} className="hover:bg-white/[0.02] transition-colors">
                {(row.values || []).map((cell, cIdx) => {
                  const isMono = Boolean(cell?.is_mono ?? cell?.isMono);
                  const isHighlight = Boolean(cell?.highlight);

                  if (cIdx === 0) {
                    return (
                      <td
                        key={`${row.label}-${cIdx}`}
                        className="px-4 py-3 leading-snug font-medium text-white min-w-[200px]"
                      >
                        <div className="flex items-center gap-3">
                          {hasImage && (
                            <img
                              src={row.image_url}
                              alt=""
                              className="w-9 h-9 object-contain rounded-lg bg-white/[0.04] p-1 border border-white/[0.08] shrink-0"
                              onError={(e) => {
                                e.currentTarget.style.display = 'none';
                              }}
                            />
                          )}
                          <div className="min-w-0">
                            {productUrl ? (
                              <a
                                href={productUrl}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="inline-flex items-center gap-1.5 hover:text-[#06B6D4] text-white transition-colors group font-semibold"
                                title="View product on original store"
                              >
                                <span className="line-clamp-2">{cell?.text || row.label}</span>
                                <ExternalLink className="w-3.5 h-3.5 opacity-60 group-hover:opacity-100 shrink-0 text-[#06B6D4]" />
                              </a>
                            ) : (
                              <span className="line-clamp-2">{cell?.text || row.label}</span>
                            )}
                          </div>
                        </div>
                      </td>
                    );
                  }

                  return (
                    <td
                      key={`${row.label}-${cIdx}`}
                      className={`px-4 py-3 leading-snug ${
                        isMono ? 'font-mono tabular-nums font-semibold whitespace-nowrap' : ''
                      } ${
                        isHighlight
                          ? 'text-[#10B981]'
                          : 'text-slate-300'
                      }`}
                    >
                      {cell?.text ?? '—'}
                    </td>
                  );
                })}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
