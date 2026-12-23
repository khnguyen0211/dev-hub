// G-1. The page scrolls like any page. When the reader reaches an entry the clock turns to its hour, once, and the sky follows.
(() => {
const { run, stage, live, clamp, mix, smooth, SCREEN } = Motion;

const SKY = `#version 300 es
precision highp float; out vec4 o;
uniform vec2 res,sun; uniform vec3 tint; uniform float time,cell,power;
float bayer2(vec2 a){ a=floor(a); return fract(a.x/2.+a.y*a.y*.75); }
float bayer(vec2 a){ return (bayer2(.25*a)*.25+bayer2(.5*a))*.25+bayer2(a); }
float hash(vec2 p){ return fract(sin(dot(p,vec2(41.3,289.1)))*43758.5); }
float noise(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y); }
void main(){
  vec2 px=floor(gl_FragCoord.xy/cell), uv=px*cell/res; float asp=res.x/res.y, sea=.3;
  vec2 q=uv; float water=step(uv.y,sea);
  if(water>.5){ float deep=(sea-uv.y)/sea; q.y=sea+(sea-uv.y)*1.5; q.x+=(noise(vec2(uv.x*3.,uv.y*70.-time*.9))-.5)*(.05+.22*deep); }
  vec2 v=(q-sun)*vec2(asp,1.); float d=length(v);
  float disc=smoothstep(.215,.2,d), glow=exp(-d*2.3)*.85+exp(-d*.95)*.3;
  float haze=noise(vec2(q.x*2.6+time*.03,q.y*9.-time*.02))*.5+noise(vec2(q.x*7.-time*.05,q.y*22.))*.25;
  float bands=glow*(.62+haze*.75)+exp(-abs(uv.y-sea)*26.)*.2*exp(-abs(q.x-sun.x)*1.6);
  float level=max(bands,disc*.95)*power*(water>.5?.62:1.);
  float steps=5.; float lit=floor(level*steps+bayer(px))/steps; lit=clamp(lit,0.,1.);
  vec3 bg=vec3(.043,.051,.059); vec3 c=bg+tint*lit*.52;
  float star=step(.9988,hash(px))*(1.-water)*clamp(1.-level*3.,0.,1.); c+=star*(.35+.3*sin(time*1.4+px.x));
  o=vec4(c,1.);
}`;
// minute of the story → colour, where the sun stands (from the left, from the bottom), how strong it is
const DAY = [
  [550, [0.2, 0.74, 0.72], [0.8, 0.5], 0.95], [845, [0.42, 0.78, 0.74], [0.62, 0.76], 0.8], [1140, [0.95, 0.6, 0.32], [0.72, 0.42], 1],
  [1300, [1, 0.46, 0.2], [0.8, 0.31], 1], [1308, [0.98, 0.38, 0.2], [0.82, 0.25], 0.95], [1620, [0.3, 0.42, 0.5], [0.5, -0.1], 0.5], [1940, [0.24, 0.78, 0.74], [0.24, 0.36], 1], [2060, [0.4, 0.84, 0.76], [0.5, 0.56], 1],
];
const sky = (m) => { let i = 0; while (i < DAY.length - 2 && m > DAY[i + 1][0]) i++; const [a, b] = [DAY[i], DAY[i + 1]], t = smooth((m - a[0]) / (b[0] - a[0])); return { tint: a[1].map((v, k) => mix(v, b[1][k], t)), sun: a[2].map((v, k) => mix(v, b[2][k], t)), power: mix(a[3], b[3], t) }; };

const $ = (s) => document.querySelector(s), phone = () => innerWidth < 860;
const digits = [...document.querySelectorAll(".dg")].map((el) => { const now = document.createElement("span"), next = document.createElement("span"); el.append(now, next); return { now, next }; });

/** Digit `value` that rolls to the next one by `part`; `size` digits before it starts again. */
function roll({ now, next }, value, part, size) {
  const a = String(value % size), b = String((value + 1) % size);
  if (now.textContent !== a) now.textContent = a; if (next.textContent !== b) next.textContent = b;
  now.style.transform = `translateY(${-part * 100}%)`; next.style.transform = `translateY(${100 - part * 100}%)`;
}
function setClock(minutes) {
  const m = minutes % 1440, h = Math.floor(m / 60), min = m % 60, one = min % 10, carry = clamp(one - 9), ten = Math.floor(min / 10), full = ten === 5 ? carry : 0, lastHour = h === 23;
  roll(digits[3], Math.floor(one), smooth(one % 1), 10); roll(digits[2], ten, smooth(carry), 6);
  if (lastHour) { roll(digits[1], 3, 0, 10); roll(digits[0], 2, 0, 3); } else { roll(digits[1], h % 10, smooth(full), 10); roll(digits[0], Math.floor(h / 10), h % 10 === 9 ? smooth(full) : 0, 3); }
}

/** A sky that is only drawn when its hour, its size or its drift changes. */
function painter(canvas) {
  const view = stage(canvas, SCREEN, SKY, 1); if (!view) return () => {};
  canvas.style.visibility = "hidden";
  let last = "";
  return (minutes, drift, dt, lift = 0) => {
    const w = canvas.clientWidth, h = canvas.clientHeight; if (!w) return;
    const resized = view.fit(0, w, h), key = `${minutes.toFixed(2)} ${drift.toFixed(3)} ${w} ${h}`; if (key === last && !resized) return; last = key;
    const s = sky(minutes), { gl } = view;
    view.set("res", gl.drawingBufferWidth, gl.drawingBufferHeight); view.set("cell", phone() ? 2 : 3); view.set("time", drift); view.set("tint", ...s.tint); view.set("sun", s.sun[0], s.sun[1] + lift); view.set("power", s.power); gl.drawArrays(gl.TRIANGLES, 0, 3); canvas.style.visibility = "visible";
  };
}
const hero = $(".hero"), ring = $(".ring"), end = $(".end"), windowed = $(".window"), entries = [...document.querySelectorAll(".entries li")], where = $(".where");
const title = hero.querySelector("h1"), NAV = 84;
/** The mark shares the middle line of the text and ends at the right edge of the page; on a phone it fills the room above the text. */
function placeMark(w, h) {
  if (phone()) { const top = NAV + 4, room = title.offsetTop - 22 - top, unit = Math.min(room / 26, (w - 40) / 24); return [w / 2, top + room / 2, unit]; }
  const edge = parseFloat(getComputedStyle(hero).paddingRight), unit = Math.min((h - NAV - 44) / 26, w * 0.4 / 24); return [w - edge - 12 * unit, NAV + (h - NAV - 20) / 2, unit];
}
const mark = Points(hero.querySelector("canvas"), "mark", phone() ? 15000 : 36000, 2.4, placeMark), circle = Points(ring.querySelector("canvas"), "ring", phone() ? 9000 : 20000, 2.2, (w, h) => [w / 2, h / 2, Math.min(w, h) * 0.43]);
Motion.reveal();
const drawDay = painter(windowed.querySelector("canvas")), drawDawn = painter(end.querySelector("canvas"));
const seen = (el, part = 0) => { const b = el.getBoundingClientRect(); return b.top < innerHeight * (1 - part) && b.bottom > 0; };

let at = 0, from = 550, to = 550, turn = 1, minutes = 550, drift = 10, ringOn = false;
run(({ time, dt }) => {
  // each figure gathers again when the reader comes back to it
  if (seen(hero)) mark.draw(time, dt); else mark.reset();
  if (!seen(ring)) { ringOn = false; circle.reset(); } else if (ringOn ||= seen(ring, 0.35) || !live) circle.draw(time, dt);
  if (seen(end)) drawDawn(1985, 14, dt);
  if (!live || !seen(windowed)) return;
  // the entry under the reader's eye decides the hour; the turn itself runs on time, not on the scroll
  const eye = innerHeight * (phone() ? 0.72 : 0.55), i = Math.max(0, entries.findLastIndex((el) => el.getBoundingClientRect().top < eye));
  if (i !== at || !where.textContent) { at = i; from = minutes; to = +entries[i].dataset.minute; turn = 0; where.textContent = entries[i].dataset.where; }
  if (turn < 1) { turn = Math.min(1, turn + dt / 1.3); drift += dt * (1 - turn) * 2; }
  minutes = turn === 1 ? to : mix(from, to, smooth(turn)); setClock(minutes); drawDay(minutes, drift, dt);
});
})();
