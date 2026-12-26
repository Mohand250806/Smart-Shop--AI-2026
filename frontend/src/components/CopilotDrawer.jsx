import React, { useState, useEffect, useRef } from 'react';
import {
  X,
  Bot,
  Send,
  Sparkles,
  ShoppingBag,
  BrainCircuit,
  Mic,
  ArrowRight
} from 'lucide-react';
import { useShop } from '../context/ShopContext';

export default function CopilotDrawer() {
  const {
    isCopilotOpen,
    setIsCopilotOpen,
    products,
    addToCart,
    openInsights,
    setIsVoiceOrbOpen
  } = useShop();

  const [messages, setMessages] = useState([
    {
      id: 'cp-init',
      sender: 'ai',
      text: "👋 Hi! I'm your SmartShop AI Copilot. Ask me about deals, specs, or compatibility across our verified catalog.",
      timestamp: 'Just now',
      recommendedProductIds: ['prod-sony-xm5', 'prod-keychron-q1']
    }
  ]);
  const [inputVal, setInputVal] = useState('');
  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  if (!isCopilotOpen) return null;

  const quickChips = [
    'Best value ANC headphones',
    'Ergonomic setup under $400',
    'Pour-over coffee essentials',
    'How does 10% Bundle work?'
  ];

  const handleSend = (textToSend = inputVal) => {
    if (!textToSend.trim()) return;

    const userMessage = {
      id: `usr-${Date.now()}`,
      sender: 'user',
      text: textToSend,
      timestamp: 'Just now'
    };

    setMessages(prev => [...prev, userMessage]);
    setInputVal('');

    setTimeout(() => {
      const lower = textToSend.toLowerCase();
      let reply = '';
      let recIds = [];

      if (lower.includes('bundle') || lower.includes('discount')) {
        reply = "🎉 The 10% Smart Bundle Discount applies automatically as soon as you have 2 or more items in your cart! No manual promo code is required, and coupon SMARTSHOP10 is locked in.";
      } else if (lower.includes('headphone') || lower.includes('anc') || lower.includes('audio')) {
        reply = "Top ANC Audio Picks:\n• Sony WH-1000XM5 ($328, -18% price drop, 30h battery)\n• Bose QC Ultra Earbuds ($249, -17% discount, spatial audio).\nBoth are at historical 90-day lows right now!";
        recIds = ['prod-sony-xm5', 'prod-bose-qc-ultra'];
      } else if (lower.includes('setup') || lower.includes('chair') || lower.includes('desk') || lower.includes('400')) {
        reply = "For an executive workstation, Herman Miller Embody ($1,445, -19%) is the gold-standard. For a complete desk trio under $400, I recommend the Keychron Q1 Pro ($198) + Logitech MX Master 3S ($99) + Grovemade Desk Mat ($38) = $335!";
        recIds = ['prod-keychron-q1', 'prod-logi-mx', 'prod-desk-mat'];
      } else if (lower.includes('coffee') || lower.includes('morning') || lower.includes('pour')) {
        reply = "Your morning ritual essentials:\n• Fellow Stagg EKG Gooseneck Kettle ($165, -15%)\n• Scandinavian Merino Wool Throw ($115)\nBoth feature artisan craftmanship with 96%+ verified buyer ratings.";
        recIds = ['prod-fellow-stagg', 'prod-scandi-throw'];
      } else {
        reply = `I searched our catalog for "${textToSend}". Here are the top-scoring AI recommendations matching verified historical price drops:`;
        recIds = ['prod-sony-xm5', 'prod-fellow-stagg'];
      }

      setMessages(prev => [
        ...prev,
        {
          id: `ai-${Date.now()}`,
          sender: 'ai',
          text: reply,
          timestamp: 'Just now',
          recommendedProductIds: recIds
        }
      ]);
    }, 600);
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/60 backdrop-blur-xs transition-opacity animate-fade-in">
      <div className="relative w-full max-w-md h-full bg-white dark:bg-zinc-900 border-l border-slate-200 dark:border-zinc-800 shadow-2xl flex flex-col">
        {/* Drawer Header */}
        <div className="p-4 sm:p-5 border-b border-slate-200 dark:border-zinc-800 flex items-center justify-between bg-slate-50 dark:bg-zinc-850">
          <div className="flex items-center gap-2.5">
            <div className="h-8 w-8 rounded-xl bg-indigo-600 text-white flex items-center justify-center">
              <Bot className="w-4 h-4" />
            </div>
            <div>
              <h2 className="text-sm sm:text-base font-bold text-slate-900 dark:text-white">
                AI Shopping Copilot
              </h2>
              <div className="flex items-center gap-1.5 text-[11px] text-emerald-600 dark:text-emerald-400 font-medium">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse" />
                Live Shopping Assistant
              </div>
            </div>
          </div>

          <button
            onClick={() => setIsCopilotOpen(false)}
            className="p-2 rounded-xl text-slate-400 hover:text-slate-700 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-zinc-800 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Quick Prompt Chips */}
        <div className="p-3 border-b border-slate-100 dark:border-zinc-800/80 flex items-center gap-1.5 overflow-x-auto scrollbar-none bg-white dark:bg-zinc-900">
          {quickChips.map((chip, idx) => (
            <button
              key={idx}
              onClick={() => handleSend(chip)}
              className="px-2.5 py-1 rounded-lg text-[11px] font-semibold whitespace-nowrap bg-slate-100 dark:bg-zinc-800 text-slate-700 dark:text-zinc-300 hover:bg-indigo-50 dark:hover:bg-indigo-950 hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors"
            >
              {chip}
            </button>
          ))}
        </div>

        {/* Message Thread */}
        <div className="flex-1 p-4 overflow-y-auto space-y-4">
          {messages.map((msg) => (
            <div
              key={msg.id}
              className={`flex gap-2.5 ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              {msg.sender === 'ai' && (
                <div className="h-6 w-6 rounded-lg bg-indigo-600 text-white flex items-center justify-center flex-shrink-0 text-xs mt-1">
                  <Sparkles className="w-3 h-3" />
                </div>
              )}

              <div
                className={`max-w-[85%] rounded-2xl p-3 text-xs sm:text-sm leading-relaxed ${
                  msg.sender === 'user'
                    ? 'bg-indigo-600 text-white rounded-br-xs'
                    : 'bg-slate-100 dark:bg-zinc-800 text-slate-800 dark:text-zinc-200 rounded-bl-xs border border-slate-200/80 dark:border-zinc-700/80'
                }`}
              >
                <p className="whitespace-pre-line">{msg.text}</p>

                {/* Inline Product Cards */}
                {msg.recommendedProductIds && msg.recommendedProductIds.length > 0 && (
                  <div className="mt-3 pt-2.5 border-t border-slate-200 dark:border-zinc-700 space-y-2">
                    {msg.recommendedProductIds.map(prodId => {
                      const prod = products.find(p => p.id === prodId);
                      if (!prod) return null;
                      return (
                        <div
                          key={prod.id}
                          className="flex items-center justify-between gap-2 p-2 rounded-xl bg-white dark:bg-zinc-900 border border-slate-200 dark:border-zinc-800 shadow-xs"
                        >
                          <div className="flex items-center gap-2 min-w-0">
                            <img
                              src={prod.image}
                              alt={prod.name}
                              className="h-10 w-10 rounded-lg object-cover flex-shrink-0"
                            />
                            <div className="min-w-0">
                              <div className="text-xs font-bold text-slate-900 dark:text-white truncate">
                                {prod.name}
                              </div>
                              <div className="text-xs font-mono font-bold text-emerald-600 dark:text-emerald-400">
                                ${prod.price}{' '}
                                {prod.originalPrice > prod.price && (
                                  <span className="text-[10px] text-slate-400 line-through">
                                    ${prod.originalPrice}
                                  </span>
                                )}
                              </div>
                            </div>
                          </div>

                          <div className="flex items-center gap-1 flex-shrink-0">
                            <button
                              onClick={() => {
                                setIsCopilotOpen(false);
                                openInsights(prod);
                              }}
                              className="p-1.5 rounded-lg bg-slate-100 dark:bg-zinc-800 text-slate-600 dark:text-zinc-300 hover:text-indigo-600"
                              title="View Insights"
                            >
                              <BrainCircuit className="w-3.5 h-3.5" />
                            </button>
                            <button
                              onClick={() => addToCart(prod, 1)}
                              className="p-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white"
                              title="Add to Bag"
                            >
                              <ShoppingBag className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}

                <span className="block text-[10px] text-right mt-1 opacity-60">
                  {msg.timestamp}
                </span>
              </div>
            </div>
          ))}
          <div ref={messagesEndRef} />
        </div>

        {/* Input Bar */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleSend();
          }}
          className="p-3 border-t border-slate-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 flex items-center gap-2"
        >
          <button
            type="button"
            onClick={() => {
              setIsCopilotOpen(false);
              setIsVoiceOrbOpen(true);
            }}
            className="p-2 text-indigo-600 hover:bg-indigo-50 dark:hover:bg-indigo-950/60 rounded-xl transition-colors"
            title="Voice Input"
          >
            <Mic className="w-4 h-4" />
          </button>

          <input
            type="text"
            value={inputVal}
            onChange={(e) => setInputVal(e.target.value)}
            placeholder="Ask Copilot anything..."
            className="flex-1 py-2 px-3 rounded-xl bg-slate-100 dark:bg-zinc-800 text-xs sm:text-sm text-slate-900 dark:text-white placeholder:text-slate-400 focus:outline-none focus:ring-1 focus:ring-indigo-500"
          />

          <button
            type="submit"
            disabled={!inputVal.trim()}
            className="p-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-40 text-white transition-colors"
          >
            <Send className="w-4 h-4" />
          </button>
        </form>
      </div>
    </div>
  );
}
