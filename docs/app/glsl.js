// Shared GLSL. Units follow the Blender scene: radiance out = albedo/pi * irradiance.
export const COMMON = /* glsl */`
precision highp float; precision highp int; precision highp sampler2DShadow;
uniform vec3 uSunDir, uSunE, uLampE, uHaze, uCloud, uEye; uniform vec3 uSkyDeep; uniform float uWash, uHazeLen, uTime, uCloudCov, uStars, uSkyAz; uniform vec3 uSH[9];
uniform sampler2D uSkyTex; uniform sampler2DShadow uSh0, uSh1; uniform mat4 uShM0, uShM1; uniform float uShTexel0, uShTaps, uShSoft;
#define PI 3.14159265
vec3 octDecode(vec2 e){ vec3 n=vec3(e,1.-abs(e.x)-abs(e.y)); if(n.z<0.) n.xy=(1.-abs(n.yx))*vec2(n.x>=0.?1.:-1.,n.y>=0.?1.:-1.); return normalize(n); }
vec3 irr(vec3 n){ return max(uSH[0]+uSH[1]*n.y+uSH[2]*n.z+uSH[3]*n.x+uSH[4]*(n.x*n.y)+uSH[5]*(n.y*n.z)+uSH[6]*(3.*n.z*n.z-1.)+uSH[7]*(n.x*n.z)+uSH[8]*(n.x*n.x-n.y*n.y),vec3(0.)); }
float h21(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float h31(vec3 p){ p=fract(p*.1031); p+=dot(p,p.zyx+31.32); return fract((p.x+p.y)*p.z); }
float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); }
float vn3(vec3 p){ vec3 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z); }
float fbm(vec2 p){ float a=.5,s=0.; for(int i=0;i<5;i++){ s+=a*vn(p); p=mat2(1.6,1.2,-1.2,1.6)*p; a*=.5; } return s; }
float fbm3(vec3 p){ float a=.5,s=0.; for(int i=0;i<4;i++){ s+=a*vn3(p); p=p*2.03+7.1; a*=.5; } return s; }
vec3 skyClear(vec3 d){ float az=atan(d.x,d.y)-uSkyAz; az=abs(mod(az+PI,2.*PI)-PI)/PI; float z=asin(clamp(d.z,0.,1.))/(PI*.5); return texture(uSkyTex,vec2(mix(.5/64.,63.5/64.,az),mix(.5/32.,31.5/32.,z))).rgb; }
// cheap surroundings for reflections: sky above, tree belt at the horizon, lawn below
vec3 envRefl(vec3 d){ vec3 s=skyClear(vec3(d.xy,max(d.z,.02)))*uSkyDeep; s=mix(s,uCloud*1.05,.28*smoothstep(.0,.25,d.z)); vec3 g=irr(vec3(0,0,1))*vec3(.026,.052,.012)+uSunE*max(uSunDir.z,0.)*vec3(.015,.030,.006); float t=vn(vec2(atan(d.x,d.y)*14.,2.))*.06+.10; return mix(g,s,smoothstep(t-.03,t+.03,d.z)); }
`;
export const SHADOW = /* glsl */`
float shTap(sampler2DShadow t, vec3 p){ return texture(t,p); }
float shadowAt(vec3 w, vec3 n){
  if(dot(uSunE,vec3(1.))<=0.) return 0.;
  float nl=clamp(dot(n,uSunDir),0.,1.); vec3 o=w+n*(.05+.10*(1.-nl))+uSunDir*.05; vec3 p=(uShM0*vec4(o,1.)).xyz; vec2 b=abs(p.xy-.5);
  if(max(b.x,b.y)<.495){ float r=max(uShTexel0*1.2,uShSoft*.00026); if(uShTaps<2.) return texture(uSh0,p);
    float a=h21(gl_FragCoord.xy)*6.283, s=0.; for(float i=.5;i<uShTaps;i++){ float t=a+i*2.39996; s+=texture(uSh0,p+vec3(vec2(cos(t),sin(t))*r*sqrt(i/uShTaps),0.)); } return s/uShTaps; }
  p=(uShM1*vec4(w+n*.25+uSunDir*.3,1.)).xyz; b=abs(p.xy-.5); return max(b.x,b.y)<.495?texture(uSh1,p):1.; }
vec3 hazed(vec3 c, vec3 w){ return mix(uHaze,c,exp(-distance(w,uEye)/uHazeLen)); }
`;
