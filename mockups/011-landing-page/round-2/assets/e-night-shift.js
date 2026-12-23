// E. Night shift. The scroll sets the time of day; the time sets the clock, the sky, the parcel on the relay line and the ruler.
(() => {
const { run, stage, live, clamp, mix, smooth, rest, through, pointer, SCREEN } = Motion;

const SKY = `#version 300 es
precision highp float; out vec4 o;
uniform vec2 res,sun,mouse; uniform vec3 tint; uniform float time,cell,power,on;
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
  vec2 m=(uv-mouse)*vec2(asp,1.); level+=on*.16*exp(-dot(m,m)*26.);
  float steps=5.; float lit=floor(level*steps+bayer(px))/steps; lit=clamp(lit,0.,1.);
  vec3 bg=vec3(.043,.051,.059); vec3 c=bg+tint*lit*mix(.34,.56,smoothstep(.12,.5,uv.y));
  float star=step(.9988,hash(px))*(1.-water)*clamp(1.-level*3.,0.,1.); c+=star*(.35+.3*sin(time*1.4+px.x));
  o=vec4(c,1.);
}`;
// minute of the story → colour, where the sun stands (from the left, from the bottom), how strong it is
const DAY = [
  [550, [0.2, 0.74, 0.72], [0.8, 0.5], 0.95], [845, [0.42, 0.78, 0.74], [0.62, 0.76], 0.8], [1140, [0.95, 0.6, 0.32], [0.72, 0.42], 1],
  [1300, [1, 0.46, 0.2], [0.8, 0.31], 1], [1308, [0.98, 0.38, 0.2], [0.82, 0.25], 0.95], [1620, [0.3, 0.42, 0.5], [0.5, -0.1], 0.5], [1940, [0.24, 0.78, 0.74], [0.24, 0.36], 1], [2060, [0.4, 0.84, 0.76], [0.5, 0.56], 1],
];
const sky = (m) => { let i = 0; while (i < DAY.length - 2 && m > DAY[i + 1][0]) i++; const [a, b] = [DAY[i], DAY[i + 1]], t = smooth((m - a[0]) / (b[0] - a[0])); return { tint: a[1].map((v, k) => mix(v, b[1][k], t)), sun: a[2].map((v, k) => mix(v, b[2][k], t)), power: mix(a[3], b[3], t) }; };

const BEATS = [550, 550, 845, 1300, 1308, 1940];
// what travels on the relay line during a beat: from, to (0 = dev, .5 = DevHub, 1 = test), its name
const PARCELS = [null, [0, 0.5, "notes"], [0, 1, "build"], null, [1, 0.5, "test run"], [0.5, 0, "cause"]];
const view = stage(document.querySelector(".bgc"), SCREEN, SKY, 1);
const day = document.querySelector(".day"), beats = [...document.querySelectorAll(".beat")], words = [...document.querySelectorAll(".keeps h3")], end = document.querySelector(".end");
const clock = document.querySelector(".clock"), relay = document.querySelector(".relay"), parcel = document.querySelector(".parcel"), ruler = document.querySelector(".ruler canvas"), pen = ruler.getContext("2d");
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
function drawRuler(minutes, tint) {
  const r = Math.min(devicePixelRatio || 1, 2), w = innerWidth, h = 56; if (ruler.width !== Math.round(w * r)) { ruler.width = Math.round(w * r); ruler.height = h * r; }
  pen.setTransform(r, 0, 0, r, 0, 0); pen.clearRect(0, 0, w, h); const unit = w / 420, mid = w / 2;
  for (let m = Math.floor((minutes - 215) / 10) * 10; m < minutes + 215; m += 10) { const x = mid + (m - minutes) * unit, hour = m % 60 === 0; pen.fillStyle = hour ? "#F1F2F0" : "#5C656C"; pen.fillRect(x, h, 1.5, hour ? -20 : -10); if (hour) { pen.font = '500 14px "Chivo Mono", monospace'; pen.textAlign = "center"; pen.fillText(String(Math.floor(m / 60) % 24).padStart(2, "0"), x, h - 28); } }
  pen.fillStyle = `rgb(${tint.map((v) => Math.round(v * 255))})`; pen.fillRect(mid - 1.5, 0, 4, h);
}
const shown = document.querySelector(".now"); const tick = () => { shown.hidden = false; shown.querySelector("b").textContent = new Date().toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" }); }; tick(); setInterval(tick, 10000);

run(({ y, time, dt }) => {
  const raw = through(day, y) * (BEATS.length - 1), u = live ? rest(raw, 0.5) : 5, i = Math.min(BEATS.length - 2, Math.floor(u)), t = u - i;
  const after = smooth((y + innerHeight - end.offsetTop) / innerHeight), idle = live && raw < 0.4 ? (1 - smooth(time / 2.2)) * -190 : 0; // the clock runs up to 09:10 when the page opens
  const minutes = mix(BEATS[i], BEATS[i + 1], t) + idle + after * 120, s = sky(minutes);
  if (view) {
    view.fit(dt); const { gl } = view;
    const phone = innerWidth < 860;
    view.set("res", gl.drawingBufferWidth, gl.drawingBufferHeight); view.set("cell", Math.max(1, Math.round((phone ? 2 : 3) * view.ratio))); view.set("time", time); view.set("tint", ...s.tint); view.set("sun", s.sun[0], phone ? s.sun[1] * 0.8 + 0.2 : s.sun[1]); view.set("power", s.power); view.set("mouse", pointer.x / 2 + 0.5, pointer.y / 2 + 0.5); view.set("on", pointer.on);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  if (!live) return;
  setClock(Math.max(0, minutes)); drawRuler(minutes, s.tint);
  relay.style.setProperty("--in", smooth((raw - 0.45) / 0.3));
  beats.forEach((el, k) => { const off = raw - k, o = clamp(1 - (Math.abs(off) - 0.33) / 0.12); el.style.setProperty("--o", o); el.style.setProperty("--v", o > 0.01 ? "visible" : "hidden"); el.style.setProperty("--d", -off * 110 * (1 - o)); });
  const near = Math.round(raw), move = PARCELS[near], along = smooth((raw - near + 0.34) / 0.5);
  parcel.style.opacity = move ? clamp((0.45 - Math.abs(raw - near)) / 0.1) : 0;
  if (move) { if (parcel.textContent !== move[2]) parcel.textContent = move[2]; const at = mix(move[0], move[1], along); const [a, b] = [relay.firstElementChild.offsetWidth + 8, relay.clientWidth - relay.querySelector(".test").offsetWidth - 8 - parcel.offsetWidth]; parcel.style.transform = `translate(${mix(a, b, at)}px, -50%)`; }
  for (const word of words) { const box = word.getBoundingClientRect(); word.style.setProperty("--f", clamp((innerHeight * 0.96 - box.top) / (innerHeight * 0.6))); }
});
})();
