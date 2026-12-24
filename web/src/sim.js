// 航海の進行。描画・音・画面に依存しないので、そのまま自動試験にかけられる。
import { Waves, SEAS } from './waves.js';
import { Boat, KN, shipMatrix, apply } from './boat.js';
import { Captain } from './captain.js';
import { LEG1, LEGS, Path } from './route.js';
import { Player, Doors, floorAt } from './player.js';
import { START, SAFE, SEATS, DOOR, EYE } from './layout.js';
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
export const SAVE_VERSION = 1, AUTO_DEPART = 150;

export class Sim {
  constructor(nav, { sea = SEAS.fair, start = 'berth', clock = 18 * 3600 + 42 * 60, warpMax = 4, leg = LEG1 } = {}) {
    this.nav = nav; this.leg = leg; this.waves = new Waves(sea); this.boat = new Boat(); this.doors = new Doors(); this.player = new Player(this.doors); this.events = []; this.t = 0; this.clock = clock; this.clockRate = 1;
    this.captain = new Captain(leg, nav, (text, kind) => this.say(text, kind)); this.captain.sea = sea; this.captain.onDrop = () => this.emit({ type: 'anchor' }); this.captain.onAnchored = () => { this.arrived = true; this.emit({ type: 'arrived' }); };
    this.lights = { saloon: start === 'berth', helm: false, lower: true, deck: start === 'berth' };      // 出港前は灯りを点けて迎える
    this.warpSel = warpMax; this.warp = 1; this.warpTo = 1; this.hold = false; this.arrived = false; this.speedWarn = 0; this.start = start; this.leaving = null; this.wait = 0; this.elapsed = 0;
    const b = this.boat, R = this.captain.route;
    if (start === 'offshore') { const s = R.sOf(leg.startShort), q = R.at(s); b.x = q.x; b.z = q.z; b.psi = R.at(s + 20).h; b.u = 12 * KN; b.power = b.lever = 0.42; this.captain.mode = 'follow'; this.captain.s = s; this.clock += 960; for (const c of leg.calls) if (c.at < leg.startShort) this.captain.called[c.at] = 1; }
    else { const q = R.P[0]; b.x = q.x; b.z = q.z; b.psi = nav.meta.berth.h * Math.PI / 180; }
    this.player.place(START.p[0], START.p[1], START.deck, START.yaw);
    for (let i = 0; i < 600; i++) { this.waves.t -= 0; b.attitude(1 / 30, this.env()); this.waves.t += 1 / 30; }        // 揺れを定常にしてから始める
  }
  emit(e) { this.events.push(e); }
  say(text, kind = 'cap') { this.emit({ type: 'say', text, kind }); this.lastSay = text; }
  env() { const c = this.captain, m = c.mode === 'moored' || c.mode === 'undock'; return { waves: this.waves, nav: this.nav, warp: this.warp, moored: m, anchor: c.anchor }; }
  get helming() { return this.captain.mode === 'manual'; }
  get zone() { return this._zone || (this._zone = this.captain.zone(this.boat)); }

  // --- 操作 ---
  depart(manual = false) { const c = this.captain; if (c.mode !== 'moored') return false; if (manual) { this.say('もやいを外しました。舵をお願いします。港内は3ノットまでです', 'cap'); c.mode = 'manual'; this.emit({ type: 'cast' }); } else { c.depart(this.boat); this.emit({ type: 'cast' }); } return true; }
  takeHelm() {                                  // 着席したまま「操船する」。速力と舵はそのまま引き継ぐ
    const c = this.captain; if (this.player.seat?.id !== 'helm' || this.player.mode !== 'seat') return false;
    if (c.mode === 'moored') return this.depart(true);
    if (['follow', 'stop', 'hold', 'weigh', 'undock'].includes(c.mode)) { if (c.mode === 'weigh') c.anchor = null; c.giveUp(); this.warpTo = this.warp = 1; this.say('舵をお渡しします', 'cap'); this.emit({ type: 'helm', on: true }); return true; }
    return false;
  }
  giveHelm(stand = true) {                       // 「船長に任せて立つ」。引き継ぎ完了後に立つ
    if (!this.helming) return false; const ok = this.captain.takeOver(this.boat);
    this.say(ok ? '代わります。航路へ戻します' : '航路へ戻る線上がふさがれています。減速して停めます', ok ? 'cap' : 'warn'); this.emit({ type: 'helm', on: false }); this.leaving = { t: 1.1, stand }; return true;
  }
  standUp() { if (this.player.mode !== 'seat') return false; if (this.helming) return this.giveHelm(true); if (this.leaving) return false; return this.player.stand(); }
  anchorNow() { if (this.helming && this.captain.canAnchor(this.boat)) { this.captain.drop(this.boat); return true; } return false; }
  act(t = this.player.target(this)) {
    if (!t) return false;
    if (t.kind === 'door') { const o = this.doors.toggle(t.id); this.emit({ type: 'doorStart', id: t.id, open: o > 0.5 }); }
    else if (t.kind === 'seat') { this.player.sit(t.id); this.emit({ type: 'sit' }); }
    else if (t.kind === 'light') { this.lights[t.id] = !this.lights[t.id]; this.emit({ type: 'light', id: t.id, on: this.lights[t.id] }); }
    else if (t.kind === 'chart') this.emit({ type: 'chart' });
    else if (t.kind === 'locked') { this.emit({ type: 'note', text: t.msg }); this.emit({ type: 'locked' }); }
    return true;
  }

