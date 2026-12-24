// 合格条件1: 24ノット相当で10分間、直進・旋回・減速中に各経路を往復できる。静止時の床とのずれ5cm以内。落下や視点飛びがない
import { loadNav, rep } from './util.mjs'; import { Sim, KN } from '../web/src/sim.js'; import { Walker } from './walker.mjs'; import { SEAS } from '../web/src/waves.js'; import { apply, shipMatrix } from '../web/src/boat.js';
import { Path } from '../web/src/route.js'; import { floorHeight, FLOORS, PATHS } from '../web/src/layout.js';
const nav = loadNav(), dt = 1 / 60; nav.dist = () => 3000; nav.shelter = () => 1;      // 何もない海面
for (const seaId of (process.argv[2] || 'fair,swell').split(',')) {
  const s = new Sim(nav, { sea: SEAS[seaId], warpMax: 1 }), c = s.captain, b = s.boat; c.mode = 'manual'; b.x = b.z = 0; b.psi = 0; b.lever = b.power = 0.875; b.u = 24 * KN; s.leg = { ...s.leg, calls: [] };
  let t = 0, maxDrift = 0, maxStep = 0, maxVy = 0, falls = 0, vmin = 99, vmax = 0, turnMax = 0, rollMax = 0, trips = {}, still = null, stillT = 0, moving = 0, prev = null, off = 0, stuck = 0; const phases = {}, names = ['roof', 'cabin', 'bow'];
  s.player.place(0.2, -2.45, 'main', 0); let w = new Walker(s, 'roof'), k = 0, rev = false;
  while (t < 600) {
    // 企画の「直進・旋回・減速」を順に繰り返す。操作は手動操船と同じ入力
    const ph = t % 120 < 35 ? '直進' : t % 120 < 80 ? '旋回' : t % 120 < 95 ? '減速' : '再加速'; b.rudder = ph === '旋回' ? (Math.floor(t / 120) % 2 ? -1 : 1) * (t % 40 < 22 ? 0.95 : -0.6) : -2 * b.r; b.lever = ph === '減速' ? 0.22 : 0.875;
    let inp = {}; if (stillT > 0) { stillT -= dt; const foot = s.footWorld(), mark = apply(shipMatrix(b), still); maxDrift = Math.max(maxDrift, Math.hypot(foot[0] - mark[0], foot[1] - mark[1], foot[2] - mark[2])); }
    else { inp = w.step(dt); moving += dt; if (Math.random() < dt / 7) { still = null; } }
    s.helmingLock = 1; const hold = b.lever, rud = b.rudder; s.leaving = { t: 9e9 }; s.step(dt, inp); b.lever = hold; b.rudder = rud; t += dt; s.events.length = 0;
    if (still === null && w.sim.player.mode === 'walk') { s.player.vx = s.player.vz = 0; still = [s.player.x, s.player.y, s.player.z]; stillT = 1.5; }
    const p = s.player, e = p.eyePos, sup = Math.max(...FLOORS.filter(f => p.x >= f.x0 - 1e-6 && p.x <= f.x1 + 1e-6 && p.z >= f.z0 - 1e-6 && p.z <= f.z1 + 1e-6 && !(f.not && p.x > f.not.x0 && p.x < f.not.x1 && p.z > f.not.z0 && p.z < f.not.z1)).map(f => floorHeight(f, p.x, p.z)).filter(h => h <= p.y + 0.3)); off = Math.max(off, Math.abs(p.y - sup));
    if (prev) { const d = Math.hypot(e[0] - prev[0], e[1] - prev[1], e[2] - prev[2]); maxStep = Math.max(maxStep, d); maxVy = Math.max(maxVy, Math.abs(e[1] - prev[1]) / dt); if (e[1] - prev[1] < -0.05) falls++; } prev = e;
    vmin = Math.min(vmin, b.u / KN); vmax = Math.max(vmax, b.u / KN); turnMax = Math.max(turnMax, Math.abs(b.r) * 180 / Math.PI); rollMax = Math.max(rollMax, Math.abs(b.roll) * 180 / Math.PI); stuck = Math.max(stuck, w.stuck);
    if (w.done) { const key = names[k] + (rev ? '復' : '往'); trips[key] = (trips[key] || 0) + 1; (phases[names[k]] ??= new Set()).add(ph); if (!rev) { rev = true; w.load(names[k], true); } else { rev = false; k = (k + 1) % 3; const a = PATHS[names[k]][0]; w.load(names[k]); w.q.unshift(...(names[k] === 'cabin' ? [[0, 0.4], [-0.35, 3.0]] : names[k] === 'bow' ? [[-0.9, 0.9], [-0.4, 3.0]] : [[0.15, 8.6], [0.15, 6.8], [-0.4, 3.0], [-0.4, 0.2], [-0.45, -1.8]])); } }
    else (phases[w.name] ??= new Set()).add(ph);
  }
  console.log(`--- 海況: ${SEAS[seaId].name} (波高${SEAS[seaId].hs}m)  速力 ${vmin.toFixed(1)}〜${vmax.toFixed(1)}kn  最大回頭 ${turnMax.toFixed(1)}度/秒  最大横傾斜 ${rollMax.toFixed(1)}度  歩行 ${s.player.walked.toFixed(0)}m`);
  rep('3経路をすべて往復', names.every(n => trips[n + '往'] >= 1 && trips[n + '復'] >= 1), JSON.stringify(trips));
  rep('直進・旋回・減速のどの区間でも歩行', names.every(n => ['直進', '旋回', '減速'].every(q => phases[n].has(q))), names.map(n => n + ':' + [...phases[n]].join('')).join(' '));
  rep('静止時の床とのずれ 5cm以内', maxDrift < 0.05, `最大 ${(maxDrift * 100).toFixed(4)}cm (世界座標で比較)`);
  rep('歩行中も足が床から離れない', off < 0.02, `最大 ${(off * 100).toFixed(2)}cm`);
  rep('落下・段差での視点飛びなし', falls === 0 && maxStep < 0.06, `1/60秒の最大移動 ${(maxStep * 100).toFixed(1)}cm  上下 ${maxVy.toFixed(2)}m/秒`);
  rep('立ち往生なし', stuck < 6, `最長 ${stuck.toFixed(1)}秒`);
}
