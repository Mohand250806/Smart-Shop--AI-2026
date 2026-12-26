import { useId } from 'react';

export default function Dropdown({
  label,
  value,
  onChange,
  options = [],
  hint,
  id: providedId,
  ...props
}) {
  const generatedId = useId();
  const selectId = providedId || generatedId;
  const hintId = hint ? `${selectId}-hint` : undefined;

  return (
    <div className="field-group">
      {label && (
        <label htmlFor={selectId} className="field-label">
          {label}
        </label>
      )}
      {hint && (
        <span id={hintId} className="field-hint">
          {hint}
        </span>
      )}
      <select
        id={selectId}
        className="select"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        aria-describedby={hintId}
        {...props}
      >
        {options.map((opt) => {
          const item = typeof opt === 'string' ? { value: opt, label: opt } : opt;
          return (
            <option key={item.value} value={item.value}>
              {item.label}
            </option>
          );
        })}
      </select>
    </div>
  );
}
