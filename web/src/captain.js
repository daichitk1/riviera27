// 船長。経路追従、速力管理、交代の可否判定、減速停止、投錨。プレイヤーと同じ操作量(レバーと舵)だけを動かす。
import { Boat, KN, speedLever } from './boat.js';
import { Path } from './route.js';
const clamp = (v, a, b) => v < a ? a : v > b ? b : v, wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
const FLAT = { height: () => 0, sea: null, t: 0 };
const NEED = z => z === 'harbour' ? 4.4 : z === 'bay' ? 7 : 10;      // 航路の中心線から障害物までに要る距離(m)
const HULL = [[0, -13.4], [2.2, -9], [-2.2, -9], [3.3, -3], [-3.3, -3], [3.3, 5], [-3.3, 5], [2.9, 13], [-2.9, 13]];      // 離隔を見る船体の輪郭

export class Captain {
  constructor(leg, nav, say) {
    this.leg = leg; this.nav = nav; this.say = say; this.route = new Path(leg.pts); this.path = this.route; this.s = 0;
    this.mode = 'moored';       // moored / undock / follow / manual / stop / hold / anchoring / anchored / weigh
    this.t = 0; this.blocked = false; this.anchor = null; this.called = {}; this.scanT = 0; this.vcap = 99; this.pending = null; this.reason = '';
    this.assist = false; this.guardT = 0; this.warnT = 0; this.off = false; this.aim = null;
  }
  room(b) { let m = 1e9; for (const [lx, lz] of HULL) { const [x, z] = b.toWorld(lx, lz); m = Math.min(m, this.nav.dist(x, z)); } return m; }
  get inCharge() { return this.mode !== 'manual'; }
  zone(b) { const n = this.route.nearest(b.x, b.z); const p = this.route.at(n.s); return { zone: p.zone, w: p.w, s: n.s, d: n.d }; }
  remaining() { return Math.max(0, this.path.len - this.s); }

  // 出港
  depart(b) { if (this.mode !== 'moored') return; this.mode = 'undock'; this.t = 0; this.path = this.route; this.s = 0; this.say('もやいを外します。離岸します', 'cap'); }

  // 経路を追う1ステップ分の舵とレバー
  steer(b, path, s, warp = 1, vcap = 99) {
    const n = path.nearest(b.x, b.z, s, 60 + 60 * warp), u = Math.max(0.3, b.u), la = clamp(u * 5.2 + 13, 15, 95) * (1 + 0.30 * (warp - 1));
    const q = path.at(n.s + la), near = path.len - n.s < la, e = wrap(Math.atan2(q.x - b.x, -(q.z - b.z)) - b.psi);
    const endH = path.at(path.len - 1).h, err = near && path.len - n.s < 14 ? wrap(endH - b.psi) : e;
    const rudder = clamp(2.1 * err - (3.2 + 0.05 * u) * b.r, -1, 1);
    let v = Math.min(path.at(n.s + u * 1.2 * warp).v, path.at(n.s).v + 0.4, vcap); const big = Math.abs(err);
    if (big > 0.5) v = Math.min(v, Math.max(1.6, u * 0.985, 5.2 - big * 1.4)); if (n.d > 40) v = Math.min(v, 9);
    const yaw = big > 0.9 && u < 3 ? clamp(1.1 * err - 12 * b.r, -0.6, 0.6) : 0; if (yaw && big > 1.2) v = Math.min(v, this.nav.dist(b.x, b.z) > 45 ? 0.7 : 0);      // 大きく向きを変えるときは、左右の推力差とスラスターでその場で回す
    return { s: n.s, d: n.d, err, rudder, yaw, v, lever: clamp(speedLever(v) + 0.055 * (v - b.u), -0.34, 0.90) };
  }

