// 合格条件2: 舵を切っている最中を含め10回連続で交代できる。寝室にいても目的地で止まる。障害物で進めない場合も試す
import { loadNav, rep } from './util.mjs'; import { Sim, KN } from '../web/src/sim.js'; import { rng } from '../web/src/waves.js';
const nav = loadNav(), dt = 1 / 60, deg = 180 / Math.PI, clearance = s => Math.min(...[[0, -13.4], [3.3, -5], [-3.3, -5], [3.3, 8], [-3.3, 8], [0, 13.5]].map(p => nav.dist(...s.boat.toWorld(...p))));
const says = s => { const a = s.events.filter(e => e.type === 'say').map(e => e.text); s.events.length = 0; return a; };
{ // --- 10回連続の交代。毎回、舵を一杯に切った状態や加減速の途中で渡す
  const s = new Sim(nav, { start: 'offshore', warpMax: 4 }), r = rng(5); let okAll = true, jumpMax = 0, xteMax = 0, back = 0, minC = 1e9, log = []; s.player.place(0.4, -2.45, 'main', 0);
  for (let i = 0; i < 10; i++) {
    s.act({ kind: 'seat', id: 'helm' }); for (let t = 0; t < 1.2; t += dt) s.step(dt); const seatOnly = s.captain.mode === 'follow';     // 着席だけなら船長が続行
    const u0 = s.boat.u, st0 = s.boat.steer, lv0 = s.boat.lever; const took = s.takeHelm(); const keep = Math.abs(s.boat.u - u0) < 1e-9 && s.boat.steer === st0 && s.boat.lever === lv0;
    const rud = i % 2 ? 1 : -1, hard = i % 3 !== 2, T = 4 + r() * 7; let mid = 0; for (let t = 0; t < T; t += dt) { s.step(dt, { rud: hard ? rud : rud * 0.4, thr: i % 4 === 3 ? -0.6 : i % 4 === 1 ? 0.5 : 0 }); minC = Math.min(minC, clearance(s)); } mid = s.boat.rudder;
    const h0 = s.boat.psi, e0 = s.captain.route.nearest(s.boat.x, s.boat.z).d; const gave = s.standUp(); const seatedDuring = s.player.mode === 'seat'; for (let t = 0; t < 2.6; t += dt) s.step(dt); const stood = s.player.mode === 'walk' && s.captain.mode !== 'manual';
    let tb = 0; while (tb < 120) { s.step(dt); tb += dt; minC = Math.min(minC, clearance(s)); if (s.captain.route.nearest(s.boat.x, s.boat.z).d < 12 && tb > 5) break; }
    const ok = seatOnly && took && keep && gave && seatedDuring && stood && tb < 120; okAll &&= ok; xteMax = Math.max(xteMax, e0); back = Math.max(back, tb); log.push(`${i + 1}:${ok ? '○' : '×'}(舵${(mid * 35).toFixed(0)}° 回頭${(s.boat.r * deg).toFixed(0)} 逸脱${e0.toFixed(0)}m 復帰${tb.toFixed(0)}s)`);
    s.player.place(0.4, -2.45, 'main', 0); for (let t = 0; t < 4; t += dt) s.step(dt);
  }
  rep('10回連続で交代', okAll, log.join(' ')); rep('速力・舵を引き継ぎ、着席だけなら船長が続行', okAll); rep('交代中の接触なし', minC > 20, `最小離隔 ${minC.toFixed(0)}m`);
}
{ // --- 寝室で過ごしていても到着して止まる。到着の知らせは1回だけ
  const s = new Sim(nav, { start: 'offshore', warpMax: 4 }); s.player.place(1.35, 3.4, 'lower', 0); s.act({ kind: 'seat', id: 'bedS' }); let t = 0, arrive = 0, minC = 1e9, moved = false; while (t < 1500 && s.captain.mode !== 'anchored') { s.step(dt); t += dt; minC = Math.min(minC, clearance(s)); for (const e of s.events.splice(0)) if (e.type === 'arriveSoon') arrive++; }
  moved = s.player.seat?.id !== 'bedS'; for (let k = 0; k < 60 * 60; k++) s.step(dt); const e = s.captain.route.at(1e9), d = Math.hypot(s.boat.x - e.x, s.boat.z - e.z);
  rep('寝室にいても目的地で停まる', s.captain.mode === 'anchored' && s.boat.sog < 0.3 && d < 90, `${(t / 60).toFixed(1)}分で投錨、1分後の対地速力 ${(s.boat.sog / KN).toFixed(2)}kn、停泊点から${d.toFixed(0)}m`); rep('到着の知らせは一度だけ、強制移動なし', arrive === 1 && !moved); rep('航程中の接触なし', minC > 40, `最小離隔 ${minC.toFixed(0)}m`);
}
{ // --- 航路上に障害物: 手前で停まり、どけば進む
  const s = new Sim(nav, { start: 'offshore', warpMax: 4 }); const q = s.captain.route.at(s.captain.s + 2600), ob = { x: q.x, z: q.z, r: 30 }; nav.extra.push(ob); let t = 0, min = 1e9; while (t < 420) { s.step(dt); t += dt; min = Math.min(min, clearance(s)); if (s.captain.blocked && s.boat.u < 0.15 && t > 20) break; } const w = s.warp, tx = says(s);
  rep('進路上の障害物の手前で停まる', s.boat.u < 0.3 && min > 4, `停止時の離隔 ${clearance(s).toFixed(0)}m、時間短縮 ${w.toFixed(1)}倍、「${tx.filter(x => x.includes('障害物'))[0]}」`); nav.extra.length = 0; for (let k = 0; k < 60 * 40; k++) s.step(dt); rep('障害物がなくなると再び進む', s.boat.u > 5, `${(s.boat.u / KN).toFixed(0)}kn 「${says(s).filter(x => x.includes('進路'))[0]}」`);
}
{ // --- 航路外で離席、復帰線上が塞がれている: 減速停止して知らせる
  const s = new Sim(nav, { start: 'offshore', warpMax: 1 }), b = s.boat; b.x = 1500; b.z = -1350; b.psi = 0.1; b.u = 9 * KN; b.lever = b.power = 0.37; s.captain.mode = 'manual'; s.player.seatNow('helm'); for (let a = 0; a < 360; a += 12) nav.extra.push({ x: 1500 + Math.cos(a / deg) * 130, z: -1380 + Math.sin(a / deg) * 130, r: 16 }); s.standUp(); let min = 1e9, t = 0; while (t < 60) { s.step(dt); t += dt; min = Math.min(min, clearance(s)); } const tx = says(s);
  rep('復帰線が塞がれていれば停止を優先', s.captain.mode === 'hold' && Math.abs(b.u) < 0.3 && min > 0, `最小離隔 ${min.toFixed(0)}m 「${tx.find(x => x.includes('ふさがれ'))}」`); rep('引き継ぎ後に立てる', s.player.mode === 'walk'); nav.extra.length = 0; for (let k = 0; k < 60 * 60; k++) s.step(dt); rep('塞ぎが解けると航路へ戻る', s.captain.mode === 'follow', `「${says(s).find(x => x.includes('開きました'))}」`);
}
{ // --- 岸に向けたまま離席
  const s = new Sim(nav, { start: 'offshore', warpMax: 1 }), b = s.boat; b.x = 420; b.z = -1150; b.psi = 0; b.u = 14 * KN; b.lever = b.power = 0.55; s.captain.mode = 'manual'; s.player.seatNow('helm'); const d0 = clearance(s); s.standUp(); let min = 1e9; for (let t = 0; t < 120; t += dt) { s.step(dt); min = Math.min(min, clearance(s)); } rep('岸へ14ノットで向かう途中の離席でも接触しない', min > 15, `離席時 ${d0.toFixed(0)}m → 最小 ${min.toFixed(0)}m、${s.captain.mode}`);
}
