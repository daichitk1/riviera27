// 組み立て: 読み込み → タイトル → 船内。1コマごとに 入力 → 航海 → 音 → 描画 → 画面 の順で進める。
import { View, loadNav } from './gl/view.js';
import { Sim, SEAS, KN, LEGS, AUTO_DEPART } from './sim.js';
import { Path } from './route.js';
import { Chart, sheet, SHEET_TEXT } from './chart.js';
import { Screens } from './screens.js';
import { Sound } from './audio.js';
import { Store } from './store.js';
import { realSea, hosted } from './realsea.js';
import { sun, hm } from './astro.js';
import { UI, $, el, fit, miles, mins, range, check, choice } from './ui.js';
const clamp = (v, a, b) => v < a ? a : v > b ? b : v, D2R = Math.PI / 180, H = (h, m = 0) => h * 3600 + m * 60;
const G = globalThis.r27 = { st: 'load', set: Store.settings(), fade: 0, fadeTo: 1, fadeT: 1.6 };
let nav, chart, view, ui, snd = new Sound(), scr, sim, tsim, dl = null, tts = null;
const set = G.set, canvas = $('c');
const PLACE = { harbour: 'エルキュール港', near: 'モナコ沖', open: '外海', cape: 'カップ・フェラ沖', bay: 'ヴィルフランシュ湾' }, ROOM = { aft: '船尾テラス', saloon: 'ラウンジ', helm: '操縦席', side: '右舷の外通路', bow: '船首', stairUp: '外階段', upper: '屋上', stairDown: '内階段', hall: '階段ホール', master: '主寝室' };
const SUNSET = (() => { let c = H(17); while (sun(c).alt > -.0047 && c < H(22)) c += 20; return c; })();

// ------------------------------------------------------------ 読み込み
function loadView(p, msg) {
  const [x, w, h] = fit($('lc')), all = loadView.r || (loadView.r = new Path(LEGS[0].pts)), s = all.len * clamp(p, 0, 1), q = all.at(s), b = { x: q.x, z: q.z, psi: q.h }; if (chart) ui.map(x, w, h, { path: all, from: s, all, boat: b, pad: Math.max(34, Math.min(w, h) * .09), place: w > 700 ? 17 : 13, box: w > h ? [-5600, 5600, -4600, 4700] : [-5400, 5200, -4300, 9000] }); else { x.fillStyle = '#f0f9fb'; x.fillRect(0, 0, w, h); }
  $('lp').textContent = msg || `海図と沿岸を読み込んでいます　${Math.round(p * 100)}%`;
}
function fail(h, m) { $('eh').textContent = h; $('em').textContent = m; ui ? ui.mode('err') : document.body.className = 'load err'; G.st = 'err'; }
async function boot(hot = {}) {
  try { loadView(0); nav = await loadNav('assets/'); chart = new Chart(nav); ui = new UI(chart); ui.sunset = SUNSET; loadView(.08); await new Promise(f => setTimeout(f)); try { view = new View(canvas); } catch { return fail('この環境では表示できません', '3Dの描画に必要なWebGL 2が使えません。ブラウザーを新しくするか、設定で「ハードウェアアクセラレーション」を有効にしてから開き直してください。'); }
    await view.load('assets/', nav, p => loadView(.08 + p * .88)); await Promise.race([Promise.all(['500 118px "Cormorant Garamond"', '400 40px "Cormorant Garamond"', '300 40px "Josefin Sans"', '400 40px "Josefin Sans"', '400 24px "Zen Kaku Gothic New"', '500 24px "Zen Kaku Gothic New"', '700 24px "Zen Kaku Gothic New"', 'italic 400 24px "Cormorant Garamond"', '500 24px "Cormorant Garamond"'].map(f => document.fonts.load(f, SHEET_TEXT + '27'))), new Promise(f => setTimeout(f, 2500))]); view.yacht.paintStatic((c, px) => sheet(c, chart, loadView.r, view.hero.marks.map((m, i) => ({ x: m.p[0], z: m.p[2], c: ['#b5195f', '#c4262e', '#c4262e', '#1a7f45'][i] })), px)); loadView(.98, '描画の準備をしています'); await new Promise(f => setTimeout(f, 30)); await view.warm(); }
  catch (e) { console.error(e); return fail('読み込めませんでした', '通信が途中で切れた可能性があります。接続を確かめて、もう一度読み込んでください。'); }
  scr = new Screens(chart, (k, cv) => view.yacht.screen(k, cv)); buildSettings(); buildKeys(); apply(); canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); keep(); fail('描画が止まりました', 'グラフィックの処理が中断されました。読み込み直すと、保存したところから続けられます。'); });
  new ResizeObserver(() => { view.resize(); G.dirty = 1; }).observe(canvas); requestAnimationFrame(tick);
  if (hot.save) { const s = Sim.load(nav, hot.save); if (s) { start(s, false); return; } } title();
}

