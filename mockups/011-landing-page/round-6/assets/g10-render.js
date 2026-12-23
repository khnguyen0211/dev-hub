// A small renderer for the model world of G-10: boxes, cylinders and balls, one sun with soft shadows, a camera that looks from above.
const Render = (() => {
const SCENE = `#version 300 es
in vec3 v; in vec3 vn; in vec4 a; in vec4 s; in vec4 c; uniform mat4 eye,sun; out vec3 n; out vec3 col; out vec3 at; out vec4 lit; out float glow; out vec3 loc; out vec3 dim;
vec3 turn(vec3 p){ float x=s.w; p=vec3(p.x,p.y*cos(x)-p.z*sin(x),p.y*sin(x)+p.z*cos(x)); float y=a.w; return vec3(p.x*cos(y)+p.z*sin(y),p.y,-p.x*sin(y)+p.z*cos(y)); }
void main(){ at=turn(v*s.xyz)+a.xyz; n=turn(vn/max(s.xyz,vec3(.001))); col=c.rgb; glow=c.a; loc=v; dim=s.xyz; lit=sun*vec4(at+normalize(n)*.03,1.); gl_Position=eye*vec4(at,1.); }`;
const PAINT = `#version 300 es
precision highp float; precision highp sampler2DShadow; in vec3 n; in vec3 col; in vec3 at; in vec4 lit; in float glow; in vec3 loc; in vec3 dim; uniform sampler2DShadow shade; uniform vec3 ground,toSun; uniform float night,plain,hush,soft; uniform vec4 box; uniform vec3 lamps[3]; out vec4 o;
// the model gives way to the plain ground where words stand
float words(){ vec2 q=max(box.xy-gl_FragCoord.xy,gl_FragCoord.xy-box.zw); return hush*(1.-smoothstep(0.,soft,length(max(q,0.)))); }
float sunlight(float r){ vec3 p=lit.xyz*.5+.5; if(p.x<0.||p.x>1.||p.y<0.||p.y>1.) return 1.; float t=0.; for(int x=-2;x<=2;x++) for(int y=-2;y<=2;y++) t+=texture(shade,vec3(p.xy+vec2(x,y)*r/2048.,p.z-.0012)); return t/25.; }
void main(){
  if(plain>.5){ float s=sunlight(2.6); vec3 g=ground*mix(mix(.76,.8,night),1.,s); for(int i=0;i<3;i++) g+=night*vec3(.34,.24,.12)*exp(-dot(at-lamps[i],at-lamps[i])*.09); o=vec4(mix(g,ground,words()),1.); return; }
  vec3 m=normalize(n); float d=max(dot(m,toSun),0.), s=sunlight(1.1); vec3 day=col*(vec3(.60,.62,.65)+vec3(.52,.49,.42)*d*s+vec3(.1,.09,.07)*max(m.y,0.));
  vec3 e=(.5-abs(loc))*dim; float edge=min(max(e.x,e.y),min(max(e.y,e.z),max(e.x,e.z))); day+=col*.16*smoothstep(.035,.0,edge)*step(plain,.5);
  vec3 dark=col*(vec3(.2,.25,.31)+vec3(.24,.32,.38)*d*s); for(int i=0;i<3;i++){ vec3 r=lamps[i]-at; float q=dot(r,r); dark+=col*vec3(1.5,1.05,.6)*(.25+.75*max(dot(m,r/sqrt(q+.01)),0.))/(1.+q*.42); } vec3 l=mix(day,dark,night); l=mix(l,col*mix(1.08,1.25,night),clamp(glow,0.,1.));
  o=vec4(mix(l,ground,words()),1.); }`;
const DEPTH = `#version 300 es
precision mediump float; void main(){}`;
const mul = (a, b) => { const o = new Float32Array(16); for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) for (let k = 0; k < 4; k++) o[i * 4 + j] += b[i * 4 + k] * a[k * 4 + j]; return o; };
const norm = (v) => { const l = Math.hypot(...v); return v.map((x) => x / l); }, cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
function look(from, to) { const z = norm(from.map((v, i) => v - to[i])), x = norm(cross([0, 1, 0], z)), y = cross(z, x); return new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -dot(x, from), -dot(y, from), -dot(z, from), 1]); }
const flat = (w, h, near, far) => new Float32Array([1 / w, 0, 0, 0, 0, 1 / h, 0, 0, 0, 0, -2 / (far - near), 0, 0, 0, -(far + near) / (far - near), 1]);
const deep = (f, aspect, near, far, sx, sy) => new Float32Array([f / aspect, 0, 0, 0, 0, f, 0, 0, -sx, -sy, (far + near) / (near - far), -1, 0, 0, (2 * far * near) / (near - far), 0]);

function solids() {
  const box = [], tube = [], ball = [];
  for (const [n, u, w] of [[[1, 0, 0], [0, 1, 0], [0, 0, 1]], [[-1, 0, 0], [0, 0, 1], [0, 1, 0]], [[0, 1, 0], [0, 0, 1], [1, 0, 0]], [[0, -1, 0], [1, 0, 0], [0, 0, 1]], [[0, 0, 1], [1, 0, 0], [0, 1, 0]], [[0, 0, -1], [0, 1, 0], [1, 0, 0]]]) for (const [i, j] of [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]]) box.push(...n.map((v, k) => (v + u[k] * i + w[k] * j) / 2), ...n);
  const N = 28; for (let i = 0; i < N; i++) { const p = [i, i + 1].map((k) => [Math.cos((k / N) * 6.28319) / 2, Math.sin((k / N) * 6.28319) / 2]), [A, B] = p, side = (q, y) => tube.push(q[0], y, q[1], q[0] * 2, 0, q[1] * 2); side(A, -0.5); side(B, 0.5); side(B, -0.5); side(A, -0.5); side(A, 0.5); side(B, 0.5); for (const y of [0.5, -0.5]) tube.push(0, y, 0, 0, y * 2, 0, B[0], y, B[1], 0, y * 2, 0, A[0], y, A[1], 0, y * 2, 0); }
  const U = 20, V = 12, on = (i, j) => { const a = (i / U) * 6.28319, b = (j / V) * 3.14159; return [Math.sin(b) * Math.cos(a), Math.cos(b), Math.sin(b) * Math.sin(a)]; }; for (let i = 0; i < U; i++) for (let j = 0; j < V; j++) for (const [x, y] of [[0, 0], [1, 1], [0, 1], [0, 0], [1, 0], [1, 1]]) { const q = on(i + x, j + y); ball.push(...q.map((v) => v / 2), ...q); }
  return [box, tube, ball];
}

