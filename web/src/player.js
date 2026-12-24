// 歩行。位置はすべて船体座標で持つので、船がどれだけ速く動いても床との関係は変わらない。
import { FLOORS, COLLIDERS, DOOR, SEATS, SAFE, SWITCHES, LOCKED, EYE, BODY, RADIUS, floorHeight, LIGHTS } from './layout.js';
const D2R = Math.PI / 180, clamp = (v, a, b) => v < a ? a : v > b ? b : v, ease = t => t * t * (3 - 2 * t);
const STEP = 0.30;                       // これより高い段は越えない・降りない

export class Doors {
  constructor() { this.d = {}; for (const k in DOOR) this.d[k] = { a: 0, to: 0 }; }
  toggle(k) { const d = this.d[k]; d.to = d.to > 0.5 ? 0 : 1; return d.to; }
  // その開き具合のときの扉板(線分)
  leaf(k, a = this.d[k].a) {
    const o = DOOR[k];
    if (o.kind === 'slide') { const w = o.x1 - o.x0; return { ax: o.x0, az: o.z, bx: o.x1 - a * w, bz: o.z, r: 0.04, y0: o.y0, y1: o.y1, gone: a > 0.985 }; }
    const t = a * o.open * D2R; return { ax: o.hinge, az: o.z, bx: o.hinge + Math.cos(t) * o.len, bz: o.z + Math.sin(t) * o.len, r: 0.035, y0: o.y0, y1: o.y1 };
  }
  step(dt, pl) {
    const ev = [];
    for (const k in this.d) {
      const d = this.d[k]; if (d.a === d.to) continue;
      const na = clamp(d.a + Math.sign(d.to - d.a) * dt / DOOR[k].time, 0, 1), next = (d.to > d.a && na >= d.to) || (d.to < d.a && na <= d.to) ? d.to : na;
      const l = this.leaf(k, next);        // 動く先に人がいれば待つ
      if (pl && pl.mode === 'walk' && !l.gone && pl.y < l.y1 && pl.y + BODY > l.y0 && distSeg(pl.x, pl.z, l) < RADIUS + l.r - 0.01) { d.wait = (d.wait || 0) + dt; continue; }
      d.a = next; d.wait = 0; if (d.a === d.to) ev.push({ type: 'door', id: k, open: d.a > 0.5 });
    }
    return ev;
  }
}
function distSeg(x, z, s) { const ex = s.bx - s.ax, ez = s.bz - s.az, L = ex * ex + ez * ez || 1e-9, t = clamp(((x - s.ax) * ex + (z - s.az) * ez) / L, 0, 1); return Math.hypot(x - s.ax - ex * t, z - s.az - ez * t); }

export function floorAt(x, z, y) {
  let best = null, bh = -1e9;
  for (const f of FLOORS) { if (x < f.x0 || x > f.x1 || z < f.z0 || z > f.z1) continue; const n = f.not; if (n && x > n.x0 && x < n.x1 && z > n.z0 && z < n.z1) continue; const h = floorHeight(f, x, z); if (h <= y + STEP && h > bh) { bh = h; best = f; } }
  return best ? { f: best, h: bh } : null;
}