// ------------------------------------------------------------ 場面
function placeAt(s, w, kn) { const c = s.captain, R = c.route, k = R.sOf(w), q = R.at(k), b = s.boat; b.x = q.x; b.z = q.z; b.psi = R.at(k + 20).h; b.u = kn * KN; b.v = b.r = 0; b.power = b.lever = kn / 28; c.mode = 'follow'; c.s = k; for (const a of s.leg.calls) c.called[a.at] = 1; for (let i = 0; i < 240; i++) { s.waves.t += 1 / 30; b.attitude(1 / 30, s.env()); } }
function titleSim() { tsim = new Sim(nav, { start: 'offshore', warpMax: 1 }); tsim.clock = SUNSET - 29 * 60; placeAt(tsim, 21.45, 20); tsim.lights.deck = true; tsim.lights.saloon = true; view.reset = true; view.ocean.resetWake(); G.tt = 0; }
function title() { G.st = 'title'; sim = null; titleSim(); G.fade = 0; G.fadeTo = 1; G.fadeT = 1.4; const s = Store.load(), m = []; if (s?.v) m.push(['続きから', saveText(s), () => { const q = Sim.load(nav, s); q ? go(q, false) : begin('berth'); }]); m.push(['モナコから出港', `夕方の全行程`, () => begin('berth')], ['港外から', '外海から始める短い航程', () => begin('offshore')], ['設定と操作', '', () => { G.back = 'title'; ui.mode('title pause'); G.st = 'pause'; head('設定と操作', '', false); }], ['出典と注意', '', () => ui.mode('title about')]); $('menu').replaceChildren(...m.map(([t, d, fn], i) => el('button', { type: 'button', className: i ? '' : 'pri', on: fn }, t, el('span', { text: d })))); ui.mode('title'); ui.clear(); ui.talk(false); ui.card(false); snd.hush(true); }
function saveText(s) { try { const q = new Path(LEGS.find(l => l.id === s.leg).pts), n = q.nearest(s.boat.x, s.boat.z), z = q.at(n.s).zone, y = s.player.y; return `${s.cap.mode === 'anchored' ? LEGS.find(l => l.id === s.leg).to : PLACE[z]}　${y > 3 ? '屋上' : y < .6 ? '寝室の階' : 'メインデッキ'}　${hm(s.clock)}`; } catch { return ''; } }
function begin(where) { const s = new Sim(nav, { start: where, warpMax: set.warp, sea: (set.sea === 'saved' && SEAS.now) || SEAS[set.sea] || SEAS.fair }); if (where === 'offshore') { s.doors.d.saloon.a = s.doors.d.saloon.to = 0; } go(s, true, where); }
function go(s, fresh, where) { snd.start(); fadeOut(.6, () => start(s, fresh, where)); lock(); }
function start(s, fresh = true, where) {
  sim = s; tsim = null; G.st = 'play'; G.sit = 0; ui.mode('play'); ui.clear(); ui.talk(false); ui.card(false); view.reset = true; view.ocean.resetWake(); apply(); scr.eta = null; scr.update(sim, .1, true); snd.hush(false); G.fade = 0; G.fadeTo = 1; G.fadeT = 1.6; G.saveT = 6; G.greet = fresh ? 2.2 : 0; G.where = where; if (s.moved) ui.say('保存した場所がふさがっていたので、近くの通路に戻りました', 'note');
  const t = document.body.classList.contains('touch'); ui.chips(!fresh ? [] : t ? [{ id: 'move', k: [], t: '左側をなぞって歩く' }, { id: 'look', k: [], t: '右側をなぞって見回す' }] : [{ id: 'move', k: ['W', 'A', 'S', 'D'], t: '歩く' }, { id: 'look', k: ['マウス'], t: '見回す' }, { id: 'use', k: ['E'], t: '扉、椅子、照明にさわる' }, { id: 'talk', k: ['Q'], t: '船長に伝える' }, { id: 'card', k: ['M'], t: '航程を見る' }]); G.chipT = 70; canvas.focus();
}
function fadeOut(t, fn) { G.fadeTo = 0; G.fadeT = t; G.after = fn; }
function keep() { if (sim) Store.save(sim.save()); }
function head(h, p, go = true) { $('ph').textContent = h; $('ps').textContent = p; $('pGo').textContent = go ? '再開する' : '閉じる'; $('pTitle').hidden = !go; }
function pause() { if (G.st !== 'play') return; keep(); G.back = 'play'; G.st = 'pause'; ui.talk(false); head('一時停止', `${sim.captain.mode === 'anchored' ? sim.leg.to : PLACE[sim.zone.zone]}　${ROOM[sim.player.zone] || ''}　${hm(sim.clock)}`); ui.mode('play pause'); snd.hush(true); unlock(); $('pGo').focus(); keys.clear(); }
function resume() { if (G.back === 'title') { ui.mode('title'); G.st = 'title'; snd.hush(true); return; } G.st = 'play'; ui.mode('play'); snd.start(); snd.hush(false); lock(); canvas.focus(); }

