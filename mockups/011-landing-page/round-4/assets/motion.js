// One loop, a softened scroll position and small WebGL helpers. Nothing here listens to the mouse.
// A plain script, not a module: browsers refuse modules when a page is opened from disk.
const Motion = (() => {
const live = document.documentElement.classList.contains("live");
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const mix = (a, b, t) => a + (b - a) * t;
const smooth = (t) => { t = clamp(t); return t * t * (3 - 2 * t); };
/** How far the page has scrolled through `el` while it fills the window: 0 at its start, 1 at its end. */
const through = (el, y) => clamp((y - el.offsetTop) / Math.max(1, el.offsetHeight - innerHeight));
/** A step that rests on whole numbers: the middle `hold` of each step stands still. */
const rest = (u, hold = 0.5) => { const i = Math.floor(u), f = u - i; return i + smooth((f - hold / 2) / (1 - hold)); };


/** Text arrives once, when it is first seen. Without motion it is simply there. */
function reveal(heads = "main h1, main h2", texts = "main h3, main p, main dt, main dd, main td, main th, main .sheet, main figcaption") {
  if (!live) return;
  const watch = new IntersectionObserver((seen) => { let n = 0; for (const e of seen) if (e.isIntersecting) { e.target.style.setProperty("--n", Math.min(n++, 5)); e.target.classList.add("in"); watch.unobserve(e.target); } }, { rootMargin: "0px 0px -7% 0px" });
  for (const el of document.querySelectorAll(heads)) {
    let i = 0; const parts = el.textContent.trim().split(/ +/).map((word) => { const w = document.createElement("span"); w.className = "w"; w.textContent = word; w.style.setProperty("--i", i++); return w; });
    const pen = document.createElement("span"); pen.className = "pen"; pen.append(...parts.flatMap((w, k) => (k ? [" ", w] : [w]))); el.replaceChildren(pen); el.classList.add("rh"); watch.observe(el);
  }
  for (const el of document.querySelectorAll(texts)) if (!el.parentElement.closest(".sheet, [data-still]")) { el.classList.add("rv"); watch.observe(el); }
}
/** Calls start() the first time `part` of the element is in the window. */
function once(el, start, part = 0.35) {
  if (!live) return start();
  new IntersectionObserver((seen, self) => { if (seen[0].isIntersecting) { self.disconnect(); start(); } }, { threshold: part }).observe(el);
}

/** Calls draw({ y, time }) each frame; without motion only when the page scrolls or changes size. */
function run(draw) {
  let y = scrollY, time = 0, last = performance.now();
  const first = document.querySelector("main > :first-child"); // after the opening the header needs a ground of its own
  const frame = (now) => {
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    time += dt;
    y = live ? y + (scrollY - y) * (1 - Math.exp(-dt * 9)) : scrollY;
    if (Math.abs(scrollY - y) < 0.3) y = scrollY;
    document.documentElement.classList.toggle("past", y > first.offsetHeight * 0.12);
    draw({ y, time, dt });
    if (live) requestAnimationFrame(frame);
  };
  if (!live) { const once = () => requestAnimationFrame(frame); addEventListener("scroll", once, { passive: true }); addEventListener("resize", once); }
  requestAnimationFrame(frame);
}

/** A WebGL2 canvas that keeps its size, and lowers its resolution when frames get slow. Returns null without WebGL. */
function stage(canvas, vertex, fragment, density = 1.5) {
  const gl = canvas.getContext("webgl2", { antialias: false, alpha: false, powerPreference: "high-performance" });
  if (!gl) { canvas.remove(); return null; }
  const program = gl.createProgram();
  for (const [type, source] of [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]]) {
    const shader = gl.createShader(type); gl.shaderSource(shader, source); gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(shader));
    gl.attachShader(program, shader);
  }
  gl.linkProgram(program); gl.useProgram(program);
  const places = new Map();
  const at = (name) => { if (!places.has(name)) places.set(name, gl.getUniformLocation(program, name)); return places.get(name); };
  let ratio = Math.min(devicePixelRatio || 1, density), slow = 0, seen = 0;
  const self = {
    gl, program, get ratio() { return ratio; },
    set(name, ...v) { gl[`uniform${v.length}f`](at(name), ...v); },
    fit(dt, width = innerWidth, height = innerHeight) {
      if (seen++ > 30) slow = dt > 0.03 ? slow + 1 : Math.max(0, slow - 1);
      if (slow > 25 && ratio > 0.6) { ratio *= 0.75; slow = 0; }
      const w = Math.round(width * ratio), h = Math.round(height * ratio);
      if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; gl.viewport(0, 0, w, h); return true; }
      return false;
    },
  };
  return self;
}

const SCREEN = `#version 300 es
void main(){ vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2); gl_Position=vec4(p*2.-1.,0.,1.); }`;

return { live, clamp, mix, smooth, through, rest, reveal, once, run, stage, SCREEN };
})();
