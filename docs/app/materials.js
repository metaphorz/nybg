import * as THREE from '../lib/three.min.js';
import { COMMON, SHADOW } from './glsl.js';
const v3 = (...a) => new THREE.Vector3(...a);
export const U = { // shared by every material
  uSkyDeep: { value: v3(1, 1, 1) }, uWash: { value: 1 }, // whitewash on the roof glass: 1 in summer, 0 from autumn to spring
  uSunDir: { value: v3(0, 0, 1) }, uSunE: { value: v3() }, uLampE: { value: v3() }, uHaze: { value: v3() }, uCloud: { value: v3() }, uEye: { value: v3() }, uHazeLen: { value: 1e3 }, uTime: { value: 0 }, uCloudCov: { value: .475 }, uStars: { value: 0 }, uSkyAz: { value: 0 },
  uSH: { value: Array.from({ length: 9 }, () => v3()) }, uSkyTex: { value: null }, uSh0: { value: null }, uSh1: { value: null }, uShM0: { value: new THREE.Matrix4() }, uShM1: { value: new THREE.Matrix4() }, uShTexel0: { value: 1 / 4096 }, uShTaps: { value: 4 }, uShSoft: { value: 1 },
};
const mat = (vs, fs, u = {}, o = {}) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: COMMON + vs, fragmentShader: COMMON + SHADOW + 'layout(location=0) out vec4 o_;\n' + fs, uniforms: { ...U, ...u }, side: THREE.DoubleSide, ...o });