export class Player {
  constructor(doors) { this.doors = doors; this.x = 0; this.y = 0; this.z = 0; this.yaw = 0; this.pitch = 0; this.vx = 0; this.vz = 0; this.mode = 'walk'; this.seat = null; this.eye = EYE; this.floor = FLOORS[0]; this.walked = 0; this.stride = 0; this.tr = null; this.bob = 0; this.slips = 0; }
  place(x, z, deck, yaw = this.yaw) { const y0 = { main: 1.95, upper: 3.95, lower: -0.6 }[deck] ?? 1.95, g = floorAt(x, z, y0); this.x = x; this.z = z; if (g) { this.y = g.h; this.floor = g.f; } this.yaw = yaw; this.mode = 'walk'; this.seat = null; this.eye = EYE; this.vx = this.vz = 0; this.tr = null; }
  // 半径 RADIUS の円として壁から押し出す。戻り値は残っためり込み
  resolve(x, z, y, it = 5) {
    let pen = 0; const lo = y + 0.12, hi = y + BODY, list = this.near(x, z, lo, hi);
    for (let k = 0; k < it; k++) {
      pen = 0;
      for (const c of list) {
        let nx, nz, d;
        if (c.t === 'box') {
          const px = clamp(x, c.x0, c.x1), pz = clamp(z, c.z0, c.z1); nx = x - px; nz = z - pz; d = Math.hypot(nx, nz);
          if (d < 1e-7) { const e = [x - c.x0, c.x1 - x, z - c.z0, c.z1 - z], m = Math.min(...e), i = e.indexOf(m); nx = i === 0 ? -1 : i === 1 ? 1 : 0; nz = i === 2 ? -1 : i === 3 ? 1 : 0; const q = m + RADIUS; x += nx * q; z += nz * q; pen = Math.max(pen, q); continue; }
          const q = RADIUS - d; if (q > 0) { x += nx / d * q; z += nz / d * q; pen = Math.max(pen, q); }
        } else {
          const ex = c.bx - c.ax, ez = c.bz - c.az, L = ex * ex + ez * ez || 1e-9, t = clamp(((x - c.ax) * ex + (z - c.az) * ez) / L, 0, 1); nx = x - c.ax - ex * t; nz = z - c.az - ez * t; d = Math.hypot(nx, nz) || 1e-6;
          const q = RADIUS + c.r - d; if (q > 0) { x += nx / d * q; z += nz / d * q; pen = Math.max(pen, q); }
        }
      }
      if (pen < 1e-4) break;
    }
    return { x, z, pen };
  }
  near(x, z, lo, hi) {
    const m = 0.7, out = [];
    for (const c of COLLIDERS) { if (c.y1 <= lo || c.y0 >= hi) continue; if (c.t === 'box' ? (x < c.x0 - m || x > c.x1 + m || z < c.z0 - m || z > c.z1 + m) : (x < Math.min(c.ax, c.bx) - m || x > Math.max(c.ax, c.bx) + m || z < Math.min(c.az, c.bz) - m || z > Math.max(c.az, c.bz) + m)) continue; out.push(c); }
    for (const k in DOOR) { const l = this.doors.leaf(k); if (!l.gone && l.y1 > lo && l.y0 < hi) out.push({ t: 'seg', ...l }); }
    return out;
  }
  free(x, z, y) { const r = this.resolve(x, z, y, 1); if (Math.hypot(r.x - x, r.z - z) > 0.012) return false; const g = floorAt(x, z, y + 0.05); return !!g && Math.abs(g.h - y) < 0.12; }