  // --- 1ステップ ---
  step(dt, inp = {}) {
    this._zone = null; const b = this.boat, c = this.captain, w = this.waves; this.t += dt; this.elapsed += dt; w.t += dt; if (this.seaTo || w.gain < 1) this.seaStep(dt);
    // 自動の出港
    if (c.mode === 'moored' && this.start === 'berth' && !this.hold && !this.arrived) { this.wait += dt; if (this.wait > 45 && !this.said1) { this.said1 = true; this.say('準備ができました。操縦席で、いつでも出せます', 'cap'); } if (this.wait > AUTO_DEPART - 25 && !this.said2) { this.said2 = true; this.say('まもなく離岸します。待つ場合は声をかけてください', 'cap'); } if (this.wait > AUTO_DEPART) this.depart(false); }
    // 手動操船
    if (this.helming && !this.leaving) {
      const { thr = 0, rud = 0, neutral = false } = inp; c.guard(dt, b, this.zone.zone); if (c.assist) b.lever += clamp(-0.5 * Math.sign(b.u) - b.lever, -dt * 0.9, dt * 0.9); else if (neutral) b.lever += clamp(-b.lever, -dt * 0.9, dt * 0.9); else if (thr) { const p = b.lever; b.lever = clamp(b.lever + thr * dt * 0.30, -1, 1); if (p !== 0 && Math.sign(p) !== Math.sign(b.lever)) b.lever = 0; }
      b.rudder += clamp((rud || 0) - b.rudder, -dt * 1.5, dt * 1.5);
      const z = this.zone; this.speedWarn -= dt; if (z.zone === 'harbour' && z.d < 90 && b.u > 3.7 * KN && this.speedWarn < 0) { this.speedWarn = 22; this.say('港内は3ノットまでです', 'warn'); }
    }
    // 時間の短縮: 外海の自動航行だけ。水面と揺れは等速のまま、陸の進みだけが速くなる
    const z = this.zone, left = c.route.openLeft(z.s);
    const allow = c.mode === 'follow' && !c.blocked && z.zone === 'open' && z.d < 160 && left > b.u * this.warp * 2.6 + 60 && b.u > 7 && this.nav.dist(b.x, b.z) > 180;
    this.warpTo = allow ? this.warpSel : 1; this.warp += clamp(this.warpTo - this.warp, -dt * 1.6, dt * 0.8);
    c.step(dt, b, { warp: this.warp }); b.step(dt, this.env()); if (b.bump) { this.emit({ type: 'bump', v: b.bump }); if (this.helming) this.say('当たりました。いったん離してください', 'warn'); b.bump = 0; }
    this.clock += dt * this.warp * this.clockRate; if (this.clockTo != null && this.clock >= this.clockTo) { this.clockTo = null; this.clockRate = 1; }
    // 通過の知らせ(各1回)
    if (c.mode !== 'moored' && z.d < 700) for (const k of this.leg.calls) if (!c.called[k.at] && z.w >= k.at && z.w < k.at + 5) { c.called[k.at] = 1; if (k.text.includes('等速') && this.warpSel === 1) continue; this.say(k.text, k.arrive ? 'arrive' : 'cap'); if (k.arrive) this.emit({ type: 'arriveSoon' }); }
    // 引き継ぎ完了後に立つ
    if (this.leaving) { this.leaving.t -= dt; if (this.leaving.t <= 0) { const s = this.leaving.stand; this.leaving = null; if (s) this.player.stand(); } }
    for (const e of this.doors.step(dt, this.player)) this.emit(e); for (const e of this.player.step(dt, inp)) this.emit(e);
  }
  // 次の航程。錨を揚げて、いまの向きから航路へ乗せる
  nextLeg(leg) { const c = this.captain; if (c.mode !== 'anchored') return false; this.leg = c.leg = leg; c.route = new Path(leg.pts); c.path = c.route; c.s = 0; c.called = {}; c.mode = 'weigh'; c.t = 0; this.arrived = false; this._zone = null; this.say(`錨を揚げます。${leg.to}へ向かいます`, 'cap'); this.emit({ type: 'weigh' }); return true; }
  // 海況を替える。波をいったん静めてから次の波へ移すので、床が跳ねない
  setSea(sea) { this.seaTo = sea; }
  seaStep(dt) { const w = this.waves; if (this.seaTo) { w.gain = Math.max(0, w.gain - dt / 5); if (w.gain <= 0) { const t = w.t; w.set(this.seaTo); w.t = t; w.gain = 0; this.captain.sea = this.seaTo; this.seaTo = null; } } else if (w.gain < 1) w.gain = Math.min(1, w.gain + dt / 7); }
  skipClock(to, rate = 60) { this.clockTo = to; this.clockRate = rate; }

