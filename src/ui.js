// 画面の部品。中身の文字はすべて textContent で入れる。
import { KN } from './boat.js';
import { hm } from './astro.js';
import { PLACES } from './chart.js';
export const $ = id => document.getElementById(id);
export const el = (tag, o = {}, ...kids) => { const e = document.createElement(tag); for (const k in o) k === 'text' ? e.textContent = o[k] : k === 'on' ? e.addEventListener('click', o[k]) : k in e && k !== 'list' ? e[k] = o[k] : e.setAttribute(k, o[k]); e.append(...kids.filter(k => k != null)); return e; };
const deg = r => ((r * 180 / Math.PI) % 360 + 360) % 360;
export const miles = d => (d / 1852).toFixed(1), mins = s => s < 45 ? 'まもなく' : `約${Math.max(1, Math.round(s / 60))}分`;
export function fit(cv, max = 2) { const r = cv.getBoundingClientRect(), k = Math.min(max, devicePixelRatio || 1), w = Math.max(1, Math.round(r.width * k)), h = Math.max(1, Math.round(r.height * k)); if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; } const x = cv.getContext('2d'); x.setTransform(k, 0, 0, k, 0, 0); return [x, r.width, r.height]; }

export class UI {
  constructor(chart) { this.chart = chart; this.q = []; this.subT = 0; this.asked = ''; this.noteS = ''; this.cardOn = false; }
  mode(m) { document.body.classList.remove('load', 'title', 'play', 'pause', 'photo', 'shot', 'about', 'err'); document.body.classList.add(...m.split(' ')); }
  flag(k, v) { document.body.classList.toggle(k, !!v); }
  // ---- 字幕。短い間に続いたときは順番に出す ----
  say(text, kind = 'cap') { if (this.q.length > 2) this.q.shift(); this.q.push({ text, kind }); }
  clear() { this.q = []; this.subT = 0; this.subAge = 9; $('sub').classList.remove('on'); }
  tick(dt) { this.subT -= dt; this.subAge = (this.subAge ?? 9) + dt; if (this.q.length && (this.subT <= 0 || this.subAge > 2.4)) { const { text, kind } = this.q.shift(), s = $('sub'); s.className = 'on ' + kind; s.lastElementChild.textContent = text; this.subT = Math.max(3.4, 1.8 + text.length * .16); this.subAge = 0; } else if (this.subT <= 0) $('sub').classList.remove('on'); }
  note(s) { if (s === this.noteS) return; this.noteS = s; const n = $('note'); if (s) n.textContent = s; n.classList.toggle('on', !!s); }
  // ---- 触れるものの案内 ----
  ask(list) { const key = list.map(a => a.k + a.t).join('|'); if (key === this.asked) return; this.asked = key; $('ask').replaceChildren(...list.map(a => { const s = el('span', {}, ...[a.k].flat().map(k => el('kbd', { text: k })), a.t); s.onclick = a.fn; return s; })); }
  chips(list) { $('chips').replaceChildren(...list.map(c => { const s = el('span', { id: 'ch-' + c.id }, ...c.k.map(k => el('kbd', { text: k })), c.t); return s; })); }
  used(id) { const e = $('ch-' + id); if (e && !e.className) { e.className = 'done'; setTimeout(() => e.remove(), 700); } }
  // ---- 航程 ----
  card(on, sim) { this.cardOn = on; $('card').classList.toggle('on', on); if (on) this.drawCard(sim, 1); }
  drawCard(sim, force) {
    if (!force && (this.cT = (this.cT || 0) + 1) % 20) return; const b = sim.boat, c = sim.captain, e = sim.eta(), [x, w, h] = fit($('cm')), P = c.mode === 'follow' ? c.path : c.route; this.map(x, w, h, { path: P, from: c.mode === 'follow' ? c.s : sim.zone.s, all: c.route, boat: b });
    const st = { moored: '係留中', undock: '離岸中', manual: '手動で操船中', stop: '減速しています', hold: '停まって待機中', anchoring: '投錨中', anchored: '停泊中', weigh: '揚錨中' }[c.mode], N = (v, u) => { const t = el('b', { text: v }); t.append(el('i', { text: u })); return t; }, R = (n, v) => el('div', {}, n, v), rest = c.mode === 'anchored' || c.mode === 'anchoring';
    $('cd').replaceChildren(el('div', { text: st ? `${rest ? sim.leg.to : sim.leg.name.replace(' → ', 'から') + 'へ'}　${st}` : sim.leg.name.replace(' → ', 'から') + 'へ' }), ...(rest ? [] : [R('残り', N(miles(e.d), '海里')), R('到着まで', N(mins(e.real).replace('約', '').replace('分', ''), /分/.test(mins(e.real)) ? '分' : ''))]), R('時刻', N(hm(sim.clock), '')), R('日没', N(hm(this.sunset), '')), R('速力', N((Math.abs(b.sog ?? b.u) / KN).toFixed(1), 'ノット')), R('海況', el('span', { text: sim.waves.sea.name })));
  }
  map(x, w, h, { path, from = 0, all, boat, pad = 26, box, place = 13 }) {
    let a = box; if (!a) { const X = all.P.map(p => p.x), Z = all.P.map(p => p.z); a = [Math.min(...X), Math.max(...X), Math.min(...Z), Math.max(...Z)]; } const mpp = Math.max((a[1] - a[0]) / (w - pad * 2), (a[3] - a[2]) / (h - pad * 2)), cx = (a[0] + a[1]) / 2, cz = (a[2] + a[3]) / 2 - mpp * 6;
    this.chart.paint(x, w, h, { cx, cz, mpp }, (x, m) => { x.globalAlpha = .35; this.chart.route(x, all, m, '#b5195f', 2); x.globalAlpha = 1; if (path) this.chart.route(x, path, m, '#b5195f', 2.6, from); const e = all.P.at(-1); x.fillStyle = '#b5195f'; x.beginPath(); x.arc(e.x, e.z, 4.5 * m, 0, 7); x.fill(); if (boat) { x.save(); x.shadowColor = '#fff'; x.shadowBlur = 5; this.chart.ship(x, boat, m, '#102f3a', 17); this.chart.ship(x, boat, m, '#102f3a', 17); x.restore(); } });
    x.fillStyle = '#3f4e3a'; x.font = `500 ${place}px "Zen Kaku Gothic New","Hiragino Kaku Gothic ProN",sans-serif`; x.textBaseline = 'middle'; for (const p of PLACES) { if (p.max && mpp > p.max) continue; const u = w / 2 + (p.x - cx) / mpp, v = h / 2 + (p.z - cz) / mpp; if (u < 30 || u > w - 30 || v < 10 || v > h - 10) continue; x.textAlign = 'center'; x.lineWidth = 3; x.strokeStyle = 'rgba(243,238,222,.9)'; x.strokeText(p.n, u, v); x.fillText(p.n, u, v); }
    return { cx, cz, mpp };
  }
  // ---- 船長へ ----
  talk(on, items, title = '船長に伝える') { this.talkOn = on; this.items = on ? items : null; $('talk').classList.toggle('on', on); if (!on) return; $('talk').firstElementChild.textContent = title; $('tl').replaceChildren(...items.map((it, i) => el('button', { type: 'button', disabled: !!it.off, on: () => this.pick(i) }, el('i', { text: String(i + 1) }), it.t, it.s ? el('small', { text: it.s }) : null))); }
  pick(i) { const it = this.items?.[i]; if (!it || it.off) return false; const r = it.fn(); if (r !== 'keep') this.talk(false); return true; }
  // ---- 操船 ----
  helm(sim, can) {
    const b = sim.boat, [x, w0, h0] = fit($('hc')), w = w0 - 28, h = h0 - 16, T = (s, px, X, Y, a = 'center', o = 1, f = '"Josefin Sans","Zen Kaku Gothic New",sans-serif', wt = 400) => { x.globalAlpha = o; x.font = `${wt} ${px}px ${f}`; x.textAlign = a; x.textBaseline = 'alphabetic'; x.fillText(s, X, Y); x.globalAlpha = 1; }, J = '"Zen Kaku Gothic New","Hiragino Kaku Gothic ProN",sans-serif'; x.clearRect(0, 0, w0, h0); x.translate(14, 8); x.fillStyle = '#fff'; x.strokeStyle = 'rgba(255,255,255,.45)';
    // 出力: 縦のレバー
    const lx = 13, ly = 5, lh = h - 10, my = ly + lh * .62, L = b.lever, yv = L >= 0 ? my - L * lh * .62 : my - L * lh * .38; x.lineWidth = 2; x.beginPath(); x.moveTo(lx, ly); x.lineTo(lx, ly + lh); x.moveTo(lx - 7, my); x.lineTo(lx + 7, my); x.stroke(); x.fillStyle = L < 0 ? '#ff9d86' : '#8fe0c0'; x.fillRect(lx - 3, Math.min(my, yv), 6, Math.abs(yv - my)); x.fillStyle = '#fff'; x.fillRect(lx - 9, yv - 3, 18, 6); T(L > .015 ? '前進' : L < -.015 ? '後進' : '中立', 14, lx + 20, 22, 'left', 1, J, 500); if (Math.abs(L) > .015) T(`${Math.round(Math.abs(L) * 100)}%`, 17, lx + 20, 44, 'left');
    // 速力
    const mx = w / 2, sp = (Math.abs(b.u) / KN).toFixed(1); T(sp, 38, mx - 18, 34, 'center', 1, undefined, 300); T('ノット', 13, mx + (sp.length > 3 ? 30 : 20), 33, 'left', .9, J); const dep = sim.nav.depth(b.x, b.z); T(`針路 ${String(Math.round(deg(b.psi)) % 360).padStart(3, '0')}°　水深 ${dep > 199 ? '200m以上' : Math.round(dep) + 'm'}`, 13, mx, h - 3, 'center', .95, J);
    // 舵
    const rw = Math.min(118, w * .24), rx = w - rw / 2 - 6, ry = 40; x.lineWidth = 2; x.beginPath(); x.moveTo(rx - rw / 2, ry); x.lineTo(rx + rw / 2, ry); x.moveTo(rx, ry - 7); x.lineTo(rx, ry + 7); x.stroke(); const rp = rx + b.steer * rw / 2; x.fillStyle = b.steer < 0 ? '#ff9d86' : '#8fe0c0'; x.fillRect(Math.min(rx, rp), ry - 3, Math.abs(rp - rx), 6); x.fillStyle = '#fff'; x.fillRect(rp - 3, ry - 9, 6, 18); const rd = Math.round(b.steer * 35); T(rd ? `${rd > 0 ? '右' : '左'}舵 ${Math.abs(rd)}°` : '舵中央', 14, rx, 22, 'center', 1, J, 500);
    const key = can.map(a => a.k + a.t).join(); if (key !== this.hkS) { this.hkS = key; $('hk').replaceChildren(...can.map(a => { const s = el('span', {}, ...[a.k].flat().map(k => el('kbd', { text: k })), a.t); s.onclick = a.fn; return s; })); document.body.style.setProperty('--hh', $('helm').offsetHeight + 'px'); }
  }
}

