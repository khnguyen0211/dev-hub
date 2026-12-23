// The opening of G-3: log lines run away from the reader and meet in one place on the horizon, from the dev side (teal, left) and the
// test side (orange, right). The horizon lights up, the floor unfolds downward from it and rests. Nothing is drawn behind the text.
const Floor = (() => {
const { stage, clamp, smooth, live } = Motion;
const VERTEX = `#version 300 es
in vec4 a; in vec4 b; uniform vec2 res,eye; uniform float deep,shift,lit,size,tilt; out vec4 tint;
void main(){
  float line=step(a.y,0.), z=a.y-shift, k=line>.5?0.:1./max(z,.02);
  float wave=.13*sin(a.x*.0052+a.y*1.15)+.07*sin(a.x*.011-a.y*2.1);
  vec2 p=line>.5?eye+a.xz:eye+vec2(a.x,(deep*(1.-wave)+a.z)*tilt)*k;
  float far=1.-smoothstep(.05,.42,k), shown=line>.5?lit:smoothstep(1.35,1.,k)*step(.6,z);
  gl_Position=vec4(p.x/res.x*2.-1.,1.-p.y/res.y*2.,0.,1.);
  gl_PointSize=size*(line>.5?1.:.62+1.15*min(k,1.2))*(.7+.6*b.w);
  vec3 side=a.x<0.?vec3(.27,.78,.765):vec3(1.,.5,.28); side=mix(vec3(.95),side,smoothstep(15.,line>.5?300.:200.,abs(a.x)*(line>.5?1.:k)));
  tint=vec4(mix(b.rgb,side,line>.5?1.:far),a.w*shown*(line>.5?1.:mix(1.,.62,far)*mix(.16,1.,tilt)));
}`;
const FRAGMENT = `#version 300 es
precision mediump float; in vec4 tint; out vec4 o; void main(){ float e=smoothstep(.5,.12,length(gl_PointCoord-.5)); o=vec4(tint.rgb*tint.a*e,1.); }`;
const rnd = Math.random, spread = (n) => (rnd() + rnd() + rnd() - 1.5) * n, GREY = [0.5, 0.55, 0.58], TEAL = [0.27, 0.78, 0.765], ORANGE = [1, 0.5, 0.28];
const FLOW = 2.9, FAR = 24; // seconds until the lines rest; the depth of the picture, where 1 is the lower edge of the window

/** `shore` is the element whose upper edge is the horizon. draw() lets the lines flow and then rests; reset() lets them flow again. */
return function floor(canvas, shore, count) {
  const view = stage(canvas, VERTEX, FRAGMENT); if (!view) return { draw() {}, reset() {} };
  const { gl, program } = view, buffers = { a: gl.createBuffer(), b: gl.createBuffer() };
  const fill = (name, data) => { const at = gl.getAttribLocation(program, name); gl.bindBuffer(gl.ARRAY_BUFFER, buffers[name]); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW); gl.enableVertexAttribArray(at); gl.vertexAttribPointer(at, 4, gl.FLOAT, false, 0, 0); };
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.clearColor(0.043, 0.051, 0.059, 1); canvas.style.visibility = "hidden";
  let start = null, built = "", eye = [0, 0], deep = 1;
  /** Points are spread evenly over the resting picture and kept where a word of their line is. */
  const build = (w, h) => {
    eye = [w * (w < 860 ? 0.5 : 0.62), shore.offsetTop]; deep = h - eye[1];
    const a = new Float32Array(count * 4), b = new Float32Array(count * 4), pitch = w < 860 ? 30 : 44, lanes = new Map(), edge = Math.round(count * 0.09);
    const words = (lane) => { if (!lanes.has(lane)) { const list = []; for (let z = 0.5 + rnd() * 0.5; z < FAR + 1; ) { const long = 0.12 + rnd() * rnd() * 0.95; list.push({ from: z, to: z + long, light: 0.35 + rnd() * 0.6, color: rnd() < 0.3 ? (lane < 0 ? TEAL : ORANGE) : GREY }); z += long + 0.07 + rnd() * 0.1; } lanes.set(lane, list); } return lanes.get(lane); };
    for (let i = 0; i < edge; i++) { const u = rnd() * rnd(), left = rnd() < eye[0] / w, x = left ? -u * eye[0] : u * (w - eye[0]); a.set([x, 0, spread(1.5 + 5 * Math.exp(-Math.abs(x) / 60)), 0.16 + 0.5 * (1 - u) ** 2], i * 4); b.set([1, 1, 1, rnd()], i * 4); }
    for (let i = edge; i < count; ) {
      const k = 1 / FAR + rnd() * (1.12 - 1 / FAR), z = 1 / k, lane = Math.round((rnd() * w - eye[0]) * z / pitch - 0.5) + 0.5, word = words(lane).find((q) => z >= q.from && z <= q.to); if (!word) continue;
      a.set([lane * pitch + spread(11), z, spread(5), word.light * (0.45 + 0.55 * rnd())], i * 4); b.set([...word.color, rnd()], i * 4); i++;
    }
    fill("a", a); fill("b", b);
  };
  return {
    reset() { start = null; canvas.style.visibility = "hidden"; },
    draw(time, dt) {
      const w = canvas.clientWidth, h = canvas.clientHeight, resized = view.fit(dt, w, h), key = [w, h, shore.offsetTop].join(" ");
      if (start !== null && time > start + FLOW + 0.2 && !resized && key === built) return; // at rest: nothing is drawn any more
      if (key !== built) { built = key; build(w, h); }
      start ??= time; const t = live ? clamp((time - start) / FLOW) : 1;
      view.set("res", w, h); view.set("eye", ...eye); view.set("deep", deep); view.set("shift", 1.6 * (1 - t) ** 3); view.set("lit", smooth(t / 0.3)); view.set("tilt", 1 - (1 - clamp((t - 0.1) / 0.9)) ** 3 * (1 + 3 * clamp((t - 0.1) / 0.9)));
      view.set("size", (w < 860 ? 2 : 2.4) * view.ratio * clamp(h / 900, 0.85, 1.4)); gl.clear(gl.COLOR_BUFFER_BIT); gl.drawArrays(gl.POINTS, 0, count); canvas.style.visibility = "visible";
    },
  };
};
})();
