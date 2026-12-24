// 描画の共通部品: 全画面の描き込み、ノイズ画像、共有する GLSL
import * as THREE from '../../vendor/three.module.min.js';
export { THREE };
const tri = new THREE.BufferGeometry(); tri.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
const cam0 = new THREE.Camera();
export class Pass {
  constructor(frag, uniforms = {}, opt = {}) {
    this.mat = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms, vertexShader: 'out vec2 vUv; void main(){ vUv=position.xy*.5+.5; gl_Position=vec4(position.xy,0.,1.); }', fragmentShader: 'precision highp float; in vec2 vUv; out vec4 o;\n' + frag, depthTest: false, depthWrite: false, ...opt });
    this.mesh = new THREE.Mesh(tri, this.mat); this.mesh.frustumCulled = false; this.scene = new THREE.Scene(); this.scene.add(this.mesh); this.u = uniforms;
  }
  render(r, target) { r.setRenderTarget(target); r.render(this.scene, cam0); }
}
export const rt = (w, h, o = {}) => { const t = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false, generateMipmaps: false, ...o }); if (o.wrap) t.texture.wrapS = t.texture.wrapT = THREE.RepeatWrapping; if (o.wrapS) t.texture.wrapS = o.wrapS; return t; };

// 継ぎ目のないノイズ。R=なだらかな起伏(fbm) G=別のfbm B=細胞状 A=白色
export function noiseTexture(n = 256) {
  let s = 1234567; const rnd = () => (s = (Math.imul(s, 1103515245) + 12345) >>> 0) / 4294967296, d = new Uint8Array(n * n * 4);
  const layer = f => { const g = new Float32Array(f * f * 2); for (let i = 0; i < f * f; i++) { const a = rnd() * 6.2832; g[i * 2] = Math.cos(a); g[i * 2 + 1] = Math.sin(a); } return (x, y) => { x *= f; y *= f; const i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j, w = t => t * t * t * (t * (t * 6 - 15) + 10), G = (a, b) => { const k = ((j + b) % f) * f + (i + a) % f; return g[k * 2] * (u - a) + g[k * 2 + 1] * (v - b); }, U = w(u), V = w(v); return (G(0, 0) * (1 - U) + G(1, 0) * U) * (1 - V) + (G(0, 1) * (1 - U) + G(1, 1) * U) * V; }; };
  const A = [4, 8, 16, 32, 64].map(layer), B = [6, 12, 24, 48, 96].map(layer), pts = [], c = 14; for (let i = 0; i < c * c; i++) pts.push([rnd(), rnd()]);
  for (let y = 0, k = 0; y < n; y++) for (let x = 0; x < n; x++, k += 4) {
    const u = x / n, v = y / n; let a = 0, b = 0, w = 1; for (let i = 0; i < 5; i++) { a += A[i](u, v) * w; b += B[i](u, v) * w; w *= 0.52; }
    const cx = Math.floor(u * c), cy = Math.floor(v * c); let m = 9; for (let j = -1; j < 2; j++) for (let i = -1; i < 2; i++) { const p = pts[((cy + j + c) % c) * c + (cx + i + c) % c], dx = cx + i + p[0] - u * c, dy = cy + j + p[1] - v * c; m = Math.min(m, dx * dx + dy * dy); }
    d[k] = 127.5 + a * 150; d[k + 1] = 127.5 + b * 150; d[k + 2] = Math.min(1, Math.sqrt(m)) * 255; d[k + 3] = rnd() * 255;
  }
  const t = new THREE.DataTexture(d, n, n, THREE.RGBAFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t;
}

// どの材質も同じ空・霞・陸の影を使う。描画座標 = 地理座標 - uOrg (船のまわりを原点にして単精度の崩れを防ぐ)
export const COMMON = `
precision highp float; precision highp int;
#define PI 3.14159265
float sq(float x){ return x*x; }
float p5(float x){ x=max(x,0.); float y=x*x; return y*y*x; }
uniform sampler2D uEnv, uShade, uNoise; uniform vec3 uSunDir, uSunCol, uMoonDir, uMoonCol, uOrg, uCam, uAmb; uniform vec4 uShadeM; uniform float uTime, uDusk, uHaze, uGl;
vec2 eqUv(vec3 d){ return vec2(atan(d.x,abs(d.x)+abs(d.z)<1e-6?1.:-d.z)*.15915494+.5, asin(clamp(d.y,-1.,1.))*.31830989+.5); }
vec3 envL(vec3 d, float lod){ return textureLod(uEnv, eqUv(d), lod).rgb; }
float hash1(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
float sunVis(vec3 p){ vec2 g=p.xz+uOrg.xz, u=(g-uShadeM.xy)*uShadeM.zw; if(any(lessThan(u,vec2(0.)))||any(greaterThan(u,vec2(1.)))) return 1.; vec2 s=textureLod(uShade,u,0.).rg; return smoothstep(-s.g,s.g,p.y-s.r); }
vec3 hazeT(float d){ return exp(-d*(vec3(5.8,13.5,31.)*1e-6*.8+uHaze)); }
vec3 haze(vec3 c, vec3 rel){ float d=length(rel); vec3 v=rel/max(d,1e-3), T=hazeT(d); vec3 L=envL(normalize(vec3(v.x,max(v.y,0.)*.5+.012,v.z)),3.); return c*T+L*(1.-T); }
float curv(vec2 rel){ return dot(rel,rel)*6.77e-8; }
vec3 toLin(vec3 c){ return c*c*(c*.305306011+.682171111)+c*.012522878; }
// 灯りのついた窓の中。q は部屋の中の位置(左下0,0→右上1,1)。天井ぎわが明るく、下は家具の影になる
vec3 roomGlow(vec2 q,float sd){ float h=hash1(vec2(sd,3.7)), k=hash1(vec2(sd,9.1)), f=.12+.30*textureLod(uNoise,vec2(q.x*.17+sd*3.1,sd*.7),1.).r; float sp=exp(-sq((q.x-.22-.56*h)*3.4)-sq((q.y-.90)*2.4)), cu=max(smoothstep(.12,.05,q.x),smoothstep(.88,.95,q.x)); return mix(vec3(1.,.56,.25),vec3(1.,.78,.52),k)*(.30+.80*h)*(.30+.45*smoothstep(.0,1.,q.y)+1.5*sp)*mix(.28,1.,smoothstep(f-.03,f+.05,q.y))*mix(1.,.50,cu*step(.35,k)); }
`;
// 船体の断面(tools/build_yacht.py と同じ形の近似)。高さ y・前後 z での片側の幅。海面のくり抜き、船べりの白波、しぶきが同じ形を使う
export const HULL = `
float c01(float x){ return clamp(x,0.,1.); }
float hChine(float z){ return .95-.61*c01((z+12.96)/2.46)-.72*c01((z+10.5)/3.)-.38*c01((z+7.5)/3.)-.06*c01((z+4.5)/4.5)+.02*c01(z/5.)+.25*c01((z-5.)/7.4); }
float hKeel(float z){ return .95-1.05*c01((z+12.96)/.96)-.90*c01((z+12.)/2.)-.45*c01((z+10.)/3.)-.17*c01((z+7.)/5.)+.17*c01((z+2.)/14.4); }
float hBow(float y){ return -7.-3.2*c01((y+1.5)/.4)-1.7*c01((y+1.1)/.6)-.55*c01((y+.5)/.5)-.53*c01(y)-.34*c01(y-1.)-.23*c01((y-2.)/1.1); }
float hHalf(float y,float z){ float s=smoothstep(0.,2.3,y), t=c01((-2.-z)/(-2.-hBow(y))), q=max(0.,(z-7.)/6.5); return (3.04+.26*s)*pow(max(1e-5,1.-pow(t+1e-6,1.9+.4*s)),.98-.26*s)-.22*q*q; }
float hullX(float y,float z){ float c=hChine(z); if(y>=c) return hHalf(y,z); float k=hKeel(z); if(y<=k) return 0.; return hHalf(c,z)*(1.-pow((c-y)/(c-k),1.111)); }
`;
// 走っている船の真後ろ: 船底から離れた水がえぐれ、少し先で盛り上がって戻る。q は船の座標(右舷, 船尾向き)
export const TROUGH = `
float trough(vec2 q){ float sp=uShipV.x, k=smoothstep(3.2,6.8,sp)*uHullOn, z=q.y-12.2, x=abs(q.x); if(k<=0.||z<-3.2||z>34.||x>8.) return 0.; float L=1.6+.52*sp, t=clamp(z/L,0.,1.), d=min(0.,uShip.z-12.3*uShip.w-.42); float a=z>L?.20*exp((L-z)/(L*.9)):mix(d,.20,smoothstep(0.,1.,t)), w=mix(2.60,3.1,t)+max(0.,z-L)*.10; return k*a*(1.-smoothstep(w-.35,w+.95,x))*smoothstep(-3.2,-1.2,z); }`;
export function shared() { const v3 = () => ({ value: new THREE.Vector3() }); return { uGl: { value: 1 }, uEnv: { value: null }, uShade: { value: null }, uNoise: { value: null }, uSunDir: v3(), uSunCol: v3(), uMoonDir: v3(), uMoonCol: v3(), uOrg: v3(), uCam: v3(), uAmb: v3(), uShadeM: { value: new THREE.Vector4(0, 0, 1, 1) }, uTime: { value: 0 }, uDusk: { value: 0 }, uHaze: { value: 4.0e-5 } }; }
export const loadBitmap = async (url, flip = false) => { const r = await fetch(url); if (!r.ok) throw new Error(url + ' ' + r.status); return createImageBitmap(await r.blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none', imageOrientation: flip ? 'flipY' : 'none' }); };
export function imgTexture(bm, { srgb = true, mip = true, wrap = false, aniso = 4 } = {}) { const t = new THREE.Texture(bm); t.flipY = false; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.generateMipmaps = mip; t.minFilter = mip ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter; t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = wrap ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping; t.anisotropy = aniso; t.needsUpdate = true; return t; }
// 名所に置き換える建物を見分ける: 輪郭の中にある頂点なら、自動生成の建物を描かない
export function skipper(polys) { const Q = polys.map(p => ({ p, a: Math.min(...p.map(q => q[0])), b: Math.max(...p.map(q => q[0])), c: Math.min(...p.map(q => q[1])), d: Math.max(...p.map(q => q[1])) })); return (x, z) => Q.some(({ p, a, b, c, d }) => { if (x < a || x > b || z < c || z > d) return false; let s = false; for (let i = 0, j = p.length - 1; i < p.length; j = i++) if ((p[i][1] > z) !== (p[j][1] > z) && x < (p[j][0] - p[i][0]) * (z - p[i][1]) / (p[j][1] - p[i][1]) + p[i][0]) s = !s; return s; }); }
