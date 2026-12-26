import { Link, useLocation } from 'react-router-dom';
import { Bot } from 'lucide-react';
import EcommerceHeader from './EcommerceHeader';
import ErrorBoundary from './ErrorBoundary';
import Footer from './Footer';

export default function AppShell({ children }) {
  const location = useLocation();

  const isAssistantPage =
    location.pathname === '/assistant' || location.pathname === '/ai-assistant';

  // Landing page renders its own EcommerceHeader and Footer
  if (location.pathname === '/') {
    return <>{children}</>;
  }

  return (
    <div
      className={`bg-[#F8FAFC] dark:bg-[#050508] text-slate-900 dark:text-slate-100 flex flex-col font-sans transition-colors duration-200 ${
        isAssistantPage ? 'h-dvh overflow-hidden bg-[#050508] text-slate-100' : 'min-h-screen'
      }`}
    >
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:p-2 focus:bg-indigo-600 focus:text-white"
      >
        Skip to main content
      </a>

      {/* Universal E-Commerce & Section Navigation Header */}
      <EcommerceHeader />

      {/* Main Content Canvas Area */}
      <main
        id="main-content"
        tabIndex={-1}
        className={`flex-1 focus:outline-none ${
          isAssistantPage ? 'min-h-0 flex flex-col overflow-hidden' : 'pb-16'
        }`}
      >
        <ErrorBoundary>{children}</ErrorBoundary>
      </main>

      {/* Floating Compact Shopping Copilot Shortcut (hidden when already on Shopping Copilot) */}
      {!isAssistantPage && (
        <div className="fixed bottom-5 right-5 z-40">
          <Link
            to="/assistant"
            className="group flex items-center gap-2 px-4 py-2.5 rounded-full bg-[#0D1017]/95 hover:bg-[#131722] text-white shadow-[0_0_24px_rgba(6,182,212,0.28)] hover:shadow-[0_0_28px_rgba(139,92,246,0.4)] transition-all duration-200 active:scale-95 border border-[#06B6D4]/40 backdrop-blur-xl"
            aria-label="Open Shopping Copilot"
          >
            <div className="relative flex items-center justify-center">
              <Bot className="w-4 h-4 text-[#06B6D4] group-hover:scale-110 transition-transform" />
              <span className="absolute -top-1 -right-1 flex h-2 w-2 rounded-full bg-[#10B981]" />
            </div>
            <span className="text-xs font-semibold tracking-tight">
              Shopping Copilot
            </span>
          </Link>
        </div>
      )}

      {/* Professional Footer (hidden on full-height Shopping Copilot chat view) */}
      {!isAssistantPage && <Footer />}
    </div>
  );
}
