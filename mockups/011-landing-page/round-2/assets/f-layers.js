// F. Layers. Each plate is moved between two poses, lying in the stack and facing the reader; the background is a map of flowing contour lines.
(() => {
const { run, stage, live, clamp, mix, smooth, rest, through, pointer, SCREEN } = Motion;

const LAND = `#version 300 es
precision highp float; out vec4 o; uniform vec2 res,mouse; uniform float time,move,on,calm;
float hash(vec2 p){ return fract(sin(dot(p,vec2(41.3,289.1)))*43758.5); }
float noise(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*f*(f*(f*6.-15.)+10.); return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y); }
void main(){
  vec2 uv=gl_FragCoord.xy/res; float asp=res.x/res.y; vec2 p=(uv-.5)*vec2(asp,1.);
  vec2 q=p*1.25+vec2(0.,-move); q+=.35*vec2(noise(q*1.1+time*.035),noise(q*1.1+7.-time*.03));
  float h=noise(q*1.5+time*.02)*.7+noise(q*3.1-time*.025)*.24;
  vec2 m=p-mouse*vec2(asp,1.)*.5; float hill=exp(-dot(m,m)*9.)*on; h+=hill*.34;
  float l=h*17., w=fwidth(l), f=abs(fract(l-.5)-.5), line=1.-smoothstep(w*.5,w*1.5,f);
  float major=step(.5,abs(mod(floor(l+.5),5.)-2.)<.5?1.:0.);
  vec3 side=mix(vec3(.27,.78,.765),vec3(1.,.5,.28),smoothstep(.3,.72,uv.x+(h-.5)*.7));
  float pulse=smoothstep(.93,1.,sin(h*9.-time*.55));
  vec3 c=vec3(.043,.051,.059)+side*(h*h*.085+hill*.05);
  c+=side*line*(.13+major*.17+pulse*.42+hill*.4)*calm; o=vec4(c,1.);
}`;
const view = stage(document.querySelector(".bgc"), SCREEN, LAND, 1.25);
const stack = document.querySelector(".stack"), beats = [...document.querySelectorAll(".beat")], plates = [".notes", ".builds", ".runs"].map((s) => document.querySelector(s)), pins = plates.map((p) => p.querySelector(".pin"));
const threads = document.querySelector(".threads"), pen = threads.getContext("2d");
const FACE = [2, 3, 4]; // the beat in which each plate turns to the reader

/** How strongly beat `k` is on stage at position `u`. */
const near = (u, k) => smooth(1 - Math.abs(u - k));

function place(u, time) {
  const w = innerWidth, h = innerHeight, phone = w < 860, enter = smooth(time / 1.8);
  const lying = phone ? Math.min(w / 700, h / 1250) : Math.min(w / 1260, h / 860), facing = phone ? Math.min((w - 40) / 520, h * 0.46 / 350) : Math.min(w * 0.44 / 520, h * 0.62 / 350);
  const open = Math.max(smooth(u), 0), gap = mix(46, phone ? 210 : 235, open) * lying + (1 - enter) * 160, reading = clamp(near(u, 2) + near(u, 3) + near(u, 4));
  const cx = phone ? 0 : w * 0.235, cy = phone ? -h * 0.17 : 0;
  plates.forEach((el, i) => {
    const f = near(u, FACE[i]), away = reading * (1 - f), up = 1 - i; // notes lie on top, runs at the bottom
    const active = u > 1.5 && u < 4.5 ? Math.round(u) - 2 : 1, push = Math.sign(active - i) * away * h * 0.34;
    const x = mix(cx + (phone ? 0 : pointer.x * 10), phone ? 0 : w / 2 - clamp(w * 0.044, 20, 72) - facing * 260, f), y = cy + mix(h * 0.03, 0, f) - push + Math.sin(time * 0.8 + i) * 5 * (1 - f);
    const rx = mix(58 - pointer.y * 5, 0, f), rz = mix(-40 + pointer.x * 7 + (1 - enter) * 50, 0, f), ry = f * pointer.x * 5;
    el.style.transform = `translate3d(${x}px, ${y}px, ${f * 260 - away * 200}px) rotateX(${rx}deg) rotateY(${ry}deg) rotateZ(${rz}deg) translateZ(${up * gap * (1 - f)}px) scale(${mix(lying, facing * 0.9, f)})`;
    // a see-through plate loses its thickness first: the browser flattens it, and the edge would cover its face
    el.style.opacity = smooth(time / 1.1) * (1 - clamp(away * 1.5 - 0.5) * 0.86); el.style.setProperty("--edge", 0.38 * smooth((time - 1.1) / 0.6) * (1 - clamp(away * 3)));
  });
}
/** The thread: from the failed run up through the build to the note. It only shows while the stack is open. */
function thread(u, time) {
  const r = Math.min(devicePixelRatio || 1, 2), w = innerWidth, h = innerHeight; if (threads.width !== Math.round(w * r) || threads.height !== Math.round(h * r)) { threads.width = Math.round(w * r); threads.height = Math.round(h * r); }
  pen.setTransform(r, 0, 0, r, 0, 0); pen.clearRect(0, 0, w, h);
  const lit = smooth((u - 4.45) / 0.5), faint = near(u, 1) * 0.55, power = Math.max(lit, faint); if (power < 0.02) return;
  const at = pins.map((p) => { const b = p.getBoundingClientRect(); return [b.left, b.top]; }).reverse(), drawn = u > 4 ? lit : 1;
  const point = (t) => { const s = t * 2, i = Math.min(1, Math.floor(s)), k = s - i; return [mix(at[i][0], at[i + 1][0], k), mix(at[i][1], at[i + 1][1], k)]; };
  const color = pen.createLinearGradient(...at[0], ...at[2]); color.addColorStop(0, "#FF8048"); color.addColorStop(0.5, "#F1F2F0"); color.addColorStop(1, "#45C7C3");
  pen.globalAlpha = power; pen.strokeStyle = color; pen.lineJoin = "round"; pen.beginPath(); pen.moveTo(...at[0]); for (let t = 0.02; t <= drawn + 0.001; t += 0.02) pen.lineTo(...point(Math.min(1, t)));
  pen.shadowColor = "#F1F2F0"; pen.shadowBlur = 22 * lit; pen.lineWidth = lit > 0.05 ? 4.5 : 1.5; if (lit < 0.05) pen.setLineDash([3, 7]); pen.stroke(); pen.setLineDash([]);
  at.forEach((p, i) => { if (drawn < i / 2 - 0.01) return; pen.fillStyle = ["#FF8048", "#F1F2F0", "#45C7C3"][i]; pen.beginPath(); pen.arc(...p, 4 + 5 * lit, 0, 7); pen.fill(); });
  if (lit > 0.98) { pen.fillStyle = "#fff"; pen.beginPath(); pen.arc(...point((time * 0.42) % 1), 7, 0, 7); pen.fill(); }
  pen.shadowBlur = 0; pen.globalAlpha = 1;
}

// The question is typed once, when it comes into view
const talk = document.querySelector(".talk"), typed = talk.querySelector("[data-type]"), question = typed.textContent;
if (live) {
  talk.classList.add("waiting", "typing"); typed.textContent = ""; typed.parentElement.setAttribute("aria-label", question);
  new IntersectionObserver((seen, self) => { if (!seen[0].isIntersecting) return; self.disconnect(); let n = 0; const step = () => { typed.textContent = question.slice(0, ++n); if (n < question.length) setTimeout(step, 38); else setTimeout(() => talk.classList.remove("waiting", "typing"), 450); }; step(); }, { threshold: 0.6 }).observe(talk);
}
document.querySelector(".calm-btn").addEventListener("click", () => document.documentElement.classList.toggle("calm"));

run(({ y, time, dt }) => {
  const raw = through(stack, y) * (beats.length - 1), u = rest(raw, 0.5);
  if (view) { view.fit(dt); view.set("res", view.gl.drawingBufferWidth, view.gl.drawingBufferHeight); view.set("time", time + 20); view.set("move", y / innerHeight * 0.16); view.set("mouse", pointer.x, pointer.y); view.set("on", pointer.on); view.set("calm", 1); view.gl.drawArrays(view.gl.TRIANGLES, 0, 3); }
  if (!live || y > stack.offsetTop + stack.offsetHeight) return;
  place(u, time); thread(u, time);
  beats.forEach((el, k) => { const off = raw - k, o = clamp(1 - (Math.abs(off) - 0.33) / 0.12); el.style.setProperty("--o", o); el.style.setProperty("--v", o > 0.01 ? "visible" : "hidden"); el.style.setProperty("--d", -off * 110 * (1 - o)); });
});
})();
