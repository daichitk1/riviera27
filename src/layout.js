// 艇の間取り。歩行の当たり判定、3Dモデル(tools/build_yacht.py)、試験がすべてこの定義を使う。
// 船体座標: x=右舷(+), y=上(喫水線=0), z=船尾(+)。単位m。向きは 0=船首, 90=右舷, 180=船尾 (時計回り)。

export const LOA = 27, BEAM = 6.6;
export const Y = { lower: -0.70, main: 1.55, helm: 1.85, fore: 1.90, upper: 3.85 };
export const EYE = 1.60, BODY = 1.75, RADIUS = 0.21;

// 甲板の高さでの船体の半幅
export function halfBeam(z) {
  if (z >= -2) return 3.3 - 0.22 * Math.max(0, (z - 7) / 6.5) ** 2;
  const t = Math.min(1, (-2 - z) / 11.5);
  return 3.3 * Math.pow(Math.max(0, 1 - Math.pow(t, 2.3)), 0.72);
}
export const sideDeckY = z => {            // 右舷外通路: 船尾1.55 → 船首1.90 の緩い上り
  const t = Math.min(1, Math.max(0, (4 - z) / 7));
  return Y.main + (Y.fore - Y.main) * (t * t * (3 - 2 * t));
};

const R = (x0, x1, z0, z1) => ({ x0: Math.min(x0, x1), x1: Math.max(x0, x1), z0: Math.min(z0, z1), z1: Math.max(z0, z1) });

// ---- 床。h(x,z) が高さ。mat は足音と質感 ----
export const FLOORS = [
  { id: 'terrace', deck: 'main', zone: 'aft', mat: 'teak', ...R(-3.05, 3.05, 8.0, 12.2), y: Y.main },
  { id: 'saloon', deck: 'main', zone: 'saloon', mat: 'wood', ...R(-2.65, 2.0, -0.35, 8.0), y: Y.main },
  { id: 'passage', deck: 'main', zone: 'saloon', mat: 'wood', ...R(-1.72, 2.0, -1.5, -0.35), y: Y.main },
  { id: 'helmstep', deck: 'main', zone: 'helm', mat: 'wood', ...R(-1.72, 2.0, -2.05, -1.5), ramp: { z0: -1.5, y0: Y.main, z1: -2.05, y1: Y.helm } },
  { id: 'helm', deck: 'main', zone: 'helm', mat: 'wood', ...R(-2.65, 2.0, -4.6, -2.05), y: Y.helm, not: R(-2.65, -1.72, -2.95, -2.05) },
  { id: 'side', deck: 'main', zone: 'side', mat: 'teak', ...R(2.05, 3.15, -4.9, 8.0), fn: 'side' },
  { id: 'fore', deck: 'main', zone: 'bow', mat: 'teak', ...R(-3.1, 3.15, -12.2, -4.9), y: Y.fore },
  { id: 'stairUp', deck: 'main', zone: 'stairUp', mat: 'teak', ...R(-2.95, -2.05, 8.6, 11.25), ramp: { z0: 11.25, y0: Y.main, z1: 8.6, y1: Y.upper } },
  { id: 'upper', deck: 'upper', zone: 'upper', mat: 'teak', ...R(-3.05, 3.05, -0.95, 11.7), y: Y.upper, not: R(-3.05, -2.05, 8.6, 11.35) },
  { id: 'stairDown', deck: 'lower', zone: 'stairDown', mat: 'wood', ...R(-2.62, -1.72, -2.95, -0.35), ramp: { z0: -0.35, y0: Y.main, z1: -2.95, y1: Y.lower } },
  { id: 'hall', deck: 'lower', zone: 'hall', mat: 'wood', ...R(-2.62, 1.3, -3.95, -0.2), y: Y.lower, not: R(-2.62, -1.72, -2.95, -0.2) },
  { id: 'master', deck: 'lower', zone: 'master', mat: 'carpet', ...R(-2.6, 2.6, -0.2, 5.0), y: Y.lower },
];
export function floorHeight(f, x, z) {
  if (f.ramp) { const r = f.ramp, t = Math.min(1, Math.max(0, (z - r.z0) / (r.z1 - r.z0))); return r.y0 + (r.y1 - r.y0) * t; }
  if (f.fn === 'side') return sideDeckY(z);
  return f.y;
}

