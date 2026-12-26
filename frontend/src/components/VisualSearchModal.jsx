import React, { useState } from 'react';
import {
  X,
  Camera,
  UploadCloud,
  Sparkles,
  ShoppingBag,
  Check,
  ArrowRight,
  Eye,
  ScanLine
} from 'lucide-react';
import { useShop } from '../context/ShopContext';
import { SAMPLE_VISUAL_SCENES } from '../data/mockProducts';

export default function VisualSearchModal() {
  const { isVisualSearchOpen, setIsVisualSearchOpen, products, addToCart, openInsights } = useShop();
  const [selectedScene, setSelectedScene] = useState(SAMPLE_VISUAL_SCENES[0]);
  const [isScanning, setIsScanning] = useState(false);
  const [dragActive, setDragActive] = useState(false);

  if (!isVisualSearchOpen) return null;

  const handleSelectScene = (scene) => {
    setSelectedScene(scene);
    setIsScanning(true);
    setTimeout(() => {
      setIsScanning(false);
    }, 600);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragActive(false);
    setIsScanning(true);
    // Switch to first scene as simulated custom image match
    setSelectedScene(SAMPLE_VISUAL_SCENES[0]);
    setTimeout(() => {
      setIsScanning(false);
    }, 700);
  };

  const matchedProducts = products.filter(p =>
    selectedScene?.matchedProductIds?.includes(p.id)
  );

  const handleAddAll = () => {
    matchedProducts.forEach(prod => addToCart(prod, 1));
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-md overflow-y-auto">
      <div className="relative w-full max-w-4xl my-8 rounded-3xl bg-white dark:bg-zinc-900 border border-slate-200 dark:border-zinc-800 shadow-2xl overflow-hidden animate-fade-in-up">
        {/* Modal Header */}
        <div className="p-5 sm:p-6 border-b border-slate-200 dark:border-zinc-800 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-xl bg-indigo-50 dark:bg-indigo-950/80 text-indigo-600 dark:text-indigo-400 flex items-center justify-center">
              <Camera className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-black text-slate-900 dark:text-white font-display">
                AI Visual & Scene Recognition
              </h2>
              <p className="text-xs text-slate-500 dark:text-zinc-400">
                Match entire aesthetic rooms or gear packs from photos with computer vision.
              </p>
            </div>
          </div>

          <button
            onClick={() => setIsVisualSearchOpen(false)}
            className="p-2 rounded-xl text-slate-400 hover:text-slate-700 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-zinc-800 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Modal Body */}
        <div className="p-5 sm:p-6 space-y-6">
          {/* Drag & Drop Upload Zone */}
          <div
            onDragOver={(e) => { e.preventDefault(); setDragActive(true); }}
            onDragLeave={() => setDragActive(false)}
            onDrop={handleDrop}
            onClick={() => handleSelectScene(SAMPLE_VISUAL_SCENES[1])}
            className={`p-6 rounded-2xl border-2 border-dashed text-center cursor-pointer transition-all duration-200 ${
              dragActive
                ? 'border-indigo-500 bg-indigo-50/50 dark:bg-indigo-950/30 scale-[0.99]'
                : 'border-slate-300 dark:border-zinc-700 hover:border-indigo-400 bg-slate-50/50 dark:bg-zinc-800/30'
            }`}
          >
            <UploadCloud className="w-8 h-8 text-indigo-500 mx-auto mb-2" />
            <div className="text-sm font-bold text-slate-800 dark:text-zinc-200">
              Drag & drop any photo or click to test AI scene analysis
            </div>
            <div className="text-xs text-slate-400 mt-1">
              Supports PNG, JPG, WebP up to 25MB • Automatically segments individual objects
            </div>
          </div>

          {/* 3 Instant Sample Scene Cards */}
          <div>
            <div className="text-xs font-mono font-bold uppercase tracking-wider text-slate-400 mb-3">
              Or Select an Instant AI Scene Archetype:
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              {SAMPLE_VISUAL_SCENES.map((scene) => {
                const isSelected = selectedScene.id === scene.id;
                return (
                  <button
                    key={scene.id}
                    onClick={() => handleSelectScene(scene)}
                    className={`relative p-3 rounded-2xl border text-left transition-all duration-200 overflow-hidden group ${
                      isSelected
                        ? 'border-indigo-600 dark:border-indigo-500 ring-2 ring-indigo-500/20 bg-indigo-50/30 dark:bg-indigo-950/30'
                        : 'border-slate-200 dark:border-zinc-800 hover:border-slate-300 dark:hover:border-zinc-700 bg-white dark:bg-zinc-900'
                    }`}
                  >
                    <div className="aspect-16/9 w-full rounded-xl overflow-hidden mb-2.5 relative bg-slate-100">
                      <img
                        src={scene.image}
                        alt={scene.title}
                        className="h-full w-full object-cover group-hover:scale-105 transition-transform duration-300"
                      />
                      <span className="absolute top-1.5 right-1.5 px-2 py-0.5 rounded-full text-[10px] font-mono font-bold bg-black/75 text-emerald-300 backdrop-blur-xs">
                        {scene.confidence}% Match
                      </span>
                    </div>

                    <div className="font-bold text-xs sm:text-sm text-slate-900 dark:text-white">
                      {scene.title}
                    </div>
                    <div className="text-[11px] text-slate-500 dark:text-zinc-400 line-clamp-1 mt-0.5">
                      {scene.subtitle}
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Detected Objects Results Header */}
          <div className="pt-2">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b border-slate-200 dark:border-zinc-800">
              <div>
                <div className="flex items-center gap-2">
                  <ScanLine className="w-4 h-4 text-emerald-500" />
                  <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                    AI Visual Matches ({matchedProducts.length} detected products)
                  </h3>
                </div>
                <p className="text-xs text-slate-500 dark:text-zinc-400 mt-0.5">
                  Extracted from <span className="font-semibold text-slate-700 dark:text-zinc-200">{selectedScene.title}</span> • {selectedScene.confidence}% Vision Confidence
                </p>
              </div>

              <button
                onClick={handleAddAll}
                className="flex items-center justify-center gap-1.5 px-4 py-2 rounded-xl text-xs font-extrabold bg-emerald-600 hover:bg-emerald-700 text-white shadow-xs transition-colors"
              >
                <ShoppingBag className="w-3.5 h-3.5" />
                <span>Add All ({matchedProducts.length}) to Bag</span>
              </button>
            </div>

            {/* Matched Products Grid */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mt-4">
              {matchedProducts.map((product) => (
                <div
                  key={product.id}
                  className="flex items-center justify-between gap-3 p-3 rounded-2xl bg-slate-50 dark:bg-zinc-800/50 border border-slate-200 dark:border-zinc-800 hover:border-indigo-400 transition-colors"
                >
                  <div
                    onClick={() => {
                      setIsVisualSearchOpen(false);
                      openInsights(product);
                    }}
                    className="flex items-center gap-3 min-w-0 cursor-pointer flex-1"
                  >
                    <img
                      src={product.image}
                      alt={product.name}
                      className="h-14 w-14 rounded-xl object-cover flex-shrink-0"
                    />
                    <div className="min-w-0">
                      <div className="flex items-center gap-1.5 mb-0.5">
                        <span className="text-[10px] font-mono uppercase text-slate-400 font-semibold">
                          {product.brand}
                        </span>
                        <span className="text-[10px] px-1.5 rounded-full bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 font-bold">
                          {product.matchScore}% Match
                        </span>
                      </div>
                      <div className="text-xs font-bold text-slate-900 dark:text-white truncate">
                        {product.name}
                      </div>
                      <div className="font-mono text-sm font-black text-slate-900 dark:text-white mt-0.5">
                        ${product.price}
                      </div>
                    </div>
                  </div>

                  <button
                    onClick={() => addToCart(product, 1)}
                    className="flex items-center gap-1 px-3 py-2 rounded-xl text-xs font-bold bg-slate-900 dark:bg-white text-white dark:text-zinc-900 hover:bg-emerald-600 dark:hover:bg-emerald-500 hover:text-white transition-colors flex-shrink-0"
                  >
                    <ShoppingBag className="w-3.5 h-3.5" />
                    <span>+ Bag</span>
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
