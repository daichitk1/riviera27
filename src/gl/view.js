// 描画の組み立て。空→海→沿岸→艇→仕上げ の順に、同じ太陽・同じ空気で描く。
import { THREE, shared, noiseTexture, rt } from './util.js';
import { Sky } from './sky.js';
import { World } from './world.js';
import { Ocean } from './ocean.js';
import { Yacht } from './yacht.js';
import { Boats } from './boats.js';
import { Hero, QUAYS } from './hero.js';
import { Spray } from './spray.js';
import { Post } from './post.js';
import { Nav } from '../grids.js';
import { pngGray } from '../pack.js';
import { shipMatrix, apply } from '../boat.js';
import { sun, moon, sidereal } from '../astro.js';
const D2R = Math.PI / 180;
export const QUALITY = { low: { px: .66, msaa: 0, nt: 5, refl: .25, reflEvery: 2, ar: 128, arEvery: 3 }, mid: { px: .85, msaa: 2, nt: 9, refl: .4, reflEvery: 1, ar: 256, arEvery: 2 }, high: { px: 1, msaa: 4, nt: 13, refl: .5, reflEvery: 1, ar: 512, arEvery: 2 } };

export async function loadNav(base) { const meta = await (await fetch(base + 'world/nav.json')).json(), im = {}; await Promise.all(['sea', 'herc', 'depth', 'shelter'].map(async k => { im[k] = (await pngGray(await (await fetch(`${base}world/nav_${k}.png`)).arrayBuffer())).data; })); return new Nav(meta, im); }

