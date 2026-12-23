// The sky behind the clock and behind the end of the page: a sun over water whose colour and height follow the hour.
import { ground, mix, phone, smooth } from "./motion";
import { BAYER, SCREEN, stage } from "./stage";

const SKY = `#version 300 es
precision highp float; out vec4 o;
uniform vec2 res,sun; uniform vec3 tint,ground; uniform float time,cell,power;
${BAYER}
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
  vec3 c=ground+tint*lit*.52;
  float star=step(.9988,hash(px))*(1.-water)*clamp(1.-level*3.,0.,1.); c+=star*(.35+.3*sin(time*1.4+px.x));
  o=vec4(c,1.);
}`;

type Hour = { minute: number; tint: [number, number, number]; sun: [number, number]; power: number };
/** Minute of the story, the colour, where the sun stands (from the left, from the bottom), how strong it is. */
const DAY: Hour[] = [
  { minute: 550, tint: [0.2, 0.74, 0.72], sun: [0.8, 0.5], power: 0.95 },
  { minute: 845, tint: [0.42, 0.78, 0.74], sun: [0.62, 0.76], power: 0.8 },
  { minute: 1140, tint: [0.95, 0.6, 0.32], sun: [0.72, 0.42], power: 1 },
  { minute: 1300, tint: [1, 0.46, 0.2], sun: [0.8, 0.31], power: 1 },
  { minute: 1308, tint: [0.98, 0.38, 0.2], sun: [0.82, 0.25], power: 0.95 },
  { minute: 1620, tint: [0.3, 0.42, 0.5], sun: [0.5, -0.1], power: 0.5 },
  { minute: 1940, tint: [0.24, 0.78, 0.74], sun: [0.24, 0.36], power: 1 },
  { minute: 2060, tint: [0.4, 0.84, 0.76], sun: [0.5, 0.56], power: 1 },
];

export function skyAt(minute: number): Omit<Hour, "minute"> {
  const next = Math.max(1, DAY.findIndex((h, i) => i === DAY.length - 1 || h.minute >= minute));
  const a = DAY[next - 1]!, b = DAY[next]!, t = smooth((minute - a.minute) / (b.minute - a.minute));
  return {
    tint: [mix(a.tint[0], b.tint[0], t), mix(a.tint[1], b.tint[1], t), mix(a.tint[2], b.tint[2], t)],
    sun: [mix(a.sun[0], b.sun[0], t), mix(a.sun[1], b.sun[1], t)],
    power: mix(a.power, b.power, t),
  };
}

/** Draws the sky of `minute` on the canvas, and only when the hour, the drift of the haze or the size changed. */
export function painter(canvas: HTMLCanvasElement): (minute: number, drift: number) => void {
  const view = stage(canvas, SCREEN, SKY, 1);
  if (!view) return () => {};
  const { gl } = view;
  canvas.style.visibility = "hidden";
  view.set("ground", ...ground());
  let last = "";
  return (minute, drift) => {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w) return;
    const resized = view.fit(0, w, h), key = `${minute.toFixed(2)} ${drift.toFixed(3)}`;
    if (key === last && !resized) return;
    last = key;
    const { tint, sun, power } = skyAt(minute);
    view.set("res", gl.drawingBufferWidth, gl.drawingBufferHeight);
    view.set("cell", phone() ? 2 : 3);
    view.set("time", drift);
    view.set("tint", ...tint);
    view.set("sun", ...sun);
    view.set("power", power);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    canvas.style.visibility = "visible";
  };
}
