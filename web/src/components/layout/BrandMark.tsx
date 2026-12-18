// The dev-hub glyph: the dev side in teal, the hub, the test side in orange. Used by the rail and the sign-in page.
export function BrandMark({ size = 18 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" aria-hidden="true">
      <rect x="1" y="3" width="4" height="10" fill="var(--dev)" /><rect x="6" y="1" width="4" height="14" fill="var(--ink)" />
      <rect x="11" y="5" width="4" height="8" fill="var(--test)" />
    </svg>
  );
}