// ---- 壁・家具・手すり ----
// box: 軸に沿った箱 / seg: 太さ r の線分。y0〜y1 の高さで効く。
const box = (id, x0, x1, z0, z1, y0, y1, o = {}) => ({ id, t: 'box', ...R(x0, x1, z0, z1), y0, y1, ...o });
const seg = (id, ax, az, bx, bz, y0, y1, r = 0.03, o = {}) => ({ id, t: 'seg', ax, az, bx, bz, r, y0, y1, ...o });
const M = Y.main, U = Y.upper, LO = Y.lower, H = Y.helm, F = Y.fore;

export const DOOR = {
  saloon: { id: 'saloon', name: 'ガラス戸', kind: 'slide', x0: -0.60, x1: 0.95, z: 8.0, y0: M, y1: M + 2.05, time: 1.15, at: [0.2, 8.0], deck: 'main' },
  master: { id: 'master', name: '寝室の扉', kind: 'hinge', x0: -0.45, x1: 0.45, z: -0.2, hinge: -0.45, len: 0.90, open: 96, y0: LO, y1: LO + 1.92, time: 0.9, at: [0.05, -0.2], deck: 'lower' },
};

const bulwark = [];
{ // 舷側: 船体の曲線に沿った手すり。メインデッキ
  const pts = []; for (let z = 12.2; z >= -11.9; z -= 0.6) pts.push([halfBeam(z) - 0.2, z]);
  for (let i = 1; i < pts.length; i++) {
    const [a, za] = pts[i - 1], [b, zb] = pts[i];
    bulwark.push(seg('rail', a, za, b, zb, M - 0.2, F + 1.05, 0.05, { rail: 1 }));
    if (za > 7.9 || zb < -4.6) bulwark.push(seg('rail', -a, za, -b, zb, M - 0.2, F + 1.05, 0.05, { rail: 1 }));
  }
}
export const COLLIDERS = [
  ...bulwark,
  // メイン: 上部構造の外壁
  seg('aftglass', -2.75, 8.0, -0.60, 8.0, M, M + 2.1, 0.04), seg('aftglass', 0.95, 8.0, 2.05, 8.0, M, M + 2.1, 0.04),
  seg('hullport', -2.70, 8.0, -2.70, -4.7, M - 0.3, U, 0.05),
  seg('stbdwall', 2.05, 8.0, 2.05, -3.4, M, U, 0.05), seg('stbdwall', 2.05, -3.4, 1.80, -4.75, M, U, 0.05),
  // 船尾テラス
  box('transomL', -1.0, 2.05, 11.35, 12.2, M, M + 0.85), seg('gate', 2.05, 12.15, 3.05, 12.15, M, M + 0.95, 0.04), seg('gate', -3.05, 12.15, -1.0, 12.15, M, M + 0.95, 0.04),
  box('aftTable', -0.1, 1.2, 10.15, 10.9, M, M + 0.72),
  seg('stairSide', -2.05, 8.62, -2.05, 11.2, M, U + 1.0, 0.03), seg('stairSide', -2.05, 8.0, -2.05, 8.62, M, M + 1.9, 0.03), seg('stairEnd', -3.0, 8.45, -2.05, 8.45, M, M + 1.6, 0.03),
  box('planter', -1.75, -1.15, 8.15, 8.6, M, M + 0.9),
  // ラウンジ
  box('sofa', -2.65, -1.72, 4.0, 7.3, M, M + 0.8), box('coffee', -1.15, -0.45, 4.9, 6.4, M, M + 0.38),
  box('sideboard', 1.55, 2.0, 5.0, 7.4, M, M + 0.5), box('armchair', 0.95, 1.75, 3.35, 4.15, M, M + 0.8),
  // ダイニングとキッチン
  box('tallunit', -2.65, -2.0, 2.85, 3.55, M, M + 2.1), box('galley', -2.65, -2.0, 0.72, 2.85, M, M + 0.92),
  box('dtable', 0.62, 1.42, 0.55, 2.55, M, M + 0.75), box('banquette', 1.5, 2.0, 0.35, 2.75, M, M + 0.85),
  box('chairA', 0.08, 0.56, 0.82, 1.28, M, M + 0.85), box('chairB', 0.08, 0.56, 1.82, 2.28, M, M + 0.85),
  // 内階段のガラス手すり
  seg('wellSide', -1.72, -0.35, -1.72, -2.95, LO, H + 1.0, 0.03), seg('wellEnd', -2.70, -2.98, -1.72, -2.98, M, H + 1.0, 0.03),
  // 操縦席まわり
  box('settee', 1.35, 2.0, -1.45, -0.05, M, M + 0.8), box('console', -1.0, 1.95, -4.6, -3.95, H, H + 1.05), box('consoleP', -2.65, -1.0, -4.6, -4.15, H, H + 0.9),
  box('helmchair', 0.62, 1.28, -3.35, -2.70, H, H + 1.2), box('cochair', -0.48, 0.18, -3.35, -2.70, H, H + 1.2),
  // 船首
  box('coach', -2.5, 1.80, -5.9, -4.65, F - 0.1, F + 0.8), box('bowbench', -1.4, 1.4, -6.75, -5.9, F, F + 0.8), seg('portgate', -3.1, -4.95, -2.4, -4.95, F - 0.1, F + 1.0, 0.04),
  box('bowpad', -1.1, 1.1, -9.9, -8.0, F, F + 0.36), box('windlass', -0.55, 0.55, -11.9, -11.0, F, F + 0.5), seg('pulpit', -1.4, -11.75, 1.4, -11.75, F, F + 1.0, 0.05),
  // 屋上
  seg('uRailP', -2.94, 11.6, -2.94, 1.0, U, U + 1.0, 0.04, { rail: 1 }), seg('uRailP', -2.94, 1.0, -2.35, -0.9, U, U + 1.0, 0.04, { rail: 1 }),
  seg('uRailS', 2.94, 11.6, 2.94, 1.0, U, U + 1.0, 0.04, { rail: 1 }), seg('uRailS', 2.94, 1.0, 2.35, -0.9, U, U + 1.0, 0.04, { rail: 1 }),
  seg('uRailA', -2.05, 11.6, 2.94, 11.6, U, U + 1.0, 0.04, { rail: 1 }), seg('uRailA', -2.94, 11.6, -2.05, 11.6, U, U + 1.0, 0.04, { rail: 1 }), seg('uDash', -2.4, -0.88, 2.4, -0.88, U, U + 1.0, 0.05),
  seg('uWellS', -2.05, 8.6, -2.05, 11.4, U - 0.4, U + 1.0, 0.03, { rail: 1 }), seg('uWellA', -3.0, 11.38, -2.05, 11.38, U - 0.4, U + 1.0, 0.03, { rail: 1 }),
  box('pads', 0.05, 2.15, 9.5, 11.45, U, U + 0.4),
  box('uSofa', -2.88, -2.0, 3.2, 6.4, U, U + 0.8), box('uTable', -1.45, -0.75, 4.1, 5.5, U, U + 0.42),
  box('bar', 1.40, 1.95, 3.1, 5.5, U, U + 1.05), box('barback', 2.45, 2.9, 3.1, 5.5, U, U + 0.95),
  box('stool1', 0.86, 1.22, 3.42, 3.78, U, U + 0.75), box('stool2', 0.86, 1.22, 4.12, 4.48, U, U + 0.75), box('stool3', 0.86, 1.22, 4.82, 5.18, U, U + 0.75),
  box('lookP', -1.9, -0.55, 0.05, 0.85, U, U + 0.9), box('lookS', 0.55, 1.9, 0.05, 0.85, U, U + 0.9),
  seg('pole', -2.75, 1.7, -2.75, 1.7, U, U + 2.3, 0.05), seg('pole', 2.75, 1.7, 2.75, 1.7, U, U + 2.3, 0.05), seg('pole', -2.75, 7.4, -2.75, 7.4, U, U + 2.3, 0.05), seg('pole', 2.75, 7.4, 2.75, 7.4, U, U + 2.3, 0.05),
  // 下部: 廊下と主寝室
  seg('hallP', -2.66, -0.35, -2.66, -4.0, LO, M + 0.9, 0.04), seg('hallF', -2.66, -4.0, 1.35, -4.0, LO, LO + 2, 0.05), seg('hallS', 1.35, -4.0, 1.35, -0.2, LO, LO + 2, 0.05),
  seg('mFwd', -2.66, -0.2, -0.45, -0.2, LO, LO + 2, 0.05), seg('mFwd', 0.45, -0.2, 2.7, -0.2, LO, LO + 2, 0.05),
  seg('mPort', -2.55, -0.2, -2.55, 5.0, LO, LO + 2, 0.05), seg('mStbd', 2.55, -0.2, 2.55, 5.0, LO, LO + 2, 0.05), seg('mAft', -2.6, 5.0, 2.6, 5.0, LO, LO + 2, 0.05),
  box('bed', -0.95, 0.95, 2.75, 5.0, LO, LO + 0.58), box('ntP', -1.45, -0.95, 4.45, 5.0, LO, LO + 0.55), box('ntS', 0.95, 1.45, 4.45, 5.0, LO, LO + 0.55),
  box('vanity', 2.05, 2.55, 1.2, 2.6, LO, LO + 0.76), box('vstool', 1.45, 1.87, 1.7, 2.1, LO, LO + 0.46), box('chaise', -2.55, -1.75, 0.9, 2.8, LO, LO + 0.75),
  box('wardP', -2.55, -1.4, -0.15, 0.42, LO, LO + 1.95), box('wardS', 1.25, 2.55, -0.15, 0.42, LO, LO + 1.95),
];