  step(dt, inp) {
    const ev = [];
    if (this.mode === 'move') {
      const t = this.tr; t.t = Math.min(1, t.t + dt / t.T); const k = ease(t.t), L = (a, b) => a + (b - a) * k; this.x = L(t.a[0], t.b[0]); this.y = L(t.a[1], t.b[1]); this.z = L(t.a[2], t.b[2]); this.eye = L(t.a[3], t.b[3]); if (t.turn) this.yaw = t.y0 + t.dy * k;
      if (t.t >= 1) { this.mode = t.to; this.tr = null; if (t.to === 'walk') { this.seat = null; const g = floorAt(this.x, this.z, this.y + 0.05); if (g) { this.y = g.h; this.floor = g.f; } } ev.push({ type: t.to === 'seat' ? 'sat' : 'stood', id: this.seat?.id }); }
      return ev;
    }
    if (this.mode === 'seat') return ev;
    let { f = 0, s = 0, run = false } = inp || {}; const n = Math.hypot(f, s); if (n > 1) { f /= n; s /= n; }
    const ya = this.yaw * D2R, sp = run ? 2.5 : 1.45, tx = (Math.sin(ya) * f + Math.cos(ya) * s) * sp, tz = (-Math.cos(ya) * f + Math.sin(ya) * s) * sp, k = 1 - Math.exp(-dt * (n > 0 ? 11 : 15));
    this.vx += (tx - this.vx) * k; this.vz += (tz - this.vz) * k; const v = Math.hypot(this.vx, this.vz); if (n === 0 && v < 0.02) this.vx = this.vz = 0;
    const x0 = this.x, z0 = this.z, dist = v * dt; let m = Math.max(1, Math.ceil(dist / 0.035)); const dx = this.vx * dt / m, dz = this.vz * dt / m;
    const slope = this.floor.ramp && Math.abs(this.floor.ramp.y1 - this.floor.ramp.y0) > 1 ? 0.72 : 1;       // 階段はゆっくり
    if (dist > 0) for (let i = 0; i < m; i++) if (!this.tryMove(this.x + dx * slope, this.z + dz * slope) && !this.tryMove(this.x + dx * slope, this.z) && !this.tryMove(this.x, this.z + dz * slope)) { this.slips++; break; }
    if (dist === 0) { const r = this.resolve(this.x, this.z, this.y); if (r.pen > 1e-4 || r.x !== this.x) this.tryMove(this.x, this.z); }
    const g = floorAt(this.x, this.z, this.y + 0.02); if (g) { this.y = g.h; this.floor = g.f; }
    const w = Math.hypot(this.x - x0, this.z - z0); this.walked += w; this.stride += w; const len = run ? 0.95 : 0.70;
    if (this.stride > len) { this.stride -= len; ev.push({ type: 'step', mat: this.floor.mat, run }); }
    this.bob = w > 1e-5 ? Math.min(1, this.bob + dt * 5) : Math.max(0, this.bob - dt * 5);
    this.eye += (EYE - this.eye) * (1 - Math.exp(-dt * 10));
    return ev;
  }
  tryMove(x, z) { const r = this.resolve(x, z, this.y); if (r.pen > 0.02) return false; const g = floorAt(r.x, r.z, this.y); if (!g || g.h < this.y - STEP) return false; const moved = Math.hypot(r.x - this.x, r.z - this.z); this.x = r.x; this.z = r.z; this.y = g.h; this.floor = g.f; return moved > 1e-6; }

  sit(id) { const s = SEATS.find(q => q.id === id); if (!s || this.mode !== 'walk') return false; this.seat = s; this.vx = this.vz = 0; this.bob = 0; let dy = ((s.yaw - this.yaw) % 360 + 540) % 360 - 180; this.tr = { t: 0, T: s.lie ? 1.1 : 0.75, a: [this.x, this.y, this.z, this.eye], b: [s.p[0], s.y, s.p[1], s.eye], to: 'seat', turn: true, y0: this.yaw, dy }; this.mode = 'move'; return true; }
  seatNow(id) { const s = SEATS.find(q => q.id === id); if (!s) return false; this.seat = s; this.x = s.p[0]; this.y = s.y; this.z = s.p[1]; this.eye = s.eye; this.mode = 'seat'; this.tr = null; return true; }
  // 着席解除: 元の通路側の候補を順に調べ、空いている場所へ戻る
  exitSpot(s = this.seat) { for (const o of s.out) if (this.free(o[0], o[1], s.y)) return o; for (let r = 0.5; r < 2.2; r += 0.15) for (let a = 0; a < 360; a += 20) { const x = s.p[0] + Math.cos(a * D2R) * r, z = s.p[1] + Math.sin(a * D2R) * r; if (this.free(x, z, s.y)) return [x, z]; } return SAFE[s.deck].find(o => this.free(o[0], o[1], s.y)) || SAFE[s.deck][0]; }
  stand() { if (this.mode !== 'seat') return false; const s = this.seat, o = this.exitSpot(s), g = floorAt(o[0], o[1], s.y + 0.1); this.tr = { t: 0, T: s.lie ? 1.0 : 0.7, a: [this.x, this.y, this.z, this.eye], b: [o[0], g ? g.h : s.y, o[1], EYE], to: 'walk' }; this.mode = 'move'; return true; }