// ---------------------------------------------------------------- the building and all hard surfaces
const VS_B = /* glsl */`uniform vec3 uC,uS; in vec4 col; out vec3 vW,vN; out vec3 vB; out vec2 vUv;
void main(){ vW=position*uS+uC; vN=octDecode(normal.xy); vB=vec3(col.xy,col.z*col.z*40.); vUv=uv*65535./64.; gl_Position=projectionMatrix*viewMatrix*vec4(vW,1.); }`;
const ALB = {
  white: `vec3 a=vec3(.80,.82,.81)*(.955+.045*vn3(vW*3.));`,
  stone: `vec3 a=vec3(.50,.44,.37)*mix(.72,1.06,fbm3(vW*3.)); { vec2 q=vec2(abs(n.x)>abs(n.y)?vW.y:vW.x,vW.z); vec2 b=vec2(q.x/.72+.5*mod(floor(q.y/.31),2.),q.y/.31); vec2 f=abs(fract(b)-.5); float m=smoothstep(.485,.5,f.x)+smoothstep(.465,.5,f.y); if(abs(n.z)<.5) a*=mix(1.,.72,min(m,1.))*(.92+.16*h21(floor(b))); }`,
  limestone: `vec3 a=vec3(.66,.62,.56)*mix(.80,1.05,fbm3(vW*3.)); { vec2 q=vec2(abs(n.x)>abs(n.y)?vW.y:vW.x,vW.z); vec2 b=vec2(q.x/1.1+.5*mod(floor(q.y/.42),2.),q.y/.42); vec2 f=abs(fract(b)-.5); float m=smoothstep(.49,.5,f.x)+smoothstep(.475,.5,f.y); if(abs(n.z)<.5) a*=mix(1.,.84,min(m,1.)); }`,
  gravel: `vec3 a=vec3(.47,.41,.34)*mix(.80,1.06,fbm(vW.xy*7.));`,
  stone_cap: `vec3 a=vec3(.62,.57,.51)*mix(.86,1.05,fbm3(vW*6.));`,
  granite: `vec3 a=vec3(.56,.47,.41)*mix(.76,1.08,vn3(vW*34.)*.6+vn3(vW*9.)*.4);`,
  iron: `vec3 a=vec3(.13,.14,.14);`,
  terracotta: `vec3 a=vec3(.45,.17,.085)*mix(.75,1.08,fbm3(vW*4.));`,
  soil: `vec3 a=vec3(.045,.032,.024)*mix(.6,1.5,fbm3(vW*5.));`,
  floor: `vec3 a=vec3(.33,.30,.27)*mix(.85,1.05,fbm3(vW*3.));`,
  paving: `vec2 q=mat2(.707,-.707,.707,.707)*vW.xy; float rw=floor(q.y/.2); vec2 b=vec2(q.x/.4+.5*mod(rw,2.),q.y/.2); vec2 e=abs(fract(b)-.5)*vec2(.4,.2); vec2 fw=fwidth(q); float lod=clamp(1.-max(fw.x,fw.y)*14.,0.,1.); float mo=max(smoothstep(.2-.008,.2,e.x),smoothstep(.1-.008,.1,e.y))*lod; vec3 a=mix(vec3(.25,.238,.235),vec3(.20,.195,.20),h21(floor(b))*lod+.5*(1.-lod)); a=mix(a,mix(vec3(.12),vec3(.42,.40,.38),fbm(vW.xy*9.)),.30); a=mix(a,vec3(.09),mo*.8);`,
  lawn: `float f=.3*fbm(vW.xy*.16+3.)+.5*fbm(vW.xy*14.)+.12; vec3 a=mix(mix(vec3(.062,.122,.018),vec3(.088,.166,.025),smoothstep(.30,.52,f)),vec3(.122,.208,.037),smoothstep(.52,.72,f)); a*=.93;`,
};
export function hard(name, box) {
  const wht = name === 'white', fs = /* glsl */`in vec3 vW,vN,vB; in vec2 vUv;
void main(){ vec3 B=clamp(vB,vec3(0.),vec3(1.,1.,40.)); vec3 n=normalize(vN), v=normalize(uEye-vW); ${ALB[name]}
  float al_=dot(a,vec3(.33)), ao=max(B.x,.12); ao/=1.-al_*(1.-ao); float s0=shadowAt(vW,n), sh=s0*mix(1.,mix(.26,.08,uWash),B.y); vec3 E=irr(n)*ao*mix(1.,mix(.60,.5,uWash),B.y)+uSunE*max(uSunDir.z,0.)*B.y*ao*.075+uSunE*max(dot(n,uSunDir),0.)*sh+uLampE*B.z; ${name === 'lawn' ? '' : 'E+=(uSunE*max(uSunDir.z,0.)*.07*sh+irr(vec3(0,0,1))*.05)*max(-n.z*.5+.5,0.)*ao;'}
  vec3 c=a*E/PI; ${wht || name === 'granite' ? 'float F=.03+.45*pow(clamp(1.-max(dot(n,v),0.),0.,1.),5.); c+=envRefl(reflect(-v,n))*F*ao*.5;' : ''}
  o_=vec4(${name === 'lawn' ? 'hazed(c,vW)' : 'c'},1.); }`;
  return mat(VS_B, fs, { uC: { value: v3(...box.slice(0, 3)) }, uS: { value: v3(...box.slice(3)) } });
}
export function glassRoof(name, box) {
  const [clear, body] = { roof_glass: [.035, '.84,.92,.92'], dome_glass: [.03, '.87,.93,.93'], frost_glass: [.07, '.80,.92,.88'] }[name];
  return mat(VS_B, /* glsl */`in vec3 vW,vN,vB; in vec2 vUv; uniform float uInside;
void main(){ vec3 g=normalize(vN), v=normalize(uEye-vW); ${name === 'frost_glass' ? 'if(dot(g,v)<0.) g=-g;' : 'if(g.z<0.) g=-g;'} vec3 n=dot(g,v)<0.?-g:g; vec2 fw=fwidth(vUv), cell=floor(vUv); float det=clamp(1.3-max(fw.x,fw.y)*1.4,0.,1.);
  float r=mix(.5,h21(cell+.5),det), st=fbm(vUv*vec2(1.3,.35)), lap=(1.-smoothstep(.05,.05+fw.y+.02,fract(vUv.y)))*det; float fine=fbm(vUv*vec2(5.5,.22)+cell.x*3.7)*det+.47*(1.-det), k=.44+.22*r+.52*st+.42*fine-.24*lap; vec3 c=min(mix(vec3(${body}),vec3(.88,.93,.94),h21(cell+9.)*det)*k,vec3(.95));
  float nl=dot(g,uSunDir); float out_=dot(g,v)>0.?1.:0.; float sh=shadowAt(vW,g*sign(nl+1e-4)); vec3 S=uSunE*sh; // lit from outside; from within only what the house lets through
  vec3 Eo=irr(g)+S*max(nl,0.), Ei=(irr(vec3(0,0,1))*.16+uSunE*max(uSunDir.z,0.)*.05)*${name === 'frost_glass' ? '5.' : '1.'}+S*max(-nl,0.)*.12; vec3 E=mix(.60*Ei+.22*Eo,.52*Eo+.30*Ei,out_)+uLampE*max(vB.z,0.)*.42;
  vec3 cc=c*E/PI${name === 'frost_glass' ? '*1.6' : ''}; float wash=${name === 'frost_glass' ? 'mix(.42,1.,uWash)' : 'uWash'}; float al=mix(.05+.16*st*st+.05*r,1.-${clear.toFixed(3)}*(.4+1.2*r),wash*wash*(3.-2.*wash)); float F=.04+.96*pow(clamp(1.-abs(dot(n,v)),0.,1.),5.); F=min(F,.75); vec3 rf=envRefl(reflect(-v,n))*mix(.45,1.,out_); vec3 hv=normalize(v+uSunDir); float sp=pow(max(dot(n,hv),0.),220.)*out_*sh; rf+=uSunE*sp*2.2;
  o_=vec4(cc*al*(1.-F)+rf*F,1.-(1.-al)*(1.-F)*mix(.38,1.,wash)); }`, { uC: { value: v3(...box.slice(0, 3)) }, uS: { value: v3(...box.slice(3)) } }, { transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, depthWrite: true });
}
export function glassClear(box) {
  return mat(VS_B, /* glsl */`in vec3 vW,vN,vB; in vec2 vUv; void main(){ vec3 n=normalize(vN), v=normalize(uEye-vW); if(dot(n,v)<0.) n=-n; float F=.08+.92*pow(clamp(1.-dot(n,v),0.,1.),5.); vec3 r=envRefl(normalize(reflect(-v,n)+.006*(vec3(vn3(vW*.9),vn3(vW*.9+9.),vn3(vW*.9+5.))-.5))); o_=vec4(r*F*.9,clamp(F+.20,0.,1.)); }`,
    { uC: { value: v3(...box.slice(0, 3)) }, uS: { value: v3(...box.slice(3)) } }, { transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, depthWrite: false });
}
export function water(box, R) {
  return mat(VS_B, /* glsl */`in vec3 vW,vN,vB; in vec2 vUv; uniform sampler2D uRefl; uniform mat4 uReflM; uniform float uReflOn;
void main(){ vec3 v=normalize(uEye-vW); vec2 p=vW.xy*1.1; float t=uTime*.16; vec2 g=vec2(vn(p+t)-vn(p+vec2(.35,0)+t),vn(p*1.1-t)-vn(p*1.1+vec2(0,.35)-t))*.022*smoothstep(90.,8.,distance(vW,uEye)); vec3 n=normalize(vec3(g,1.)); float F=.03+.97*pow(clamp(1.-max(dot(n,v),0.),0.,1.),5.);
  vec3 r; if(uReflOn>.5){ vec4 q=uReflM*vec4(vW,1.); vec2 s=q.xy/q.w+g*vec2(.55,1.1); r=texture(uRefl,clamp(s,.002,.998)).rgb; } else r=envRefl(reflect(-v,n)); vec3 hv=normalize(v+uSunDir); float sh=shadowAt(vW,vec3(0,0,1)); r+=uSunE*pow(max(dot(n,hv),0.),900.)*sh*8.;
  vec3 E=irr(vec3(0,0,1))+uSunE*max(uSunDir.z,0.)*sh; o_=vec4(vec3(.006,.012,.012)*E/PI*(1.-F)+r*min(F*1.25,1.),1.); }`, { ...R, uC: { value: v3(...box.slice(0, 3)) }, uS: { value: v3(...box.slice(3)) } });
}

