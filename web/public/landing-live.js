// The landing page only (landing.html). Runs before the first paint, so that text which will arrive is not painted first; a file of its own
// because the CSP allows no inline script. Without it, or with reduced motion, the page is plain and still.
if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
  const root = document.documentElement;
  root.classList.add("live");
  // The scenes never started (their file did not load): show everything as it is. src/landing/main.ts sets `data-scenes`.
  setTimeout(() => { if (!root.dataset.scenes) root.classList.remove("live"); }, 3000);
}
