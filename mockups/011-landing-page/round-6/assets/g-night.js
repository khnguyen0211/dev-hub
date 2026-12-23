// The opening of G-8: one night. The test lab on the left shore fails a test, the log crosses the water, the sun rises where the developer works.
(() => {
const { stage, clamp, smooth, mix, SCREEN } = Motion, hero = document.querySelector(".hero"), canvas = hero.querySelector("canvas"), now = document.querySelector(".hour"), words = hero.querySelector(".words"), foot = hero.querySelector(".hours");
const NIGHT = `#version 300 es
precision highp float; out vec4 o; uniform vec2 res; uniform vec4 box,low; uniform float hour,cell,sent,sea,big,run,rise;
float bayer2(vec2 a){ a=floor(a); return fract(a.x/2.+a.y*a.y*.75); } float bayer(vec2 a){ return (bayer2(.25*a)*.25+bayer2(.5*a))*.25+bayer2(a); }
float hash(vec2 p){ vec3 q=fract(p.xyx*vec3(.1031,.1030,.0973)); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float noise(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y); }
float fbm(vec2 p){ return noise(p)*.55+noise(p*2.1+7.)*.28+noise(p*4.3+3.)*.17; }
const vec3 ORANGE=vec3(1.,.47,.2), TEAL=vec3(.2,.8,.75);
float asp; float dusk(){ return smoothstep(23.2,21.4,hour); } float dawn(){ return smoothstep(29.6,32.3,hour); }
vec2 sun(){ return vec2(asp*.5-.5*big,sea-.2+rise*dawn()); }
// a block of windows: x and y of its foot, its size, the share of lit windows, the colour of the light
void block(vec2 p,vec4 b,float share,vec3 light,float key,inout vec3 c){
  vec2 q=p-b.xy; if(q.x<0.||q.x>b.z||q.y<0.||q.y>b.w) return; c=vec3(.016,.024,.028)+TEAL*.03*dawn();
  vec2 g=vec2(.0125,.019)*big, i=floor(q/g), f=fract(q/g); if(q.y>b.w-g.y*.7||q.x<g.x*.4||q.x>b.z-g.x*.4) return;
  float w=step(.28,f.x)*step(.34,f.y), h=hash(i+b.xy*31.); c+=w*light*step(h,share)*(.35+.5*hash(i*1.7+b.x)); c+=w*light*key*step(abs(i.x-floor(b.z/g.x*.5)),1.5)*step(abs(i.y-floor(b.w/g.y*.62)),.5)*1.3;
}
vec3 scene(vec2 p,float wet){
  vec2 s=sun(); float ds=length(p-s), night=1.-max(dusk(),dawn()), up=clamp((p.y-sea)/(1.-sea),0.,1.);
  vec2 e=vec2(-asp*.5+.3*big,sea+.01); float de=length((p-e)*vec2(.62,1.5));
  float haze=fbm(vec2(p.x*2.1+run*.05,p.y*8.));
  vec3 c=vec3(.03,.04,.052)+vec3(.02,.045,.06)*(1.-up)*night;
  c+=ORANGE*dusk()*(exp(-de*2.6)*1.15+exp(-de*.95)*.42)*(.55+.8*haze);
  c+=TEAL*dawn()*(exp(-ds*3.)*.62+exp(-ds*1.15)*.27)*(.55+.8*haze);
  vec3 air=c; float disc=smoothstep(.165*big,.155*big,ds)*dawn(); c=mix(c,vec3(.5,.93,.84)*(.62+.3*smoothstep(-.16,.16,(p.y-s.y)/big)),disc);
  vec2 g=floor(p*150.); float star=step(.9972,hash(g))*(1.-wet)*up; c+=star*(.25+.55*hash(g+3.))*(1.-.75*max(dusk(),dawn()))*(.75+.25*sin(run*3.+g.x));
  float far=sea+.055+.17*big*fbm(vec2(p.x*1.7+4.,1.))*smoothstep(-.1,.9,abs(p.x)/asp*2.+.25); if(p.y<far) c=mix(vec3(.03,.05,.06),air,.38)+TEAL*dawn()*.05;
  float near=sea+.10*big*fbm(vec2(p.x*3.1+11.,2.))*smoothstep(.02,.5,abs(p.x)/asp-.02); if(p.y<near) c=vec3(.02,.032,.038)+TEAL*dawn()*.035+ORANGE*dusk()*.02*step(p.x,0.);
  float L=-asp*.5, R=asp*.5, lab=smoothstep(33.,21.,hour)*.35+.12, home=.10+.12*dusk();
  block(p,vec4(L+.10*big,sea,.15*big,.085*big),lab,ORANGE,1.,c); block(p,vec4(L+.27*big,sea,.09*big,.15*big),lab*.8,ORANGE,0.,c); block(p,vec4(L+.38*big,sea,.2*big,.055*big),lab,ORANGE,0.,c);
  float woke=smoothstep(31.4,32.2,hour); block(p,vec4(R-.86*big,sea,.11*big,.13*big),home,vec3(.75,.95,.92),0.,c); block(p,vec4(R-.71*big,sea,.095*big,.3*big),home,vec3(.75,.95,.92),0.,c); block(p,vec4(R-.3*big,sea,.12*big,.24*big),home+.1*woke,vec3(.75,.95,.92),woke,c); block(p,vec4(R-.16*big,sea,.2*big,.12*big),home,vec3(.75,.95,.92),0.,c);
  // the wire over the water: it lights up as the log travels along it
  vec2 A=vec2(L+.315*big,sea+.15*big), B=vec2(R-.6625*big,sea+.3*big); if(abs(p.x-A.x)<.0022&&p.y>A.y&&p.y<A.y+.05*big) c=vec3(.12); if(abs(p.x-B.x)<.0022&&p.y>B.y&&p.y<B.y+.04*big) c=vec3(.12);
  float k=(p.x-A.x)/(B.x-A.x), y=mix(A.y+.05*big,B.y+.04*big,k)-.13*big*4.*k*(1.-k); if(k>0.&&k<1.){ float on=step(k,sent), head=exp(-abs(k-sent)*42.)*step(sent,.999)*step(.001,sent), bead=step(.45,fract(p.x*46./big)); vec3 hue=mix(ORANGE,TEAL,k); c+=hue*step(abs(p.y-y),.0032)*(on*bead*.95+.10); c+=hue*head*exp(-abs(p.y-y)*38.)*1.5; }
  return c;
}
void main(){
  vec2 px=floor(gl_FragCoord.xy/cell), p=px*cell/res.y; asp=res.x/res.y; p.x-=asp*.5; vec3 c;
  if(p.y>sea) c=scene(p,0.); else { float d=(sea-p.y)/sea, w=(noise(vec2(p.x*5.,p.y*150.-run*1.3))-.5)*(.012+.07*d); c=scene(vec2(p.x+w,sea+(sea-p.y)*1.55),1.)*(.78-.42*d); c+=(TEAL*dawn()+ORANGE*dusk()*.6)*.05*step(.72,noise(vec2(p.x*9.,p.y*210.-run))); }
  vec2 at=vec2(gl_FragCoord.x,res.y-gl_FragCoord.y), q=max(box.xy-at,at-box.zw), l=max(low.xy-at,at-low.zw);
  c=mix(vec3(.036,.044,.052),c,.16+.84*smoothstep(-.02*res.y,.62*res.y,length(max(q,0.)*vec2(1.,q.y>0.&&at.y>box.w?5.:1.)))); c*=.3+.7*smoothstep(0.,.05*res.y,length(max(l,0.)));
  float n=9.; c=floor(pow(max(c,0.),vec3(.8))*n+bayer(px))/n; o=vec4(pow(c,vec3(1.25))*.97+vec3(.02,.026,.03),1.);
}`;
const view = stage(canvas, SCREEN, NIGHT, 1.25); if (!view) return; const { gl } = view, two = (n) => String(n).padStart(2, "0"), LENGTH = 7.2;
Play(canvas, LENGTH, (t, dt) => {
  const w = canvas.clientWidth, h = canvas.clientHeight, phone = w < 860; view.fit(dt, w, h); const k = view.ratio;
  // 21:40 stands still for a moment, the log leaves at 21:48, then the night goes by
  const hour = t < 1.2 ? 21.667 : mix(21.667, 32.334, smooth((t - 1.2) / (LENGTH - 1.6)));
  if (now) now.textContent = `${two(Math.floor(hour) % 24)}:${two(Math.floor((hour % 1) * 60 + 0.01))}`;
  const box = quiet(hero, words), low = quiet(hero, foot);
  view.set("res", canvas.width, canvas.height); view.set("box", ...box.map((v) => v * k)); view.set("low", ...low.map((v) => v * k)); view.set("cell", Math.max(2, Math.round((phone ? 2 : 2.6) * k))); view.set("hour", hour); view.set("sent", smooth((t - 1.4) / 2.6)); view.set("run", t); view.set("sea", clamp((h - low[1]) / h + 0.035, 0.12, 0.5)); view.set("rise", phone ? 0.33 : 0.45); view.set("big", phone ? 0.36 : Math.min(1, (w / h) / 1.9));
  gl.drawArrays(gl.TRIANGLES, 0, 3);
});
})();