// ---------------------------------------------------------------- plants: lit per vertex, shadowed per pixel, so millions stay cheap
const PAL = { // dark, light, translucency
  leaf: ['.016,.045,.008', '.115,.225,.034', .35], leaf2: ['.024,.062,.010', '.165,.275,.042', .35], needle: ['.010,.028,.015', '.055,.115,.050', .15], hedge: ['.018,.050,.008', '.115,.235,.028', .35], tropic: ['.022,.075,.012', '.145,.33,.050', .4], pad: ['.055,.135,.022', '.23,.40,.060', .25], lotus: ['.045,.125,.035', '.18,.36,.090', .35], reed: ['.030,.085,.013', '.17,.32,.045', .35], purple: ['.035,.008,.025', '.16,.035,.10', .3], agave: ['.05,.09,.06', '.25,.36,.24', .15], cactus: ['.030,.075,.030', '.21,.36,.15', .04], trunk: ['.10,.095,.085', '.30,.285,.26', 0, 1],
  petal_white: ['.85,.83,.60', '.92,.92,.88', .4, 1], petal_pink: ['.90,.74,.70', '.80,.17,.34', .4, 1], petal_yellow: ['.85,.55,.05', '.95,.75,.12', .4, 1], petal_red: ['.6,.05,.08', '.8,.1,.14', .4, 1], stamen: ['.85,.55,.05', '.85,.55,.05', .1, 1], bark: ['.050,.037,.028', '.105,.079,.058', 0, 1] };
