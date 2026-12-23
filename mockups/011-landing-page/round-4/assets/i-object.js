// I. Object. One hidden WebGL canvas renders the solid mark; every plate gets its own picture of it. A plate is drawn while it turns into place, then left alone.
(() => {
const { live, mix, once, reveal, run, SCREEN } = Motion;
const SOLID = `#version 300 es
precision highp float; out vec4 o; uniform vec2 res; uniform vec4 cam; uniform vec3 look; uniform vec3 part; uniform vec3 on; uniform float fine;
// cam: turn, height, distance, lens. part: how far the legs stand apart, how far the baton is out, roll. on: which parts are there
float cap(vec3 p,vec3 a,vec3 b,float r){ vec3 q=p-a,d=b-a; return length(q-d*clamp(dot(q,d)/dot(d,d),0.,1.))-r; }
vec3 roll(vec3 p){ float c=cos(part.z),s=sin(part.z); return vec3(p.x*c-p.y*s,p.x*s+p.y*c,p.z); }
vec2 map(vec3 w){ vec3 p=roll(w); vec2 r=vec2(w.y+1.66,0.);
  float a=on.x>.5?cap(p,vec3(-1.-part.x,1.125,0.),vec3(-1.-part.x,-.5,0.),.5):9., b=on.y>.5?cap(p,vec3(1.+part.x,.5,0.),vec3(1.+part.x,-1.125,0.),.5):9., c=on.z>.5?cap(p,vec3(-.94,-.44,.5+part.y),vec3(.94,.44,.5+part.y),.335):9.;
  if(a<r.x) r=vec2(a,1.); if(b<r.x) r=vec2(b,2.); if(c<r.x) r=vec2(c,3.); return r; }
vec3 normal(vec3 p){ vec2 e=vec2(.0012,-.0012); return normalize(e.xyy*map(p+e.xyy).x+e.yyx*map(p+e.yyx).x+e.yxy*map(p+e.yxy).x+e.xxx*map(p+e.xxx).x); }
float shade(vec3 p,vec3 l){ float s=1.,t=.03; for(int i=0;i<26;i++){ float h=map(p+l*t).x; s=min(s,7.*h/t); t+=clamp(h,.03,.35); if(s<.01||t>7.) break; } return clamp(s,0.,1.); }
float room(vec3 d){ float top=smoothstep(.55,.95,d.y)*smoothstep(.9,.2,abs(d.x+.1)), side=smoothstep(.72,.9,-d.x)*smoothstep(.75,.1,abs(d.y-.15)), right=smoothstep(.86,.97,d.x)*smoothstep(.6,.1,abs(d.y)); return top*1.1+side*.9+right*.5+.05; }
vec3 paint(vec2 uv){
  float c=cos(cam.x),s=sin(cam.x); vec3 at=look, eye=at+vec3(s*cam.z,cam.y,c*cam.z), f=normalize(at-eye), r=normalize(cross(f,vec3(0,1,0))), u=cross(r,f), d=normalize(f*cam.w+r*uv.x+u*uv.y);
  float t=0.; vec2 h=vec2(1.,-1.); for(int i=0;i<96;i++){ h=map(eye+d*t); if(h.x<.0015*t||t>22.) break; t+=h.x*.95; }
  vec3 back=vec3(.0046,.0056,.0066); if(t>22.) return back;
  vec3 p=eye+d*t, n=normal(p), key=normalize(vec3(-.55,1.,.75)), v=-d; float lit=max(dot(n,key),0.)*shade(p+n*.01,key), ao=clamp(.35+.65*map(p+n*.28).x/.28,0.,1.), rim=pow(1.-max(dot(n,v),0.),3.);
  if(h.y<.5){ float pool=exp(-dot(p.xz,p.xz)*.075), far=smoothstep(2.5,9.,length(p.xz)); vec3 g=back+vec3(.05,.058,.063)*lit*ao*pool; vec3 m=reflect(d,n); float k=0.,q=.05; vec2 e=vec2(9.,0.); for(int i=0;i<30;i++){ e=map(p+m*q+n*.01); if(e.x<.01||q>5.) break; q+=e.x; } if(e.x<.02&&e.y>.5){ vec3 tone=e.y<1.5?vec3(.15,.6,.58):e.y<2.5?vec3(1.,.32,.1):vec3(.8,.8,.78); g+=tone*.1*exp(-q*.9); } return mix(g,back,far); }
  vec3 tone=h.y<1.5?vec3(.055,.5,.475):h.y<2.5?vec3(1.,.2,.055):vec3(.8,.8,.77);
  vec3 col=tone*(lit*1.15+.17*ao*(.6+.4*n.y)+.05)+tone*rim*.3; col+=room(reflect(d,n))*(.05+.5*rim)*ao; return col;
}
void main(){ vec3 c=vec3(0.); int k=fine>.5?2:1; for(int i=0;i<k;i++) for(int j=0;j<k;j++){ vec2 q=gl_FragCoord.xy+(k==2?vec2(i,j)*.5-.25:vec2(0.)); c+=paint((q*2.-res)/res.y); } c/=float(k*k);
  c=c/(1.+c*.32); o=vec4(pow(c,vec3(1./2.2))*vec3(1.),1.); }`;
// each pose: from → to of [turn, height, distance, lens], where the camera looks, [legs apart, baton out, roll], which parts
const POSES = {
  whole: { cam: [[-1.5, 0.5, 5.9, 2.35], [-0.42, 0.75, 5.7, 2.35]], look: [0, -0.1, 0], part: [[0, 0, 0], [0, 0, 0]], on: [1, 1, 1], time: 2 },
  apart: { cam: [[0, 0.7, 6.3, 2.3], [0, 0.7, 6.3, 2.3]], look: [0, -0.15, 0], part: [[0, 0, 0], [2, 0, 0]], on: [1, 1, 0], time: 1.7, narrow: 0.55 },
  join: { cam: [[0.75, 0.9, 6, 2.3], [0.5, 0.8, 6, 2.3]], look: [0, -0.1, 0], part: [[0.55, 2.4, 0], [0, 0, 0]], on: [1, 1, 1], time: 1.8 },
  dev: { cam: [[-0.8, 0.2, 5.4, 2.5], [-0.35, 0.5, 5.4, 2.5]], look: [-1, 0.05, 0], part: [[0, 0, 0], [0, 0, 0]], on: [1, 0, 0], time: 1.6 },
  baton: { cam: [[1.1, 0.4, 5.2, 2.5], [0.3, 0.6, 5.2, 2.5]], look: [0, -0.15, 0.5], part: [[0, 0, -0.5], [0, 0, 0]], on: [0, 0, 1], time: 1.6 },
  test: { cam: [[0.9, 0.2, 5.4, 2.5], [0.35, 0.5, 5.4, 2.5]], look: [1, -0.4, 0], part: [[0, 0, 0], [0, 0, 0]], on: [0, 1, 0], time: 1.6 },
  rest: { cam: [[1.4, 1.6, 6.3, 2.4], [0.62, 2.1, 6.3, 2.4]], look: [0, -0.2, 0], part: [[0, 0, 0], [0, 0, 0]], on: [1, 1, 1], time: 1.8 },
};
const hidden = document.createElement("canvas"), view = Motion.stage(hidden, SCREEN, SOLID, 1.5);
const plates = view ? [...document.querySelectorAll(".plate")].map((el) => ({ el, canvas: el.firstElementChild, pen: el.firstElementChild.getContext("2d"), pose: POSES[el.dataset.pose], t: live ? 0 : 1, going: false, done: "" })) : [];
function picture(p, fine) {
  const w = p.canvas.clientWidth, h = p.canvas.clientHeight, ratio = Math.min(devicePixelRatio || 1, 1.5) * (fine ? 1 : 0.7), W = Math.round(w * ratio), H = Math.round(h * ratio), { gl } = view, { pose } = p, e = 1 - (1 - p.t) ** 3, lerp = (pair) => pair[0].map((a, i) => mix(a, pair[1][i], e));
  hidden.width = W; hidden.height = H; gl.viewport(0, 0, W, H); const cam = lerp(pose.cam), part = lerp(pose.part), aspect = w / h;
  if (pose.narrow) { part[0] *= Math.min(1, Math.max(0.25, (aspect - 0.75) / 1.2)); } cam[2] *= Math.max(1, (pose.on.every(Boolean) || pose.narrow ? 1.18 : 0.8) / aspect); // a narrow plate steps back until the object fits
  view.set("res", W, H); view.set("cam", ...cam); view.set("look", ...pose.look); view.set("part", ...part); view.set("on", ...pose.on); view.set("fine", fine ? 1 : 0); gl.drawArrays(gl.TRIANGLES, 0, 3);
  if (p.canvas.width !== W || p.canvas.height !== H) { p.canvas.width = W; p.canvas.height = H; } p.pen.drawImage(hidden, 0, 0);
}
for (const p of plates) once(p.el, () => { p.going = true; }, 0.3);
reveal();
run(({ dt }) => {
  for (const p of plates) {
    const box = p.el.getBoundingClientRect(); if (box.bottom < -200 || box.top > innerHeight + 200) continue;
    const size = `${p.canvas.clientWidth}x${p.canvas.clientHeight}`;
    if (p.going && p.t < 1) { p.t = Math.min(1, p.t + dt / p.pose.time); picture(p, p.t === 1); p.done = size; } else if (p.done !== size) { picture(p, true); p.done = size; }
  }
});
})();
