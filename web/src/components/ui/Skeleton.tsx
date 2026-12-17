// Loading placeholder bars; motion stops under prefers-reduced-motion (base.css).
export function Skeleton({ lines = 3, width }: { lines?: number; width?: string }) {
  return (
    <div className="col" aria-busy="true" aria-label="Loading" style={{ gap: 10, padding: 14 }}>
      {Array.from({ length: lines }, (_, i) => (
        <div key={i} className="skel" style={{ width: width ?? `${90 - ((i * 17) % 40)}%` }} />
      ))}
    </div>
  );
}