// ------------------------------------------------------------ 設定
function apply() { view.sway = set.sway; view.level = set.level; view.fov = set.fov; snd.setVol(set.vol); if (sim) { sim.player.bobOn = !!set.bob; sim.warpSel = set.warp; } if (set.quality !== G.q0) { G.q0 = set.quality; G.lv = LV.findIndex(l => l[0] === (set.quality === 'auto' ? (matchMedia('(pointer:coarse)').matches ? 'mid' : 'high') : set.quality)); level(G.lv); } G.dirty = 1; Store.keep(set); }
function buildSettings() {
  const S = (k, v) => { set[k] = v; apply(); }, pc = v => Math.round(v * 100) + '%'; const f = $('set'); f.append(
    choice('warp', '外海の時間短縮', set.warp, [[1, 'なし（実時間）'], [2, '2倍'], [4, '4倍']], v => S('warp', v), '船長に任せて外海を進む間だけ、船の進みを速めます。歩く速さは変わりません。'),
    choice('sea', '海況', set.sea === 'saved' ? 'real' : set.sea, [['fair', '晴天・微風'], ['calm', 'べた凪'], ['swell', 'うねり'], ['real', hosted() ? '9月20日の記録' : '実際の海況']], sea),
    choice('quality', '画質', set.quality, [['auto', '自動'], ['high', '高'], ['mid', '中'], ['low', '低']], v => S('quality', v)),
    range('sway', '船の揺れの見え方', set.sway, [0, 1, .1], v => S('sway', v), pc), check('level', '水平線を安定させる', set.level, v => S('level', v), '酔いやすいときに使います。'), check('bob', '歩くときの頭の揺れ', set.bob, v => S('bob', v)),
    range('fov', '視野の広さ', set.fov, [45, 80, 1], v => S('fov', v), v => v + '°'), range('sens', '見回す速さ', set.sens, [.3, 2.5, .1], v => S('sens', v), v => v.toFixed(1)), check('invert', '上下の見回しを反対にする', set.invert, v => S('invert', v)),
    range('vol', '音量', set.vol, [0, 1, .05], v => S('vol', v), pc), check('voice', '船長の言葉を読み上げる', set.voice, v => { S('voice', v); if (v) speak('はい、こちら操縦席です'); }));
  const n = el('p', { id: 'seaNote', role: 'status' }); n.style.cssText = 'font-size:14px;color:var(--sub);padding-top:10px'; f.append(n);
}
async function sea(k) { set.sea = k === 'real' ? 'saved' : k; const n = $('seaNote'); if (k === 'real') { n.textContent = hosted() ? '' : '実際の海況を問い合わせています'; const r = await realSea(); SEAS.now = r.sea; n.textContent = r.live ? `読み込みました。波高 ${r.sea.hs.toFixed(1)}m、風速 ${r.sea.wind.toFixed(0)}m/s` : hosted() ? '2026年9月20日18時の記録です。波高 0.1m、風速 2m/s' : '通信できないため、保存済みの海況（2026年9月20日18時）を使います'; if (sim) sim.setSea(r.sea); } else { n.textContent = ''; sim?.setSea(SEAS[k]); } Store.keep(set); }
function buildKeys() { const K = [[['W', 'A', 'S', 'D'], '歩く。操船中は出力と舵'], [['マウス'], '見回す'], [['Shift'], '少し急いで歩く'], [['E'], '扉、椅子、照明にさわる。座っているときは立つ'], [['F'], '操縦席で操船する。停泊地点では投錨'], [['Space'], '操船中、レバーを中立へ戻す'], [['Q'], '船長に伝える。番号キーで選ぶ'], [['M'], '航程と残り時間'], [['P'], '写真を撮る'], [['Esc'], '一時停止']]; $('keys').replaceChildren(...K.map(([k, t]) => el('div', {}, el('dt', {}, ...k.map(a => el('kbd', { text: a }))), el('dd', { text: t })))); if (matchMedia('(pointer:coarse)').matches) $('keys').prepend(el('div', {}, el('dt', { text: '指で操作' }), el('dd', { text: '左側をなぞって歩き、右側をなぞって見回します。扉や椅子は、出てきたボタンか画面の軽いタップで使えます。' }))); }

