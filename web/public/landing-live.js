// The landing page only (landing.html). Runs before the first paint; a file of its own because the CSP allows no inline script.

// A reload starts again at the opening; Back from another page still returns to the place. The browser follows what the page said before the
// reload, so "manual" is said ahead of it, and "auto" only while Back brings the page in.
const back = performance.getEntriesByType("navigation")[0]?.type === "back_forward";
history.scrollRestoration = back ? "auto" : "manual";
if (back) addEventListener("load", () => setTimeout(() => { history.scrollRestoration = "manual"; }));

// Text which will arrive must not be painted first. Without this, or with reduced motion, the page is plain and still.
if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
  const root = document.documentElement;
  root.classList.add("live");
  // The scenes never started (their file did not load): show everything as it is. src/landing/main.ts sets `data-scenes`.
  setTimeout(() => { if (!root.dataset.scenes) root.classList.remove("live"); }, 3000);
}