return function render(canvas) {
  const gl = canvas.getContext("webgl2", { antialias: true, alpha: false, powerPreference: "high-performance" }); if (!gl) { canvas.remove(); return null; }
  const make = (fs) => { const p = gl.createProgram(); for (const [t, src] of [[gl.VERTEX_SHADER, SCENE], [gl.FRAGMENT_SHADER, fs]]) { const s = gl.createShader(t); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); gl.attachShader(p, s); } ["v", "vn", "a", "s", "c"].forEach((n, i) => gl.bindAttribLocation(p, i, n)); gl.linkProgram(p); return p; };
  const paint = make(PAINT), depth = make(DEPTH), where = (p, n) => gl.getUniformLocation(p, n), SIZE = 2048;
  const shapes = solids().map((mesh) => { const vao = gl.createVertexArray(); gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(mesh), gl.STATIC_DRAW); for (const [i, off] of [[0, 0], [1, 12]]) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 3, gl.FLOAT, false, 24, off); } const buffer = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buffer); for (let i = 0; i < 3; i++) { gl.enableVertexAttribArray(2 + i); gl.vertexAttribPointer(2 + i, 4, gl.FLOAT, false, 48, i * 16); gl.vertexAttribDivisor(2 + i, 1); } return { vao, buffer, count: mesh.length / 6 }; });
  const map = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, map); gl.texImage2D(gl.TEXTURE_2D, 0, gl.DEPTH_COMPONENT24, SIZE, SIZE, 0, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT, null); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  const frame = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, frame); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, map, 0); gl.drawBuffers([gl.NONE]); gl.enable(gl.DEPTH_TEST); gl.enable(gl.CULL_FACE);
  const toSun = norm([-0.5, 1, 0.78]), sun = mul(flat(19, 13, 1, 60), look(toSun.map((v) => v * 30), [0, 0, 0])), floor = new Float32Array([0, -0.01, 0, 0, 400, 0.01, 400, 0, 1, 1, 1, 0]);
  /** lists: one Float32Array per shape, 12 numbers a piece. view: { to, size, yaw, pitch, x, y, ground, night } with x and y as a share of the window. */
  return function draw(lists, view) {
    const k = Math.min(devicePixelRatio || 1, 2), w = Math.round(canvas.clientWidth * k), h = Math.round(canvas.clientHeight * k); if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    shapes.forEach((q, i) => { gl.bindBuffer(gl.ARRAY_BUFFER, q.buffer); gl.bufferData(gl.ARRAY_BUFFER, lists[i], gl.DYNAMIC_DRAW); });
    const all = () => shapes.forEach((q, i) => { gl.bindVertexArray(q.vao); gl.drawArraysInstanced(gl.TRIANGLES, 0, q.count, lists[i].length / 12); });
    gl.bindFramebuffer(gl.FRAMEBUFFER, frame); gl.viewport(0, 0, SIZE, SIZE); gl.clear(gl.DEPTH_BUFFER_BIT); gl.useProgram(depth); gl.uniformMatrix4fv(where(depth, "eye"), false, sun); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1.6, 3); all(); gl.disable(gl.POLYGON_OFFSET_FILL);
    const f = 5.2, far = (view.size * f) / 2, cp = Math.cos(view.pitch), from = [view.to[0] + Math.sin(view.yaw) * cp * far, view.to[1] + Math.sin(view.pitch) * far, view.to[2] + Math.cos(view.yaw) * cp * far], eye = mul(deep(f, w / h, far * 0.2, far * 4, view.x * 2, view.y * 2), look(from, view.to));
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, w, h); gl.clearColor(...view.ground, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.useProgram(paint); gl.uniformMatrix4fv(where(paint, "eye"), false, eye); gl.uniformMatrix4fv(where(paint, "sun"), false, sun); gl.uniform3f(where(paint, "ground"), ...view.ground); gl.uniform3f(where(paint, "toSun"), ...toSun); gl.uniform1f(where(paint, "night"), view.night); const [l, t, r, b] = view.box.map((v) => v * k); gl.uniform4f(where(paint, "box"), l, h - b, r, h - t); gl.uniform1f(where(paint, "hush"), view.hush); gl.uniform1f(where(paint, "soft"), 190 * k); gl.uniform3fv(where(paint, "lamps"), new Float32Array([-8.9, 2.4, -0.4, 0, 3.0, 0.6, 9.4, 2.9, -0.6]));
    gl.uniform1f(where(paint, "plain"), 0); all();
    gl.uniform1f(where(paint, "plain"), 1); gl.bindBuffer(gl.ARRAY_BUFFER, shapes[0].buffer); gl.bufferData(gl.ARRAY_BUFFER, floor, gl.DYNAMIC_DRAW); gl.bindVertexArray(shapes[0].vao); gl.drawArraysInstanced(gl.TRIANGLES, 0, shapes[0].count, 1);
  };
};
})();
