// Plays a scene of the opening: from its start when it comes into view, then it rests. Gone from view, it starts again next time.
const Play = (() => {
const { live, clamp } = Motion;
/** `draw(seconds, dt)` paints one moment; `length` is when the scene rests. Without motion only the last moment is painted. */
return function play(canvas, length, draw) {
  let start = null, last = 0, id = 0, near = false;
  const frame = (now) => { id = 0; if (!near) return; start ??= now; const t = live ? (now - start) / 1000 : length; draw(Math.min(t, length), Math.min(0.05, (now - last) / 1000)); last = now; canvas.style.visibility = "visible"; if (t < length) ask(); };
  const ask = () => { if (!id) id = requestAnimationFrame(frame); };
  canvas.style.visibility = "hidden";
  new IntersectionObserver(([e]) => { near = e.isIntersecting; if (near) { last = performance.now(); ask(); } else { start = null; canvas.style.visibility = "hidden"; } }).observe(canvas);
  new ResizeObserver(ask).observe(canvas);
};
})();
/** The box of the text in pixels of the canvas, so that a scene can stay quiet behind it. */
const quiet = (hero, el) => { const a = hero.getBoundingClientRect(), b = el.getBoundingClientRect(); return [b.left - a.left, b.top - a.top, b.right - a.left, b.bottom - a.top]; };
