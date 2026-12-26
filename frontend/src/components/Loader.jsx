export function Spinner({ label = 'Loading content' }) {
  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        gap: '0.85rem',
        paddingBlock: '2.5rem',
      }}
    >
      <progress aria-label={label} className="loading-spinner" />
      <span className="text-muted mono" style={{ fontSize: '0.85rem' }}>
        {label}...
      </span>
    </div>
  );
}

export function ProductGridSkeleton({ count = 6 }) {
  return (
    <div className="product-grid" aria-busy="true" aria-label="Loading products">
      {Array.from({ length: count }).map((_, idx) => (
        <div key={idx} className="oled-card product-card">
          <div className="skeleton" style={{ aspectRatio: '4 / 3', inlineSize: '100%' }} />
          <div style={{ display: 'grid', gap: '0.65rem' }}>
            <div className="skeleton" style={{ blockSize: '1.1rem', inlineSize: '75%' }} />
            <div className="skeleton" style={{ blockSize: '0.9rem', inlineSize: '50%' }} />
            <div className="skeleton" style={{ blockSize: '1.4rem', inlineSize: '42%' }} />
          </div>
          <div className="skeleton" style={{ blockSize: '2.35rem', inlineSize: '100%' }} />
        </div>
      ))}
    </div>
  );
}
