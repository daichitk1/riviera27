// 間取りと航路を JSON にして、Python 側(艇のモデル・沿岸の加工)へ渡す
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
import * as L from '../web/src/layout.js'; import { LEG1, Path } from '../web/src/route.js';
const root = path.dirname(path.dirname(fileURLToPath(import.meta.url))), out = {};
for (const k of ['LOA', 'BEAM', 'Y', 'FLOORS', 'COLLIDERS', 'DOOR', 'SEATS', 'LIGHTS', 'SWITCHES', 'LOCKED', 'START']) out[k] = L[k];
out.half = []; for (let z = -13.5; z <= 13.5001; z += 0.1) out.half.push([+z.toFixed(2), L.halfBeam(z), L.sideDeckY(z)]);
const p = new Path(LEG1.pts, { step: 25 }); out.route = p.P.map(q => [q.x, q.z, q.zone]);
fs.writeFileSync(path.join(root, 'data/work/layout.json'), JSON.stringify(out));
console.log('layout.json', out.half.length, '断面', out.route.length, '点の航路');