// ---- 座る・横になる。eye は床からの目の高さ、out は立ち上がる位置(先頭から順に空きを探す) ----
export const SEATS = [
  { id: 'aft1', name: '船尾のソファ', deck: 'main', p: [0.5, 11.72], y: M, eye: 1.10, yaw: 0, out: [[-1.45, 11.0], [-0.55, 10.4], [1.7, 10.6]] },
  { id: 'aft2', name: '船尾のソファ', deck: 'main', p: [1.55, 11.72], y: M, eye: 1.10, yaw: 0, out: [[1.75, 10.9], [2.4, 10.9]] },
  { id: 'sofa1', name: 'ソファ', deck: 'main', p: [-2.15, 6.45], y: M, eye: 1.06, yaw: 90, out: [[-1.42, 6.95], [-0.1, 6.9]] },
  { id: 'sofa2', name: 'ソファ', deck: 'main', p: [-2.15, 4.75], y: M, eye: 1.06, yaw: 90, out: [[-1.42, 4.45], [-0.1, 4.4]] },
  { id: 'arm', name: '椅子', deck: 'main', p: [1.35, 3.75], y: M, eye: 1.06, yaw: 235, out: [[0.62, 3.9], [0.5, 3.2]] },
  { id: 'dine1', name: '食卓の椅子', deck: 'main', p: [0.36, 1.05], y: M, eye: 1.17, yaw: 90, out: [[-0.35, 1.05], [-0.35, 0.3]] },
  { id: 'dine2', name: '食卓の椅子', deck: 'main', p: [0.36, 2.05], y: M, eye: 1.17, yaw: 90, out: [[-0.35, 2.05], [-0.35, 2.8]] },
  { id: 'helm', name: '操縦席', deck: 'main', p: [0.95, -2.98], y: H, eye: 1.33, yaw: 0, out: [[0.4, -2.45], [0.95, -2.35], [-0.8, -2.5]], helm: true },
  { id: 'co', name: '副操縦席', deck: 'main', p: [-0.15, -2.98], y: H, eye: 1.33, yaw: 0, out: [[-0.85, -2.6], [0.4, -2.45]] },
  { id: 'bow1', name: '船首のベンチ', deck: 'main', p: [0.65, -6.38], y: F, eye: 1.10, yaw: 0, out: [[0.65, -7.3], [1.75, -6.6]] },
  { id: 'bow2', name: '船首のベンチ', deck: 'main', p: [-0.65, -6.38], y: F, eye: 1.10, yaw: 0, out: [[-0.65, -7.3], [-1.75, -6.6]] },
  { id: 'bowpad', name: '船首のマット', deck: 'main', p: [0, -9.3], y: F, eye: 0.72, yaw: 0, lie: true, out: [[1.45, -8.9], [-1.45, -8.9]] },
  { id: 'usofa1', name: '屋上のソファ', deck: 'upper', p: [-2.38, 5.6], y: U, eye: 1.06, yaw: 90, out: [[-1.7, 5.95], [-1.0, 6.2]] },
  { id: 'usofa2', name: '屋上のソファ', deck: 'upper', p: [-2.38, 4.0], y: U, eye: 1.06, yaw: 90, out: [[-1.7, 3.6], [-1.0, 3.4]] },
  { id: 'stool', name: 'バーの椅子', deck: 'upper', p: [1.04, 4.3], y: U, eye: 1.32, yaw: 90, out: [[0.4, 4.3], [0.4, 3.4]] },
  { id: 'lookP', name: '展望席', deck: 'upper', p: [-1.22, 0.5], y: U, eye: 1.12, yaw: 0, out: [[-1.22, -0.4], [-0.1, 0.3]] },
  { id: 'lookS', name: '展望席', deck: 'upper', p: [1.22, 0.5], y: U, eye: 1.12, yaw: 0, out: [[1.22, -0.4], [0.1, 0.3]] },
  { id: 'pad1', name: '日光浴用ベッド', deck: 'upper', p: [0.58, 10.0], y: U, eye: 0.78, yaw: 180, lie: true, out: [[-0.35, 10.2], [0.6, 9.1]] },
  { id: 'pad2', name: '日光浴用ベッド', deck: 'upper', p: [1.62, 10.0], y: U, eye: 0.78, yaw: 180, lie: true, out: [[1.6, 9.1], [2.5, 10.2]] },
  { id: 'bedS', name: 'ベッド', deck: 'lower', p: [0.48, 4.46], y: LO, eye: 0.98, yaw: 0, lie: true, out: [[1.35, 3.4], [1.35, 2.6]] },
  { id: 'bedP', name: 'ベッド', deck: 'lower', p: [-0.48, 4.46], y: LO, eye: 0.98, yaw: 0, lie: true, out: [[-1.35, 3.4], [-1.35, 2.6]] },
  { id: 'chaise', name: '窓辺のソファ', deck: 'lower', p: [-2.12, 1.9], y: LO, eye: 1.02, yaw: 90, out: [[-1.45, 1.9], [-1.3, 1.1]] },
];

