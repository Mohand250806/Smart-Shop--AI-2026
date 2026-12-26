import React from "react";
import { Link, useNavigate } from "react-router-dom";
import { Sparkles, LayoutDashboard, Cpu, Search, Tag, MessageSquare } from "lucide-react";

/**
 * FloatingNavbar — Centered Rounded Pill Navbar for Futuristic AI Nexus Landing Page
 * Left: Swirling violet/cyan S emblem + SMARTSHOP AI brand text
 * Center: Gradient-highlighted SMARTSHOP AI title
 * Right: Translucent Dashboard button opening main application workspace
 */
export default function FloatingNavbar({ onOpenDashboard }) {
  const navigate = useNavigate();

  const handleDashboardClick = () => {
    if (onOpenDashboard) {
      onOpenDashboard();
    } else {
      navigate("/products");
    }
  };

  return (
    <header className="fixed top-4 md:top-6 left-0 right-0 z-50 flex justify-center px-4 pointer-events-none">
      <div className="pointer-events-auto flex items-center justify-between w-full max-w-4xl px-4 py-2.5 rounded-full bg-[#0a0d1a]/80 backdrop-blur-xl border border-violet-500/25 shadow-[0_0_24px_rgba(139,92,246,0.22)] transition-all duration-300 hover:border-violet-400/40 hover:shadow-[0_0_32px_rgba(139,92,246,0.3)]">
        {/* Left: Swirling S Emblem & Brand */}
        <Link to="/" className="flex items-center gap-2.5 group">
          <div className="relative w-8 h-8 rounded-full flex items-center justify-center p-[1px] bg-gradient-to-tr from-violet-600 via-fuchsia-500 to-cyan-400 animate-spin-slow shadow-[0_0_12px_rgba(139,92,246,0.5)]">
            <div className="w-full h-full rounded-full bg-[#05050A] flex items-center justify-center">
              <span className="font-mono font-black text-xs text-transparent bg-clip-text bg-gradient-to-r from-violet-400 to-cyan-300">
                S
              </span>
            </div>
          </div>
          <div className="flex flex-col leading-tight">
            <span className="font-mono font-bold tracking-wider text-xs md:text-sm text-slate-100 group-hover:text-cyan-300 transition-colors">
              SMARTSHOP<span className="text-cyan-400">.AI</span>
            </span>
            <span className="text-[9px] uppercase tracking-widest text-violet-400/80 font-mono hidden sm:inline-block">
              Neural Nexus
            </span>
          </div>
        </Link>

        {/* Center: Gradient-Highlighted Title & Quick Nav */}
        <div className="hidden md:flex items-center gap-6">
          <div className="flex items-center gap-1.5 px-3 py-1 rounded-full bg-violet-500/10 border border-violet-500/20">
            <Sparkles className="w-3.5 h-3.5 text-violet-400 animate-pulse" />
            <span className="text-xs font-medium tracking-wide bg-gradient-to-r from-violet-300 via-fuchsia-200 to-cyan-300 bg-clip-text text-transparent">
              FUTURISTIC AI NEXUS
            </span>
          </div>

          <nav className="flex items-center gap-4 text-xs font-mono text-slate-400">
            <Link to="/products" className="hover:text-cyan-300 transition-colors flex items-center gap-1">
              <Search className="w-3 h-3 text-cyan-400" />
              <span>Catalog</span>
            </Link>
            <Link to="/offers" className="hover:text-amber-300 transition-colors flex items-center gap-1">
              <Tag className="w-3 h-3 text-amber-400" />
              <span>Deals</span>
            </Link>
            <Link to="/assistant" className="hover:text-violet-300 transition-colors flex items-center gap-1">
              <Cpu className="w-3 h-3 text-violet-400" />
              <span>Copilot</span>
            </Link>
          </nav>
        </div>

        {/* Right: Translucent Dashboard Button */}
        <div className="flex items-center gap-2">
          <button
            onClick={handleDashboardClick}
            className="flex items-center gap-2 px-4 py-1.5 rounded-full text-xs font-mono font-semibold text-cyan-200 bg-cyan-500/10 hover:bg-cyan-500/20 border border-cyan-400/30 hover:border-cyan-400/60 shadow-[0_0_16px_rgba(34,211,238,0.2)] hover:shadow-[0_0_24px_rgba(34,211,238,0.4)] transition-all cursor-pointer group active:scale-95"
          >
            <LayoutDashboard className="w-3.5 h-3.5 text-cyan-400 group-hover:rotate-12 transition-transform" />
            <span>Dashboard</span>
            <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-ping hidden sm:inline-block" />
          </button>
        </div>
      </div>
    </header>
  );
}