// ------------------------------------------------------------ 船長とのやりとり
function where() { const c = sim.captain, z = sim.zone, e = sim.eta(); if (c.mode === 'moored') return sim.hold ? 'お声がかかるまで、このまま待ちます' : `エルキュール港です。あと${Math.max(1, Math.round((AUTO_DEPART - sim.wait) / 60))}分ほどで離岸します`; if (c.mode === 'anchored' || c.mode === 'anchoring') return `${sim.leg.to}に錨を下ろしています`; if (c.mode === 'stop' || c.mode === 'hold') return `${PLACE[z.zone]}で停まっています。進める向きになるのを待っています`; return `${z.zone === 'near' && z.d > 900 ? '沖合' : PLACE[z.zone]}です。${sim.leg.to}まで${miles(e.d)}海里、${mins(e.real)}${e.real < 45 ? '着きます' : 'で着きます'}`; }
function talkItems() {
  const c = sim.captain, m = c.mode, A = [], ask = { t: 'いまどのあたりですか', fn: () => { sim.say(where()); } }, pic = { t: '写真を撮る', fn: () => { photo(); } }, L = sim.lights, all = L.saloon && L.deck;
  if (m === 'moored') A.push({ t: '出してください', s: '船長が離岸して、航路を進みます', fn: () => sim.depart(false) }, sim.hold ? { t: 'いつでもどうぞ', s: '頃合いを見て船長が出します', fn: () => { sim.hold = false; sim.wait = Math.max(sim.wait, AUTO_DEPART - 50); sim.say('わかりました。まもなく離岸します'); } } : { t: 'まだ待ってください', s: '声をかけるまで港に留まります', fn: () => { sim.hold = true; sim.say('わかりました。お声がかかるまで待ちます'); } });
  if (m === 'anchored') { const nx = LEGS.find(l => l !== sim.leg); A.push({ t: '時刻を進める', s: `いまは${hm(sim.clock)}`, fn: () => { ui.talk(true, clockItems(), '時刻を進める'); return 'keep'; } }, { t: '次の航程を選ぶ', fn: () => { ui.talk(true, [{ t: nx.name.replace(' → ', 'から') + 'へ', s: '錨を揚げて出発します', fn: () => { sim.nextLeg(nx); sim.warpSel = set.warp; } }, { t: 'ニース空港沖', s: '準備中です', off: 1 }, { t: 'アンティーブ', s: '準備中です', off: 1 }], '次の航程を選ぶ'); return 'keep'; } }); }
  if (['moored', 'anchored', 'follow', 'undock'].includes(m)) A.push({ t: all ? 'ラウンジと屋外の照明を消してください' : 'ラウンジと屋外の照明を点けてください', fn: () => { L.saloon = L.deck = !all; sim.emit({ type: 'light' }); } });
  if (m === 'manual') A.push({ t: '代わってください', s: '座ったまま、船長が操船します', fn: () => sim.giveHelm(false) });
  if (['follow', 'undock', 'weigh', 'stop', 'hold'].includes(m)) { const n = { 1: 2, 2: 4, 4: 1 }[sim.warpSel] || 1; A.push({ t: n === 1 ? '外海も実時間で進んでください' : `外海の時間短縮を${n}倍に`, s: sim.warpSel === 1 ? 'いまは短縮なし' : `いまは${sim.warpSel}倍`, fn: () => { set.warp = n; apply(); $('s-warp')?.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b.dataset.v === String(n))); sim.say(n === 1 ? 'わかりました。外海も実時間で進みます' : `わかりました。外海だけ${n}倍で進みます`); } }); }
  A.push(ask, pic); if (document.body.classList.contains('touch')) A.push({ t: '閉じる', fn: () => { } }); return A;
}
function clockItems() { const T = [['日没', SUNSET], ['宵', H(19, 52)], ['夜', H(21, 30)], ['夜明け', H(7, 6)], ['昼', H(12, 30)], ['夕方', H(18, 40)]], now = ((sim.clock % 86400) + 86400) % 86400; return T.map(([n, c]) => [n, c, ((c - now) % 86400 + 86400) % 86400]).filter(a => a[2] > 300).sort((a, b) => a[2] - b[2]).map(([n, c, d]) => ({ t: n, s: hm(c), fn: () => { sim.skipClock(sim.clock + d, Math.max(45, d / 15)); G.skip = 1; } })); }
function speak(t) { if (tts) tts.speak(t, { language: 'ja' }).catch(() => { }); else snd.say(t); }
function events() {
  for (const e of sim.events.splice(0)) {
    snd.event(e, sim);
    if (e.type === 'say') { ui.say(e.text, e.kind); if (set.voice) speak(e.text); } else if (e.type === 'note') ui.say(e.text, 'note');
    else if (e.type === 'chart') card(); else if (e.type === 'arrived') { keep(); G.arr = 5; } else if (e.type === 'sat') { G.sit = 5; ui.used('use'); } else if (e.type === 'doorStart') ui.used('use');
  }
}