// ---- そのほか手で触れるもの ----
export const LIGHTS = {
  saloon: { name: 'ラウンジの照明' }, helm: { name: '操縦席の夜間灯' }, lower: { name: '寝室と廊下の照明' }, deck: { name: '屋外の照明' },
};
export const SWITCHES = [
  { id: 'swSaloon', light: 'saloon', p: [0.98, 7.959], y: M + 1.15, face: 0, from: 'in', slim: true },
  { id: 'swSaloon2', light: 'saloon', p: [-2.24, 3.556], y: M + 1.15, face: 180 },
  { id: 'swHelm', light: 'helm', p: [1.994, -2.45], y: H + 0.57, face: 270 },
  { id: 'swDeck', light: 'deck', p: [0.98, 8.041], y: M + 1.15, face: 180, from: 'out', slim: true },
  { id: 'swDeckU', light: 'deck', p: [2.55, 5.506], y: U + 0.7, face: 180 },
  { id: 'swMaster', light: 'lower', p: [0.72, -0.144], y: LO + 1.12, face: 180 },
  { id: 'swBed', light: 'lower', p: [1.64, 4.994], y: LO + 0.85, face: 0 },
  { id: 'swHall', light: 'lower', p: [0.72, -0.256], y: LO + 1.12, face: 0 },
];
export const LOCKED = [
  { id: 'vip', name: 'ゲスト室', p: [0.0, -3.94], y: LO + 1.0, msg: 'ゲスト室は次の拡張で開きます' },
  { id: 'twin', name: 'ゲスト室', p: [1.29, -1.8], y: LO + 1.0, msg: 'ゲスト室は次の拡張で開きます' },
  { id: 'swim', name: '海水浴用プラットフォーム', p: [2.55, 12.15], y: M + 0.8, msg: '海へ降りるデッキは次の拡張で開きます' },
];

