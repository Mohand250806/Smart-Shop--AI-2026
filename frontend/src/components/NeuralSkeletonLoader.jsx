export function NeuralProductCardSkeleton() {
  return (
    <div className="rounded-2xl border border-white/5 bg-slate-900/40 p-4 space-y-3 backdrop-blur-xl animate-neural-shimmer">
      <div className="aspect-[4/3] rounded-xl bg-slate-800/60" />
      <div className="space-y-2">
        <div className="h-4 w-1/3 rounded bg-slate-800/80" />
        <div className="h-5 w-4/5 rounded bg-slate-800/80" />
        <div className="h-6 w-1/2 rounded bg-slate-800/80" />
      </div>
      <div className="pt-2 flex items-center justify-between border-t border-white/5">
        <div className="h-4 w-1/4 rounded bg-slate-800/60" />
        <div className="h-7 w-20 rounded-lg bg-slate-800/80" />
      </div>
    </div>
  );
}

export function NeuralGridSkeleton({ count = 6 }) {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
      {Array.from({ length: count }).map((_, i) => (
        <NeuralProductCardSkeleton key={i} />
      ))}
    </div>
  );
}

export function NeuralDetailSkeleton() {
  return (
    <div className="space-y-8 animate-neural-shimmer">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
        <div className="aspect-[4/3] rounded-3xl bg-slate-900/60 border border-white/5" />
        <div className="space-y-4">
          <div className="h-5 w-1/4 rounded bg-slate-800" />
          <div className="h-9 w-3/4 rounded bg-slate-800" />
          <div className="h-8 w-1/3 rounded bg-slate-800" />
          <div className="h-24 w-full rounded-2xl bg-slate-900/50" />
        </div>
      </div>
      <div className="h-64 rounded-3xl bg-slate-900/50 border border-white/5" />
    </div>
  );
}
