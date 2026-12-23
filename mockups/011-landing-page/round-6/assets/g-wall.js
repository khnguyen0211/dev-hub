// The opening of G-2: a wall of log lines writes itself; one line in the middle splits in two and opens a clean band for the text.
// Above the band is the dev machine (teal), below it the test machine (orange).
const Wall = (() => {
const { stage, clamp, live, smooth } = Motion;
const VERTEX = `#version 300 es
in vec4 a; in vec4 b; in vec4 r; uniform float write,open,size; out vec4 tint;
const vec3 C[4]=vec3[4](vec3(.42,.47,.5),vec3(.27,.78,.765),vec3(1.,.5,.28),vec3(.95,.95,.94));
void main(){ float d=clamp(open*1.25-r.x*.25,0.,1.); d=d*d*(3.-2.*d); vec2 p=mix(a.xy,b.xy,d);
  float seen=clamp((write*1.5-a.z-(a.x*.5+.5)*.8)*9.,0.,1.), tip=seen*(1.-smoothstep(.0,.16,write*1.5-a.z-(a.x*.5+.5)*.8));
  gl_Position=vec4(p,0.,1.); gl_PointSize=size*(.75+r.y*r.y*1.9);
  vec3 from=a.w>.5?C[3]:C[int(b.w)]; tint=vec4(mix(from,C[int(b.w)],d),(.34+.5*r.y)*(1.-fract(b.w))*seen+tip*.5*(1.-fract(b.w))); }`;
const FRAGMENT = `#version 300 es
precision mediump float; in vec4 tint; out vec4 o; void main(){ float e=smoothstep(.5,.12,length(gl_PointCoord-.5)); o=vec4(tint.rgb*tint.a*e,1.); }`;
const rnd = Math.random, spread = (n) => (rnd() + rnd() + rnd() - 1.5) * n, GREY = 0, TEAL = 1, ORANGE = 2;

/** `band` is the element that must stay clean, `clear` the elements of the header that stay readable. */
return function wall(canvas, band, clear, count) {
  const view = stage(canvas, VERTEX, FRAGMENT); if (!view) return { draw() {}, reset() {} };
  const { gl, program } = view, buffers = { a: gl.createBuffer(), b: gl.createBuffer(), r: gl.createBuffer() };
  const fill = (name, data) => { const at = gl.getAttribLocation(program, name); gl.bindBuffer(gl.ARRAY_BUFFER, buffers[name]); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW); gl.enableVertexAttribArray(at); gl.vertexAttribPointer(at, 4, gl.FLOAT, false, 0, 0); };
  fill("r", Float32Array.from({ length: count * 4 }, rnd)); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.clearColor(0.043, 0.051, 0.059, 1); canvas.style.visibility = "hidden";
  /** Rows of words above and below the band. They start pushed together over the band and part like a curtain. */
  const build = (w, h) => {
    const a = new Float32Array(count * 4), b = new Float32Array(count * 4), top = band.offsetTop, end = top + band.offsetHeight, mid = (top + end) / 2, pitch = w < 860 ? 19 : 26, X = (x) => x / w * 2 - 1, Y = (y) => 1 - y / h * 2, rows = [];
    const free = clear.map((el) => el.getBoundingClientRect()).map((q) => [q.left - 14, q.top + scrollY - 8, q.right + 14, q.bottom + scrollY + 8]);
    for (let y = top - pitch * 0.9; y > -pitch; y -= pitch) rows.push({ y, from: mid - (top - y) * (mid / top), side: TEAL });
    for (let y = end + pitch * 0.9; y < h + pitch; y += pitch) rows.push({ y, from: mid + (y - end) * ((h - mid) / (h - end)), side: ORANGE });
    let total = 0; for (const row of rows) { row.late = rnd() * 0.45; row.words = []; for (let x = -rnd() * 60; x < w; ) { const long = 26 + rnd() * rnd() * 190; row.words.push({ x, long, color: rnd() < 0.13 ? row.side : GREY + (rnd() < 0.3 ? 0.45 : 0.1) }); total += long; x += long + 14 + rnd() * 16; } }
    const line = Math.round(count * 0.15); let i = 0;
    for (; i < line; i++) { const x = rnd() * w, up = i % 2; a.set([X(x), Y(mid + spread(2.4)), 0.1, 1], i * 4); b.set([X(x), Y((up ? top : end) + spread(2.6)), 0, up ? TEAL : ORANGE], i * 4); }
    const all = rows.flatMap((row) => row.words.map((word) => ({ row, word }))); let left = count - line;
    for (const { row, word } of all) for (let n = Math.round((count - line) * word.long / total); n > 0 && left > 0; n--, left--, i++) {
      const x = word.x + rnd() * word.long, jitter = spread(6), y = row.y + jitter, hidden = free.some((q) => x > q[0] && x < q[2] && y > q[1] && y < q[3]), low = clamp((h - y) / 90);
      const color = Math.floor(word.color), dim = 1 - (1 - (word.color - color)) * (hidden ? 0 : low); a.set([X(x), Y(row.from + jitter), row.late, 0], i * 4); b.set([X(x), Y(y), 0, color + Math.min(0.99, dim)], i * 4);
    }
    fill("a", a); fill("b", b);
  };
  let start = null, built = "", opened = false;
  return {
    reset() { start = null; canvas.style.visibility = "hidden"; },
    draw(time, dt) {
      const w = canvas.clientWidth, h = canvas.clientHeight, resized = view.fit(dt, w, h), key = [w, h, band.offsetTop, band.offsetHeight].join(" ");
      if (start !== null && time > start + 2.7 && !resized && key === built) { opened = true; return; }
      if (key !== built) { built = key; build(w, h); }
      start ??= time; const t = live ? time - start : 9; view.set("write", clamp(t / 1.5)); view.set("open", opened || !live ? 1 : smooth((t - 1.05) / 1.3)); // the band opens once; later only the lines write themselves again
      view.set("size", (innerWidth < 860 ? 1.9 : 2.25) * view.ratio * clamp(h / 900, 0.85, 1.5)); gl.clear(gl.COLOR_BUFFER_BIT); gl.drawArrays(gl.POINTS, 0, count); canvas.style.visibility = "visible";
    },
  };
};
})();
