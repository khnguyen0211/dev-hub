// The thread of G-12: hundreds of fine fibres twisted from a teal and an orange strand. It follows points placed in the page and grows as the reader goes on.
const Thread = (() => {
const { clamp, mix, live } = Motion, K = 2048, STEPS = 640;
const VERTEX = `#version 300 es
precision highp float; precision highp sampler2D; uniform sampler2D path; uniform vec2 res; uniform float scroll,from,to,total,head,time,fibres,scale; out vec4 tint;
float hash(float n){ return fract(sin(n*127.1+11.3)*43758.547); }
void main(){
  float l=mix(from,to,float(gl_VertexID)/${STEPS - 1}.), id=float(gl_InstanceID), k=l/total*${K - 1}., f=fract(k); int i=int(k), j=min(i+1,${K - 1});
  vec4 A=mix(texelFetch(path,ivec2(i,0),0),texelFetch(path,ivec2(j,0),0),f), B=mix(texelFetch(path,ivec2(i,1),0),texelFetch(path,ivec2(j,1),0),f);
  vec2 n=normalize(vec2(-B.y,B.x)); float r=A.z, fray=A.w, split=B.z, hot=B.w;
  float side=mod(id,2.)*2.-1., h1=hash(id), h2=hash(id+71.), h3=hash(id+193.), turn=mix(texelFetch(path,ivec2(i,2),0).x,texelFetch(path,ivec2(j,2),0).x,f), tight=1.-smoothstep(0.,.5*r+1.,split);
  float a=turn+(side>0.?0.:3.14159), b=turn*2.1+h1*6.28318, q=.56*sqrt(h2);
  float off=r*(.52*cos(a)*tight+q*cos(b)), z=.52*sin(a)*tight+q*sin(b); off+=side*split;
  off+=fray*scale*((h1-.5)*170.+70.*sin(l*.0052/scale+h2*40.+time*.35)*(h3-.3)+34.*sin(l*.017/scale+h1*70.-time*.5)*h2);
  vec2 p=A.xy+n*off; p.y-=scroll; gl_Position=vec4(p.x/res.x*2.-1.,1.-p.y/res.y*2.,0.,1.);
  vec3 c=side<0.?vec3(.23,.80,.77):vec3(1.,.46,.2); c=mix(c,vec3(.96,.97,.95),step(.9,h3)*.85); c=mix(c,vec3(1.,.38,.12),hot*.85);
  float shine=.16+.95*pow(clamp(z*.62+.5,0.,1.),2.6), pulse=0.; for(int m=0;m<3;m++){ float d=l-mod(time*(230.+h1*60.)*scale+float(m)*total/3.+h2*50.,total); pulse+=exp(-d*d/(2600.*scale*scale))*step(.62,h3); }
  float gone=smoothstep(head+6.,head-(60.+h1*240.)*scale,l)*smoothstep(-1.,30.,l), wide=mix(1.,1.7,clamp((r+split+fray*150.)/(260.*scale)-.2,0.,1.));
  float tip=exp(-pow((l-head+50.*scale)/(70.*scale),2.))*.5; tint=vec4(c*(shine*.40*wide*mix(.5,1.,clamp(r/(34.*scale),0.,1.))+pulse*.55+tip*step(.6,h3))*gone,1.); }`;
const FRAGMENT = `#version 300 es
precision mediump float; in vec4 tint; out vec4 o; void main(){ o=tint; }`;

/** The points of the page the thread passes, as smooth samples at equal steps: x, y, thickness, fray, direction, split, heat. */
function trace(knots) {
  const pts = []; for (const el of knots) {
    if (!el.getClientRects().length) continue;
    const b = el.getBoundingClientRect(), d = el.dataset, x = b.left + b.width / 2, y = b.top + scrollY + b.height / 2, s = Math.min(1, innerWidth / 1300 + 0.12), calm = innerWidth < 860 && !el.closest(".open") ? 0.45 : 1, more = [+(d.r ?? 24) * s, +(d.fray ?? 0) * calm, (+(d.split ?? 0) * calm * innerWidth) / 100, +(d.hot ?? 0)];
    if (d.loop) { const n = Math.round(Math.abs(+d.loop) * 18), way = Math.sign(+d.loop), start = +(d.at ?? -90) * (Math.PI / 180); for (let i = 0; i <= n; i++) { const g = start + way * (i / 18) * Math.PI * 2, grow = 1 + (+(d.grow ?? 0) * i) / n; pts.push([x + (Math.cos(g) * b.width * grow) / 2, y + (Math.sin(g) * b.height * grow) / 2, ...more]); } } else if (!pts.length || Math.hypot(x - pts.at(-1)[0], y - pts.at(-1)[1]) > 90) pts.push([x, y, ...more]);
  }
  const fine = []; for (let i = 0; i < pts.length - 1; i++) { const a = pts[Math.max(0, i - 1)], b = pts[i], c = pts[i + 1], d = pts[Math.min(pts.length - 1, i + 2)], m = Math.max(6, Math.ceil(Math.hypot(c[0] - b[0], c[1] - b[1]) / 8)); for (let j = 0; j < m; j++) { const t = j / m, curve = (k) => 0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3), e = t * t * (3 - 2 * t); fine.push([curve(0), curve(1), ...[2, 3, 4, 5].map((k) => mix(b[k], c[k], e))]); } } fine.push(pts.at(-1));
  const long = [0]; for (let i = 1; i < fine.length; i++) long.push(long[i - 1] + Math.hypot(fine[i][0] - fine[i - 1][0], fine[i][1] - fine[i - 1][1])); const total = long.at(-1), data = new Float32Array(K * 12), small = Math.min(1, innerWidth / 1300 + 0.12); let phase = 0; // the twist is summed along the way, so it stays even where the thread gets thicker
  for (let i = 0, j = 0; i < K; i++) { const l = (i / (K - 1)) * total; while (j < fine.length - 2 && long[j + 1] < l) j++; const t = clamp((l - long[j]) / Math.max(1e-6, long[j + 1] - long[j])), v = fine[j].map((q, k) => mix(q, fine[j + 1][k], t)); data.set(v.slice(0, 4), i * 4); data.set([fine[j + 1][0] - fine[j][0], fine[j + 1][1] - fine[j][1], v[4], v[5]], (K + i) * 4); phase += ((total / (K - 1)) * 6.28318) / (150 * small + v[2] * 5.5); data[(K * 2 + i) * 4] = phase; }
  return { data, total };
}
return function thread(canvas, knots, fibres) {
  const view = Motion.stage(canvas, VERTEX, FRAGMENT, 2); if (!view) return null; const { gl } = view; gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.clearColor(0.027, 0.035, 0.043, 1); gl.bindVertexArray(gl.createVertexArray());
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture()); for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, gl.NEAREST);
  let path = null, was = "", head = 0;
  return function draw(y, time, dt) {
    const w = innerWidth, h = innerHeight, key = `${w} ${document.documentElement.scrollHeight}`; view.fit(dt, w, h); if (key !== was) { was = key; path = trace(knots); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA32F, K, 3, 0, gl.RGBA, gl.FLOAT, path.data); }
    // the part in the window, and how far the thread has grown: always a little ahead of the reader
    let a = K, b = 0, goal = 0; const last = y + h > document.documentElement.scrollHeight - 90; for (let i = 0; i < K; i++) { const at = path.data[i * 4 + 1] - y; if (at > -260 && at < h + 260) { a = Math.min(a, i); b = Math.max(b, i); } if (at < h * 0.86) goal = i; } if (last) goal = K - 1;
    const step = path.total / (K - 1), want = goal * step + 40; head = live ? head + (want - head) * (1 - Math.exp(-dt * (Math.abs(want - head) > h * 3 ? 6 : 2.6))) : path.total + 900; gl.clear(gl.COLOR_BUFFER_BIT); if (a >= b) return;
    view.set("res", w, h); view.set("scroll", y); view.set("from", a * step); view.set("to", Math.min(b * step, head + 20)); view.set("total", path.total); view.set("head", head); view.set("time", live ? time : 3); view.set("scale", Math.min(1, w / 1300 + 0.12)); gl.drawArraysInstanced(gl.LINE_STRIP, 0, STEPS, fibres);
  };
};
})();