export class View {
  constructor(canvas) {
    const r = this.r = new THREE.WebGLRenderer({ canvas, antialias: false, depth: false, stencil: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: false }); r.autoClear = false; r.setClearColor(0, 1); r.debug.checkShaderErrors = true; r.info.autoReset = false; r.sortObjects = true; this.canvas = canvas; this.U = shared(); this.U.uNoise.value = noiseTexture(); this.scene = new THREE.Scene(); this.cam = new THREE.PerspectiveCamera(60, 16 / 9, 1, 120000); this.cam.matrixAutoUpdate = false; this.near = new THREE.PerspectiveCamera(60, 16 / 9, .026, 200); this.mir = new THREE.PerspectiveCamera(60, 16 / 9, 1, 120000); this.mir.matrixAutoUpdate = false; this.mir.matrixWorldAutoUpdate = false; this.post = new Post(r); this.q = QUALITY.high; this.scale = 1; this.t = 0; this.n = 0; this.reset = true; this.fov = 62; this.sway = 1; this.level = 0; this.org = { x: 0, z: 0 };
  }
  async load(base, nav, onProgress) {
    const W = { 'world/terrain.png': 18, 'world/buildings.png': 5, 'world/trees.png': 3, 'world/lamps.png': 1, 'world/far.png': 2, trees: 6, yacht: 4, ortho: 32, prep: 8 }; let done = {}, tot = 18 + 5 + 3 + 1 + 2 + 6 + 28 + 32 + 12; const tick = (n, f) => { done[n] = n === 'yacht' ? (done[n] || 0) + 4 : n === 'ortho' ? f * 32 : W[n] || 0; onProgress?.(Math.min(.99, Object.values(done).reduce((a, b) => a + b, 0) / tot), n); }; this.nav = nav; const r = this.r, U = this.U;
    this.sky = new Sky(r, U); this.world = new World(r, U); this.ocean = new Ocean(r, U); this.yacht = new Yacht(r, U); this.boats = null; const p = [this.world.load(base, tick), this.yacht.load(base, tick)]; await Promise.all(p); this.boats = new Boats(this.world, nav.meta); this.boats.place((x, z) => this.groundAt(x, z)); Hero.sink(this.world.tiles, QUAYS); this.hero = new Hero(this.world, nav.meta, this.world.hero, this.yacht.u.uPM); this.hero.cape(this.boats.light); tick('prep'); await new Promise(f => setTimeout(f));
    // 水深と遮蔽の図。10m 格子にそろえ、岸ぎわは距離から浅くする
    const g = nav.sea, dep = new Uint8Array(g.w * g.h); for (let j = 0, k = 0; j < g.h; j++) for (let i = 0; i < g.w; i++, k++) { const d = g.d[k]; if (d < -8) { dep[k] = 0; continue; } const x = g.x0 + (i + .5) * g.res, z = g.z0 + (j + .5) * g.res; dep[k] = Math.max(0, Math.min(255, Math.min(nav.depth(x, z), .4 + Math.max(0, d) * .42) * 2)); }
    const tx = (a, w, h, x0, z0, res) => { const t = new THREE.DataTexture(a, w, h, THREE.RedFormat); t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; return { t, x0, z0, w: w * res, d: h * res }; }, s = nav.shl, sa = new Uint8Array(s.w * s.h); for (let i = 0; i < sa.length; i++) sa[i] = Math.max(0, Math.min(255, s.d[i] * 255)); this.ocean.setMaps(nav, { depth: tx(dep, g.w, g.h, g.x0, g.z0, g.res), shelter: tx(sa, s.w, s.h, s.x0, s.z0, s.res) });
    const S = this.scene; S.add(this.sky.dome); S.add(this.world.geo); S.add(this.ocean.mesh); S.add(this.yacht.group); this.spray = new Spray(U, this.yacht.u.uPM, this.yacht.u.uInv, this.ocean.u); S.add(this.spray.group); this.ocean.u.uInvS = this.yacht.u.uInv; this.refl = rt(16, 16, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, depthBuffer: true }); this.ocean.u.uReflT.value = this.refl.texture; this.yacht.u.uWA.value = this.ocean.A; this.yacht.u.uShip.value = this.ocean.u.uShip.value; this.yacht.u.uShipV.value = this.ocean.u.uShipV.value; this.yacht.u.uQ.value = this.sky.Q.texture; this.resize(); onProgress?.(1, 'prep');
  }
  // 最初のコマで止まらないよう、材質を先に組み立てておく
  async warm() { this.r.setRenderTarget(this.post.main); let p; try { p = this.r.compileAsync(this.scene, this.cam); } catch { } this.r.setRenderTarget(null); try { await p; } catch { } }
  groundAt(x, z) { const w = this.world, t = w.tiles.find(t => x >= t.ox && x < t.ox + 1024 && z >= t.oz && z < t.oz + 1024); if (!t) return 0; const p = t.mesh.geometry.attributes.position.array, lx = (x - t.ox) * 60, lz = (z - t.oz) * 60; let b = 1e18, y = 0; for (let i = 0; i < p.length; i += 3) { const d = (p[i] - lx) ** 2 + (p[i + 2] - lz) ** 2; if (d < b) { b = d; y = p[i + 1]; } } return y / 40 - 10; }
  setQuality(k) { this.q = QUALITY[k] || QUALITY.high; if (this.ocean) this.ocean.u.uNT.value = this.q.nt; this.resize(); }
  resize(w = this.canvas.clientWidth || 1280, h = this.canvas.clientHeight || 720, dpr = Math.min(2, globalThis.devicePixelRatio || 1)) {
    const cap = Math.min(1, Math.sqrt(3.4e6 / Math.max(1, w * h * dpr * dpr))), k = dpr * cap * this.q.px * this.scale, W = Math.max(64, Math.round(w * k)), H = Math.max(64, Math.round(h * k)); if (this.W === W && this.H === H && this.sm === this.q.msaa) return; this.W = W; this.H = H; this.sm = this.q.msaa; this.r.setPixelRatio(1); this.r.setSize(W, H, false); this.post.size(W, H, this.q.msaa); this.refl?.setSize(Math.max(32, Math.round(W * this.q.refl)), Math.max(32, Math.round(H * this.q.refl))); this.asp = w / h;
  }
  // cam: {ship:[x,y,z],yaw,pitch} 船内 / {pos:[x,y,z],look:[x,y,z]} 船の位置からの相対(外から)
  frame(sim, cam, dt, { still = false } = {}) {
    const r = this.r, U = this.U, b = sim.boat, org = this.org; this.t += dt; this.n++; r.info.reset(); org.x = b.x; org.z = b.z; U.uOrg.value.set(b.x, 0, b.z); U.uTime.value = sim.waves.t;
    // 船の姿勢と視点
    const k = this.sway, M = shipMatrix(b, k); this.yacht.pose(M, org); this.yacht.u.uShel1.value = this.nav.shelter(b.x, b.z); let eye, X, Yv, Z; const on = !!cam.ship;
    if (on) { const e = apply(M, cam.ship); eye = [e[0] - b.x, e[1], e[2] - b.z]; const q = this.level, R = q > 0 ? shipMatrix({ psi: b.psi, pitch: b.pitch * (1 - q), roll: b.roll * (1 - q), x: 0, z: 0, heave: 0 }, k).R : M.R; const ya = cam.yaw * D2R, pi = cam.pitch * D2R, cy = Math.cos(ya), sy = Math.sin(ya), cp = Math.cos(pi), sp = Math.sin(pi), m = v => [0, 1, 2].map(i => R[i][0] * v[0] + R[i][1] * v[1] + R[i][2] * v[2]); X = m([cy, 0, sy]); Z = m([-sy * cp, -sp, cy * cp]); Yv = m([-sy * -sp * -1, cp, cy * -sp * -1]); }
    else { eye = cam.pos; const f = new THREE.Vector3(...cam.look).sub(new THREE.Vector3(...eye)).normalize(), x = new THREE.Vector3().crossVectors(f, new THREE.Vector3(0, 1, 0)).normalize(), y = new THREE.Vector3().crossVectors(x, f); X = x.toArray(); Yv = y.toArray(); Z = f.multiplyScalar(-1).toArray(); }
    const c = this.cam, n = this.near, fov = cam.fov || (this.asp < 1 ? Math.min(82, this.fov * 1.22) : this.fov); for (const q of [c, n]) if (q.fov !== fov || q.aspect !== this.asp) { q.fov = fov; q.aspect = this.asp; q.updateProjectionMatrix(); } c.near = on ? 1 : (cam.near || 1); c.updateProjectionMatrix(); c.matrix.set(X[0], Yv[0], Z[0], eye[0], X[1], Yv[1], Z[1], eye[1], X[2], Yv[2], Z[2], eye[2], 0, 0, 0, 1); c.updateMatrixWorld(true); U.uCam.value.set(...eye); this.yacht.split = on; this.yacht.u.uPM.value.copy(on ? n.projectionMatrix : c.projectionMatrix); this.world.uF && (this.world.uF.value = this.H * .5 * c.projectionMatrix.elements[5]);
    // 太陽・月・空
    const s = sun(sim.clock), mo = moon(sim.clock); const lum = this.sky.set(s.az, s.alt, mo, sidereal(sim.clock), sim.waves.sea.cloud, sim.t); const hz = this.world.horizonAt(s.az), v = Math.min(1, Math.max(0, (s.alt - hz + .0047) / .0094)); U.uSunCol.value.multiplyScalar(v); this.sunAlt = s.alt; this.sky.update(b.psi, this.reset);
    this.world.update(org); this.world.shade(U.uSunDir.value, this.reset); this.boats.lod(b.x, b.z, this.reset ? 1e9 : this.t); if (this.reset) this.boats.t = this.t; const o = this.ocean, y = this.yacht; o.u.uDeckL.value.w = y.lamps[3] + .35 * y.lamps[0]; o.update(sim, sim.waves.t, this.sway); y.moving = Object.values(sim.doors.d).some(d => d.a !== d.to); y.dynamic(sim, this.t); y.light(sim, this.reset ? 9 : dt, v > 0 ? 1 : 0); this.hero.update(sim, M, org, dt, y.group); this.spray.update(sim, y.ship.matrix, this.H * .5 * c.projectionMatrix.elements[5], this.reset ? .016 : dt); this.scene.updateMatrixWorld(true); y.shadow(U.uSunDir.value, this.reset);
    const ds = this.nav.dist(b.x, b.z); if (this.reset || (!still && this.n % (this.q.arEvery * (ds < 700 ? 1 : 3)) === 0)) y.around(this.world, this.q.ar, this.reset); if (this.reset) y.reflect(true); else if (!still && (on || this.n % 4 === 0)) y.reflect(false); this.scene.updateMatrixWorld(true);
    // 水面への映り込み(岸に近いとき、または外から見るとき)
    const ro = Math.max(on ? 0 : 1, 1 - Math.min(1, Math.max(0, (ds - 900) / 700))); o.u.uReflOn.value = ro; if (ro > 0 && (this.reset || this.n % this.q.reflEvery === 0)) this.mirror(on, eye, X, Yv, Z);
    r.setRenderTarget(this.post.main); r.setClearColor(0, 1); r.clear(); r.render(this.scene, c); this.post.render(null, dt, this.t, { reset: this.reset, ev: cam.ev || 0, fade: cam.fade ?? 1 }); this.reset = false; this.lum = lum;
  }
  mirror(on, e, X, Y, Z) {
    const r = this.r, m = this.mir, U = this.U, y = this.yacht, S = v => [v[0], -v[1], v[2]], x = S(X).map(a => -a), u = S(Y), z = S(Z); m.projectionMatrix.copy(this.cam.projectionMatrix); m.projectionMatrixInverse.copy(this.cam.projectionMatrixInverse); m.matrixWorld.set(x[0], u[0], z[0], e[0], x[1], u[1], z[1], -e[1], x[2], u[2], z[2], e[2], 0, 0, 0, 1); m.matrixWorldInverse.copy(m.matrixWorld).invert(); this.ocean.u.uReflM.value.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(m.projectionMatrix).multiply(m.matrixWorldInverse);
    const w = this.world, vis = [this.sky.dome.visible, this.ocean.mesh.visible, y.group.visible, w.farMesh.visible], cam0 = U.uCam.value.clone(), pm = y.u.uPM.value.clone(), sp = y.split; const tr = w.tree.visible; w.tree.visible = this.q.refl > .3; this.sky.dome.visible = false; this.ocean.mesh.visible = false; y.group.visible = !on; const sg = this.spray.group.visible; this.spray.group.visible = false; y.split = false; y.u.uPM.value.copy(m.projectionMatrix); y.u.uClipY.value = -.05; w.uClip.value = -.15; U.uGl.value = 5; U.uCam.value.set(e[0], -e[1], e[2]); this.ocean.u.uReflP.value.set(m.projectionMatrix.elements[0], m.projectionMatrix.elements[5], this.refl.height); r.setRenderTarget(this.refl); r.setClearColor(0, 0); r.clear(); r.render(this.scene, m); r.setClearColor(0, 1); [this.sky.dome.visible, this.ocean.mesh.visible, y.group.visible, w.farMesh.visible] = vis; w.tree.visible = tr; U.uCam.value.copy(cam0); y.u.uPM.value.copy(pm); y.split = sp; this.spray.group.visible = sg; w.uClip.value = -1e9; y.u.uClipY.value = -1e9; U.uGl.value = 1;
  }
}
