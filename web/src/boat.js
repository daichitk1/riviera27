// 船体運動。前後・左右・回頭は3自由度、上下・縦揺れ・横揺れは船首/船尾/両舷の水位差から求める。
// 値の目安: 満載約93t、巡航上限24ノット、最高28ノット (企画書の公表値)。旋回・燃費は未検証の近似。
import { Y } from './layout.js';
export const KN = 0.514444, VMAX = 28 * KN;
const clamp = (v, a, b) => v < a ? a : v > b ? b : v, lerp = (a, b, t) => a + (b - a) * t, ss = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };

export function leverSpeed(l) { return l >= 0 ? VMAX * Math.pow(l, 1.15) : -4.2 * Math.pow(-l, 1.1); }     // レバー位置→定常速力(m/s)
export function speedLever(v) { return v >= 0 ? Math.pow(clamp(v / VMAX, 0, 1), 1 / 1.15) : -Math.pow(clamp(-v / 4.2, 0, 1), 1 / 1.1); }
function drag(u) { const a = Math.abs(u); return Math.sign(u) * (0.0040 * a * a + 0.020 * a + 0.13 * Math.exp(-(((a - 7.6) / 2.4) ** 2)) * Math.min(1, a / 2)); }   // m/s^2。7〜8m/sに滑走前の抵抗の山

export class Boat {
  constructor() {
    this.x = 0; this.z = 0; this.psi = 0;            // 地理位置(m)と船首方位(rad, 北0・東正)
    this.u = 0; this.v = 0; this.r = 0;              // 対水の前後・左右速度、回頭角速度
    this.lever = 0; this.rudder = 0;                 // 指令 -1..1
    this.power = 0; this.steer = 0;                  // 実際の出力・舵 (遅れあり)
    this.thrLat = 0; this.thrYaw = 0;                // スラスター -1..1
    this.heave = 0; this.pitch = 0; this.roll = 0; this.dh = 0; this.dp = 0; this.dr = 0;
    this.wx = 0; this.wz = 0;                        // 時間短縮で余分に進んだ量。水の座標 = 地理座標 - (wx,wz)
    this.sog = 0; this.cog = 0; this.dist = 0; this.hit = 0;
  }
  fwd() { return [Math.sin(this.psi), -Math.cos(this.psi)]; }
  get knots() { return this.u / KN; }
  toWorld(lx, lz) { const s = Math.sin(this.psi), c = Math.cos(this.psi); return [this.x + c * lx - s * lz, this.z + s * lx + c * lz]; }

