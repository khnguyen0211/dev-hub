// What the scenes share: one loop with a softened scroll position, text that arrives, and a WebGL canvas. Nothing here listens to the mouse.

/** False with reduced motion, or when landing-live.js gave up waiting: then every scene shows its last moment and nothing moves. */
export const live = document.documentElement.classList.contains("live");
export const phone = () => innerWidth < 860;

export const clamp = (v: number, low = 0, high = 1) => Math.min(high, Math.max(low, v));
export const mix = (a: number, b: number, t: number) => a + (b - a) * t;
export const smooth = (t: number) => { const c = clamp(t); return c * c * (3 - 2 * c); };

export function find<T extends Element = HTMLElement>(selector: string, inside: ParentNode = document): T {
  const el = inside.querySelector<T>(selector);
  if (!el) throw new Error(`landing.html has no ${selector}`);
  return el;
}

/** The page's own ground (`--bg` of the app's dark theme) as WebGL wants it, so a canvas has no visible edge. */
export function ground(): [number, number, number] {
  const hex = getComputedStyle(document.documentElement).getPropertyValue("--bg").trim();
  const part = (at: number) => (parseInt(hex.slice(at, at + 2), 16) || 0) / 255;
  return [part(1), part(3), part(5)];
}

/** Text arrives when the reader scrolls down to it, and again if they went back above it. */
export function reveal(heads: string, texts: string) {
  if (!live) return;
  const watch = new IntersectionObserver((seen) => {
    let n = 0;
    for (const { target, isIntersecting, boundingClientRect } of seen) {
      if (isIntersecting) {
        (target as HTMLElement).style.setProperty("--n", String(Math.min(n++, 5)));
        target.classList.add("in");
      } else if (boundingClientRect.top > innerHeight * 0.9) target.classList.remove("in");
    }
  }, { rootMargin: "0px 0px -7% 0px" });

  for (const el of document.querySelectorAll(heads)) {
    const words = (el.textContent ?? "").trim().split(/\s+/).map((word, i) => {
      const w = document.createElement("span");
      w.className = "w";
      w.textContent = word;
      w.style.setProperty("--i", String(i));
      return w;
    });
    el.replaceChildren(...words.flatMap((w, i) => (i ? [" ", w] : [w])));
    el.classList.add("rh");
    watch.observe(el);
  }
  for (const el of document.querySelectorAll(texts)) {
    if (el.parentElement?.closest(".sheet, .turn, .two, .window")) continue; // arrives with the piece it is in
    el.classList.add("rv");
    watch.observe(el);
  }
}

/** Calls `draw` each frame; without motion only when the page scrolls or changes size. */
export function run(draw: (now: { time: number; dt: number }) => void) {
  const opening = find("main > :first-child"); // after it the header needs a ground of its own
  let y = scrollY, time = 0, last = performance.now();
  const frame = (now: number) => {
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    time += dt;
    y = live ? y + (scrollY - y) * (1 - Math.exp(-dt * 9)) : scrollY;
    if (Math.abs(scrollY - y) < 0.3) y = scrollY;
    document.documentElement.classList.toggle("past", y > opening.offsetHeight * 0.12);
    draw({ time, dt });
    if (live) requestAnimationFrame(frame);
  };
  if (!live) {
    const once = () => requestAnimationFrame(frame);
    addEventListener("scroll", once, { passive: true });
    addEventListener("resize", once);
  }
  requestAnimationFrame(frame);
}

/** Plays a scene from its start when it comes into view, then it rests; out of view it is reset. `draw` paints the moment `seconds`, `length` is when the scene rests. */
export function play(canvas: HTMLCanvasElement, length: number, draw: (seconds: number, dt: number) => void) {
  let start: number | null = null, last = 0, id = 0, near = false;
  const ask = () => { if (!id) id = requestAnimationFrame(frame); };
  const frame = (now: number) => {
    id = 0;
    if (!near) return;
    start ??= now;
    const t = live ? (now - start) / 1000 : length;
    draw(Math.min(t, length), Math.min(0.05, (now - last) / 1000));
    last = now;
    canvas.style.visibility = "visible";
    if (t < length) ask();
  };
  canvas.style.visibility = "hidden"; // an empty WebGL canvas is black, not the colour of the page
  new IntersectionObserver((entries) => {
    near = entries.at(-1)?.isIntersecting ?? false;
    if (near) { last = performance.now(); ask(); } else { start = null; canvas.style.visibility = "hidden"; }
  }).observe(canvas);
  new ResizeObserver(ask).observe(canvas);
}
