// 太陽と月の位置(低精度の式。誤差は0.3度ほど)。方位は北0・東正、単位はrad
const R = Math.PI / 180;
export const DATE = { y: 2026, m: 9, d: 20, tz: 2 };         // 保存済み海況と同じ9月20日、中央ヨーロッパ夏時間
function jd(clock) { const { y, m, d, tz } = DATE; return Date.UTC(y, m - 1, d) / 86400000 + 2440587.5 + clock / 86400 - tz / 24; }
function toAzAlt(ra, dec, T, lat, lon) { const gmst = (280.46061837 + 360.98564736629 * T) % 360, H = (gmst + lon) * R - ra, a = Math.asin(Math.sin(lat) * Math.sin(dec) + Math.cos(lat) * Math.cos(dec) * Math.cos(H)), z = Math.atan2(-Math.cos(dec) * Math.sin(H), Math.sin(dec) * Math.cos(lat) - Math.cos(dec) * Math.sin(lat) * Math.cos(H)); return { az: z, alt: a, H }; }
export function sun(clock, latDeg = 43.71, lon = 7.37) {
  const T = jd(clock) - 2451545, g = (357.529 + 0.98560028 * T) * R, q = 280.459 + 0.98564736 * T, L = (q + 1.915 * Math.sin(g) + 0.020 * Math.sin(2 * g)) * R, e = (23.439 - 3.6e-7 * T) * R;
  const o = toAzAlt(Math.atan2(Math.cos(e) * Math.sin(L), Math.cos(L)), Math.asin(Math.sin(e) * Math.sin(L)), T, latDeg * R, lon); const h = o.alt / R; o.alt += (h > -1.2 ? 1.02 / Math.tan((h + 10.3 / (h + 5.11)) * R) / 60 : 0) * R; return o;     // 大気差
}
export function moon(clock, latDeg = 43.71, lon = 7.37) {
  const T = jd(clock) - 2451545, L = 218.316 + 13.176396 * T, M = (134.963 + 13.064993 * T) * R, F = (93.272 + 13.229350 * T) * R, D = (297.850 + 12.190749 * T) * R;
  const lam = (L + 6.289 * Math.sin(M) + 1.274 * Math.sin(2 * D - M) + 0.658 * Math.sin(2 * D)) * R, be = 5.128 * Math.sin(F) * R, e = 23.439 * R;
  const ra = Math.atan2(Math.sin(lam) * Math.cos(e) - Math.tan(be) * Math.sin(e), Math.cos(lam)), dec = Math.asin(Math.sin(be) * Math.cos(e) + Math.cos(be) * Math.sin(e) * Math.sin(lam));
  const o = toAzAlt(ra, dec, T, latDeg * R, lon), g = (357.529 + 0.98560028 * T) * R, ls = (280.459 + 0.98564736 * T + 1.915 * Math.sin(g)) * R; o.alt -= 0.95 * R * Math.cos(o.alt); o.phase = (1 - Math.cos(lam - ls)) / 2; o.wax = Math.sin(lam - ls) > 0; return o;
}
export function sidereal(clock, lon = 7.37) { return ((280.46061837 + 360.98564736629 * (jd(clock) - 2451545) + lon) % 360) * R; }
export const hm = c => { c = ((c % 86400) + 86400) % 86400; return `${Math.floor(c / 3600)}:${String(Math.floor(c / 60) % 60).padStart(2, '0')}`; };
