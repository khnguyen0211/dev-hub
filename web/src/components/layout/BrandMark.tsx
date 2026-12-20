// The Baton (mockup 010, mark 1): an H whose legs run offset like two runners at a handoff, the dev leg in teal and the test leg
// in orange, with the ink baton passed between them. Used by the rail and the sign-in pages; `public/favicon.svg` draws the same.
export function BrandMark({ size = 22 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
      <rect x="4" y="3" width="8" height="21" rx="4" fill="var(--dev)" />
      <rect x="20" y="8" width="8" height="21" rx="4" fill="var(--test)" />
      <path d="M8.5 19.5L23.5 12.5" stroke="var(--ink)" strokeWidth="5.4" strokeLinecap="round" />
    </svg>
  );
}
