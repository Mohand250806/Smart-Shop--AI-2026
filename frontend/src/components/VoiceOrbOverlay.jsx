import React, { useState, useEffect } from 'react';
import {
  X,
  Mic,
  Volume2,
  Sparkles,
  CheckCircle2,
  Radio,
  ArrowRight
} from 'lucide-react';
import { useShop } from '../context/ShopContext';

export default function VoiceOrbOverlay() {
  const { isVoiceOrbOpen, setIsVoiceOrbOpen, executeVoiceCommand } = useShop();
  const [transcript, setTranscript] = useState('Listening... Speak naturally or click a command below:');
  const [isProcessing, setIsProcessing] = useState(false);
  const [activeCommand, setActiveCommand] = useState(null);

  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === 'Escape' && isVoiceOrbOpen) {
        setIsVoiceOrbOpen(false);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isVoiceOrbOpen, setIsVoiceOrbOpen]);

  // Reset transcript when opened
  useEffect(() => {
    if (isVoiceOrbOpen) {
      setTranscript('Listening... Speak naturally or click a command below:');
      setIsProcessing(false);
      setActiveCommand(null);
    }
  }, [isVoiceOrbOpen]);

  if (!isVoiceOrbOpen) return null;

  const sampleVoiceCommands = [
    {
      text: 'Find noise-cancelling headphones under $350',
      description: 'Filters Audio category for high-performance ANC under budget'
    },
    {
      text: 'Show me deals on ergonomic workspace gear',
      description: 'Activates Price Drops filter for Workspace category'
    },
    {
      text: 'Add Sony WH-1000XM5 to my cart',
      description: 'Instant hands-free add to bag & opens Smart Cart'
    },
    {
      text: 'Compare Keychron keyboard with Logitech MX Master',
      description: 'Opens Side-by-Side AI Compare Matrix'
    },
    {
      text: 'Filter by price drops only',
      description: 'Shows items at verified historical lows'
    }
  ];

  const handleCommandClick = (cmdText) => {
    setActiveCommand(cmdText);
    setTranscript(`"${cmdText}"`);
    setIsProcessing(true);

    setTimeout(() => {
      executeVoiceCommand(cmdText);
      setIsProcessing(false);
      setIsVoiceOrbOpen(false);
    }, 900);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-2xl transition-all duration-300">
      {/* Close Button Top Right */}
      <button
        onClick={() => setIsVoiceOrbOpen(false)}
        className="absolute top-6 right-6 p-3 rounded-full bg-white/10 hover:bg-white/20 text-white transition-colors"
        title="Close Voice Assistant (Esc)"
      >
        <X className="w-5 h-5" />
      </button>

      {/* Main Voice Container */}
      <div className="w-full max-w-2xl flex flex-col items-center text-center">
        {/* Status Pill */}
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 text-emerald-400 border border-white/10 text-xs font-mono font-medium mb-6">
          <Radio className="w-3.5 h-3.5 animate-pulse" />
          <span>Ambient Neural Voice Assistant • Live</span>
        </div>

        {/* Central Breathing Animated Gradient Orb */}
        <div className="relative flex items-center justify-center my-6">
          {/* Outermost Pulsing Glow Ring */}
          <div className="absolute w-64 h-64 sm:w-72 sm:h-72 rounded-full bg-gradient-to-tr from-indigo-600/30 via-cyan-500/20 to-emerald-500/30 blur-2xl animate-pulse" />

          {/* Secondary Breathing Outer Halo */}
          <div className="absolute w-52 h-52 sm:w-60 sm:h-60 rounded-full bg-gradient-to-br from-indigo-500/40 to-emerald-400/40 blur-xl animate-orb-breath" />

          {/* Center Orb Core */}
          <div className="relative w-36 h-36 sm:w-44 sm:h-44 rounded-full bg-gradient-to-tr from-indigo-600 via-purple-600 to-emerald-400 p-1 shadow-2xl shadow-indigo-500/50 flex items-center justify-center animate-orb-breath">
            <div className="w-full h-full rounded-full bg-gradient-to-br from-zinc-950 via-slate-900 to-indigo-950 flex flex-col items-center justify-center relative overflow-hidden">
              {/* Internal Swirling Wave Overlay */}
              <div className="absolute inset-0 bg-gradient-to-t from-emerald-500/20 via-transparent to-indigo-500/30 animate-orb-spin opacity-70" />

              <Mic className={`w-10 h-10 sm:w-12 sm:h-12 text-white relative z-10 transition-transform ${isProcessing ? 'scale-110 text-emerald-400' : 'animate-pulse'}`} />

              <span className="text-[10px] font-mono tracking-widest uppercase text-slate-300 mt-1 relative z-10">
                {isProcessing ? 'PROCESSING' : 'LISTENING'}
              </span>
            </div>
          </div>
        </div>

        {/* Live Audio Equalizer Waveform Bars */}
        <div className="flex items-center justify-center gap-1.5 h-12 my-3">
          {[24, 40, 16, 48, 32, 20, 52, 28, 44, 18, 36, 48, 22, 38, 50, 26].map((initialHeight, idx) => (
            <div
              key={idx}
              className="w-1.5 rounded-full bg-gradient-to-t from-indigo-500 to-emerald-400 opacity-80"
              style={{
                height: `${initialHeight}px`,
                animation: `waveBar 1.2s ease-in-out infinite alternate`,
                animationDelay: `${(idx * 0.08).toFixed(2)}s`
              }}
            />
          ))}
        </div>

        {/* Live Transcript Display Box */}
        <div className="w-full mt-4 px-6 py-4 rounded-2xl bg-white/5 border border-white/10 backdrop-blur-md">
          <p className="text-base sm:text-lg font-medium text-white transition-all">
            {transcript}
          </p>
          {isProcessing && (
            <div className="mt-2 text-xs font-mono text-emerald-400 flex items-center justify-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5 animate-spin" />
              <span>Executing hands-free shopping intent...</span>
            </div>
          )}
        </div>

        {/* Clickable Simulated Voice Commands */}
        <div className="w-full mt-6 text-left">
          <div className="text-xs font-mono font-bold uppercase tracking-wider text-slate-400 mb-3 text-center">
            Or Click a Simulated Voice Command:
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            {sampleVoiceCommands.map((cmd, idx) => (
              <button
                key={idx}
                onClick={() => handleCommandClick(cmd.text)}
                disabled={isProcessing}
                className={`p-3 rounded-xl border text-left transition-all group flex items-start justify-between gap-3 ${
                  activeCommand === cmd.text
                    ? 'bg-emerald-500/20 border-emerald-400/80 text-white'
                    : 'bg-white/5 hover:bg-white/10 border-white/10 hover:border-indigo-400/60 text-slate-200'
                }`}
              >
                <div>
                  <div className="text-xs sm:text-sm font-semibold flex items-center gap-1.5">
                    <Volume2 className="w-3.5 h-3.5 text-indigo-400 flex-shrink-0" />
                    <span>"{cmd.text}"</span>
                  </div>
                  <div className="text-[11px] text-slate-400 mt-1">
                    {cmd.description}
                  </div>
                </div>
                <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-emerald-400 group-hover:translate-x-0.5 transition-all flex-shrink-0 mt-0.5" />
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
