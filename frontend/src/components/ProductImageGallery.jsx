import React, { useState, useRef, useEffect, useCallback } from 'react';
import {
  ChevronLeft,
  ChevronRight,
  Maximize2,
  X,
  Heart,
  ZoomIn,
  ImageOff,
} from 'lucide-react';

/**
 * Extract genuine product images from SerpApi / database records.
 * STRICT POLICY: Never inject stock photos, Unsplash URLs, or fake category perspectives.
 * Returns only genuine product image URLs.
 */
export function extractProductGalleryImages(product, selectedVariant) {
  const list = [];

  // 1. Primary product image
  if (product?.image_url) list.push(product.image_url);
  if (product?.image) list.push(product.image);
  if (product?.thumbnail) list.push(product.thumbnail);

  // 2. Variant images if user selected a variant
  if (selectedVariant?.image_url) list.push(selectedVariant.image_url);
  if (Array.isArray(selectedVariant?.images)) {
    selectedVariant.images.forEach((img) => img && list.push(img));
  }

  // 3. Additional product images array from API / backend
  if (Array.isArray(product?.images)) {
    product.images.forEach((img) => img && list.push(img));
  }
  if (Array.isArray(product?.specs_json?.images)) {
    product.specs_json.images.forEach((img) => img && list.push(img));
  }

  // 4. Multi-store offer images (genuine retailer images)
  if (Array.isArray(product?.prices)) {
    product.prices.forEach((p) => {
      if (p?.image_url) list.push(p.image_url);
    });
  }

  // 5. Filter unique valid strings, explicitly banning any Unsplash stock photos
  const cleanUrls = Array.from(
    new Set(
      list.filter(
        (u) =>
          typeof u === 'string' &&
          u.trim().length > 0 &&
          !u.includes('unsplash.com')
      )
    )
  );

  return cleanUrls;
}

