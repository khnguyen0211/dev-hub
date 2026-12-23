// The opening of G-9: the pages of a project fly about, then file themselves into one ring, and the two that explain the failure come out.
(() => {
const { clamp, smooth, mix } = Motion, hero = document.querySelector(".hero"), canvas = hero.querySelector("canvas"), room = hero.querySelector(".room"), words = hero.querySelector(".words");
const gl = canvas.getContext("webgl2", { antialias: true, alpha: false, powerPreference: "high-performance" }); if (!gl) { canvas.remove(); return; }
const VERTEX = `#version 300 es
in vec2 v; in vec4 at; in vec4 q; in vec4 look; uniform vec2 res,mid; uniform float unit; out vec2 uv; out vec3 n; out float deep; flat out vec4 l;
vec3 turn(vec3 p){ return p+2.*cross(q.xyz,cross(q.xyz,p)+q.w*p); }
void main(){ vec3 p=turn(vec3(v*vec2(.8,1.)*at.w,0.))+at.xyz; n=turn(vec3(0.,0.,1.)); deep=9.-p.z; l=look; uv=v*.5+.5; uv.y=1.-uv.y; float f=9.*unit; vec2 s=p.xy*f/res*2.; gl_Position=vec4(s+mid*deep,(deep-9.5)*deep/9.5,deep); }`;
const FRAGMENT = `#version 300 es
precision highp float; in vec2 uv; in vec3 n; in float deep; flat in vec4 l; uniform sampler2D pages; uniform vec4 box; uniform vec2 res,size; out vec4 o;
void main(){ vec2 u=gl_FrontFacing?uv:vec2(1.-uv.x,uv.y); vec2 cell=vec2(mod(l.x,4.),floor(l.x/4.)); vec3 c=texture(pages,(cell+clamp(u,.004,.996))/4.).rgb; if(!gl_FrontFacing) c=mix(c,vec3(.55),.25);
  vec3 m=normalize(gl_FrontFacing?n:-n); float light=.42+.8*pow(max(dot(m,normalize(vec3(-.45,.55,.75))),0.),1.3); light*=mix(exp(-max(deep-6.8,0.)*.13),1.,l.y); light=mix(light,1.,l.y);
  c*=light*l.z; vec2 px=vec2(gl_FragCoord.x,size.y-gl_FragCoord.y)*res.y/size.y, q=max(box.xy-px,px-box.zw); float away=smoothstep(0.,110.,length(max(q,0.))); vec3 bg=vec3(.043,.051,.059); o=vec4(mix(bg,bg*.4+c,mix(.035,1.,away)),1.); }`;
const program = gl.createProgram(); for (const [type, src] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, FRAGMENT]]) { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); gl.attachShader(program, s); } gl.linkProgram(program); gl.useProgram(program);
const place = (name) => gl.getUniformLocation(program, name), COUNT = 132, data = new Float32Array(COUNT * 12);
const attach = (name, size, stride, offset, each) => { const a = gl.getAttribLocation(program, name); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, size, gl.FLOAT, false, stride, offset); gl.vertexAttribDivisor(a, each); };
gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW); attach("v", 2, 0, 0, 0);
gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, data.byteLength, gl.DYNAMIC_DRAW); attach("at", 4, 48, 0, 1); attach("q", 4, 48, 16, 1); attach("look", 4, 48, 32, 1);
gl.enable(gl.DEPTH_TEST); gl.clearColor(0.043, 0.051, 0.059, 1);
const times = (a, b) => [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]];
const about = (x, y, z, a) => { const s = Math.sin(a / 2); return [x * s, y * s, z * s, Math.cos(a / 2)]; };
const blend = (a, b, t) => { const sign = a.reduce((n, v, i) => n + v * b[i], 0) < 0 ? -1 : 1, r = a.map((v, i) => mix(v, b[i] * sign, t)), l = Math.hypot(...r); return r.map((v) => v / l); };
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647; // the same flight every time
const LEAN = 0.6, TILT = about(1, 0, 0, LEAN), R = 2.95, OUT = [[-0.83, -0.88, 3.2, 0.12], [0.83, -0.74, 3.2, -0.12]];
const cards = Array.from({ length: COUNT }, (_, i) => {
  const g = (i / COUNT) * Math.PI * 2, axis = [rnd() - 0.5, rnd() - 0.5, rnd() - 0.5], l = Math.hypot(...axis), far = 1.4 + rnd() * 4.6, h = rnd() * 6.283, p = [Math.sin(g) * R, 0, Math.cos(g) * R], c = Math.cos(LEAN), s = Math.sin(LEAN);
  return { from: [Math.cos(h) * far * 1.15, Math.sin(h) * far * 0.8, (rnd() - 0.6) * 6], axis: axis.map((v) => v / l), turn: rnd() * 6.283, pace: 0.5 + rnd() * 1.1, wait: 0.7 + ((i * 0.618) % 1) * 1.5, page: i % 5 === 2 ? 2 : i % 11 === 4 ? 3 : 4 + ((i * 7) % 12), to: [p[0], p[2] * -s + 0.75, p[2] * c - 0.6], q: times(TILT, about(0, 1, 0, g + 0.95)) };
});
cards[0].page = 0; cards[1].page = 1;
/** Every card at a moment: adrift, on its way, filed; the first two then come out to the reader. */
function put(t) {
  cards.forEach((k, i) => {
    const go = smooth((t - k.wait) / 1.7), drift = about(...k.axis, k.turn + Math.min(t, 4) * k.pace), arc = Math.sin(go * Math.PI) * 0.7; let at = k.from.map((v, j) => mix(v + (j === 1 ? Math.sin(t * 0.8 + i) * 0.12 : 0), k.to[j], go) + (j === 1 ? arc : 0)), q = blend(drift, k.q, go), size = 0.6, lit = 0;
    if (i < 2) { const out = smooth((t - 3.7 - i * 0.22) / 1.1), goal = OUT[i]; at = at.map((v, j) => mix(v, goal[j], out) + (j === 1 ? Math.sin(out * Math.PI) * 0.9 : 0)); q = blend(q, times(about(0, 1, 0, goal[3]), about(0, 0, 1, i ? -0.035 : 0.045)), out); size = mix(0.6, 0.86, out); lit = out; }
    data.set([...at, size, ...q, k.page, lit, i < 2 ? 1 : mix(1, 0.86, smooth((t - 3.7) / 1.2)), 0], i * 12);
  });
}
Promise.all([document.fonts.load('600 40px "Chivo"'), document.fonts.load('500 25px "Chivo Mono"')]).finally(() => {
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture()); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, Pages.canvas()); gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); const far = gl.getExtension("EXT_texture_filter_anisotropic"); if (far) gl.texParameterf(gl.TEXTURE_2D, far.TEXTURE_MAX_ANISOTROPY_EXT, 8);
  Play(canvas, 5.3, (t) => {
    const w = canvas.clientWidth, h = canvas.clientHeight, k = Math.min(devicePixelRatio || 1, 2), W = Math.round(w * k), H = Math.round(h * k); if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; } gl.viewport(0, 0, W, H);
    const [l, top, r, b] = quiet(hero, room); put(t); gl.bufferSubData(gl.ARRAY_BUFFER, 0, data);
    gl.uniform2f(place("res"), w, h); gl.uniform2f(place("size"), W, H); gl.uniform2f(place("mid"), (l + r) / w - 1, 1 - (top + b) / h); gl.uniform1f(place("unit"), Math.min((r - l) / 7, (b - top) / 5)); gl.uniform4f(place("box"), ...quiet(hero, words).map((v) => v));
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, COUNT);
  });
});
})();