  get eyePos() { const b = this.bobOn === false ? 0 : this.bob * Math.sin(this.stride / 0.7 * Math.PI) * 0.014; return [this.x, this.y + this.eye + b, this.z]; }
  get deck() { return this.seat ? this.seat.deck : this.floor.id === 'stairDown' && this.y > 0.4 ? 'main' : this.floor.id === 'stairUp' && this.y > 2.9 ? 'upper' : this.floor.deck; }
  get zone() { if (this.seat) { const g = floorAt(this.seat.out[0][0], this.seat.out[0][1], this.seat.y + 0.1); return g ? g.f.zone : 'saloon'; } return this.floor.zone; }

  // 見ている先にある、手の届くもの
  target(sim) {
    if (this.mode !== 'walk') return null; const e = this.eyePos, ya = this.yaw * D2R, pi = this.pitch * D2R, d = [Math.sin(ya) * Math.cos(pi), Math.sin(pi), -Math.cos(ya) * Math.cos(pi)]; let best = null, bs = 1e9;
    const test = (x, y, z, reach, cone, o) => { const v = [x - e[0], y - e[1], z - e[2]], h = Math.hypot(v[0], v[2]), L = Math.hypot(...v); if (h > reach || Math.abs(v[1]) > 2.1) return; const c = (v[0] * d[0] + v[1] * d[1] + v[2] * d[2]) / (L || 1), a = Math.acos(clamp(c, -1, 1)) / D2R; const lim = cone + 22 / Math.max(0.5, L); if (a > lim) return; const sc = a / lim + L * 0.28 + (o.bias || 0); if (sc < bs) { bs = sc; best = o; } };
    for (const k in DOOR) { const o = DOOR[k], st = this.doors.d[k]; if (o.deck === 'lower' ? this.y > 0.2 : this.y < 1 || this.y > 3) continue; const l = this.doors.leaf(k), mx = o.kind === 'hinge' && st.a > 0.5 ? (l.ax + l.bx) / 2 : (o.x0 + o.x1) / 2 - (o.kind === 'slide' ? st.a * 0.75 : 0), mz = o.kind === 'hinge' && st.a > 0.5 ? (l.az + l.bz) / 2 : o.z; test(mx, o.y0 + 1.1, mz, 1.9, 24, { kind: 'door', id: k, text: o.name + (st.to > 0.5 ? 'を閉める' : 'を開ける'), bias: -0.25 }); }
    for (const s of SEATS) if (Math.abs(s.y - this.y) < 0.5) test(s.p[0], s.y + (s.lie ? 0.5 : 0.6), s.p[1], s.lie ? 1.9 : 1.6, 17, { kind: 'seat', id: s.id, text: s.lie ? s.name + 'に横になる' : s.name + 'に座る' });
    for (const s of SWITCHES) if (Math.abs(s.y - 1.1 - this.y) < 0.75 && (!s.from || (s.from === 'in' ? this.z < 8 : this.z > 8)) && (s.id !== 'swMaster' || this.z > -0.2) && (s.id !== 'swHall' || this.z < -0.2)) test(s.p[0], s.y, s.p[1], 1.35, 9, { kind: 'light', id: s.light, text: LIGHTS[s.light].name + (sim?.lights[s.light] ? 'を消す' : 'を点ける'), bias: -0.12 });
    for (const s of LOCKED) if (Math.abs(s.y - 1.0 - this.y) < 0.6) test(s.p[0], s.y, s.p[1], 1.3, 14, { kind: 'locked', id: s.id, text: s.name, msg: s.msg, bias: 0.15 });
    if (this.y > 1.6 && this.y < 2.2 && this.x > -2.6 && this.z > -4.25) test(-1.9, 2.75, -4.39, 1.35, 15, { kind: 'chart', id: 'chart', text: '海図を見る', bias: 0.05 });
    return best;
  }
}