  step(dt, env) {
    const { waves, nav, warp = 1, moored = false, anchor = null, ghost = false } = env, sea = waves.sea;
    // --- 操作の遅れ ---
    const dl = clamp(this.lever - this.power, -dt * 0.42, dt * 0.36); this.power += dl;
    const ds = clamp(this.rudder - this.steer, -dt * 0.9, dt * 0.9); this.steer += ds;
    // --- 前後 ---
    const u = this.u, us = leverSpeed(this.power);
    let ax = clamp(drag(us) - drag(u) + 0.16 * (us - u), -0.50, 0.38);          // 定常では us に落ち着く。0→20ノットで約30秒
    // --- 回頭と横滑り ---
    const au = Math.abs(u), del = this.steer * 0.61, wash = Math.max(0, us - u) * 0.9, uw = Math.max(0, u) + wash * (us > 0 ? 1 : 0);
    const eff = 1 / (1 + 0.5 * (au / 9) ** 2), low = 1 - ss(1.6, 4.2, au);
    let ar = 6.9e-4 * del * uw * uw * eff - 2.4e-4 * del * Math.min(0, u) ** 2 - (0.035 * au + 0.085) * this.r;
    ar += low * (this.steer * 0.0052 * (0.35 + 0.65 * Math.abs(this.power)) + this.thrYaw * 0.0105);   // 低速は左右の推力差とスラスター
    let av = -(0.10 + 0.32 * au) * this.v - 0.25 * Math.abs(this.v) * this.v - 0.42 * this.r * u + this.thrLat * 0.055 * low;
    // --- 風 ---
    const wf = (sea.windFrom + 180) * Math.PI / 180 - this.psi, W = sea.wind * (nav ? lerp(0.45, 1, nav.shelter(this.x, this.z)) : 1);
    const wa = Math.cos(wf) * W - u, wb = Math.sin(wf) * W - this.v, wn = Math.hypot(wa, wb);
    if (!moored) { ax += 2.0e-4 * wn * wa; av += 6.0e-4 * wn * wb; }
    // --- 錨: 鎖が張ると引き戻し、船首を錨へ向ける ---
    if (anchor) {
      const [bx, bz] = this.toWorld(0, -12.6), ex = anchor.x - bx, ez = anchor.z - bz, d = Math.hypot(ex, ez) || 1, slack = d - anchor.len;
      if (slack > -anchor.len * 0.35) {
        const pull = clamp((slack + anchor.len * 0.35) * 0.004, 0, 0.22), s = Math.sin(this.psi), c = Math.cos(this.psi), nx = ex / d, nz = ez / d;
        const f = nx * s - nz * c, l = nx * c + nz * s; ax += pull * f - 0.05 * u; av += pull * l * 0.8; ar += pull * l * 0.055;
      }
    }
    this.u += ax * dt; this.v += av * dt; this.r += ar * dt;
    if (Math.abs(this.power) < 0.01 && Math.abs(this.u) < 0.02) this.u *= 1 - Math.min(1, dt * 0.5);
    this.r = clamp(this.r, -0.16, 0.16);
    if (moored) { this.u *= 1 - Math.min(1, dt * 2); this.v *= 1 - Math.min(1, dt * 2); this.r *= 1 - Math.min(1, dt * 2); }
    this.psi += this.r * dt;
    // --- 位置: 船速は地理座標に一度だけ足す。短縮分は wx,wz にも足して、水面は等速のまま流れる ---
    const s = Math.sin(this.psi), c = Math.cos(this.psi), cu = moored || anchor ? 0 : sea.cur * (nav ? ss(0.12, 0.7, nav.shelter(this.x, this.z)) : 1), ct = sea.curTo * Math.PI / 180;
    const vx = this.u * s + this.v * c + cu * Math.sin(ct), vz = -this.u * c + this.v * s - cu * Math.cos(ct);
    this.x += vx * dt * warp; this.z += vz * dt * warp; this.wx += vx * dt * (warp - 1); this.wz += vz * dt * (warp - 1);
    this.sog = Math.hypot(vx, vz); if (this.sog > 0.05) this.cog = Math.atan2(vx, -vz); this.dist += this.sog * dt * warp;
    // --- 接触: 船体の輪郭が岸や他船に入ったら押し戻して止める ---
    this.hit = Math.max(0, this.hit - dt);
    if (nav && !moored && !ghost) {      // ghost: 先読みの計算では接触を起こさない
      let worst = 0, px = 0, pz = 0, lz0 = 0;
      for (const [lx, lz] of HULL_PTS) { const [wx, wz] = this.toWorld(lx, lz), d = nav.dist(wx, wz); if (d < worst) { worst = d; [px, pz] = nav.grad(wx, wz); lz0 = lz; } }
      if (worst < -0.05) {
        this.x += px * -worst * 0.6; this.z += pz * -worst * 0.6;
        const f = px * s - pz * c, l = px * c + pz * s; if (this.u * f < 0) this.u *= -0.12; if (this.v * l < 0) this.v = 0;
        this.r += -Math.sign(lz0) * l * 0.01; this.r = clamp(this.r, -0.04, 0.04);
        if (this.hit <= 0) this.bump = Math.min(1, Math.abs(this.u) / 2 + 0.3); this.hit = 1.2;
      }
    }
    if (!ghost) this.attitude(dt, env);
  }
  // 船首・船尾・両舷と中央の水位から目標姿勢を出し、固有周期の振動系で追わせる
  attitude(dt, { waves, nav, moored = false }) {
    const sh = nav ? nav.shelter(this.x, this.z) : 1, x = this.x - this.wx, z = this.z - this.wz, s = Math.sin(this.psi), c = Math.cos(this.psi);
    const H = (lx, lz) => waves.height(x + c * lx - s * lz, z + s * lx + c * lz, sh);
    const b1 = H(0, -10), b2 = H(0, -5), m = H(0, 0), a1 = H(0, 5), a2 = H(0, 10), P = (H(-2.7, -4) + H(-2.7, 4)) / 2, S = (H(2.7, -4) + H(2.7, 4)) / 2;
    const au = Math.abs(this.u), plane = ss(6.5, 11.5, au), hump = Math.exp(-(((au - 7.8) / 2.6) ** 2));
    const tH = (b1 + b2 + m + a1 + a2) / 5 * (1 - 0.25 * plane) - 0.09 * hump + 0.17 * plane;
    const tP = ((b1 - a2) / 20 * 0.7 + (b2 - a1) / 10 * 0.3) * (1 - 0.35 * plane) + 0.052 * hump + 0.032 * plane;   // 船首上げが正
    const lean = this.u * this.r;                                                                                     // 旋回加速度
    const tR = (P - S) / 5.4 * 0.75 + lean * lerp(-0.02, 0.125, ss(4.5, 9, au)) + (moored ? 0 : this.v * 0.01);       // 右舷下げが正。滑走時は内側へ傾く
    const osc = (y, dy, t, T, zeta) => { const w = 2 * Math.PI / T; return dy + (w * w * (t - y) - 2 * zeta * w * dy) * dt; };
    this.dh = osc(this.heave, this.dh, tH, 2.6, 0.55); this.heave += this.dh * dt;
    this.dp = osc(this.pitch, this.dp, tP, 2.9, 0.50); this.pitch += this.dp * dt;
    this.dr = osc(this.roll, this.dr, tR, 4.2, 0.32); this.roll += this.dr * dt;
  }
}
export const HULL_PTS = [[0, -13.4], [1.6, -11], [-1.6, -11], [2.9, -6.5], [-2.9, -6.5], [3.3, 0], [-3.3, 0], [3.3, 7], [-3.3, 7], [3.0, 13.4], [-3.0, 13.4], [0, 13.5]];

// 船体座標の点を世界座標へ。描画と試験の両方がこの合成を使う。
export function shipMatrix(b, k = 1) {          // k = 揺れの見せ方(揺れ軽減)
  const h = b.psi, p = b.pitch * k, r = b.roll * k, ch = Math.cos(h), sh = Math.sin(h), cp = Math.cos(p), sp = Math.sin(p), cr = Math.cos(r), sr = Math.sin(r);
  // 横揺れ(右舷下げ+) → 縦揺れ(船首上げ+) → 方位 の順
  const rl = [[cr, sr, 0], [-sr, cr, 0], [0, 0, 1]], pt = [[1, 0, 0], [0, cp, -sp], [0, sp, cp]], yw = [[ch, 0, -sh], [0, 1, 0], [sh, 0, ch]];
  const mul = (A, B) => A.map(a => [0, 1, 2].map(j => a[0] * B[0][j] + a[1] * B[1][j] + a[2] * B[2][j]));
  return { R: mul(yw, mul(pt, rl)), t: [b.x, b.heave * k, b.z] };
}
export function apply(M, p) { const R = M.R, t = M.t; return [0, 1, 2].map(i => R[i][0] * p[0] + R[i][1] * p[1] + R[i][2] * p[2] + t[i]); }
export { Y };
