export default function Button({
  children,
  variant = 'default',
  size = 'md',
  type = 'button',
  loading = false,
  disabled = false,
  className = '',
  ...props
}) {
  const variantClass = variant !== 'default' ? `btn--${variant}` : '';
  const sizeClass = size === 'sm' ? 'btn--sm' : '';
  return (
    <button
      type={type}
      className={`btn ${variantClass} ${sizeClass} ${className}`.trim()}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      {...props}
    >
      {loading ? 'Working...' : children}
    </button>
  );
}
