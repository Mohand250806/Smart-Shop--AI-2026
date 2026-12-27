import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { AlertCircle, RotateCw, Copy, Check, RotateCcw } from 'lucide-react';
import InlineProductCard from './InlineProductCard';
import InlineComparisonTable from './InlineComparisonTable';
import TypingIndicator from './TypingIndicator';

function formatMessageTime(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  return d.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' });
}

export default function CopilotMessage({
  message,
  isGenerating = false,
  isLatest = false,
  onRetry,
  onRegenerate,
}) {
  const [copied, setCopied] = useState(false);
  const isUser = message.role === 'user';
  const timeLabel = formatMessageTime(message.timestamp);

  const handleCopy = async () => {
    if (!message.content) return;
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Fallback
    }
  };

  if (isUser) {
    return (
      <div className="flex flex-col items-end w-full gap-1">
        <div className="max-w-[88%] sm:max-w-[75%] rounded-2xl rounded-br-md bg-[#151926] border border-white/[0.08] px-4 py-2.5 text-sm sm:text-[15px] text-slate-100 leading-relaxed whitespace-pre-wrap break-words shadow-sm">
          {message.content}
        </div>
        {timeLabel && (
          <span className="text-[10px] font-mono text-slate-500 px-1">{timeLabel}</span>
        )}
      </div>
    );
  }

  const hasProducts = Array.isArray(message.products) && message.products.length > 0;
  const hasComparison = Boolean(message.comparison);

  return (
    <div className="flex justify-start w-full">
      <div className="w-full min-w-0 pl-3 sm:pl-4 border-l-2 border-[#06B6D4] space-y-4">
        {isGenerating && !message.content && !message.isError ? (
          <TypingIndicator />
        ) : (
          <>
            {message.isError ? (
              <div className="rounded-xl bg-[#0D1017] border border-rose-500/30 p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="flex items-start gap-2.5 text-xs sm:text-sm text-rose-300">
                  <AlertCircle className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" aria-hidden="true" />
                  <span>{message.content || 'Something went wrong while generating a response.'}</span>
                </div>
                {onRetry && message.retryPrompt && (
                  <button
                    type="button"
                    onClick={() => onRetry(message)}
                    className="inline-flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#131722] hover:bg-[#191F2E] border border-white/[0.1] text-xs font-medium text-slate-100 transition-colors shrink-0 cursor-pointer"
                  >
                    <RotateCw className="w-3.5 h-3.5 text-[#06B6D4]" aria-hidden="true" />
                    <span>Retry</span>
                  </button>
                )}
              </div>
            ) : (
              message.content && (
                <div className="text-sm sm:text-[15px] text-slate-200 leading-relaxed space-y-3 break-words">
                  <ReactMarkdown
                    remarkPlugins={[remarkGfm]}
                    components={{
                      h1({ children }) {
                        return (
                          <h1 className="text-lg sm:text-xl font-bold text-white tracking-tight mt-4 mb-2">
                            {children}
                          </h1>
                        );
                      },
                      h2({ children }) {
                        return (
                          <h2 className="text-base sm:text-lg font-bold text-white tracking-tight mt-5 mb-2.5 flex items-center gap-2">
                            {children}
                          </h2>
                        );
                      },
                      h3({ children }) {
                        return (
                          <h3 className="text-sm sm:text-base font-semibold text-cyan-300 tracking-tight mt-4 mb-1.5">
                            {children}
                          </h3>
                        );
                      },
                      p({ children }) {
                        return <p className="leading-relaxed text-slate-200 my-1">{children}</p>;
                      },
                      strong({ children }) {
                        return <strong className="font-semibold text-white">{children}</strong>;
                      },
                      blockquote({ children }) {
                        return (
                          <blockquote className="border-l-2 border-[#8B5CF6] pl-3.5 py-1.5 my-2 text-slate-300 bg-white/[0.02] rounded-r-lg italic">
                            {children}
                          </blockquote>
                        );
                      },
                      ul({ children }) {
                        return (
                          <ul className="ml-4 list-disc space-y-1.5 my-2 text-slate-200 marker:text-[#06B6D4]">
                            {children}
                          </ul>
                        );
                      },
                      ol({ children }) {
                        return (
                          <ol className="ml-4 list-decimal space-y-1.5 my-2 text-slate-200 marker:text-[#8B5CF6]">
                            {children}
                          </ol>
                        );
                      },
                      li({ children }) {
                        return <li className="leading-relaxed">{children}</li>;
                      },
                      table({ children }) {
                        return (
                          <div className="overflow-x-auto rounded-xl border border-white/[0.08] bg-[#0D1017] my-3">
                            <table className="w-full text-left text-xs sm:text-[13px]">{children}</table>
                          </div>
                        );
                      },
                      thead({ children }) {
                        return <thead className="bg-[#131722] border-b border-white/[0.08] text-slate-300">{children}</thead>;
                      },
                      th({ children }) {
                        return <th className="px-3 py-2 font-semibold whitespace-nowrap">{children}</th>;
                      },
                      td({ children }) {
                        return <td className="px-3 py-2 border-t border-white/[0.06] text-slate-200">{children}</td>;
                      },
                      code({ inline, children, ...props }) {
                        if (inline) {
                          return (
                            <code
                              className="rounded bg-[#131722] border border-white/[0.08] px-1.5 py-0.5 font-mono text-[12.5px] text-[#06B6D4]"
                              {...props}
                            >
                              {children}
                            </code>
                          );
                        }
                        return (
                          <pre className="rounded-xl bg-[#0D1017] border border-white/[0.08] p-3.5 overflow-x-auto font-mono text-xs text-slate-200 my-2">
                            <code {...props}>{children}</code>
                          </pre>
                        );
                      },
                      a({ href, children }) {
                        return (
                          <a
                            href={href}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-[#06B6D4] underline underline-offset-2 hover:text-[#67E8F9] transition-colors"
                          >
                            {children}
                          </a>
                        );
                      },
                    }}
                  >
                    {message.content}
                  </ReactMarkdown>
                </div>
              )
            )}

            {/* Rich Inline Product Cards */}
            {hasProducts && (
              <div className="space-y-3 pt-1">
                {message.products.map((product, idx) => (
                  <InlineProductCard key={product.id || idx} product={product} />
                ))}
              </div>
            )}

            {/* Rich Inline Comparison Table */}
            {hasComparison && (
              <div className="pt-1">
                <InlineComparisonTable comparison={message.comparison} />
              </div>
            )}

            {/* Assistant Action Bar: Copy, Regenerate, Timestamp */}
            {!message.isError && message.content && (
              <div className="flex items-center justify-between pt-1 text-[11px] font-mono text-slate-500">
                <div className="flex items-center gap-2 flex-wrap">
                  {timeLabel && <span>{timeLabel}</span>}
                  {message.isMock && (
                    <span className="text-[#A78BFA]">• Local Mock Preview</span>
                  )}
                  {!message.isMock && message.providerUsed === 'gemini' && (
                    <span className="text-[#06B6D4]">
                      • Gemini{message.modelUsed ? ` (${message.modelUsed})` : ''}
                    </span>
                  )}
                  {!message.isMock && message.providerUsed === 'catalog-fallback' && (
                    <span className="text-amber-400">
                      • Catalog Summary (AI temporarily unavailable)
                    </span>
                  )}
                </div>

                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={handleCopy}
                    className="inline-flex items-center gap-1 px-2 py-1 rounded-md text-slate-400 hover:text-white hover:bg-white/[0.06] transition-colors cursor-pointer"
                    title="Copy full response"
                    aria-label="Copy response"
                  >
                    {copied ? (
                      <>
                        <Check className="w-3.5 h-3.5 text-emerald-400" />
                        <span className="text-emerald-400 font-sans text-xs">Copied</span>
                      </>
                    ) : (
                      <>
                        <Copy className="w-3.5 h-3.5" />
                        <span className="font-sans text-xs">Copy</span>
                      </>
                    )}
                  </button>

                  {onRegenerate && isLatest && !isGenerating && (
                    <button
                      type="button"
                      onClick={() => onRegenerate(message)}
                      className="inline-flex items-center gap-1 px-2 py-1 rounded-md text-slate-400 hover:text-white hover:bg-white/[0.06] transition-colors cursor-pointer"
                      title="Regenerate this response"
                      aria-label="Regenerate response"
                    >
                      <RotateCcw className="w-3.5 h-3.5 text-[#06B6D4]" />
                      <span className="font-sans text-xs">Regenerate</span>
                    </button>
                  )}
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