  // 前方の障害物: 停止距離ぶん先まで船幅で調べる
  scan(b, path, s, warp) {
    const D = Math.min(900, b.u * b.u / 0.34 + b.u * 5 * warp + 34); let q0 = path.at(s + 14);
    for (let d = 15; d < D; d += 6) { if (s + d > path.len) break; const q = path.at(s + d), need = NEED(q.zone); if (this.nav.dist(q.x, q.z) < need) return d; }
    return Infinity;
  }
  // これから通る道が、走行中の見張りに引っかからない幅を持つか
  wide(path, upto) { for (let s = 14; s < Math.min(path.len, upto); s += 5) { const q = path.at(s); if (this.nav.dist(q.x, q.z) < NEED(q.zone) + 0.4) return false; } return true; }

  // ある経路へ実際の運動特性で戻れるかを先読みする。最小の離隔(m)を返す
  predict(b, path, T = 100, need = 1.2) {
    const g = Object.assign(new Boat(), b); need = Math.min(need, Math.max(0.4, this.room(b) - 0.3)); let s = path.nearest(g.x, g.z, 0, 200).s, min = Infinity, ok = 0, last = 1e9, run = 0; const env = { waves: { ...FLAT, sea: this.sea }, nav: this.nav, ghost: true }, dt = 0.25;
    for (let t = 0; t < T; t += dt) {
      const c = this.steer(g, path, s, 1, 10.5); s = c.s; g.lever = c.lever; g.rudder = c.rudder; g.thrYaw = c.yaw; g.step(dt, env); run += Math.abs(g.u) * dt; last = c.d;
      for (const [lx, lz] of HULL) { const [x, z] = g.toWorld(lx, lz), d = this.nav.dist(x, z); if (d < min) min = d; if (min < need) return { min, ok: false }; }
      if (c.d < 6 && Math.abs(c.err) < 0.15) { ok += dt; if (ok > 4 && run > 60) return { min, ok: true }; } else ok = 0;
    }
    return { min, ok: last < 25 };
  }
  // 交代: 航路へ戻る候補を手前から試し、全部だめなら停止を優先する
  plan(b) {
    const R = this.route, n = R.nearest(b.x, b.z), F = b.fwd(), harbour = R.at(n.s).zone === 'harbour', need = harbour ? 2.2 : 7.5;
    if (n.d < 9 && Math.abs(wrap(R.at(n.s + 20).h - b.psi)) < 0.6) { const p = this.predict(b, R, 40, need * 0.8); if (p.ok) return { path: R, s: n.s }; }
    for (const ds of [25, 60, 110, 180, 280, 420, 620, 900, 1300, 1900]) {
      const s1 = n.s + ds + Math.min(260, n.d * 0.5); if (s1 > R.len - 5) break;
      const j = R.at(s1), dx = j.x - b.x, dz = j.z - b.z, L = Math.hypot(dx, dz); if (L < 18) continue;
      let clear = true; for (let q = 14; q < L; q += 5) if (this.nav.dist(b.x + dx * q / L, b.z + dz * q / L) < 3.3 + need) { clear = false; break; }
      if (!clear) continue;
      const run = clamp(b.u * 4, 8, 60), kn = Math.min(harbour ? 3 : this.nav.dist(b.x, b.z) > 170 && Math.hypot(b.u, b.v) > 5 ? 17 : 12, Math.max(harbour ? 3 : 6, R.at(s1).v / KN)), pts = [[b.x, b.z, kn, j.zone], [b.x + F[0] * run, b.z + F[1] * run, kn, j.zone]];
      const cosA = (F[0] * dx + F[1] * dz) / L; if (cosA < 0.2) pts.pop();
      pts.push([b.x + dx * 0.55, b.z + dz * 0.55, kn, j.zone]);
      const iw = Math.ceil(j.w + 0.05); pts.push([j.x, j.z, R.at(s1).v / KN, j.zone]); for (let i = iw; i < R.wp.length; i++) if (Math.hypot(R.wp[i][0] - j.x, R.wp[i][1] - j.z) > 12) pts.push(R.wp[i]);
      if (pts.length < 3) continue;
      const path = new Path(pts); if (!this.wide(path, L + 120)) continue; const p = this.predict(b, path, clamp(40 + L / 2.5, 60, 260), need); if (p.ok) return { path, s: 0 };
    }
    // 直線で戻れないとき: 障害物をよける道を探す。向きが悪くて通れない場合は、まず向けたい方位だけ覚える
    const path = this.search(b, need); this.aim = null; if (!path) return null;
    if (this.wide(path, 1200) && this.predict(b, path, clamp(60 + path.len, 90, 420), need).ok) return { path, s: 0 };
    const q = path.at(26); this.aim = Math.atan2(q.x - b.x, -(q.z - b.z)); return null;
  }
  // 格子の上で最短の道を探す(ダイクストラ法)。岸に近い升ほど遠回りの扱いにして、水路の中ほどを通す
  search(b, need) {
    const R = this.route, n = R.nearest(b.x, b.z), end = this.leg.end === 'anchor', far = Math.min(R.len, n.s + Math.max(420, n.d * 1.7)), G = []; for (let s = n.s + 12; s < far; s += 20) G.push(s); if (far > R.len - 30 && end) G.push(R.len); if (!G.length) return null;
    const P = G.map(s => R.at(s)); let x0 = b.x, x1 = b.x, z0 = b.z, z1 = b.z; for (const p of P) { x0 = Math.min(x0, p.x); x1 = Math.max(x1, p.x); z0 = Math.min(z0, p.z); z1 = Math.max(z1, p.z); }
    const E = Math.max(x1 - x0, z1 - z0), pad = Math.max(130, E * 0.3), h = clamp((E + pad * 2) / 150, 4, 45), w = Math.ceil((x1 - x0 + pad * 2) / h), m = Math.ceil((z1 - z0 + pad * 2) / h); x0 -= pad; z0 -= pad;
    const N = w * m, lim = 3.3 + need + (h > 8 ? h * 0.4 : 0), cost = new Float32Array(N), D = new Float32Array(N).fill(1e9), from = new Int32Array(N).fill(-1), cell = (x, z) => Math.round((z - z0) / h) * w + Math.round((x - x0) / h), near = Math.max(24, h * 2);
    for (let j = 0; j < m; j++) for (let i = 0; i < w; i++) { const x = x0 + i * h, z = z0 + j * h, d = this.nav.dist(x, z); cost[j * w + i] = d >= lim ? 1 + 3 * Math.max(0, 1 - d / (lim + 14)) ** 2 : d > 0.5 && Math.hypot(x - b.x, z - b.z) < near ? 9 : 0; }
    const heap = [], up = (k, v) => { let i = heap.length; heap.push([k, v]); while (i) { const p = (i - 1) >> 1; if (heap[p][0] <= k) break; heap[i] = heap[p]; i = p; } heap[i] = [k, v]; }, pop = () => { const t = heap[0], e = heap.pop(); if (heap.length) { let i = 0; for (;;) { let c = 2 * i + 1; if (c >= heap.length) break; if (c + 1 < heap.length && heap[c + 1][0] < heap[c][0]) c++; if (heap[c][0] >= e[0]) break; heap[i] = heap[c]; i = c; } heap[i] = e; } return t; };
    const s0 = cell(b.x, b.z); D[s0] = 0; up(0, s0); while (heap.length) { const [k, v] = pop(); if (k > D[v]) continue; const i = v % w, j = (v / w) | 0; for (let dj = -1; dj < 2; dj++) for (let di = -1; di < 2; di++) { const a = i + di, e = j + dj; if ((!di && !dj) || a < 0 || e < 0 || a >= w || e >= m) continue; const q = e * w + a; if (!cost[q]) continue; const c = k + h * (di && dj ? 1.4142 : 1) * (cost[q] + (cost[v] || 1)) / 2; if (c < D[q] - 1e-3) { D[q] = c; from[q] = v; up(c, q); } } }
    let best = -1, bc = 1e9; for (let i = 0; i < G.length; i++) { const c = D[cell(P[i].x, P[i].z)] + (far - G[i]); if (c < bc) { bc = c; best = i; } } if (best < 0 || bc > 1e8) return null;
    // 見通せる点だけを残して、なめらかな通過点にする
    const g = P[best], raw = []; for (let v = cell(g.x, g.z); v >= 0; v = from[v]) raw.push([x0 + (v % w) * h, z0 + ((v / w) | 0) * h]); raw.reverse(); raw[0] = [b.x, b.z]; raw[raw.length - 1] = [g.x, g.z];
    const clr = p => this.nav.dist(p[0], p[1]), see = (p, q, lo) => { const L = Math.hypot(q[0] - p[0], q[1] - p[1]); for (let t = 4; t < L; t += 4) if (this.nav.dist(p[0] + (q[0] - p[0]) * t / L, p[1] + (q[1] - p[1]) * t / L) < lo) return false; return true; }, way = [raw[0]];
    for (let i = 0; i < raw.length - 1;) { let j = i + 1, lo = 1e9; for (let k = i + 1; k < raw.length; k++) { if (k > 1) lo = Math.min(lo, clr(raw[k])); if (see(raw[i], raw[k], Math.min(lo, 40) * 0.85)) j = k; else if (k > j + 12) break; } way.push(raw[j]); i = j; }
    const harbour = g.zone === 'harbour', pts = []; for (const p of way) { const q = pts[pts.length - 1]; if (q && p !== way[way.length - 1] && Math.hypot(p[0] - q[0], p[1] - q[1]) < 12) continue; pts.push([p[0], p[1], harbour ? 2.4 : clr(p) < 60 ? 5 : 11, g.zone]); }
    const last = G[best] >= R.len - 1; if (!last) { pts[pts.length - 1][2] = g.v / KN; const iw = Math.ceil(g.w + 0.05); for (let i = iw; i < R.wp.length; i++) if (Math.hypot(R.wp[i][0] - g.x, R.wp[i][1] - g.z) > 12) pts.push(R.wp[i]); } else pts[pts.length - 1][2] = 3;
    return pts.length > 1 ? new Path(pts) : null;
  }
  // 船体の各点が障害物に近いほど強く、離れる向きへ押す(船体座標の前後・左右・回頭)
  push(b, m) { let f = 0, l = 0, t = 0; const s = Math.sin(b.psi), c = Math.cos(b.psi); for (const [lx, lz] of HULL) { const [x, z] = b.toWorld(lx, lz), d = this.nav.dist(x, z); if (d >= m) continue; const [gx, gz] = this.nav.grad(x, z), k = 1 - Math.max(0, d) / m, F = (gx * s - gz * c) * k, L = (gx * c + gz * s) * k; f += F; l += L; t -= (lz * L + lx * F) / 13; } return { f: clamp(f, -1, 1), l: clamp(l, -1, 1), t: clamp(t, -1, 1), on: f || l || t }; }
  // 手動 → 船長。完了までの間も船長が操作量を握る
  takeOver(b) {
    if (this.mode !== 'manual') return true; this.t = 0; this.assist = this.off = false; const p = this.plan(b); this.pending = null; this.blocked = false; this.vcap = 99;
    if (p) { this.path = p.path; this.s = p.s; this.mode = 'follow'; this.reason = ''; return true; }
    this.mode = 'stop'; this.reason = 'blocked'; this.stopSide = this.bestStop(b); return false;
  }
  bestStop(b) {      // 直進・左右のうち、停止までの離隔が最も広いもの
    let best = 0, bd = -1e9; for (const r of [0, -1, 1]) { const g = Object.assign(new Boat(), b), env = { waves: { ...FLAT, sea: this.sea }, nav: this.nav, ghost: true }; let m = 1e9; for (let t = 0; t < 40 && g.u > 0.15; t += 0.2) { g.lever = -0.45; g.rudder = r * Math.min(1, t); g.step(0.2, env); const [x, z] = g.toWorld(0, -13); m = Math.min(m, this.nav.dist(x, z), this.nav.dist(g.x, g.z) - 3); } if (m > bd + (r ? 6 : 0)) { bd = m; best = r; } } return best;
  }
  giveUp() { this.mode = 'manual'; this.blocked = false; this.reason = ''; this.assist = false; this.warnT = 0; }

