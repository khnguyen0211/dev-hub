// Segmented control: one choice out of a few (theme, language, filters). Mockup `.seg`.
import type { ReactNode } from "react";

export type SegOption<T extends string> = { value: T; label: ReactNode; count?: number; title?: string };

export function Seg<T extends string>({ options, value, onChange, mini, label }: {
  options: SegOption<T>[]; value: T; onChange: (value: T) => void; mini?: boolean; label: string;
}) {
  return (
    <div className={mini ? "seg mini" : "seg"} role="radiogroup" aria-label={label}>
      {options.map((option) => (
        <button
          key={option.value}
          type="button"
          role="radio"
          aria-checked={option.value === value}
          className={option.value === value ? "on" : undefined}
          title={option.title}
          onClick={() => onChange(option.value)}
        >
          {option.label}
          {option.count !== undefined && <span className="n">{option.count}</span>}
        </button>
      ))}
    </div>
  );
}
