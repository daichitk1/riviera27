// 出発位置から実際に歩いて届く地点を全部集めて data/work/walk.json へ書く(プレイヤーの移動処理そのものを使う)。
// 使い方: node check_yacht.mjs のあと、python check_yacht.py
import fs from 'node:fs'; import path from 'node:path'; import { SEATS } from '../web/src/layout.js'; import { Sim } from '../web/src/sim.js'; import { ROOT, loadNav } from '../test/util.mjs';
const sim = new Sim(loadNav(), {}), p = sim.player, ST = 0.08, seen = new Set(), walk = [], q = [];
for (const d of Object.values(sim.doors.d)) d.to = d.a = 1;
const add = () => { const k = [Math.round(p.x / ST), Math.round(p.z / ST), Math.round(p.y / 0.6)].join(); if (seen.has(k)) return; seen.add(k); q.push([p.x, p.z, p.y]); walk.push([+p.x.toFixed(4), +p.y.toFixed(4), +p.z.toFixed(4), p.floor.id]); };
p.place(0, 10, 'main', 0); add();
for (let i = 0; i < q.length; i++) for (let a = 0; a < 8; a++) { [p.x, p.z, p.y] = q[i]; const t = a * Math.PI / 4; if (p.tryMove(p.x + Math.sin(t) * ST, p.z + Math.cos(t) * ST)) add(); }
const count = {}; for (const w of walk) count[w[3]] = (count[w[3]] || 0) + 1;
fs.writeFileSync(path.join(ROOT, 'data/work/walk.json'), JSON.stringify({ walk, seats: SEATS.map(s => [s.p[0], s.y + s.eye, s.p[1], s.id]) }));
console.log(walk.length, '地点', JSON.stringify(count));
