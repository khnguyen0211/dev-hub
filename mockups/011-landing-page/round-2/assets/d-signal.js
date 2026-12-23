// D. Signal. Every scene is a list of points (x, y, depth, colour); the shader carries each point from one scene to the next.
(() => {
const { run, stage, live, clamp, smooth, through, pointer } = Motion;

const VERTEX = `#version 300 es
in vec4 a; in vec4 b; in vec4 r;
uniform float t,time,aspect,size,spinA,spinB,waveA,waveB,on; uniform vec2 mouse; out vec4 tint;
const vec3 C[4]=vec3[4](vec3(.42,.47,.5),vec3(.27,.78,.765),vec3(1.,.5,.28),vec3(.95,.95,.94));
vec3 place(vec4 p,float spin,float wave){
  float c=cos(spin),s=sin(spin); vec3 q=vec3(p.x*c-p.y*s,p.x*s+p.y*c,p.z);
  q.y+=wave*(sin(p.x*2.1+time*.7+p.z*5.)+sin(p.x*.9-time*.45+p.z*9.))*.055*(1.4+p.z); return q; }
void main(){
  float d=clamp(t*1.7-r.x*.7,0.,1.); d=d*d*(3.-2.*d); float m=sin(d*3.14159);
  vec3 p=mix(place(a,spinA,waveA),place(b,spinB,waveB),d);
  p.xy+=m*.3*vec2(sin(r.z*6.28+p.y*3.+time*.4),cos(r.w*6.28+p.x*3.-time*.3)); p.z+=m*(r.w-.5)*1.6;
  p.xy+=.005*vec2(sin(time*.9+r.z*6.28),cos(time*.8+r.w*6.28));
  vec2 away=p.xy-mouse; float q=exp(-dot(away,away)*16.)*on; p.xy+=normalize(away+1e-4)*q*.12; p.z+=q*.5;
  p.xy+=mouse*p.z*.05*on;
  float k=1./(1.-clamp(p.z,-2.,1.8)*.35);
  gl_Position=vec4(p.x/aspect*k,p.y*k,0.,1.); gl_PointSize=size*(.75+r.y*r.y*1.9)*k*(1.+q*.6);
  float pulse=smoothstep(.95,1.,sin(p.x*1.8-time*1.25+r.z*.5));
  float ca=a.w,cb=b.w; vec3 c=mix(C[int(ca)],C[int(cb)],d); float dim=mix(fract(ca),fract(cb),d);
  tint=vec4(c,(.34+.5*r.y)*(1.-dim)+pulse*.4*(1.-dim)+q*.3);
}`;
const FRAGMENT = `#version 300 es
precision mediump float; in vec4 tint; out vec4 o;
void main(){ float d=length(gl_PointCoord-.5); float e=smoothstep(.5,.12,d); o=vec4(tint.rgb*tint.a*e,1.); }`;

const GREY = 0, TEAL = 1, ORANGE = 2, WHITE = 3, FAINT = 0.72; // the fraction of the colour number dims a point
const rnd = Math.random, spread = (n) => (rnd() + rnd() + rnd() - 1.5) * n, pick = (list) => list[Math.floor(rnd() * list.length)];

/** Points of one scene. `make(i / n)` returns [x, y, z, colour]; a few points are always dust in the far room. */
function scene(n, aspect, make) {
  const out = new Float32Array(n * 4);
  for (let i = 0; i < n; i++) out.set(i % 14 === 0 ? [spread(2.4 * aspect), spread(2.2), -rnd() * 1.5, GREY + 0.3] : make(i / n), i * 4);
  return out;
}
const inCapsule = (x, y, [x1, y1, x2, y2, r]) => { const t = clamp(((x - x1) * (x2 - x1) + (y - y1) * (y2 - y1)) / ((x2 - x1) ** 2 + (y2 - y1) ** 2)); return Math.hypot(x - x1 - t * (x2 - x1), y - y1 - t * (y2 - y1)) - r; };
const DEV = [8, 7, 8, 20, 4], TEST = [24, 12, 24, 25, 4], BATON = [8.5, 19.5, 23.5, 12.5, 2.7];
const along = (x1, y1, x2, y2, fuzz) => { const t = rnd(); return [x1 + (x2 - x1) * t + spread(fuzz), y1 + (y2 - y1) * t + spread(fuzz)]; };

function scenes(n, aspect) {
  const tall = aspect < 0.9, w = aspect;
  const mark = { s: tall ? 0.034 : 0.064, x: tall ? 0 : w * 0.46, y: tall ? 0.42 : 0.03 };
  const burst = scene(n, aspect, () => { const r = 0.4 + rnd() * 2.6, a = rnd() * 6.283; return [Math.cos(a) * r * w, Math.sin(a) * r, rnd() * 3 - 1.5, pick([GREY, TEAL, ORANGE, WHITE])]; });
  const logo = scene(n, aspect, () => {
    for (;;) {
      const x = 4 + rnd() * 24, y = 3 + rnd() * 26, bat = inCapsule(x, y, BATON), side = x < 16 ? DEV : TEST, leg = inCapsule(x, y, side);
      if (bat > 0 && (leg > 0 || bat < 0.5)) continue;
      const edge = bat <= 0 ? bat : leg; if (edge < -0.7 && rnd() < 0.5) continue; // denser at the rim: it reads as a shape
      return [(x - 16) * mark.s + mark.x, (16 - y) * mark.s + mark.y, bat <= 0 ? 0.16 + spread(0.05) : spread(0.16), bat <= 0 ? WHITE : side === DEV ? TEAL : ORANGE];
    }
  });
  const box = tall ? { w: 0.34, h: 0.24, at: [[-w * 0.5 + 0.02, 0.5], [w * 0.5 - 0.02, 0.5]] } : { w: Math.min(0.62, w * 0.37), h: 0.42, at: [[-w * 0.48, 0.3], [w * 0.48, 0.3]] };
  if (tall) box.w = w * 0.42;
  const widths = Array.from({ length: 2 }, () => Array.from({ length: 15 }, () => [rnd() * 0.35, 0.3 + rnd() * 0.6]));
  const halves = scene(n, aspect, (i) => {
    const k = i < 0.5 ? 0 : 1, [cx, cy] = box.at[k], c = k ? ORANGE : TEAL;
    if (rnd() < 0.24) { const e = Math.floor(rnd() * 4), u = rnd() * 2 - 1; return [cx + (e < 2 ? u * box.w : (e - 2.5) * 2 * box.w), cy + (e < 2 ? (e - 0.5) * 2 * box.h : u * box.h), spread(0.02), c]; }
    const row = Math.floor(rnd() * 15), y = cy + box.h * (0.86 - row * 0.123), [from, len] = widths[k][row];
    if (k) return [cx + (rnd() * 1.8 - 0.9) * box.w * (row % 4 ? 1 : 0.6), y + spread(0.008), 0, row === 9 ? WHITE : c + (rnd() < 0.5 ? 0.4 : 0)]; // the log
    return [cx + (-0.86 + (from + rnd() * len) * 1.36) * box.w, y + spread(0.008), 0, c + (row % 5 ? 0 : 0.4)]; // the code
  });
  const X = (v) => v * w * (tall ? 0.86 : 0.92), low = tall ? -0.64 : -0.76;
  // the net starts under the text of its chapter, however low the window is
  const text = document.querySelector(".c2 .lead"), under = live ? 1 - (text.offsetTop + text.offsetHeight + 24) / innerHeight * 2 - 0.09 : 1, high = Math.min(tall ? 0.16 : 0.04, under), lanes = [high, (high + low) / 2, low];
  const files = [-0.86, -0.42, 0.18, 0.72], builds = [-0.66, -0.16, 0.38], tests = [-0.5, -0.24, 0.06, 0.3, 0.76];
  const links = [[0, 0, 0], [1, 1, 0], [2, 2, 0], [0, 0, 1], [1, 1, 1], [1, 2, 1], [2, 3, 1]];
  const hot = [[files[2], 0, builds[2], 1], [builds[2], 1, tests[4], 2]];
  const net = scene(n, aspect, () => {
    const u = rnd();
    if (u < 0.12) { const l = Math.floor(rnd() * 3); return [X(rnd() * 2 - 1), lanes[l], 0, GREY + 0.4]; }
    if (u < 0.32) { const [f, g, l] = pick(links), up = l ? builds : files, down = l ? tests : builds; return [...along(X(up[f]), lanes[l], X(down[g]), lanes[l + 1], 0.006), 0, GREY]; }
    if (u < 0.6) { const [x1, l1, x2, l2] = pick(hot); return [...along(X(x1), lanes[l1], X(x2), lanes[l2], 0.016), 0.05, WHITE]; }
    const l = Math.floor(rnd() * 3), i = Math.floor(rnd() * [4, 3, 5][l]), xs = [files, builds, tests][l], big = (l === 0 && i === 2) || (l === 1 && i === 2) || (l === 2 && i === 4);
    const s = big ? 0.075 : 0.038; return [X(xs[i]) + (rnd() * 2 - 1) * s, lanes[l] + (rnd() * 2 - 1) * s, 0.04, l === 0 ? TEAL : l === 1 ? WHITE : ORANGE];
  });
  const rows = 34, words = Array.from({ length: rows }, () => { const list = []; let x = -1.04; while (x < 1.04) { const l = 0.03 + rnd() * 0.12; list.push([x, l]); x += l + 0.022; } return list; });
  const lit = tall ? 0.32 : 0.28;
  const wall = scene(n, aspect, () => {
    if (rnd() < 0.15) { const top = rnd() < 0.5; return [(rnd() * 2.1 - 1.05) * w, lit + (top ? 0.075 : -0.075) + spread(0.004), 0.05, ORANGE]; }
    for (;;) { const y = 1.02 - Math.floor(rnd() * rows) * (2.04 / rows); if (Math.abs(y - lit) < 0.085) continue; const [x, l] = pick(words[Math.round((1.02 - y) / (2.04 / rows))]); const fade = y < -0.12 && x < 0.35; return [(x + rnd() * l) * w, y + spread(0.012), 0, GREY + (fade ? FAINT : 0.12)]; }
  });
  const R = tall ? w * 0.93 : 0.83;
  const ring = scene(n, aspect, () => { const g = rnd() * 6.283, far = rnd() < 0.3, r = far ? R * (1.12 + rnd() * 0.55) : R + spread(0.05); return [Math.cos(g) * r, Math.sin(g) * r, spread(0.2), far ? GREY + 0.3 : Math.cos(g) < 0 ? TEAL : ORANGE]; });
  const sea = scene(n, aspect, () => { const f = rnd() ** 1.5, x = (rnd() * 2 - 1) * w * 1.3; return [x, -0.16 - f * 0.62, f * 0.9 - 0.4, rnd() < 0.12 ? WHITE : x / w + spread(0.5) < 0 ? TEAL : ORANGE]; });
  return { list: [burst, logo, halves, net, wall, ring, sea], spots: { notes: [X(files[2]), lanes[0]], build: [X(builds[2]), lanes[1]], run: [X(tests[4]), lanes[2]] } };
}

const view = stage(document.querySelector(".bgc"), VERTEX, FRAGMENT);
if (view) {
  const { gl, program } = view, n = innerWidth < 860 ? 15000 : 34000;
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.clearColor(0.043, 0.051, 0.059, 1);
  const random = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, random); gl.bufferData(gl.ARRAY_BUFFER, Float32Array.from({ length: n * 4 }, rnd), gl.STATIC_DRAW);
  const slot = (name, buffer) => { const at = gl.getAttribLocation(program, name); gl.bindBuffer(gl.ARRAY_BUFFER, buffer); gl.enableVertexAttribArray(at); gl.vertexAttribPointer(at, 4, gl.FLOAT, false, 0, 0); };
  slot("r", random);
  let buffers = [], spots, built = "";
  const build = () => {
    const key = `${innerWidth}x${Math.round(innerHeight / 120)}`; if (key === built) return; built = key; // a phone's address bar does not rebuild it
    const made = scenes(n, innerWidth / innerHeight); spots = made.spots; buffers.forEach((b) => gl.deleteBuffer(b));
    buffers = made.list.map((data) => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW); return b; });
  };
  const story = document.querySelector(".story"), end = document.querySelector(".end"), chapters = [...document.querySelectorAll(".ch")], tags = [...document.querySelectorAll(".tag")];
  const last = chapters.length;
  run(({ y, time, dt }) => {
    build(); view.fit(dt);
    // u: 0 = the mark, 1..4 = the chapters, 5 = the end. Without motion the chapters are stacked and the nearest one counts.
    let u;
    if (live) u = through(story, y) * (last - 1) + smooth((y + innerHeight - end.offsetTop) / innerHeight);
    else u = [...chapters, end].findIndex((el) => el.getBoundingClientRect().bottom > innerHeight / 2);
    const i = Math.min(last - 1, Math.floor(u)), t = live ? clamp((u - i - 0.3) / 0.4) : u - i;
    const intro = live ? clamp(time / 2.1) : 1, opening = intro < 1 && u < 0.3;
    slot("a", buffers[opening ? 0 : i + 1]); slot("b", buffers[opening ? 1 : i + 2]);
    const s = { t: opening ? 1 - (1 - intro) ** 3 : t, time, aspect: innerWidth / innerHeight, size: (innerWidth < 860 ? 2 : 2.3) * view.ratio * clamp(innerHeight / 900, 0.85, 1.6), on: pointer.on,
      spinA: !opening && i === 4 ? time * 0.07 : 0, spinB: !opening && i === 3 ? time * 0.07 : 0, waveA: 0, waveB: !opening && i === 4 ? 1 : 0 };
    for (const [k, v] of Object.entries(s)) view.set(k, v);
    view.set("mouse", pointer.x * s.aspect, pointer.y);
    gl.clear(gl.COLOR_BUFFER_BIT); gl.drawArrays(gl.POINTS, 0, n);
    if (!live) return;
    chapters.forEach((el, k) => { const off = u - k, o = clamp(1 - (Math.abs(off) - 0.3) / 0.12); el.style.setProperty("--o", o); el.style.setProperty("--v", o > 0.01 ? "visible" : "hidden"); el.style.setProperty("--d", -off * 130 * (1 - o)); });
    for (const tag of tags) { const [x, h] = spots[tag.dataset.at]; tag.style.transform = `translate(${(x / s.aspect * 0.5 + 0.5) * innerWidth}px, ${(0.5 - h / 2) * innerHeight}px) translate(${tag.dataset.at === "run" && innerWidth < 860 ? "-70%" : "-50%"}, 44px)`; }
  });
}
})();