// ------------------------------------------------------------ 入力
const keys = new Set(), look = { x: 0, y: 0 }; let locked = false, noLock = false, stick = null, lookId = null, drag = null;
function lock() { if (document.body.classList.contains('touch') || noLock) return; try { const p = canvas.requestPointerLock?.(); p?.catch?.(() => { }); } catch { noLock = true; } }
function unlock() { if (document.pointerLockElement) { G.quiet = 1; document.exitPointerLock(); } }
document.addEventListener('pointerlockchange', () => { const on = document.pointerLockElement === canvas; if (locked && !on && G.st === 'play' && !G.quiet) pause(); locked = on; G.quiet = 0; });
document.addEventListener('mousemove', e => { if (!locked || G.st !== 'play') return; const k = .095 * set.sens; look.x += clamp(e.movementX, -260, 260) * k; look.y += clamp(e.movementY, -260, 260) * k; });
const P = e => [e.clientX, e.clientY];
canvas.addEventListener('pointerdown', e => {
  if (e.pointerType === 'touch') ui?.flag('touch', true); if (G.st === 'photo') { drag = P(e); canvas.setPointerCapture(e.pointerId); return; } if (G.st !== 'play') return; snd.start();
  if (e.pointerType === 'touch') { e.preventDefault(); if (ui.talkOn) { ui.talk(false); return; } if (e.clientX < innerWidth * .42 && !stick) { stick = { id: e.pointerId, o: P(e), v: [0, 0] }; const s = $('stick'); s.style.cssText = `display:block;left:${e.clientX}px;top:${e.clientY}px`; } else if (lookId === null) { lookId = e.pointerId; drag = P(e); G.tap = [performance.now(), 0]; } canvas.setPointerCapture(e.pointerId); return; }
  if (locked) { if (e.button === 0) use(true); return; } drag = P(e); G.tap = [performance.now(), 0]; canvas.setPointerCapture(e.pointerId); lock();
});
canvas.addEventListener('pointermove', e => {
  if (G.st === 'photo' && drag) { const q = P(e); photoLook(q[0] - drag[0], q[1] - drag[1]); drag = q; return; }
  if (stick?.id === e.pointerId) { const dx = e.clientX - stick.o[0], dy = e.clientY - stick.o[1], r = Math.hypot(dx, dy) || 1, k = Math.min(1, r / 50); stick.v = [dx / r * k, dy / r * k]; $('stick').firstElementChild.style.transform = `translate(${stick.v[0] * 40}px,${stick.v[1] * 40}px)`; return; }
  if (locked || !drag || G.st !== 'play' || (e.pointerType === 'touch' && lookId !== e.pointerId)) return; const q = P(e), k = (e.pointerType === 'touch' ? .24 : .16) * set.sens; look.x -= (q[0] - drag[0]) * k; look.y -= (q[1] - drag[1]) * k; if (G.tap) G.tap[1] += Math.hypot(q[0] - drag[0], q[1] - drag[1]); drag = q;
});
const up = e => { if (stick?.id === e.pointerId) { stick = null; $('stick').style.display = 'none'; $('stick').firstElementChild.style.transform = ''; return; } if (lookId === e.pointerId) lookId = null; if (e.pointerType === 'touch' && G.st === 'play' && G.tap && performance.now() - G.tap[0] < 260 && G.tap[1] < 9 && sim.player.mode === 'walk') use(true); drag = null; };
canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up); canvas.addEventListener('contextmenu', e => e.preventDefault());
canvas.addEventListener('wheel', e => { if (G.st !== 'photo') return; e.preventDefault(); const s = Math.sign(e.deltaY); if (G.ph.m === 'out') G.ph.d = clamp(G.ph.d * (1 + s * .08), 16, 260); else setFov(G.ph.fov + s * 2); G.dirty = 1; }, { passive: false });
addEventListener('keydown', e => {
  const c = e.code; if (G.st === 'play') { if (e.metaKey || e.ctrlKey || e.altKey) return; if (['Space', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Tab'].includes(c)) e.preventDefault(); keys.add(c); if (e.repeat) return; snd.start(); const n = /^(Digit|Numpad)([1-9])$/.exec(c); if (n && ui.talkOn) { ui.pick(+n[2] - 1); snd.tick?.(); return; } ({ KeyE: () => use(), Enter: () => use(), KeyF: helmKey, KeyM: card, KeyQ: talk, KeyP: photo, Escape: () => { if (ui.talkOn) ui.talk(false); else pause(); } })[c]?.(); return; }
  if (c === 'Escape') { if (G.st === 'pause') { document.body.classList.contains('about') ? $('aBack').click() : resume(); } else if (G.st === 'photo') photoEnd(); else if (G.st === 'shot') $('sBack').click(); else if (document.body.classList.contains('about')) $('aBack').click(); }
});
addEventListener('keyup', e => keys.delete(e.code)); addEventListener('blur', () => keys.clear());
function use(tap) { if (G.st !== 'play') return; if (ui.talkOn && !tap) { ui.talk(false); return; } const p = sim.player; if (p.mode === 'seat') { if (!tap) sim.standUp(); } else if (p.mode === 'walk') sim.act(); }
function helmKey() { const p = sim.player; if (p.mode === 'seat' && p.seat.id === 'helm') { if (sim.helming) sim.anchorNow(); else sim.takeHelm(); } }
function card() { ui.card(!ui.cardOn, sim); ui.used('card'); }
function talk() { ui.talk(!ui.talkOn, talkItems()); ui.used('talk'); }

// ------------------------------------------------------------ 写真
function setFov(v) { G.ph.fov = clamp(v, 18, 90); $('pf').value = G.ph.fov; G.dirty = 1; }
function photo() { if (G.st !== 'play') return; ui.talk(false); G.st = 'photo'; const p = sim.player; G.ph = { m: G.ph?.m || 'in', yaw: p.yaw, pitch: p.pitch, az: sim.boat.psi / D2R + 145, el: 9, d: 46, fov: set.fov, ev: 0 }; $('pe').value = 0; setFov(set.fov); photoMode(G.ph.m); ui.mode('photo'); snd.hush(true); unlock(); keys.clear(); G.dirty = 1; }
function photoMode(m) { G.ph.m = m; document.querySelectorAll('#pm button').forEach(b => b.setAttribute('aria-pressed', b.dataset.m === m)); setFov(m === 'out' ? 40 : set.fov); view.reset = true; G.dirty = 1; }
function photoLook(dx, dy) { const q = G.ph, k = q.fov / 62; if (q.m === 'in') { q.yaw -= dx * .13 * k; q.pitch = clamp(q.pitch + dy * .13 * k, -80, 80); } else { q.az += dx * .30; q.el = clamp(q.el + dy * .16, 1.2, 62); } G.dirty = 1; }
function photoCam() { const q = G.ph, b = sim.boat; if (q.m === 'in') return { ship: sim.player.eyePos, yaw: q.yaw, pitch: q.pitch, fov: q.fov, ev: q.ev }; const a = q.az * D2R, e = q.el * D2R; let d = q.d; const at = d => [Math.sin(a) * Math.cos(e) * d, 2.2 + Math.sin(e) * d, -Math.cos(a) * Math.cos(e) * d]; while (d > 15 && nav.dist(b.x + at(d)[0], b.z + at(d)[2]) < 3) d -= 2; const p = at(d); p[1] = Math.max(1.3, p[1]); return { pos: p, look: [0, 2.4, 0], fov: q.fov, ev: q.ev }; }
function photoEnd() { G.st = 'play'; view.reset = true; ui.mode('play'); snd.hush(false); lock(); canvas.focus(); }
function shoot() { const q0 = view.q, s0 = view.scale; try { view.scale = 1; view.setQuality('high'); view.reset = true; view.frame(sim, photoCam(), 0); G.url = canvas.toDataURL('image/jpeg', .93); } finally { view.scale = s0; view.q = q0; view.resize(); } $('si').src = G.url; $('sSave').hidden = !dl && hosted(); G.st = 'shot'; ui.mode('shot'); snd.start(); snd.click(.12); }
$('pShot').onclick = () => shoot(); $('pEnd').onclick = photoEnd; $('sBack').onclick = () => { G.st = 'photo'; ui.mode('photo'); G.dirty = 1; }; $('pf').oninput = e => { G.ph.fov = +e.target.value; G.dirty = 1; }; $('pe').oninput = e => { G.ph.ev = +e.target.value; G.dirty = 1; }; document.querySelectorAll('#pm button').forEach(b => b.onclick = () => photoMode(b.dataset.m));
$('sSave').onclick = async () => { try { const filename = `riviera27-${hm(sim.clock).replace(':', '')}.jpg`; if (dl) await dl.save({ filename, data: await (await fetch(G.url)).blob() }); else { const a = document.createElement('a'); a.href = G.url; a.download = filename; a.click(); } $('sm').textContent = '保存しました。'; } catch { $('sm').textContent = '保存しませんでした。画像を右クリック（スマートフォンでは長押し）しても保存できます。'; } };
$('pGo').onclick = resume; $('pTitle').onclick = () => { keep(); title(); }; $('aBack').onclick = () => ui.mode('title'); $('eGo').onclick = () => location.reload(); $('tMenu').onclick = pause; $('tCard').onclick = card; $('tTalk').onclick = talk;
document.addEventListener('visibilitychange', () => { if (document.hidden) { keep(); snd.hush(true); keys.clear(); } else if (G.st === 'play') snd.hush(false); }); addEventListener('pagehide', keep);

// ------------------------------------------------------------ 画質の自動調整
const LV = [['high', 1], ['high', .84], ['mid', 1], ['mid', .82], ['low', 1], ['low', .8], ['low', .62]];
function level(i) { G.lv = clamp(i, 0, LV.length - 1); const [q, s] = LV[G.lv]; view.scale = s; view.setQuality(q); G.ms = 0; G.msN = 0; }
function perf(ms) { if (set.quality !== 'auto' || document.hidden || ms > 400) return; G.msN++; if (G.msN < 12) return; G.ms = G.ms ? G.ms + (ms - G.ms) * .06 : ms; G.good = G.ms < 17.6 ? (G.good || 0) + ms : 0; if (G.msN > 60 && G.ms > 25) { G.failed = { l: G.lv, t: performance.now() }; level(G.lv + (G.ms > 48 ? 2 : 1)); G.good = 0; } else if (G.good > 9000 && G.lv > 0 && !(G.failed && G.failed.l >= G.lv - 1 && performance.now() - G.failed.t < 240000)) { level(G.lv - 1); G.good = 0; } }

// ------------------------------------------------------------ 1コマ
let last = 0; function tick(now) { requestAnimationFrame(tick); const ms = now - last; last = now; const dt = clamp(ms / 1000, 0, .1); try { frame(dt, ms); } catch (e) { if (!G.err) { G.err = e; console.error(e); keep(); fail('途中で止まりました', '問題が起きて続けられなくなりました。読み込み直すと、保存したところから続けられます。'); } } }
function input(dt) {
  const k = c => keys.has(c) ? 1 : 0; let f = k('KeyW') + k('ArrowUp') - k('KeyS') - k('ArrowDown'), s = k('KeyD') + k('ArrowRight') - k('KeyA') - k('ArrowLeft'); if (stick) { f = -stick.v[1]; s = stick.v[0]; } f = clamp(f, -1, 1); s = clamp(s, -1, 1); const p = sim.player; if ((f || s) && p.mode === 'walk') ui.used('move'); if ((f || s) && p.mode === 'seat') G.sit = Math.max(G.sit, 3);
  if (look.x || look.y) { p.yaw = ((p.yaw + look.x) % 360 + 360) % 360; p.pitch = clamp(p.pitch - look.y * (set.invert ? -1 : 1), -84, 84); G.lk = (G.lk || 0) + Math.abs(look.x) + Math.abs(look.y); if (G.lk > 60) ui.used('look'); look.x = look.y = 0; }
  return { f, s, run: !!(k('ShiftLeft') + k('ShiftRight')), thr: Math.abs(f) > .3 ? f : 0, rud: s, neutral: !!k('Space') };
}
function hud(dt) {
  ui.tick(dt); const p = sim.player, L = [], hs = p.mode === 'seat' && p.seat.id === 'helm'; ui.flag('helming', sim.helming); let t = null; if (!ui.talkOn) { if (p.mode === 'walk') { t = p.target(sim); if (t) L.push({ k: 'E', t: t.text, fn: () => use() }); } else if (p.mode === 'seat' && !sim.helming && !sim.leaving) { G.sit -= dt; const can = hs && !['anchored', 'anchoring'].includes(sim.captain.mode); if (can) L.push({ k: 'F', t: sim.captain.mode === 'moored' ? '自分で離岸する' : '操船する', fn: helmKey }); if (can || G.sit > 0 || document.body.classList.contains('touch')) L.push({ k: 'E', t: '立つ', fn: () => use() }); } } ui.flag('aim', t); ui.ask(L);
  if (sim.helming) { const T = document.body.classList.contains('touch'), K = T ? [] : [{ k: ['W', 'S'], t: '出力' }, { k: ['A', 'D'], t: '舵' }, { k: 'Space', t: '中立' }]; if (sim.captain.canAnchor(sim.boat)) K.push({ k: 'F', t: '投錨する', fn: helmKey }); K.push({ k: 'E', t: '船長に任せて立つ', fn: () => use() }); if (T && !G.told) { G.told = 1; ui.say('左側をなぞって操船します。上下が出力、左右が舵です', 'note'); } ui.helm(sim, K); }
  if (ui.cardOn) ui.drawCard(sim); if (G.chipT > 0) { G.chipT -= dt; if (G.chipT <= 0) ui.chips([]); }
  const sk = sim.clockTo != null; ui.note(sk ? hm(sim.clock) : sim.warp > 1.05 ? `外海の時間短縮　${sim.warp.toFixed(sim.warp > 3.95 || Math.abs(sim.warp - 2) < .05 ? 0 : 1)}倍` : '');
  if (G.greet > 0) { G.greet -= dt; if (G.greet <= 0) sim.say(G.where === 'offshore' ? 'モナコの沖を西へ向かっています。船内をご自由にどうぞ' : 'ようこそ。出港の支度をしています。船内をご覧になっていてください'); }
  if (G.arr > 0) { G.arr -= dt; if (G.arr <= 0) ui.say(document.body.classList.contains('touch') ? '「船長」から、時刻を進めたり次の航程を選んだりできます' : 'Qキーで、時刻を進めたり次の航程を選んだりできます', 'note'); }
}
function titleCam(dt) { G.tt += dt; const asp = view.asp || 1.6, k = asp < 1 ? 1.75 : asp < 1.4 ? 1.25 : 1, d = 41 * k, sd = asp > 1.2 ? 7.5 : 0, a = sun(tsim.clock).az - Math.PI + Math.atan2(sd, d) + (3 + 4 * Math.sin(G.tt * .035)) * D2R,      // 夕日が題字と船の間に入る向き
    rx = Math.cos(a), rz = Math.sin(a); return { pos: [Math.sin(a) * d, 5.2 + .8 * Math.sin(G.tt * .05), -Math.cos(a) * d], look: [rx * sd, asp < 1 ? -1.5 : 3.4, rz * sd], fov: 40, fade: G.fade }; }
function frame(dt, ms) {
  if (G.st === 'err' || G.st === 'load') return; const f = G.fade; G.fade = clamp(G.fade + Math.sign(G.fadeTo - G.fade) * dt / G.fadeT, Math.min(f, G.fadeTo), Math.max(f, G.fadeTo)); if (G.fade === G.fadeTo && G.after) { const fn = G.after; G.after = null; fn(); }
  if (tsim && (G.st === 'title' || (G.st === 'pause' && G.back === 'title'))) { const n = Math.ceil(dt * 60) || 1; for (let i = 0; i < n; i++) tsim.step(dt / n); tsim.events.length = 0; if (tsim.zone.w > 30 && !G.after) fadeOut(1.4, () => { titleSim(); G.fadeTo = 1; }); view.frame(tsim, titleCam(dt), dt); perf(ms); return; }
  if (!sim) return;
  if (G.st === 'play') { const inp = input(dt), n = Math.ceil(dt * 60) || 1; for (let i = 0; i < n; i++) sim.step(dt / n, inp); events(); snd.update(sim, dt, view.sunAlt); const p = sim.player, near = ['helm', 'saloon', 'stairDown', 'bow'].includes(p.zone); if (near) scr.update(sim, dt); view.frame(sim, { ship: p.eyePos, yaw: p.yaw, pitch: p.pitch, fade: G.fade }, dt); hud(dt); perf(ms); G.saveT -= dt; if (G.saveT <= 0) { G.saveT = 10; keep(); } return; }
  if (!G.dirty) return; G.dirty = 0; const p = sim.player; if (G.st === 'photo') view.frame(sim, { ...photoCam(), fade: 1 }, dt); else if (G.st === 'pause') view.frame(sim, { ship: p.eyePos, yaw: p.yaw, pitch: p.pitch, fade: 1 }, dt, { still: true });
}
G.sim = () => sim || tsim; G.view = () => view; G.ui = () => ui; G.snd = snd; G.begin = begin; G.start = start; G.placeAt = placeAt; G.title = title;       // 点検用

globalThis.claude?.use?.('downloads')?.then?.(d => { dl = d; }).catch?.(() => { }); globalThis.claude?.use?.('tts')?.then?.(t => { tts = t; }).catch?.(() => { });
globalThis.claude?.hot?.snapshot?.(() => ({ save: sim ? sim.save() : null })); if (matchMedia('(pointer:coarse)').matches) document.body.classList.add('touch');
globalThis.claude?.hot?.ready ? globalThis.claude.hot.ready(d => boot(d || {})) : boot(globalThis.claude?.hot?.data || {});
