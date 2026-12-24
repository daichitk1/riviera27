// 実際の海況(Open-Meteo)。読めないときは保存済みの値へ切り替える。位置はゲームの海域の固定値で、利用者の情報は送らない。
import { SEAS } from './waves.js';
const Q = 'latitude=43.67&longitude=7.38', M = `https://marine-api.open-meteo.com/v1/marine?${Q}&current=wave_height,wave_direction,wave_period,ocean_current_velocity,ocean_current_direction`, W = `https://api.open-meteo.com/v1/forecast?${Q}&current=wind_speed_10m,wind_direction_10m,cloud_cover&wind_speed_unit=ms`;
const num = (v, a, b, d) => Number.isFinite(+v) && v !== null ? Math.min(b, Math.max(a, +v)) : d;
export const hosted = () => typeof globalThis.claude?.use === 'function';       // claude.ai の公開ページでは外部への通信ができない
export async function realSea(ms = 6000) {
  if (hosted()) return { sea: SEAS.saved, live: false }; const ab = new AbortController(), t = setTimeout(() => ab.abort(), ms);
  try { const [m, w] = (await Promise.all([M, W].map(u => fetch(u, { signal: ab.signal }).then(r => { if (!r.ok) throw 0; return r.json(); })))).map(o => o.current); const hs = num(m.wave_height, .05, 1.6, NaN); if (!Number.isFinite(hs)) throw 0; return { live: true, sea: { id: 'live', name: '実際の海況', hs, tp: num(m.wave_period, 2, 9, 4), from: num(m.wave_direction, 0, 360, 200), wind: num(w.wind_speed_10m, 0, 14, 3), windFrom: num(w.wind_direction_10m, 0, 360, 210), cur: num(m.ocean_current_velocity, 0, 3, .5) / 3.6, curTo: num(m.ocean_current_direction, 0, 360, 230), cloud: num(w.cloud_cover, 0, 100, 30) / 100, seed: 27 } }; }
  catch { return { sea: SEAS.saved, live: false }; } finally { clearTimeout(t); }
}
