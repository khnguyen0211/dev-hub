// The Contact button: teal and orange dissolve into each other in pixels, the grain of the sky behind the clock. Pointed at or focused, the two sides meet.
(() => {
const { live, clamp, smooth, mix } = Motion, RANK = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map((n) => (n + 0.5) / 16), REST = 0.4, MET = 0.6;
for (const button of document.querySelectorAll(".contact")) {
  const canvas = document.createElement("canvas"), pen = canvas.getContext("2d"), cell = button.classList.contains("big") ? 5 : 3; canvas.setAttribute("aria-hidden", "true"); button.prepend(canvas); button.classList.add("grain");
  let reach = live ? 0 : REST, from = reach, to = REST, started = 0, busy = false;
  const paint = () => {
    const cols = Math.round(button.offsetWidth / cell), rows = Math.round(button.offsetHeight / cell); if (canvas.width !== cols || canvas.height !== rows) { canvas.width = cols; canvas.height = rows; } pen.clearRect(0, 0, cols, rows);
    for (let y = 0; y < rows; y++) for (let x = 0; x < cols; x++) {
      if ((x === 0 || x === cols - 1) && (y === 0 || y === rows - 1)) continue; // stepped corners
      const u = (x + 0.5) / cols + (y / rows - 0.5) * -0.12, k = RANK[(y % 4) * 4 + x % 4], teal = clamp((reach - u) / 0.34 + 0.12), orange = clamp((u - 1 + reach) / 0.34 + 0.12);
      pen.fillStyle = teal > k && teal >= orange ? "#45C7C3" : orange > k ? "#FF8048" : "#F1F2F0"; pen.fillRect(x, y, 1, 1);
    }
  };
  const step = (now) => { const t = clamp((now - started) / 480); reach = mix(from, to, smooth(t)); paint(); if (t < 1) requestAnimationFrame(step); else busy = false; };
  const go = (goal) => { from = reach; to = goal; started = performance.now(); if (!live) { reach = goal; paint(); } else if (!busy) { busy = true; requestAnimationFrame(step); } };
  const lit = () => button.matches(":hover, :focus-visible"); for (const e of ["pointerenter", "pointerleave", "focus", "blur"]) button.addEventListener(e, () => go(lit() ? MET : REST));
  new ResizeObserver(paint).observe(button); if (live) new IntersectionObserver((seen) => { if (seen[0].isIntersecting) go(REST); else { reach = 0; } }, { threshold: 0.6 }).observe(button);
}
})();
