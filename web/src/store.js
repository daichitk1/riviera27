// 保存。使えない環境でも遊べるように、失敗は黙って受け流す
const KEY = 'riviera27.save', SET = 'riviera27.set';
export const DEFAULTS = { sway: 1, level: 0, bob: 1, warp: 4, sea: 'fair', quality: 'auto', fov: 60, sens: 1, vol: .8, voice: 0, invert: 0 };
const get = k => { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } }, put = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch { return false; } };
export const Store = { mem: null, save(s) { this.mem = s; return put(KEY, s); }, load() { return this.mem || get(KEY); }, clear() { this.mem = null; try { localStorage.removeItem(KEY); } catch { } }, settings() { const reduce = globalThis.matchMedia?.('(prefers-reduced-motion: reduce)').matches ? { sway: .4, level: 1, bob: 0 } : {}; return { ...DEFAULTS, ...reduce, ...(get(SET) || {}) }; }, keep(s) { put(SET, s); } };