// 同じ階の安全な立ち位置(保存位置が塞がっていたときの戻り先)
export const SAFE = {
  main: [[0.3, 6.9], [-0.35, 3.2], [-0.4, -1.0], [2.55, 5.0], [-1.45, 9.8]],
  upper: [[-0.2, 7.6], [0.2, 2.4], [-1.2, 9.0]],
  lower: [[-0.2, -1.6], [0.0, 1.4], [1.6, 3.2]],
};
export const START = { p: [-0.7, 11.0], yaw: 356, deck: 'main' };      // 灯りの点いたラウンジを正面に見る

// 企画で往復を求める3経路 (試験と案内に使用)。扉は door: で開閉する
export const PATHS = {
  roof: [[0.2, -2.45], [-0.45, -1.8], [-0.4, 0.2], [-0.4, 3.0], [0.15, 6.8], { door: 'saloon' }, [0.15, 8.6], [-0.75, 9.6], [-1.5, 10.9], [-1.5, 11.75], [-2.5, 11.75], [-2.5, 11.2], [-2.5, 8.5], [-1.4, 7.9], [-0.2, 7.0], [-0.1, 2.6], [0, 0.4], [0, -0.4]],
  cabin: [[-0.45, 3.0], [-0.9, 0.9], [-1.3, 0.2], [-2.18, 0.2], [-2.18, -0.35], [-2.18, -3.35], [-1.2, -3.4], [0, -1.6], [0.0, -0.75], { door: 'master' }, [0.12, 0.9], [0.9, 2.2], [1.35, 3.6]],
  bow: [[0.15, 6.8], { door: 'saloon' }, [0.3, 8.6], [2.55, 8.9], [2.57, 7.5], [2.57, -2.5], [2.45, -4.6], [2.3, -6.2], [1.75, -7.4], [0, -7.45], [1.6, -8.6], [1.5, -10.4]],
};