  // いまの舵のまま delay 秒進み、そこから全力で減速したときの離隔の最小値(m)
  clearStop(b, delay) {
    const g = Object.assign(new Boat(), b), env = { waves: { ...FLAT, sea: this.sea }, nav: this.nav, ghost: true }, k = b.u < 0 ? -1 : 1; let m = 1e9;
    for (let t = 0; t < delay + 40 && (t < delay || g.u * k > 0.3); t += 0.25) { if (t >= delay) g.lever = -0.5 * k; g.step(0.25, env); m = Math.min(m, this.room(g)); }
    return m;
  }
  // 手動操船中の見張り。止まりきれない岸が先にあればまず声をかけ、間に合わなくなる前に速力を落とす
  guard(dt, b, zone) {
    this.guardT -= dt; this.warnT -= dt; if (this.guardT > 0) return; this.guardT = 0.25;
    const v = Math.abs(b.u), hb = zone === 'harbour', need = hb ? 1.5 + 2.5 * clamp(v - 1.1, 0, 1) : zone === 'bay' ? 10 : 24, fast = v > (hb ? 1.1 : 2.1);
    if (this.assist) { if (v < (hb ? 0.35 : 1.6) || this.clearStop(b, 3) > need + 8) { this.assist = false; b.lever = 0; this.warnT = 12; this.say('速力を落としました。舵はお任せします', 'cap'); } return; }
    if (!fast) return;
    if (this.clearStop(b, zone === 'harbour' ? 1.2 : 0.8) < need) { this.assist = true; this.say('近すぎます。いったん速力を落とします', 'warn'); }
    else if (this.warnT <= 0 && this.clearStop(b, 6) < need) { this.warnT = 15; this.say('この先は岸です。速力を落とすか、舵を切ってください', 'warn'); }
  }

