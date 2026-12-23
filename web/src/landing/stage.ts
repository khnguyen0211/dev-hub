// A WebGL2 canvas for one shader program. Whatever goes wrong with WebGL, the canvas goes and the page stays readable.

/** The vertex shader of a scene that fills its canvas: one triangle over all of it. */
export const SCREEN = `#version 300 es
void main(){ vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2); gl_Position=vec4(p*2.-1.,0.,1.); }`;

/** An ordered dither pattern, shared by the skies. */
export const BAYER = `
float bayer2(vec2 a){ a=floor(a); return fract(a.x/2.+a.y*a.y*.75); }
float bayer(vec2 a){ return (bayer2(.25*a)*.25+bayer2(.5*a))*.25+bayer2(a); }`;

export type Stage = {
  gl: WebGL2RenderingContext;
  program: WebGLProgram;
  ratio: () => number;
  set: (name: string, ...v: number[]) => void;
  /** Gives the canvas its size in pixels, fewer of them when frames get slow; true when the size changed. */
  fit: (dt: number, width: number, height: number) => boolean;
};

function build(gl: WebGL2RenderingContext, vertex: string, fragment: string): WebGLProgram | null {
  const program = gl.createProgram();
  for (const [type, source] of [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]] as const) {
    const shader = gl.createShader(type);
    if (!shader) return null;
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) return null;
    gl.attachShader(program, shader);
  }
  gl.linkProgram(program);
  return gl.getProgramParameter(program, gl.LINK_STATUS) ? program : null;
}

/** Null without WebGL2, or when the driver refuses the shader: the canvas is then removed. */
export function stage(canvas: HTMLCanvasElement, vertex: string, fragment: string, density: number): Stage | null {
  const gl = canvas.getContext("webgl2", { antialias: false, alpha: false, powerPreference: "high-performance" });
  const program = gl && build(gl, vertex, fragment);
  if (!gl || !program) { canvas.remove(); return null; }
  gl.useProgram(program);
  canvas.addEventListener("webglcontextlost", () => canvas.remove()); // the system took the graphics card back
  const places = new Map<string, WebGLUniformLocation | null>();
  let ratio = Math.min(devicePixelRatio || 1, density), slow = 0, seen = 0;
  return {
    gl, program, ratio: () => ratio,
    set(name, ...v) {
      if (!places.has(name)) places.set(name, gl.getUniformLocation(program, name));
      const at = places.get(name) ?? null;
      if (v.length === 1) gl.uniform1fv(at, v);
      else if (v.length === 2) gl.uniform2fv(at, v);
      else if (v.length === 3) gl.uniform3fv(at, v);
      else gl.uniform4fv(at, v);
    },
    fit(dt, width, height) {
      if (seen++ > 30) slow = dt > 0.03 ? slow + 1 : Math.max(0, slow - 1);
      if (slow > 25 && ratio > 0.6) { ratio *= 0.75; slow = 0; }
      const w = Math.round(width * ratio), h = Math.round(height * ratio);
      if (canvas.width === w && canvas.height === h) return false;
      canvas.width = w;
      canvas.height = h;
      gl.viewport(0, 0, w, h);
      return true;
    },
  };
}
