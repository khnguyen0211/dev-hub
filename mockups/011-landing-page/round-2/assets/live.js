// Runs before the first paint. Without it (no JavaScript) or with reduced motion the pages keep their plain, stacked layout.
if (!matchMedia("(prefers-reduced-motion: reduce)").matches) document.documentElement.classList.add("live");
