// The light points of D, calmed: they gather into one shape and stay. The mouse does nothing to them.
const Points = (() => {
const { stage, clamp, live } = Motion;
const VERTEX = `#version 300 es
in vec4 a; in vec4 b; in vec4 r; uniform float t,aspect,size; out vec4 tint;
const vec3 C[4]=vec3[4](vec3(.42,.47,.5),vec3(.27,.78,.765),vec3(1.,.5,.28),vec3(.95,.95,.94));
void main(){ float d=clamp(t*1.6-r.x*.6,0.,1.); d=1.-pow(1.-d,3.); vec3 p=mix(a.xyz,b.xyz,d);
  float k=1./(1.-clamp(p.z,-2.,1.8)*.35);
  gl_Position=vec4(p.x/aspect*k,p.y*k,0.,1.); gl_PointSize=size*(.75+r.y*r.y*1.9)*k; tint=vec4(C[int(b.w)],(.34+.5*r.y)*(1.-fract(b.w))*d); }`;
const FRAGMENT = `#version 300 es
precision mediump float; in vec4 tint; out vec4 o; void main(){ float e=smoothstep(.5,.12,length(gl_PointCoord-.5)); o=vec4(tint.rgb*tint.a*e,1.); }`;
const GREY = 0, TEAL = 1, ORANGE = 2, WHITE = 3, rnd = Math.random, spread = (n) => (rnd() + rnd() + rnd() - 1.5) * n;
const inCapsule = (x, y, [x1, y1, x2, y2, r]) => { const t = clamp(((x - x1) * (x2 - x1) + (y - y1) * (y2 - y1)) / ((x2 - x1) ** 2 + (y2 - y1) ** 2)); return Math.hypot(x - x1 - t * (x2 - x1), y - y1 - t * (y2 - y1)) - r; };
const DEV = [8, 7, 8, 20, 4], TEST = [24, 12, 24, 25, 4], BATON = [8.5, 19.5, 23.5, 12.5, 2.7];
/** Point i of a sequence that fills a square evenly: no clumps and no holes, unlike random places. */
const even = (i) => [(0.5 + i * 0.7548776662) % 1, (0.5 + i * 0.569840291) % 1];
/** A place on the outline of a capsule, evenly along its length. */
function outline([x1, y1, x2, y2, r], t) {
  const len = Math.hypot(x2 - x1, y2 - y1), ux = (x2 - x1) / len, uy = (y2 - y1) / len, arc = Math.PI * r, d = t * (2 * len + 2 * arc);
  if (d < len) return [x1 + ux * d - uy * r, y1 + uy * d + ux * r];
  if (d < 2 * len) return [x1 + ux * (d - len) + uy * r, y1 + uy * (d - len) - ux * r];
  const end = d < 2 * len + arc, a = ((d - 2 * len) % arc) / r - Math.PI / 2, sx = end ? ux : -ux, sy = end ? uy : -uy, cx = end ? x2 : x1, cy = end ? y2 : y1;
  return [cx + r * (sx * Math.cos(a) - sy * Math.sin(a)), cy + r * (sy * Math.cos(a) + sx * Math.sin(a))];
}
const GAP = 0.75, RIM = [[DEV, TEAL], [TEST, ORANGE], [BATON, WHITE]].map(([c, color]) => ({ c, color, long: 2 * Math.hypot(c[2] - c[0], c[3] - c[1]) + 2 * Math.PI * c[4] })), ROUND = RIM.reduce((n, r) => n + r.long, 0);
/** Each shape gives count points in its own units, y down. Everything lies in one plane, so no part is blurred or pushed aside. */
const shapes = {
  mark(count) {
    const out = [], rim = Math.round(count * 0.2);
    for (let k = 0; out.length < rim; k++) { let t = ((k * 0.6180339887) % 1) * ROUND, part = RIM.find((r) => (t -= r.long) < 0) ?? RIM[2]; const [x, y] = outline(part.c, (t + part.long) / part.long); if (part.color !== WHITE && inCapsule(x, y, BATON) < GAP) continue; out.push([x - 16 + spread(0.12), y - 16 + spread(0.12), part.color]); }
    for (let i = 0; out.length < count; i++) { const [u, v] = even(i), x = 4 + u * 24, y = 3 + v * 26, bat = inCapsule(x, y, BATON), leg = x < 16 ? DEV : TEST; if (bat > 0 && (bat < GAP || inCapsule(x, y, leg) > 0)) continue; out.push([x - 16 + spread(0.16), y - 16 + spread(0.16), bat <= 0 ? WHITE : x < 16 ? TEAL : ORANGE]); }
    return out;
  },
  ring(count) { return Array.from({ length: count }, (_, i) => { const g = ((i * 0.6180339887) % 1) * 6.283, far = i % 7 === 0, r = far ? 0.86 + rnd() * 0.28 : 1 + spread(0.055); return [Math.cos(g) * r, Math.sin(g) * r, far ? GREY + 0.3 : Math.cos(g + 0.5) < 0 ? TEAL : ORANGE]; }); },
};
/** `place(w, h)` gives the centre and the size of one unit in pixels. draw() gathers the points and then rests; reset() lets them gather again. */
return function gather(canvas, shape, count, seconds, place) {
  const view = stage(canvas, VERTEX, FRAGMENT); if (!view) return { draw() {}, reset() {} };
  const { gl, program } = view, buffers = { a: gl.createBuffer(), b: gl.createBuffer(), r: gl.createBuffer() };
  const fill = (name, data) => { const at = gl.getAttribLocation(program, name); gl.bindBuffer(gl.ARRAY_BUFFER, buffers[name]); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW); gl.enableVertexAttribArray(at); gl.vertexAttribPointer(at, 4, gl.FLOAT, false, 0, 0); };
  fill("r", Float32Array.from({ length: count * 4 }, rnd)); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.clearColor(0.043, 0.051, 0.059, 1);
  const points = shapes[shape](count); let start = null, built = "";
  canvas.style.visibility = "hidden";
  return {
    reset() { start = null; canvas.style.visibility = "hidden"; }, // an empty WebGL canvas is black, not the colour of the page
    draw(time, dt) {
      const w = canvas.clientWidth, h = canvas.clientHeight, aspect = w / h, resized = view.fit(dt, w, h), [cx, cy, unit] = place(w, h), key = [w, h, cx, cy, unit].map(Math.round).join(" ");
      if (start !== null && time > start + seconds + 0.3 && !resized && key === built) return; // gathered: nothing moves and nothing is drawn any more
      if (key !== built) {
        built = key; const a = new Float32Array(count * 4), b = new Float32Array(count * 4);
        points.forEach(([px, py, color], i) => {
          const p = i % 32 ? [((cx + px * unit) / w * 2 - 1) * aspect, 1 - (cy + py * unit) / h * 2, 0, color] : [(rnd() * 2 - 1) * aspect, rnd() * 2 - 1, 0, GREY + 0.4], g = rnd() * 6.283, far = 0.5 + rnd() * 1.6;
          b.set(p, i * 4); a.set([p[0] + Math.cos(g) * far, p[1] + Math.sin(g) * far, rnd() * 2 - 1, 0], i * 4);
        });
        fill("a", a); fill("b", b);
      }
      start ??= time; view.set("t", live ? clamp((time - start) / seconds) : 1); view.set("aspect", aspect); view.set("size", (innerWidth < 860 ? 1.9 : 2.2) * view.ratio * clamp(h / 900, 0.8, 1.5));
      gl.clear(gl.COLOR_BUFFER_BIT); gl.drawArrays(gl.POINTS, 0, count); canvas.style.visibility = "visible";
    },
  };
};
})();
