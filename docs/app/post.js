// HDR frame -> lamp bloom -> exposure, AgX, the print grade used on the poster, dither
import * as THREE from '../lib/three.min.js';
const V = `out vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }`, M = (f, u) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: V, fragmentShader: 'precision highp float; in vec2 vUv; layout(location=0) out vec4 o_;\n' + f, uniforms: u, depthTest: false, depthWrite: false });
export class Post {
  constructor(r) {
    this.r = r; const o = { type: THREE.HalfFloatType, depthBuffer: false }; this.main = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4 }); this.b = [0, 1, 2, 3].map(() => new THREE.WebGLRenderTarget(4, 4, o));
    this.cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); this.q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); this.q.frustumCulled = false; this.s = new THREE.Scene(); this.s.add(this.q);
    this.bright = M(`uniform sampler2D t; uniform float e; void main(){ vec3 c=min(texture(t,vUv).rgb*e,vec3(12.)); float l=dot(c,vec3(.3,.6,.1)); o_=vec4(c*smoothstep(.55,1.6,l),1.); }`, { t: { value: null }, e: { value: 1 } });
    this.blur = M(`uniform sampler2D t; uniform vec2 d; void main(){ vec3 c=texture(t,vUv).rgb*.1964; float w[4]=float[4](.1747,.1209,.0651,.0273); for(int i=0;i<4;i++){ vec2 o=d*(float(i)*2.+1.5); c+=(texture(t,vUv+o).rgb+texture(t,vUv-o).rgb)*w[i]; } o_=vec4(c/.9724,1.); }`, { t: { value: null }, d: { value: new THREE.Vector2() } });
    this.out = M(`uniform sampler2D t,b0,b1; uniform float ev,con,sat,gain,bl,warm; float h(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715)))); }
vec3 agxC(vec3 x){ vec3 x2=x*x,x4=x2*x2; return 15.5*x4*x2-40.14*x4*x+31.96*x4-6.868*x2*x+.4298*x2+.1191*x-.00232; }
vec3 agx(vec3 c){ const mat3 I=mat3(.856627153315983,.137318972929847,.11189821299995,.0951212405381588,.761241990602591,.0767994186031903,.0482516061458583,.101439036467562,.811302368396859), O=mat3(1.1271005818144368,-.1413297634984383,-.14132976349843826,-.11060664309660323,1.157823702216272,-.11060664309660294,-.016493938717834573,-.016493938717834257,1.2519364065950405);
 const mat3 A=mat3(.6274,.0691,.0164,.3293,.9195,.0880,.0433,.0113,.8956), B=mat3(1.6605,-.1246,-.0182,-.5876,1.1329,-.1006,-.0728,-.0083,1.1187);
 c=I*(A*c); c=clamp((log2(max(c,1e-10))+12.47393)/(4.026069+12.47393),0.,1.); c=agxC(c); float l=dot(c,vec3(.2126,.7152,.0722)); c=max(pow(max(c,0.),vec3(1.14)),0.); l=dot(c,vec3(.2126,.7152,.0722)); c=l+(c-l)*1.04; c=O*c; c=pow(max(c,0.),vec3(2.2)); return clamp(B*c,0.,1.); }
void main(){ vec3 c=texture(t,vUv).rgb*ev; c+=(texture(b0,vUv).rgb*.55+texture(b1,vUv).rgb*.45)*bl; c=agx(c); c=mix(c*12.92,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c)); float m=warm*clamp((c.r-c.b*.86-.05)/.25,0.,1.); c*=1.-m*vec3(-.05,.07,.26); c=clamp(c*gain,0.,1.); c=c+con*(c-.5)*4.*c*(1.-c); float y=dot(c,vec3(.299,.587,.114)); c=clamp(y+(c-y)*sat,0.,1.); o_=vec4(c+(h(gl_FragCoord.xy)-.5)/255.,1.); }`,
      { t: { value: null }, b0: { value: null }, b1: { value: null }, ev: { value: 1 }, con: { value: .2 }, sat: { value: 1.1 }, gain: { value: 1.07 }, bl: { value: 0 }, warm: { value: 0 } });
  }
  size(w, h) { if (this.w === w && this.h === h) return; this.w = w; this.h = h; this.main.setSize(w, h); this.b.forEach((t, i) => { const k = i < 2 ? 4 : 12; t.setSize(Math.max(2, w / k | 0), Math.max(2, h / k | 0)); }); }
  pass(m, t) { this.q.material = m; this.r.setRenderTarget(t); this.r.render(this.s, this.cam); }
  print(L, evAdd, bloom) {
    const ev = 2 ** (L.ev + evAdd), O = this.out.uniforms, [a, b, c, d] = this.b;
    if (bloom > 0) { this.bright.uniforms.t.value = this.main.texture; this.bright.uniforms.e.value = ev; this.pass(this.bright, a); const bl = (s, t, x, y) => { this.blur.uniforms.t.value = s.texture; this.blur.uniforms.d.value.set(x / t.width, y / t.height); this.pass(this.blur, t); }; bl(a, b, 1, 0); bl(b, a, 0, 1); bl(a, c, 1, 0); bl(c, d, 0, 1.3); bl(d, c, 1.3, 0); }
    O.t.value = this.main.texture; O.b0.value = a.texture; O.b1.value = c.texture; O.ev.value = ev; O.con.value = L.con; O.sat.value = L.sat; O.gain.value = L.gain; O.bl.value = bloom; O.warm.value = Math.min(1, L.lamps * 1.6); this.pass(this.out, null);
  }
}