// ---- 設定の1行ずつ ----
export function range(id, name, v, o, on, fmt = v => v, note) { const out = el('output', { text: fmt(v) }), i = el('input', { type: 'range', id: 's-' + id, min: o[0], max: o[1], step: o[2] }); i.value = v; i.addEventListener('input', () => { out.textContent = fmt(+i.value); on(+i.value); }); return el('div', { className: 'row' }, el('label', { htmlFor: i.id }, name, note ? el('small', { text: note }) : null), el('div', { className: 'rg' }, i, out)); }
export function check(id, name, v, on, note) { const i = el('input', { type: 'checkbox', id: 's-' + id, checked: !!v }); i.addEventListener('change', () => on(i.checked ? 1 : 0)); return el('div', { className: 'row' }, el('label', { htmlFor: i.id }, name, note ? el('small', { text: note }) : null), i); }
export function choice(id, name, v, opts, on, note) { const g = el('div', { className: 'seg', id: 's-' + id, role: 'group', ariaLabel: name }), set = k => [...g.children].forEach(b => b.setAttribute('aria-pressed', b.dataset.v === String(k))); for (const [k, t] of opts) { const b = el('button', { type: 'button', text: t, on: () => { set(k); on(k); } }); b.dataset.v = k; g.append(b); } set(v); return el('div', { className: 'row full' }, el('span', {}, name, note ? el('small', { text: note }) : null), g); }
