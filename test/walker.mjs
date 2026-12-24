// 経路を歩く試験用の歩行者。プレイヤーと同じ入力(前後左右・向き・E)だけを使う
import { PATHS, DOOR } from '../web/src/layout.js';
export class Walker {
  constructor(sim, name) { this.sim = sim; this.load(name); this.trips = 0; this.stuck = 0; }
  load(name, rev = false) { this.name = name; this.rev = rev; this.q = rev ? [...PATHS[name]].reverse() : [...PATHS[name]]; this.i = 0; this.best = 1e9; }
  get done() { return this.i >= this.q.length; }
  // 1ステップの入力を返す
  step(dt) {
    const p = this.sim.player, w = this.q[this.i]; if (!w) return {};
    if (w.door) { const d = this.sim.doors.d[w.door]; if (d.to < 0.5) this.sim.act({ kind: 'door', id: w.door }); if (d.a > 0.98) { this.i++; this.best = 1e9; } return {}; }
    const dx = w[0] - p.x, dz = w[1] - p.z, L = Math.hypot(dx, dz); if (L < 0.16) { this.i++; this.best = 1e9; this.stuck = 0; return this.step(dt); }
    if (L < this.best - 0.01) { this.best = L; this.stuck = 0; } else this.stuck += dt;
    let e = ((Math.atan2(dx, -dz) * 180 / Math.PI - p.yaw) % 360 + 540) % 360 - 180; p.yaw += Math.max(-300 * dt, Math.min(300 * dt, e));       // 向きはマウス相当
    return { f: Math.abs(e) < 40 ? Math.min(1, L * 2.5) : 0, s: 0 };
  }
}
