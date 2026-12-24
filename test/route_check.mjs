// 航路の実測: 船長任せで出港から停泊まで走らせ、離隔・速力・区間ごとの時間を出す
import { loadNav } from './util.mjs'; import { Sim, KN } from '../web/src/sim.js';
const nav = loadNav(), warp = +(process.argv[2] || 4), s = new Sim(nav, { warpMax: warp }); s.wait = 175; const dt = 1 / 30; let t = 0, last = '', min = {}, rows = [], vmax = {};
console.log('航路長', (s.captain.route.len / 1852).toFixed(2), '海里');
while (t < 3600 && s.captain.mode !== 'anchored') { s.step(dt, {}); t += dt; const z = s.zone; if (z.zone !== last) { rows.push([z.zone, t, s.clock]); last = z.zone; }
  const pts = [[0, -13.4], [3.3, -5], [-3.3, -5], [3.3, 8], [-3.3, 8], [0, 13.5]].map(p => nav.dist(...s.boat.toWorld(...p))), d = Math.min(...pts); min[z.zone] = Math.min(min[z.zone] ?? 1e9, d); vmax[z.zone] = Math.max(vmax[z.zone] ?? 0, s.boat.u / KN);
  for (const e of s.events.splice(0)) if (e.type === 'say') console.log(`  ${(t / 60).toFixed(1)}分  ${(s.boat.u / KN).toFixed(1)}kn w=${z.w.toFixed(1)}  ${e.text}`); }
for (let i = 0; i < rows.length; i++) console.log(rows[i][0].padEnd(8), '開始', (rows[i][1] / 60).toFixed(1), '分  所要', (((rows[i + 1]?.[1] ?? t) - rows[i][1]) / 60).toFixed(1), '分  最高', vmax[rows[i][0]].toFixed(1), 'kn  最小離隔', min[rows[i][0]].toFixed(1), 'm');
console.log('合計', (t / 60).toFixed(1), '分  終了', s.captain.mode, '時計', (s.clock / 3600).toFixed(2), '位置', s.boat.x.toFixed(0), s.boat.z.toFixed(0), '水深', nav.depth(s.boat.x, s.boat.z).toFixed(1));
