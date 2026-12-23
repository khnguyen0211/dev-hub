// The light points of D, calmed: a set of points gathers into one shape, once, and stays. The mouse does nothing to them.
const Points = (() => {
const { stage, clamp, live } = Motion;
const VERTEX = `#version 300 es
in vec4 a; in vec4 b; in vec4 r; uniform float t,aspect,size,time; out vec4 tint;
const vec3 C[4]=vec3[4](vec3(.42,.47,.5),vec3(.27,.78,.765),vec3(1.,.5,.28),vec3(.95,.95,.94));
void main(){ float d=clamp(t*1.6-r.x*.6,0.,1.); d=1.-pow(1.-d,3.); vec3 p=mix(a.xyz,b.xyz,d);
  p.xy+=.006*vec2(sin(time*.5+r.z*6.28),cos(time*.45+r.w*6.28)); float k=1./(1.-clamp(p.z,-2.,1.8)*.35);
  gl_Position=vec4(p.x/aspect*k,p.y*k,0.,1.); gl_PointSize=size*(.75+r.y*r.y*1.9)*k; tint=vec4(C[int(b.w)],(.34+.5*r.y)*(1.-fract(b.w))*d); }`;
const FRAGMENT = `#version 300 es
precision mediump float; in vec4 tint; out vec4 o; void main(){ float e=smoothstep(.5,.12,length(gl_PointCoord-.5)); o=vec4(tint.rgb*tint.a*e,1.); }`;
const GREY = 0, TEAL = 1, ORANGE = 2, WHITE = 3, rnd = Math.random, spread = (n) => (rnd() + rnd() + rnd() - 1.5) * n;
const inCapsule = (x, y, [x1, y1, x2, y2, r]) => { const t = clamp(((x - x1) * (x2 - x1) + (y - y1) * (y2 - y1)) / ((x2 - x1) ** 2 + (y2 - y1) ** 2)); return Math.hypot(x - x1 - t * (x2 - x1), y - y1 - t * (y2 - y1)) - r; };
const DEV = [8, 7, 8, 20, 4], TEST = [24, 12, 24, 25, 4], BATON = [8.5, 19.5, 23.5, 12.5, 2.7];
const shapes = {
  /** The mark: right of the text on a wide window, above it on a tall one. */
  mark(w) {
    const tall = w < 0.9, s = tall ? 0.033 : Math.min(0.064, w * 0.041), cx = tall ? 0 : w * 0.46, cy = tall ? 0.36 : 0.03;
    for (;;) {
      const x = 4 + rnd() * 24, y = 3 + rnd() * 26, bat = inCapsule(x, y, BATON), side = x < 16 ? DEV : TEST, leg = inCapsule(x, y, side);
      if (bat > 0 && (leg > 0 || bat < 0.5)) continue;
      if ((bat <= 0 ? bat : leg) < -0.7 && rnd() < 0.5) continue; // denser at the rim: it reads as a shape
      return [(x - 16) * s + cx, (16 - y) * s + cy, bat <= 0 ? 0.16 + spread(0.05) : spread(0.16), bat <= 0 ? WHITE : side === DEV ? TEAL : ORANGE];
    }
  },
  ring(w) { const g = rnd() * 6.283, far = rnd() < 0.16, r = Math.min(0.84, w * 0.84) * (far ? 0.86 + rnd() * 0.3 : 1) + spread(0.045); return [Math.cos(g) * r, Math.sin(g) * r, spread(0.12), far ? GREY + 0.3 : Math.cos(g - 0.5) < 0 ? TEAL : ORANGE]; },
};
/** Returns draw(time, dt): gathers from its first call on, then rests. */
return function gather(canvas, shape, count, seconds) {
  const view = stage(canvas, VERTEX, FRAGMENT); if (!view) return () => {};
  const { gl, program } = view, buffers = { a: gl.createBuffer(), b: gl.createBuffer(), r: gl.createBuffer() };
  const fill = (name, data) => { const at = gl.getAttribLocation(program, name); gl.bindBuffer(gl.ARRAY_BUFFER, buffers[name]); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW); gl.enableVertexAttribArray(at); gl.vertexAttribPointer(at, 4, gl.FLOAT, false, 0, 0); };
  fill("r", Float32Array.from({ length: count * 4 }, rnd)); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.clearColor(0.043, 0.051, 0.059, 1);
  let start = null, built = 0;
  return (time, dt) => {
    const w = canvas.clientWidth, h = canvas.clientHeight, aspect = w / h, resized = view.fit(dt, w, h);
    if (start !== null && time > start + seconds + 0.3 && !resized) return; // gathered: nothing moves and nothing is drawn any more
    if (Math.abs(built - aspect) > 0.12) { built = aspect; const a = new Float32Array(count * 4), b = new Float32Array(count * 4); for (let i = 0; i < count; i++) { const p = i % 16 ? shapes[shape](aspect) : [spread(2.2 * aspect), spread(2.1), -rnd(), GREY + 0.35]; b.set(p, i * 4); const g = rnd() * 6.283, far = 0.5 + rnd() * 1.6; a.set([p[0] + Math.cos(g) * far, p[1] + Math.sin(g) * far, rnd() * 2 - 1, 0], i * 4); } fill("a", a); fill("b", b); }
    start ??= time; view.set("t", live ? clamp((time - start) / seconds) : 1); view.set("time", time); view.set("aspect", aspect); view.set("size", (innerWidth < 860 ? 2 : 2.3) * view.ratio * clamp(h / 900, 0.8, 1.5));
    gl.clear(gl.COLOR_BUFFER_BIT); gl.drawArrays(gl.POINTS, 0, count);
  };
};
})();