export default function ProductImageGallery({
  product,
  selectedVariant,
  wishlisted = false,
  onToggleWishlist,
}) {
  const allImages = extractProductGalleryImages(product, selectedVariant);
  const [selectedIndex, setSelectedIndex] = useState(0);
  const [failedImages, setFailedImages] = useState(() => new Set());
  const [isZooming, setIsZooming] = useState(false);
  const [zoomCoords, setZoomCoords] = useState({ x: 50, y: 50 });
  const [isFullscreen, setIsFullscreen] = useState(false);

  const containerRef = useRef(null);

  // Reset selected image index and error set when product ID changes
  useEffect(() => {
    setSelectedIndex(0);
    setFailedImages(new Set());
  }, [product?.id]);

  // Handle image load error: track in failedImages rather than substituting a fake image
  const handleImageError = useCallback((url) => {
    setFailedImages((prev) => {
      const next = new Set(prev);
      next.add(url);
      return next;
    });
  }, []);

  // Filter out any image URLs that failed to load
  const validImages = allImages.filter((img) => !failedImages.has(img));
  const hasImages = validImages.length > 0;
  const hasMultipleImages = validImages.length > 1;

  // Safe selected image clamp
  const safeIndex = selectedIndex < validImages.length ? selectedIndex : 0;
  const currentImage = hasImages ? validImages[safeIndex] : null;

  const handlePrev = useCallback(() => {
    if (!hasMultipleImages) return;
    setSelectedIndex((prev) => (prev > 0 ? prev - 1 : validImages.length - 1));
  }, [hasMultipleImages, validImages.length]);

  const handleNext = useCallback(() => {
    if (!hasMultipleImages) return;
    setSelectedIndex((prev) => (prev < validImages.length - 1 ? prev + 1 : 0));
  }, [hasMultipleImages, validImages.length]);

  // Keyboard navigation for fullscreen lightbox modal
  useEffect(() => {
    const handleKeyDown = (e) => {
      if (isFullscreen) {
        if (e.key === 'Escape') setIsFullscreen(false);
        if (e.key === 'ArrowLeft') handlePrev();
        if (e.key === 'ArrowRight') handleNext();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isFullscreen, handlePrev, handleNext]);

  // Mouse move handler for interactive zoom lens
  const handleMouseMove = (e) => {
    if (!containerRef.current) return;
    const rect = containerRef.current.getBoundingClientRect();
    const x = Math.max(0, Math.min(100, ((e.clientX - rect.left) / rect.width) * 100));
    const y = Math.max(0, Math.min(100, ((e.clientY - rect.top) / rect.height) * 100));
    setZoomCoords({ x, y });
  };

  return (
    <div className="w-full flex flex-col space-y-3 select-none">
      {/* =========================================================================
          DESKTOP & TABLET GALLERY CONTAINER
          Desktop: Vertical thumbnails on the left + large main image in center
          Mobile: Large main image on top + horizontal thumbnails below
          ========================================================================= */}
      <div className="w-full flex flex-col md:flex-row gap-3 items-start">
        {/* =========================================================================
            1. VERTICAL THUMBNAIL STRIP (Desktop: Left column - Amazon / Flipkart standard)
            ========================================================================= */}
        {hasMultipleImages && (
          <div className="hidden md:flex flex-col gap-2 overflow-y-auto max-h-[440px] w-16 lg:w-20 shrink-0 pr-1 scrollbar-thin">
            {validImages.map((imgUrl, idx) => {
              const isSelected = safeIndex === idx;
              return (
                <button
                  key={idx}
                  type="button"
                  onClick={() => setSelectedIndex(idx)}
                  onMouseEnter={() => setSelectedIndex(idx)}
                  className={`relative w-16 h-16 lg:w-20 lg:h-20 rounded-xl overflow-hidden border-2 bg-white dark:bg-zinc-900 p-1 flex items-center justify-center shrink-0 transition-all duration-150 cursor-pointer ${
                    isSelected
                      ? 'border-indigo-600 dark:border-indigo-400 ring-2 ring-indigo-500/20 dark:ring-indigo-400/20 scale-102 shadow-xs'
                      : 'border-slate-200 dark:border-zinc-800 opacity-75 hover:opacity-100 hover:border-slate-400 dark:hover:border-zinc-600'
                  }`}
                  title={`View product perspective ${idx + 1}`}
                >
                  <img
                    src={imgUrl}
                    alt={`${product?.title || 'Product'} thumbnail ${idx + 1}`}
                    loading="lazy"
                    className="w-full h-full object-contain pointer-events-none"
                    onError={() => handleImageError(imgUrl)}
                  />
                </button>
              );
            })}
          </div>
        )}

        {/* =========================================================================
            2. MAIN LARGE PRODUCT IMAGE CONTAINER
            Clean white background, centered product image, hover zoom & fullscreen
            ========================================================================= */}
        <div
          ref={containerRef}
          onMouseEnter={() => hasImages && setIsZooming(true)}
          onMouseLeave={() => setIsZooming(false)}
          onMouseMove={handleMouseMove}
          className="relative flex-1 w-full aspect-[4/3] sm:aspect-square max-h-[440px] rounded-2xl bg-white dark:bg-[#18181B] border border-slate-200/90 dark:border-zinc-800 p-6 sm:p-8 flex items-center justify-center overflow-hidden shadow-xs cursor-crosshair group"
        >
          {hasImages ? (
            <div className="w-full h-full flex items-center justify-center overflow-hidden">
              <img
                src={currentImage}
                alt={product?.title || 'Product Image'}
                className={`max-h-full max-w-full object-contain drop-shadow-sm transition-transform duration-200 ease-out pointer-events-none ${
                  isZooming ? 'scale-180 sm:scale-200' : 'scale-100'
                }`}
                style={
                  isZooming
                    ? {
                        transformOrigin: `${zoomCoords.x}% ${zoomCoords.y}%`,
                      }
                    : undefined
                }
                onError={() => handleImageError(currentImage)}
              />
            </div>
          ) : (
            /* Clean, professional placeholder when no genuine image is available */
            <div className="w-full h-full flex flex-col items-center justify-center p-6 text-center">
              <div className="w-14 h-14 rounded-2xl bg-slate-100 dark:bg-zinc-800 border border-slate-200 dark:border-zinc-700 flex items-center justify-center mb-3">
                <ImageOff className="w-7 h-7 text-slate-400 dark:text-zinc-500" />
              </div>
              <span className="text-sm font-semibold text-slate-700 dark:text-zinc-300">
                Product image unavailable
              </span>
              <span className="text-xs text-slate-400 dark:text-zinc-500 mt-1 max-w-xs">
                Specifications and live store comparisons verified below
              </span>
            </div>
          )}

          {/* Floating Wishlist Heart Button (Top-Right) */}
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              onToggleWishlist?.();
            }}
            className={`absolute top-3.5 right-3.5 p-2 rounded-full border shadow-xs transition-all duration-150 z-20 cursor-pointer ${
              wishlisted
                ? 'bg-rose-50 border-rose-300 text-rose-600'
                : 'bg-white/95 dark:bg-zinc-800/95 border-slate-200 dark:border-zinc-700 text-slate-500 hover:text-rose-600 hover:scale-105'
            }`}
            title={wishlisted ? 'Saved in Wishlist' : 'Save to Wishlist'}
          >
            <Heart className={`w-4 h-4 ${wishlisted ? 'fill-rose-500 text-rose-500' : ''}`} />
          </button>

          {/* Fullscreen Expand Action Button (Top-Left) */}
          {hasImages && (
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                setIsFullscreen(true);
              }}
              className="absolute top-3.5 left-3.5 p-2 rounded-full bg-white/95 dark:bg-zinc-800/95 border border-slate-200 dark:border-zinc-700 text-slate-500 hover:text-indigo-600 dark:hover:text-indigo-400 shadow-xs transition-all duration-150 z-20 cursor-pointer hover:scale-105"
              title="Expand Fullscreen"
            >
              <Maximize2 className="w-3.5 h-3.5" />
            </button>
          )}

          {/* Previous Image Chevron Button */}
          {hasMultipleImages && (
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                handlePrev();
              }}
              className="absolute left-2.5 top-1/2 -translate-y-1/2 p-2 rounded-full bg-white/90 dark:bg-zinc-800/90 border border-slate-200/80 dark:border-zinc-700 text-slate-700 dark:text-zinc-200 hover:text-indigo-600 shadow-md transition-all duration-150 opacity-80 sm:opacity-0 group-hover:opacity-100 z-20 cursor-pointer hover:scale-105"
              title="Previous image"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
          )}

          {/* Next Image Chevron Button */}
          {hasMultipleImages && (
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                handleNext();
              }}
              className="absolute right-2.5 top-1/2 -translate-y-1/2 p-2 rounded-full bg-white/90 dark:bg-zinc-800/90 border border-slate-200/80 dark:border-zinc-700 text-slate-700 dark:text-zinc-200 hover:text-indigo-600 shadow-md transition-all duration-150 opacity-80 sm:opacity-0 group-hover:opacity-100 z-20 cursor-pointer hover:scale-105"
              title="Next image"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          )}

          {/* Subtle Hover Zoom Hint Badge (Bottom-Right) */}
          {hasImages && (
            <div className="absolute bottom-3 right-3 flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-white/85 dark:bg-zinc-900/85 backdrop-blur-xs border border-slate-200/60 dark:border-zinc-800 text-[10px] font-mono text-slate-600 dark:text-zinc-400 pointer-events-none transition-opacity duration-200 opacity-70 group-hover:opacity-100">
              <ZoomIn className="w-3 h-3 text-indigo-600 dark:text-indigo-400" />
              <span>Hover to Zoom • Click to Expand</span>
            </div>
          )}

          {/* Image Position Indicator */}
          {hasMultipleImages && (
            <div className="absolute bottom-3 left-3 px-2 py-0.5 rounded-md bg-slate-100/90 dark:bg-zinc-800/90 border border-slate-200/60 dark:border-zinc-700 text-[10px] font-mono font-bold text-slate-700 dark:text-zinc-300 pointer-events-none">
              {safeIndex + 1} / {validImages.length}
            </div>
          )}
        </div>
      </div>

      {/* =========================================================================
          3. HORIZONTAL THUMBNAILS CAROUSEL FOR MOBILE / SMALL SCREENS (md:hidden)
          ========================================================================= */}
      {hasMultipleImages && (
        <div className="flex md:hidden items-center gap-2 overflow-x-auto pb-1.5 scrollbar-thin w-full">
          {validImages.map((imgUrl, idx) => {
            const isSelected = safeIndex === idx;
            return (
              <button
                key={idx}
                type="button"
                onClick={() => setSelectedIndex(idx)}
                className={`relative w-14 h-14 rounded-xl overflow-hidden border-2 bg-white dark:bg-zinc-900 p-1 flex items-center justify-center shrink-0 transition-all duration-150 cursor-pointer ${
                  isSelected
                    ? 'border-indigo-600 dark:border-indigo-400 ring-2 ring-indigo-500/20 scale-102 shadow-xs'
                    : 'border-slate-200 dark:border-zinc-800 opacity-75 hover:opacity-100'
                }`}
                title={`View image ${idx + 1}`}
              >
                <img
                  src={imgUrl}
                  alt={`Thumbnail ${idx + 1}`}
                  loading="lazy"
                  className="w-full h-full object-contain pointer-events-none"
                  onError={() => handleImageError(imgUrl)}
                />
              </button>
            );
          })}
        </div>
      )}

      {/* =========================================================================
          4. FULLSCREEN LIGHTBOX MODAL
          High-res inspection modal with keyboard controls and genuine images
          ========================================================================= */}
      {isFullscreen && hasImages && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 bg-slate-950/90 backdrop-blur-md flex flex-col items-center justify-between p-4 sm:p-6"
          onClick={() => setIsFullscreen(false)}
        >
          {/* Modal Header */}
          <div
            className="w-full flex items-center justify-between text-white pb-3 border-b border-white/10"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center gap-2">
              <span className="text-xs font-mono font-bold px-2.5 py-0.5 rounded-full bg-white/10 border border-white/20">
                {safeIndex + 1} of {validImages.length}
              </span>
              <span className="text-xs sm:text-sm font-medium text-slate-300 truncate max-w-md hidden sm:inline">
                {product?.title}
              </span>
            </div>

            <button
              type="button"
              onClick={() => setIsFullscreen(false)}
              className="p-2 rounded-xl bg-white/10 hover:bg-white/20 text-white transition-colors cursor-pointer"
              title="Close Fullscreen (Esc)"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Large Hero Image Stage */}
          <div
            className="relative flex-1 w-full max-w-4xl flex items-center justify-center p-4 my-auto overflow-hidden"
            onClick={(e) => e.stopPropagation()}
          >
            <img
              src={currentImage}
              alt={product?.title || 'Fullscreen Preview'}
              className="max-h-[75vh] max-w-full object-contain rounded-xl select-none"
            />

            {/* Navigation Arrows */}
            {hasMultipleImages && (
              <>
                <button
                  type="button"
                  onClick={handlePrev}
                  className="absolute left-2 top-1/2 -translate-y-1/2 p-3 rounded-full bg-white/15 hover:bg-white/30 text-white border border-white/20 backdrop-blur-xs transition-all cursor-pointer"
                  title="Previous image (Left Arrow)"
                >
                  <ChevronLeft className="w-6 h-6" />
                </button>
                <button
                  type="button"
                  onClick={handleNext}
                  className="absolute right-2 top-1/2 -translate-y-1/2 p-3 rounded-full bg-white/15 hover:bg-white/30 text-white border border-white/20 backdrop-blur-xs transition-all cursor-pointer"
                  title="Next image (Right Arrow)"
                >
                  <ChevronRight className="w-6 h-6" />
                </button>
              </>
            )}
          </div>

          {/* Bottom Thumbnails Strip in Modal */}
          {hasMultipleImages && (
            <div
              className="flex items-center gap-2 overflow-x-auto max-w-full py-2 px-3 rounded-2xl bg-white/5 border border-white/10 scrollbar-thin"
              onClick={(e) => e.stopPropagation()}
            >
              {validImages.map((imgUrl, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => setSelectedIndex(idx)}
                  className={`w-12 h-12 rounded-xl overflow-hidden border-2 p-1 bg-white shrink-0 transition-all cursor-pointer ${
                    safeIndex === idx
                      ? 'border-indigo-400 ring-2 ring-indigo-400/40 scale-105'
                      : 'border-white/20 opacity-50 hover:opacity-100'
                  }`}
                >
                  <img
                    src={imgUrl}
                    alt={`Thumbnail ${idx + 1}`}
                    className="w-full h-full object-contain"
                  />
                </button>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