  // 残り時間(秒): 経路上の速力上限と現在の時間短縮から見積もる
  eta() { const c = this.captain, P = (c.mode === 'follow' ? c.path : c.route), s0 = c.mode === 'follow' ? c.s : this.zone.s; if (c.mode === 'anchored' || c.mode === 'anchoring') return { d: 0, real: 0, sea: 0 }; let real = 0, sea = 0; for (let s = s0; s < P.len; s += 25) { const q = P.at(s), v = Math.max(0.5, q.v), d = Math.min(25, P.len - s); sea += d / v; real += d / v / (q.zone === 'open' ? this.warpSel : 1); } return { d: P.len - s0, real, sea }; }

  // --- 保存と復帰 ---
  save() {
    const b = this.boat, c = this.captain, p = this.player, o = {}; for (const k of ['x', 'z', 'psi', 'u', 'v', 'r', 'lever', 'rudder', 'power', 'steer', 'heave', 'pitch', 'roll', 'dh', 'dp', 'dr', 'wx', 'wz', 'dist']) o[k] = b[k];
    return { v: SAVE_VERSION, leg: this.leg.id, boat: o, cap: { mode: c.mode, t: c.t, s: c.s, wp: c.path === c.route ? null : c.path.wp, anchor: c.anchor, called: c.called, reason: c.reason, stopSide: c.stopSide || 0 }, sea: this.seaTo || this.waves.sea, waveT: this.waves.t, clock: this.clock, elapsed: this.elapsed, wait: this.wait, hold: this.hold, arrived: this.arrived, start: this.start, warpSel: this.warpSel, lights: { ...this.lights }, doors: Object.fromEntries(Object.entries(this.doors.d).map(([k, d]) => [k, d.to])), player: { x: p.x, y: p.y, z: p.z, yaw: p.yaw, pitch: p.pitch, deck: p.deck, seat: p.mode === 'seat' || (p.mode === 'move' && p.tr.to === 'seat') ? p.seat.id : null } };
  }
  static load(nav, s, leg = LEGS.find(l => l.id === s?.leg) || LEG1) {
    if (!s || s.v !== SAVE_VERSION) return null; const m = new Sim(nav, { sea: s.sea, leg, warpMax: s.warpSel }); m.events.length = 0; Object.assign(m.boat, s.boat); const c = m.captain; Object.assign(c, { mode: s.cap.mode, t: s.cap.t, s: s.cap.s, anchor: s.cap.anchor, called: s.cap.called, reason: s.cap.reason, stopSide: s.cap.stopSide }); if (s.cap.wp) c.path = new Path(s.cap.wp);
    m.waves.t = s.waveT; Object.assign(m, { clock: s.clock, elapsed: s.elapsed, wait: s.wait, hold: s.hold, arrived: s.arrived, start: s.start, warpSel: s.warpSel }); m.said1 = s.wait > 45; m.said2 = s.wait > AUTO_DEPART - 25; Object.assign(m.lights, s.lights); for (const k in m.doors.d) if (k in s.doors) m.doors.d[k].a = m.doors.d[k].to = s.doors[k];
    const p = m.player, q = s.player; p.yaw = q.yaw; p.pitch = q.pitch; m.moved = false;
    if (q.seat && SEATS.some(e => e.id === q.seat)) p.seatNow(q.seat);
    else { const g = floorAt(q.x, q.z, q.y + 0.1); if (g && Math.abs(g.h - q.y) < 0.15 && p.free(q.x, q.z, g.h)) { p.x = q.x; p.z = q.z; p.y = g.h; p.floor = g.f; p.eye = EYE; p.mode = 'walk'; } else { m.moved = true; const o = SAFE[q.deck].find(o => { const h = floorAt(o[0], o[1], { main: 1.95, upper: 3.95, lower: -0.6 }[q.deck]); return h && p.free(o[0], o[1], h.h); }) || SAFE[q.deck][0]; p.place(o[0], o[1], q.deck, q.yaw); } }
    if (s.cap.mode === 'manual' && p.seat?.id !== 'helm') { c.takeOver(m.boat); }
    return m;
  }
  // 足元の世界座標(試験用)
  footWorld() { const p = this.player; return apply(shipMatrix(this.boat), [p.x, p.y, p.z]); }
}
export { KN, SEAS, DOOR, LEGS };