  step(dt, b, { warp = 1, wind } = {}) {
    this.t += dt; b.thrLat = 0; b.thrYaw = 0;
    const m = this.mode;
    if (m === 'moored') { b.lever = 0; b.rudder = 0; return; }
    if (m === 'manual') return;
    if (m === 'undock') { b.lever = 0; b.rudder = 0; if (this.t > 5) { this.mode = 'follow'; this.t = 0; } return; }
    if (m === 'follow') {
      this.scanT -= dt; if (this.scanT <= 0) {
        this.scanT = 0.25; const d = this.scan(b, this.path, this.s, warp), was = this.blocked; this.blocked = d < Infinity;
        this.vcap = this.blocked ? Math.sqrt(Math.max(0, 2 * 0.17 * (d - 30))) : 99;
        if (this.blocked && !was) this.say('前方に障害物があります。手前で停めます', 'warn'); if (!this.blocked && was) this.say('進路が開きました。進みます', 'cap');
      }
      const c = this.steer(b, this.path, this.s, warp, this.vcap); this.s = c.s; this.xte = c.d; b.rudder = c.rudder; b.lever = c.lever; b.thrYaw = c.yaw; this.vref = c.v;
      if (this.blocked && this.vcap < 0.4 && Math.abs(b.u) < 0.4) {      // 止まったまま開かなければ、よけて通る道を探す
        b.lever = 0; b.thrLat = clamp(-b.v * 3, -1, 1); this.stuckT = (this.stuckT || 0) + dt;
        if (this.stuckT > 20) { this.stuckT = 0; const p = this.plan(b); if (p && p.path !== this.path) { this.path = p.path; this.s = p.s; this.blocked = false; this.vcap = 99; this.say('よけて進みます', 'cap'); } else { this.mode = 'hold'; this.t = 0; this.off = false; } return; }
      } else this.stuckT = 0;
      if (this.path.len - this.s < 16 && Math.abs(b.u) < 0.7) { if (this.leg.end === 'anchor') this.drop(b); }
      return;
    }
    if (m === 'stop' || m === 'hold') {
      b.rudder = m === 'stop' ? this.stopSide * clamp(b.u / 3, 0, 1) - 3 * b.r : clamp(-3 * b.r, -1, 1); b.lever = clamp(-0.09 * b.u - (b.u > 2 ? 0.12 : 0), -0.5, 0.2);
      if (m === 'stop' && Math.abs(b.u) < 0.25) { this.mode = 'hold'; this.t = 0; this.say('停まりました。進める向きになったら航路へ戻ります', 'cap'); }
      if (m === 'hold') {
        if (this.canAnchor(b) && this.nearEnd(b) < 130) { this.drop(b); return; }
        // 狭くて通れないときは、障害物から離れながら、出ていく道の方へ船首を向ける
        const harbour = this.route.at(this.route.nearest(b.x, b.z).s).zone === 'harbour', P = this.push(b, harbour ? 8 : 34), e = this.aim == null ? 0 : wrap(this.aim - b.psi), uf = 1.2 * P.f;
        if ((P.on || Math.abs(e) > 0.3) && !this.off) { this.off = true; this.say('いったん離して、向きを変えます', 'cap'); }
        b.rudder = 0; b.lever = P.on ? clamp(speedLever(uf) + 0.2 * (uf - b.u), -0.5, 0.2) : clamp(-0.09 * b.u, -0.5, 0.2); b.thrLat = clamp(1.5 * P.l - b.v * (P.on ? 1.2 : 3), -1, 1); b.thrYaw = clamp(1.1 * e + 1.6 * P.t - 12 * b.r, -0.6, 0.6);
        if (this.t > 4) { this.t = 0; const p = this.plan(b); if (p) { this.path = p.path; this.s = p.s; this.mode = 'follow'; this.reason = ''; this.off = false; this.say('進路が開きました。航路へ戻ります', 'cap'); } } }
      return;
    }
    if (m === 'anchoring') { b.rudder = 0; b.lever = this.t < 14 ? -0.10 : 0; const a = this.anchor; a.len = Math.min(a.full, 9 + this.t * 2.1); if (a.len >= a.full && this.t > 20) { this.mode = 'anchored'; this.t = 0; this.say('錨が利きました。機関を止めます。ゆっくりどうぞ', 'cap'); this.onAnchored?.(); } return; }
    if (m === 'anchored') { b.lever = 0; b.rudder = 0; return; }
    if (m === 'weigh') { const a = this.anchor; b.rudder = 0; b.lever = 0.04; if (a) a.len = Math.max(6, a.len - dt * 2.4); if (this.t > 20) { this.anchor = null; this.t = 0; const p = this.plan(b) || { path: this.route, s: this.route.nearest(b.x, b.z).s }; this.path = p.path; this.s = p.s; this.mode = 'follow'; } }
  }
  // 停泊地の近くで十分遅ければ手動でも投錨できる
  nearEnd(b) { const e = this.route.at(this.route.len); return Math.hypot(b.x - e.x, b.z - e.z); }
  canAnchor(b) { const e = this.route.at(this.route.len); return this.leg.end === 'anchor' && Math.hypot(b.x - e.x, b.z - e.z) < 190 && Math.abs(b.u) < 1.3 && this.nav.dist(b.x, b.z) > 55; }
  drop(b) { const [x, z] = b.toWorld(0, -12.8); this.anchor = { x, z, len: 9, full: 46 }; this.mode = 'anchoring'; this.t = 0; this.say('投錨します', 'cap'); this.onDrop?.(); }
}