const PLANT = /* glsl */`uniform vec3 uC,uS; uniform float uKs,uSway; in vec4 off; in vec4 nt; in vec4 iP,iR,iE;
vec3 place(out vec3 n){ vec3 p=position*uS+uC+off.xyz*uKs*2.*(iR.w-1.); float h=p.z; p*=iP.w; n=nt.xyz; mat2 m=mat2(iR.x,iR.y,-iR.y,iR.x); p.xy=m*p.xy; n.xy=m*n.xy; vec3 w=p+iP.xyz; float g=1.-iE.y; float a=uSway*g*min(h*h*.012+h*.012,.35); w.xy+=a*vec2(sin(uTime*1.1+iP.x*.21+h*.35)+.4*sin(uTime*2.7+p.x*2.+h),.7*cos(uTime*.9+iP.y*.23+h*.3)+.4*sin(uTime*3.1+p.y*2.)); return w; }`;
export function plant(slot, u) {
  const [d, l, tr, flat] = PAL[slot], hz = /leaf|needle|bark/.test(slot);
  return mat(PLANT + /* glsl */`out vec3 vA,vS,vW; void main(){ vec3 n; vec3 w=place(n); vW=w; vec3 v=normalize(uEye-w); if(dot(n,v)<0.) n=-n; float t=nt.w*2.*${flat ? '1.' : slot==='hedge'?'(iR.z*.03+.83)':'(iR.z*.25+.72)'}; vec3 c=mix(vec3(${d}),vec3(${l}),clamp((t-.25)/.75,0.,1.)); float nl=dot(n,uSunDir);
  float t2=nt.w*2.; float occ=max(iE.x,.12)*mix(1.,clamp(t2*t2*1.05,.10,1.1),${flat ? '.3' : '.85'}); vec3 amb=mix(irr(n),irr(vec3(0,0,1)),.35)*occ*${flat ? '.8' : '.66'}*mix(1.,mix(.60,.5,uWash),iE.y)+uSunE*max(uSunDir.z,0.)*iE.y*.06*occ+uLampE*iE.z*iE.z*mix(9.,40.,iE.y); vA=c*amb/PI; vS=uSunE*mix(${flat ? '1.' : '.90'},mix(.28,.09,uWash),iE.y)/PI*(c*max(nl,0.)*${(1 - tr).toFixed(2)}+mix(c,vec3(${l})*vec3(1.6,1.7,.8),.5)*max(-nl,0.)*${tr.toFixed(2)}*1.15); gl_Position=projectionMatrix*viewMatrix*vec4(w,1.); }`,
    `in vec3 vA,vS,vW; void main(){ vec3 c=max(vA+vS*shadowAt(vW,uSunDir),0.); o_=vec4(${hz ? 'hazed(c,vW)' : 'c'},1.); }`, u);
}
export const plantDepth = u => mat(PLANT + `void main(){ vec3 n; gl_Position=projectionMatrix*viewMatrix*vec4(place(n),1.); }`, `void main(){ o_=vec4(1.); }`, u, { colorWrite: false });
export const hardDepth = box => mat(`uniform vec3 uC,uS; void main(){ gl_Position=projectionMatrix*viewMatrix*vec4(position*uS+uC,1.); }`, `void main(){ o_=vec4(1.); }`, { uC: { value: v3(...box.slice(0, 3)) }, uS: { value: v3(...box.slice(3)) } }, { colorWrite: false });

