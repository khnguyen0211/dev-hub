// The ring around "It lives on your own server": light points that gather once and rest. The mouse does nothing to them.
import { clamp, ground, live, phone } from "./motion";
import { stage } from "./stage";

// a: where a point starts, b: where it rests (w = its colour, the fraction dims it), r: random numbers
const VERTEX = `#version 300 es
in vec4 a; in vec4 b; in vec4 r; uniform float t,aspect,size; out vec4 tint;
const vec3 C[4]=vec3[4](vec3(.42,.47,.5),vec3(.27,.78,.765),vec3(1.,.5,.28),vec3(.95,.95,.94));
void main(){ float d=clamp(t*1.6-r.x*.6,0.,1.); d=1.-pow(1.-d,3.); vec3 p=mix(a.xyz,b.xyz,d);
  float k=1./(1.-clamp(p.z,-2.,1.8)*.35);
  gl_Position=vec4(p.x/aspect*k,p.y*k,0.,1.); gl_PointSize=size*(.75+r.y*r.y*1.9)*k; tint=vec4(C[int(b.w)],(.34+.5*r.y)*(1.-fract(b.w))*d); }`;
const FRAGMENT = `#version 300 es
precision mediump float; in vec4 tint; out vec4 o; void main(){ float e=smoothstep(.5,.12,length(gl_PointCoord-.5)); o=vec4(tint.rgb*tint.a*e,1.); }`;
const GREY = 0, TEAL = 1, ORANGE = 2, SECONDS = 2.2, TURN = Math.PI * 2;
const rnd = Math.random;

/** x and y in units of the ring's radius, and the colour. The angles are spread evenly, so the ring has no gaps. */
function ringPoint(i: number): [number, number, number] {
  const angle = ((i * 0.6180339887) % 1) * TURN, far = i % 7 === 0;
  const r = far ? 0.86 + rnd() * 0.28 : 1 + (rnd() + rnd() + rnd() - 1.5) * 0.055;
  return [Math.cos(angle) * r, Math.sin(angle) * r, far ? GREY + 0.3 : Math.cos(angle + 0.5) < 0 ? TEAL : ORANGE];
}

export type Gathering = { draw: (time: number, dt: number) => void; reset: () => void };

/** `draw` gathers the points and then rests; `reset` lets them gather again. */
export function ring(canvas: HTMLCanvasElement): Gathering {
  const view = stage(canvas, VERTEX, FRAGMENT, 1.5);
  if (!view) return { draw() {}, reset() {} };
  const { gl, program } = view, count = phone() ? 9000 : 20000;
  const buffers = new Map<string, WebGLBuffer>();
  const fill = (name: "a" | "b" | "r", data: Float32Array<ArrayBuffer>) => {
    if (!buffers.has(name)) buffers.set(name, gl.createBuffer());
    const at = gl.getAttribLocation(program, name);
    gl.bindBuffer(gl.ARRAY_BUFFER, buffers.get(name)!);
    gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(at);
    gl.vertexAttribPointer(at, 4, gl.FLOAT, false, 0, 0);
  };
  fill("r", Float32Array.from({ length: count * 4 }, rnd));
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.ONE, gl.ONE);
  gl.clearColor(...ground(), 1);
  const points = Array.from({ length: count }, (_, i) => ringPoint(i));

  function place(w: number, h: number) {
    const aspect = w / h, unit = Math.min(w, h) * 0.43, a = new Float32Array(count * 4), b = new Float32Array(count * 4);
    points.forEach(([x, y, color], i) => {
      // one in 32 floats free, anywhere in the frame
      const at = i % 32 ? [((w / 2 + x * unit) / w * 2 - 1) * aspect, 1 - (h / 2 + y * unit) / h * 2, 0, color] : [(rnd() * 2 - 1) * aspect, rnd() * 2 - 1, 0, GREY + 0.4];
      const angle = rnd() * TURN, far = 0.5 + rnd() * 1.6;
      b.set(at, i * 4);
      a.set([at[0]! + Math.cos(angle) * far, at[1]! + Math.sin(angle) * far, rnd() * 2 - 1, 0], i * 4);
    });
    fill("a", a);
    fill("b", b);
  }

  let start: number | null = null, built = "";
  const reset = () => { start = null; canvas.style.visibility = "hidden"; };
  reset();
  return {
    reset,
    draw(time, dt) {
      const w = canvas.clientWidth, h = canvas.clientHeight;
      if (!w || !h) return;
      const resized = view.fit(dt, w, h), key = `${w} ${h}`;
      if (start !== null && time > start + SECONDS + 0.3 && !resized && key === built) return; // gathered: nothing is drawn any more
      if (key !== built) { built = key; place(w, h); }
      start ??= time;
      view.set("t", live ? clamp((time - start) / SECONDS) : 1);
      view.set("aspect", w / h);
      view.set("size", (phone() ? 1.9 : 2.2) * view.ratio() * clamp(h / 900, 0.8, 1.5));
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.drawArrays(gl.POINTS, 0, count);
      canvas.style.visibility = "visible";
    },
  };
}
