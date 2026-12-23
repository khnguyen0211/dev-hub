// The engine shared by D, E and F: one loop, a softened scroll position, progress of a tall section, and small WebGL helpers.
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

const pointer = { x: 0, y: 0, tx: 0, ty: 0, on: 0, ton: 0 };
if (live && matchMedia("(pointer: fine)").matches) {
  addEventListener("pointermove", (e) => { pointer.tx = e.clientX / innerWidth * 2 - 1; pointer.ty = 1 - e.clientY / innerHeight * 2; pointer.ton = 1; }, { passive: true });
  document.documentElement.addEventListener("pointerleave", () => { pointer.ton = 0; });
}

/** Calls draw({ y, time }) each frame; without motion only when the page scrolls or changes size. */
function run(draw) {
  let y = scrollY, time = 0, last = performance.now(), paused = false;
  const first = document.querySelector("main > div"); // the full-screen story; after it the header needs a ground of its own
  const frame = (now) => {
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    if (!paused) time += dt;
    y = live ? y + (scrollY - y) * (1 - Math.exp(-dt * 9)) : scrollY;
    if (Math.abs(scrollY - y) < 0.3) y = scrollY;
    const k = 1 - Math.exp(-dt * 6);
    pointer.x += (pointer.tx - pointer.x) * k; pointer.y += (pointer.ty - pointer.y) * k; pointer.on += ((paused ? 0 : pointer.ton) - pointer.on) * k;
    document.documentElement.classList.toggle("past", y > first.offsetTop + first.offsetHeight - innerHeight * 0.9);
    draw({ y, time, dt });
    if (live) requestAnimationFrame(frame);
  };
  const button = document.querySelector(".calm-btn");
  button?.addEventListener("click", () => { paused = !paused; button.textContent = paused ? "Play background motion" : "Pause background motion"; });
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
    fit(dt) {
      if (seen++ > 30) slow = dt > 0.03 ? slow + 1 : Math.max(0, slow - 1);
      if (slow > 25 && ratio > 0.6) { ratio *= 0.75; slow = 0; }
      const w = Math.round(innerWidth * ratio), h = Math.round(innerHeight * ratio);
      if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; gl.viewport(0, 0, w, h); }
    },
  };
  return self;
}

const SCREEN = `#version 300 es
void main(){ vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2); gl_Position=vec4(p*2.-1.,0.,1.); }`;

return { live, clamp, mix, smooth, through, rest, pointer, run, stage, SCREEN };
})();