// ---------------------------------------------------------------- grass
export const grass = u => mat(/* glsl */`uniform sampler2D uMask; uniform float uExt; in vec4 bl; in vec4 iP; out vec3 vA,vS,vW;
void main(){ float a=iP.z; mat2 m=a<.5?mat2(1,0,0,1):a<1.5?mat2(0,1,-1,0):a<2.5?mat2(-1,0,0,-1):mat2(0,-1,1,0); vec2 base=m*position.xy+iP.xy; vec2 q=(base/uExt)*.5+.5; vec2 k=textureLod(uMask,q,0.).rg; if(k.r<.5){ gl_Position=vec4(2.,2.,2.,1.); return; }
  float tip=bl.z; vec2 e=m*bl.xy; float hgt=position.z; vec2 lean=m*vec2(bl.w,fract(bl.w*7.31)-.5); float gust=.5+.5*sin(uTime*1.3+base.x*.35+base.y*.22); vec3 w=vec3(base+e*iP.w+(lean*.035+vec2(.018,.010)*gust*sin(uTime*2.3+base.x*3.))*tip,k.g*3.2-2.4+hgt*tip-.012);
  vW=w; float r=h21(floor(base*60.)); vec3 c=mix(vec3(.064,.135,.020),vec3(.165,.285,.044),clamp(r*.75+tip*.45-.05,0.,1.))*(.86+.28*vn(base*.55)); vec3 E=irr(vec3(0,0,1))*mix(.30,.85,tip); vA=c*E/PI; vS=uSunE/PI*c*(.28+.60*tip)*(uSunDir.z*.72+.12); gl_Position=projectionMatrix*viewMatrix*vec4(w,1.); }`,
  `in vec3 vA,vS,vW; void main(){ o_=vec4(hazed(max(vA+vS*shadowAt(vW,vec3(0,0,1)),0.),vW),1.); }`, u);

// ---------------------------------------------------------------- sky and final print
export const skyMat = () => mat(`out vec3 vD; uniform mat4 uInv; void main(){ vec4 a=uInv*vec4(position.xy,1.,1.); vD=a.xyz/a.w-uEye; gl_Position=vec4(position.xy,1.,1.); }`, /* glsl */`in vec3 vD;
void main(){ vec3 d=normalize(vD); vec3 s=skyClear(vec3(d.xy,max(d.z,0.)))*uSkyDeep; float h=max(d.z,0.)+.10; vec2 p=d.xy/h; p=mat2(.825,.565,-.565,.825)*p*vec2(1.,1.)+vec2(uTime*.0025,0.); p*=vec2(.55,1.35)*.72; vec2 w=vec2(fbm(p*1.3+4.),fbm(p*1.3+11.))-.5; float f=fbm(p+w*1.1+2.7); f=smoothstep(uCloudCov+.02,uCloudCov+.33,f)*mix(.12,.80,smoothstep(.0,.17,d.z));
  float tw=pow(max(dot(d,uSunDir),0.),3.); vec3 c=mix(s,uCloud*(tw*.9+.55),f); float on=step(1e-4,dot(uSunE,vec3(1.))); float m=dot(d,uSunDir); c+=uSunE*on*(smoothstep(.99994,.99998,m)*60.+pow(max(m,0.),1500.)*.35+pow(max(m,0.),90.)*.035)*(1.-f*.8);
  if(uStars>0.){ vec3 q=d*95.; vec3 i=floor(q); vec3 j=fract(q)-.5; float r=h31(i); vec3 o=vec3(h31(i+3.),h31(i+5.),h31(i+8.))-.5; c+=vec3(.8,.88,1.)*step(.93,r)*smoothstep(.09,.02,length(j-o*.7))*uStars*.12*(1.-f)*smoothstep(.02,.2,d.z); }
  vec3 g=irr(vec3(0,0,1))*vec3(.03,.055,.014); c=mix(c,mix(uHaze,g,.4),smoothstep(0.,-.02,d.z)); o_=vec4(c,1.); }`, { uInv: { value: new THREE.Matrix4() } }, { depthWrite: false, depthTest: false });
