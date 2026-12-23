// The opening of G-7: the reader stands inside a drum of log lines. It spins past, slows down and stops at the one line that matters.
(() => {
const { stage, clamp, smooth, mix, SCREEN } = Motion, hero = document.querySelector(".hero"), canvas = hero.querySelector("canvas"), say = hero.querySelector(".say"), ROWS = 150, LINES = 64;
const DRUM = `#version 300 es
precision highp float; out vec4 o; uniform vec2 res; uniform vec4 box,logo; uniform float unit,spin,open,speed,hotx,hotw,tilt; uniform sampler2D logs,hot;
const float ROW=6.2831853/${ROWS}.;
float hash(float n){ vec2 p=fract(vec2(n*.1031,n*.1377)+.37); p+=dot(p,p.yx+33.33); return fract((p.x+p.y)*p.y*17.3); }
void main(){
  vec2 px=vec2(gl_FragCoord.x,res.y-gl_FragCoord.y), p=(gl_FragCoord.xy-.5*res)/unit;
  vec3 d=normalize(vec3(p,-1.05)); float c=cos(tilt), s=sin(tilt); d=vec3(c*d.x+s*d.z,d.y,-s*d.x+c*d.z);
  float t=1./length(d.yz), a=atan(d.y,-d.z), x=t*d.x, r=(.2-a)/ROW, H=2.1*open, side=sign(r);
  float inside=step(abs(r),H), row=(abs(r)-H)*side+spin; vec2 uv=vec2(x/(ROW*64.),row/${LINES}.), gx=dFdx(uv), gy=dFdy(uv);
  float id=floor(row), line=floor(hash(id)*${LINES}.), f=fract(row);
  float ink=textureGrad(logs,vec2(uv.x+hash(id+7.)*3.,(line+f)/${LINES}.),gx*(1.+speed*.3),gy*(1.+speed*5.)).r*(1.+speed*1.6);
  float k=hash(id+3.); vec3 tint=k<.07?vec3(.27,.78,.765):k>.93?vec3(1.,.5,.28):vec3(.62,.68,.71);
  float fog=exp(-max(0.,t-1.)*1.15)*smoothstep(1.55,.35,abs(a)), beam=exp(-r*r*.0065);
  float lit=(.2+.55*beam)*fog*mix(1.,.72,open)+.5*speed*fog*.3;
  vec2 q=max(box.xy-px,px-box.zw); float away=length(max(q,0.)); lit*=mix(.05,1.,smoothstep(0.,150.*res.y/900.,away)); lit*=mix(.06,1.,smoothstep(.0,.09*res.y,length(max(max(logo.xy-px,px-logo.zw),0.))));
  vec3 col=vec3(.043,.051,.059)+tint*ink*lit;
  vec2 hu=vec2((x-hotx)/hotw,r/(2.*2.1)+.5); vec4 h=texture(hot,hu); float on=inside*smoothstep(.35,1.,open);
  float edge=exp(-pow((abs(r)-H)*2.6,2.))*open*exp(-max(0.,t-1.)*.8); vec3 rim=r<0.?vec3(1.,.5,.28):vec3(.27,.78,.765);
  col=mix(col,vec3(.043,.051,.059),inside*open); if(hu.x>0.&&hu.x<1.) col+=h.rgb*on; col+=rim*edge*.95+rim*exp(-abs(abs(r)-H)*.55)*.09*open*(1.-inside);
  o=vec4(col,1.);
}`;
const view = stage(canvas, SCREEN, DRUM); if (!view) return; const { gl } = view, far = gl.getExtension("EXT_texture_filter_anisotropic");
const pick = (list) => list[Math.floor(Math.random() * list.length)], num = (n) => Math.floor(Math.random() * n), two = (n) => String(n).padStart(2, "0");
const SAY = ["INFO  updater    fetching package 1.4.2-rc4", "DEBUG door-1     heartbeat ok, latency 12 ms", "INFO  controller restarting for update", "DEBUG bus        queue depth 3, oldest 41 ms", "INFO  door-2     lock state closed, battery 88 %", "DEBUG store      wrote 214 records in 9 ms", "INFO  updater    verifying signature of package", "DEBUG net        reconnect attempt 1 of 5", "INFO  sensor-4   temperature 21.6, humidity 41", "DEBUG door-3     heartbeat ok, latency 17 ms", "INFO  scheduler  next check in 30 s", "DEBUG updater    block 118 of 240 written", "INFO  session    operator signed in from panel 2", "DEBUG cache      hit ratio 0.93, evicted 12"];
/** Text painted once and used as the skin of the drum. */
function skin(unitNo, w, h, paint) { const c = document.createElement("canvas"); c.width = w; c.height = h; const g = c.getContext("2d"); g.fillStyle = "#000"; g.fillRect(0, 0, w, h); paint(g); gl.activeTexture(gl.TEXTURE0 + unitNo); gl.bindTexture(gl.TEXTURE_2D, gl.createTexture()); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, c); gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); if (far) gl.texParameterf(gl.TEXTURE_2D, far.TEXTURE_MAX_ANISOTROPY_EXT, 8); }
const small = innerWidth < 860, HOT = small ? [["LOG", " back after 3.1 s"], ["NOTE", "it waits only 2 s"]] : [["LOG", " controller back after 3.1 s"], ["NOTE", "the updater waits only 2 s"]];
document.fonts.load('500 24px "Chivo Mono"').finally(() => {
  skin(0, 2048, LINES * 32, (g) => { g.font = '500 23px "Chivo Mono", monospace'; g.fillStyle = "#fff"; g.textBaseline = "middle"; for (let i = 0; i < LINES; i++) { let x = 0; while (x < 1500) { const s = `21:${two(num(60))}:${two(num(60))}.${num(900) + 100}  ${pick(SAY)}`; g.fillText(s, x, i * 32 + 17); x += g.measureText(s).width + 60 + num(240); } } });
  skin(1, 2048, 168, (g) => { g.textBaseline = "middle"; HOT.forEach(([tag, text], i) => { g.font = `600 ${small ? 42 : 50}px "Chivo Mono", monospace`; g.fillStyle = i ? "#45C7C3" : "#FF8048"; g.fillText(tag, 0, 46 + i * 78); g.fillStyle = "#F1F2F0"; g.fillText(text, g.measureText(tag + " ").width, 46 + i * 78); }); });
  Play(canvas, 4.6, (t, dt) => {
    const w = canvas.clientWidth, h = canvas.clientHeight; view.fit(dt, w, h); const k = view.ratio, tilt = small ? 0.12 : 0.3, unit = small ? h * 0.62 : Math.max(h, w * 0.5), u = clamp(t / 3.3), left = (1 - u) ** 4;
    // where the left edge of the text meets the drum: the lines that matter start exactly there
    const pad = parseFloat(getComputedStyle(say).paddingLeft), px = (pad - w / 2) / unit, c = Math.cos(tilt), s = Math.sin(tilt), dx = c * px - s * 1.05, dz = -s * px - c * 1.05, high = Math.tan(0.2) * -dz;
    const x0 = dx / Math.hypot(high, dz), row = (Math.PI * 2) / ROWS;
    gl.uniform1i(gl.getUniformLocation(view.program, "logs"), 0); gl.uniform1i(gl.getUniformLocation(view.program, "hot"), 1);
    view.set("res", canvas.width, canvas.height); view.set("unit", unit * k); view.set("box", ...quiet(hero, hero.querySelector(".words")).map((v) => v * k)); view.set("logo", ...quiet(hero, document.querySelector(".lockup")).map((v) => v * k)); view.set("spin", 1000 + 420 * left + 0.0001); view.set("speed", clamp((1 - u) ** 3 * 1.1)); view.set("open", smooth((t - 3) / 0.9)); view.set("tilt", tilt); view.set("hotx", x0); view.set("hotw", (row * 4.2 * 2048) / 168);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  });
});
})();
