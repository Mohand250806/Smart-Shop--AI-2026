import React, { useEffect, useId, useRef, useState } from 'react';
import { ArrowUp } from 'lucide-react';
import { isImeComposing } from '../../utils/formatters';

export default function CopilotInput({
  onSend,
  isGenerating = false,
  disabled = false,
}) {
  const [text, setText] = useState('');
  const textareaRef = useRef(null);
  const inputId = useId();

  // Fallback auto-resize only for browsers without CSS field-sizing: content
  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    const supportsFieldSizing =
      typeof CSS !== 'undefined' &&
      typeof CSS.supports === 'function' &&
      CSS.supports('field-sizing', 'content');

    if (supportsFieldSizing) return;

    el.style.height = 'auto';
    const nextHeight = Math.min(Math.max(el.scrollHeight, 28), 160);
    el.style.height = `${nextHeight}px`;
  }, [text]);

  const handleSubmit = (e) => {
    e.preventDefault();
    const trimmed = text.trim();
    if (!trimmed || isGenerating || disabled) return;
    onSend(trimmed);
    setText('');
    if (textareaRef.current) {
      textareaRef.current.style.height = '';
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      if (isImeComposing(e)) return;
      e.currentTarget.form?.requestSubmit();
    }
  };

  const canSend = Boolean(text.trim()) && !isGenerating && !disabled;

  return (
    <div className="w-full max-w-[820px] mx-auto px-4 pb-4 sm:pb-6 pt-2">
      <div className="copilot-input-shell relative rounded-2xl p-[1px] transition-all duration-200">
        <form
          onSubmit={handleSubmit}
          className="relative flex items-end gap-2.5 rounded-[15px] bg-[#0D1017]/90 backdrop-blur-xl px-3.5 py-2.5 sm:px-4 sm:py-3"
        >
          <label htmlFor={inputId} className="visually-hidden">
            Ask SMARTSHOP AI
          </label>

          <textarea
            id={inputId}
            ref={textareaRef}
            rows={1}
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={disabled}
            placeholder="Ask SMARTSHOP AI..."
            className="copilot-textarea flex-1 bg-transparent text-sm sm:text-[15px] text-slate-100 placeholder:text-slate-500 border-none outline-none focus-visible:outline-none leading-relaxed"
          />

          <button
            type="submit"
            disabled={!canSend}
            aria-label="Send message"
            className={`shrink-0 flex h-9 w-9 items-center justify-center rounded-xl transition-all duration-200 ${
              canSend
                ? 'bg-gradient-to-tr from-[#8B5CF6] to-[#06B6D4] text-white shadow-[0_0_18px_rgba(6,182,212,0.4)] hover:shadow-[0_0_24px_rgba(139,92,246,0.55)] active:scale-95 cursor-pointer'
                : 'bg-[#131722] border border-white/[0.08] text-slate-500 opacity-60 cursor-not-allowed'
            }`}
          >
            <ArrowUp className="h-4 w-4" aria-hidden="true" />
          </button>
        </form>
      </div>
    </div>
  );
}
