// Two perforated sheets in front of a light (G-11). Each alone is noise. Laid exactly on each other, light passes only where both
// have a hole, and that is the message. It is real visual cryptography: neither sheet holds the message by itself.
const Sheets = (() => {
const EYE = 4;
const FRAGMENT = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D; uniform sampler2D msg; uniform vec2 res,cells,halfs; uniform vec3 oa,ua,va,ob,ub,vb; uniform float pick,fit,power,onlyA; out vec4 o;
uint mixer(uvec2 q){ q=q*uvec2(1597334677u,3812015801u); uint n=(q.x^q.y)*1597334677u; return n^(n>>15); }
vec3 hit(vec3 O,vec3 U,vec3 V,vec3 d){ vec3 n=cross(U,V); float s=dot(O-vec3(0.,0.,${EYE}.),n)/dot(d,n); vec3 p=vec3(0.,0.,${EYE}.)+d*s-O; return vec3(dot(p,U),dot(p,V),s); }
float word(ivec2 c){ vec4 t=texelFetch(msg,ivec2(c.x,int(cells.y)-1-c.y),0); return mix(t.r,t.g,pick); }
float hole(vec2 c,float w,float other){ ivec2 k=ivec2(floor(c)); if(k.x<0||k.y<0||k.x>=int(cells.x)||k.y>=int(cells.y)) return 0.; uint h=mixer(uvec2(k)+7u); ivec2 s=ivec2(floor(fract(c)*2.)); int t=int(h%3u), b=t==0?(s.x^s.y):t==1?s.x:s.y; b^=int((h>>9)&1u); if(other>.5&&word(k)<.5) b=1-b;
  vec2 f=abs(fract(c*2.)-.5); float d=length(max(f-.22,0.))-.2; return float(b)*smoothstep(w,-w,d)*mix(1.,.8,smoothstep(.5,1.4,w)); }
float inside(vec2 q,vec2 w){ vec2 d=abs(q)-halfs; return smoothstep(w.x,-w.x,d.x)*smoothstep(w.y,-w.y,d.y); }
float rim(vec2 q,float w){ vec2 d=abs(q)-halfs; return smoothstep(w*2.6,0.,abs(max(d.x,d.y)+w*1.5)); }
void main(){
  vec2 p=(gl_FragCoord.xy*2.-res)/res.y; vec3 d=vec3(p,-${EYE}.); vec3 A=hit(oa,ua,va,d), B=hit(ob,ub,vb,d);
  vec2 ca=(A.xy/halfs*.5+.5)*cells, cb=(B.xy/halfs*.5+.5)*cells; float wa=length(fwidth(ca))*1.1, wb=length(fwidth(cb))*1.1; vec2 ea=fwidth(A.xy), eb=fwidth(B.xy);
  float ia=inside(A.xy,ea), ib=inside(B.xy,eb)*(1.-onlyA), ha=hole(ca,wa,0.), hb=hole(cb,wb,1.);
  vec3 teal=vec3(.27,.80,.77), hot=vec3(1.,.47,.24), ground=vec3(.031,.037,.043); float near=exp(-dot(A.xy,A.xy)/dot(halfs,halfs)*.9), nearB=exp(-dot(B.xy,B.xy)/dot(halfs,halfs)*.9);
  float across=clamp(A.x/halfs.x*.5+.5+A.y/halfs.y*.18,0.,1.); vec3 surfA=teal*(.075+.07*near)+teal*rim(A.xy,ea.y)*.5, surfB=hot*(.10+.16*nearB)+hot*rim(B.xy,eb.y)*.5, white=mix(vec3(.9,1.,.98),mix(across<.5?vec3(.62,1.,.97):vec3(1.,.84,.70),vec3(1.),1.-abs(across*2.-1.)),fit)*mix(.8,1.3,fit);
  vec3 back=mix(ground,mix(surfB,mix(hot*(.35+.65*nearB),white,ia),hb),ib), front=mix(surfA,mix(teal*(.35+.65*near),back,ib),ha); vec3 c=mix(back,front,ia);
  if(fit>0.){ float g=0.; vec2 m=vec2(ca.x,cells.y-ca.y)/cells; for(int i=0;i<16;i++){ float t=float(i)*2.4, r=sqrt(float(i)+.5)*.022; vec4 s=textureLod(msg,m+vec2(cos(t),sin(t))*r*vec2(cells.y/cells.x,1.),2.5); vec2 q=m+vec2(cos(t),sin(t))*r; if(all(greaterThan(q,vec2(0.)))&&all(lessThan(q,vec2(1.)))) g+=mix(s.r,s.g,pick); } c+=mix(teal,hot,across)*(.4+.5*g/16.)*g/16.*fit*.62; }
  c=mix(ground,c,power); o=vec4(c,1.); }`;
const axes = ({ rx = 0, ry = 0, rz = 0 }) => { const [a, b, c, d, e, f] = [Math.cos(rx), Math.sin(rx), Math.cos(ry), Math.sin(ry), Math.cos(rz), Math.sin(rz)], turn = ([x, y]) => { const u = x * e - y * f, v = x * f + y * e; return [u * c + v * b * d, v * a, -u * d + v * b * c]; }; return [turn([1, 0]), turn([0, 1])]; };
/** Writes the words of a message in the cells of a sheet: one channel per message. */
function write(cols, rows, messages) {
  const out = new Uint8Array(cols * rows * 4); messages.forEach((lines, m) => { const c = document.createElement("canvas"); c.width = cols; c.height = rows; const g = c.getContext("2d", { willReadFrequently: true }); g.fillStyle = "#fff"; g.textAlign = "center"; g.textBaseline = "alphabetic"; g.wordSpacing = "-3px";
    const wide = cols * 0.88, font = (s) => `800 ${s}px Chivo, Arial, sans-serif`; g.font = font(100); const size = Math.min((wide / Math.max(...lines.map((l) => g.measureText(l).width))) * 100, (rows * 0.86) / (lines.length * 0.72 + (lines.length - 1) * 0.16)), step = size * 0.88, top = (rows - (size * 0.72 + step * (lines.length - 1))) / 2 + size * 0.72; g.font = font(size); lines.forEach((l, i) => g.fillText(l, cols / 2, top + i * step));
    const d = g.getImageData(0, 0, cols, rows).data; for (let i = 0; i < cols * rows; i++) out[i * 4 + m] = d[i * 4 + 3] > 120 ? 255 : 0; }); return out;
}
/** `spot` is the box in the page the sheets rest in. `pose(t)` gives { a, b, fit, pick, power }: how far each sheet is from its rest, in sheet heights. */
return function sheets(canvas, spot, [cols, rows], messages, length, pose) {
  const view = Motion.stage(canvas, Motion.SCREEN, FRAGMENT, 2); if (!view) return; const { gl } = view; gl.bindVertexArray(gl.createVertexArray()); gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  const ink = () => { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, cols, rows, 0, gl.RGBA, gl.UNSIGNED_BYTE, write(cols, rows, messages)); gl.generateMipmap(gl.TEXTURE_2D); }; gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE); ink();
  let paint = null; document.fonts.load("800 40px Chivo").then(() => { ink(); paint?.(); });
  const draw = (t, dt) => { const box = canvas.getBoundingClientRect(), s = spot.getBoundingClientRect(), w = box.width, h = box.height; if (!w) return; view.fit(dt, w, h); const x = ((s.left + s.width / 2 - box.left) * 2 - w) / h, y = -((s.top + s.height / 2 - box.top) * 2 - h) / h, k = Math.min(s.height / h, ((s.width / h) * rows) / cols), q = pose(t);
    view.set("res", canvas.width, canvas.height); view.set("cells", cols, rows); view.set("halfs", (k * cols) / rows, k); for (const [n, p] of [["a", q.a], ["b", q.b ?? q.a]]) { const [u, v] = axes(p), z = (p.z ?? 0) * k; view.set("o" + n, x + (p.x ?? 0) * k, y + (p.y ?? 0) * k, z); view.set("u" + n, ...u); view.set("v" + n, ...v); }
    view.set("fit", q.fit ?? 0); view.set("pick", q.pick ?? 0); view.set("power", q.power ?? 1); view.set("onlyA", q.b ? 0 : 1); gl.drawArrays(gl.TRIANGLES, 0, 3); };
  let last = null; paint = () => last !== null && draw(last, 0); Play(canvas, length, (t, dt) => { last = t; draw(t, dt); });
};
})();
