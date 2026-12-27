import React, { useEffect, useRef, useState } from 'react';
import ChatHeader from '../components/copilot/ChatHeader';
import CopilotEmptyState from '../components/copilot/CopilotEmptyState';
import CopilotMessage from '../components/copilot/CopilotMessage';
import CopilotInput from '../components/copilot/CopilotInput';
import { useDocumentTitle } from '../hooks/useDocumentTitle';
import { sendMessage } from '../services/chatService';

export default function AssistantPage() {
  useDocumentTitle('SMARTSHOP AI — Shopping Copilot');

  const [messages, setMessages] = useState([]);
  const [conversationId, setConversationId] = useState(null);
  const [isGenerating, setIsGenerating] = useState(false);
  const [liveAnnouncement, setLiveAnnouncement] = useState('');

  const streamRef = useRef(null);
  const messagesEndRef = useRef(null);
  const abortControllerRef = useRef(null);

  const scrollToBottom = (behavior = 'smooth') => {
    messagesEndRef.current?.scrollIntoView({ behavior, block: 'end' });
  };

  useEffect(() => {
    if (messages.length > 0) {
      scrollToBottom('smooth');
    }
  }, [messages, isGenerating]);

  useEffect(() => {
    return () => {
      abortControllerRef.current?.abort();
    };
  }, []);

  const handleNewChat = () => {
    abortControllerRef.current?.abort();
    abortControllerRef.current = null;
    setMessages([]);
    setConversationId(null);
    setIsGenerating(false);
    setLiveAnnouncement('Started a new chat thread.');
  };

  const executeChatRequest = async (cleanText, historySnapshot, pendingAssistantId) => {
    setIsGenerating(true);
    const controller = new AbortController();
    abortControllerRef.current = controller;

    try {
      const response = await sendMessage(cleanText, historySnapshot, {
        conversationId,
        signal: controller.signal,
      });

      if (response.conversationId) {
        setConversationId(response.conversationId);
      }

      setMessages((prev) =>
        prev.map((msg) =>
          msg.id === pendingAssistantId
            ? {
                ...msg,
                content: response.reply,
                timestamp: new Date().toISOString(),
                products: response.products || [],
                comparison: response.comparison || null,
                providerUsed: response.provider_used || null,
                modelUsed: response.model_used || null,
                dataSource: response.data_source || null,
                isMock: Boolean(response.is_mock),
                isError: false,
                retryPrompt: null,
              }
            : msg
        )
      );

      setLiveAnnouncement('SMARTSHOP AI replied.');
    } catch (err) {
      if (err?.name === 'AbortError') return;
      setMessages((prev) =>
        prev.map((msg) =>
          msg.id === pendingAssistantId
            ? {
                ...msg,
                content:
                  err?.message ||
                  'Unable to complete that request right now. Please try again.',
                timestamp: new Date().toISOString(),
                isError: true,
                retryPrompt: cleanText,
              }
            : msg
        )
      );
      setLiveAnnouncement('Error generating response.');
    } finally {
      setIsGenerating(false);
      abortControllerRef.current = null;
    }
  };

  const handleSend = async (promptText) => {
    const cleanText = promptText.trim();
    if (!cleanText || isGenerating) return;

    const nowIso = new Date().toISOString();
    const userMsg = {
      id: `usr-${Date.now()}`,
      role: 'user',
      content: cleanText,
      timestamp: nowIso,
    };

    const pendingAssistantId = `asst-${Date.now() + 1}`;
    const placeholderAssistant = {
      id: pendingAssistantId,
      role: 'assistant',
      content: '',
      timestamp: nowIso,
      products: [],
      comparison: null,
      isMock: false,
      isError: false,
    };

    const historySnapshot = [...messages, userMsg];
    setMessages([...historySnapshot, placeholderAssistant]);

    await executeChatRequest(cleanText, historySnapshot, pendingAssistantId);
  };

  const handleRetry = async (failedMessage) => {
    if (isGenerating || !failedMessage?.retryPrompt) return;

    const targetIndex = messages.findIndex((m) => m.id === failedMessage.id);
    const historyBefore = targetIndex > 0 ? messages.slice(0, targetIndex) : messages;

    setMessages((prev) =>
      prev.map((msg) =>
        msg.id === failedMessage.id
          ? { ...msg, content: '', isError: false }
          : msg
      )
    );

    await executeChatRequest(failedMessage.retryPrompt, historyBefore, failedMessage.id);
  };

  const handleRegenerate = async (assistantMsg) => {
    if (isGenerating) return;

    const targetIndex = messages.findIndex((m) => m.id === assistantMsg.id);
    if (targetIndex < 0) return;

    // Find the preceding user message
    const userMsg = messages
      .slice(0, targetIndex)
      .reverse()
      .find((m) => m.role === 'user');
    if (!userMsg?.content) return;

    const historyBefore = messages.slice(0, targetIndex);

    setMessages((prev) =>
      prev.map((msg) =>
        msg.id === assistantMsg.id
          ? {
              ...msg,
              content: '',
              isError: false,
              products: [],
              comparison: null,
            }
          : msg
      )
    );

    await executeChatRequest(userMsg.content, historyBefore, assistantMsg.id);
  };

  return (
    <div className="copilot-oled-surface relative flex flex-col flex-1 min-h-0 h-full w-full overflow-hidden bg-[#050508] text-slate-100 font-sans">
      {/* Subtle Ambient Violet / Cyan OLED Background Glow */}
      <div
        className="pointer-events-none fixed inset-0 z-0 overflow-hidden"
        aria-hidden="true"
      >
        <div className="absolute -top-40 left-1/2 -translate-x-1/2 w-[720px] h-[420px] rounded-full bg-[radial-gradient(circle,rgba(139,92,246,0.12)_0%,transparent_68%)]" />
        <div className="absolute -bottom-44 left-1/3 w-[640px] h-[380px] rounded-full bg-[radial-gradient(circle,rgba(6,182,212,0.09)_0%,transparent_70%)]" />
      </div>

      {/* 1. Compact Premium Header */}
      <ChatHeader onNewChat={handleNewChat} />

      {/* 2. Centered Conversation Area (max-width 820px) */}
      <section
        ref={streamRef}
        aria-label="Shopping Copilot Conversation"
        className="relative z-10 flex-1 overflow-y-auto overflow-x-hidden scroll-smooth"
      >
        <div className="min-h-full max-w-[820px] mx-auto px-3 sm:px-4 py-5 sm:py-8 flex flex-col">
          {messages.length === 0 ? (
            <CopilotEmptyState />
          ) : (
            <div className="flex flex-col gap-5 sm:gap-6 pb-4">
              {messages.map((msg, idx) => {
                const isLatestAssistant =
                  msg.role === 'assistant' &&
                  (idx === messages.length - 1 ||
                    idx === messages.map((m) => m.role).lastIndexOf('assistant'));

                return (
                  <CopilotMessage
                    key={msg.id || idx}
                    message={msg}
                    isGenerating={isGenerating && idx === messages.length - 1}
                    isLatest={isLatestAssistant}
                    onRetry={handleRetry}
                    onRegenerate={handleRegenerate}
                  />
                );
              })}
            </div>
          )}
          <div ref={messagesEndRef} className="h-2 shrink-0" />
        </div>
      </section>

      {/* Polite live region for assistive tech */}
      <div className="visually-hidden" aria-live="polite" aria-atomic="true">
        {liveAnnouncement}
      </div>

      {/* 3. Floating Chat Input */}
      <div className="relative z-10 shrink-0 bg-gradient-to-t from-[#050508] via-[#050508]/95 to-transparent pt-2">
        <CopilotInput onSend={handleSend} isGenerating={isGenerating} />
      </div>
    </div>
  );
}
