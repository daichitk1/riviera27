"""共通の座標系と範囲。ゲーム内のローカル座標は x=東, y=上, z=南（メートル）。"""
import math, os

LAT0, LON0 = 43.7050, 7.3700
_f = math.radians(LAT0)
M_LAT = 111132.92 - 559.82 * math.cos(2 * _f) + 1.175 * math.cos(4 * _f)
M_LON = 111412.84 * math.cos(_f) - 93.5 * math.cos(3 * _f)

# 本編の範囲（モナコ東端〜ヴィルフランシュ西、ニース港の手前まで）
W, S, E, N = 7.2850, 43.6600, 7.4560, 43.7760

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
WORK = os.path.join(ROOT, "data", "work")
ASSETS = os.path.join(ROOT, "web", "assets")
for d in (RAW, WORK, ASSETS):
    os.makedirs(d, exist_ok=True)

UA = "Mozilla/5.0 (compatible; geodata-fetch/1.0)"


def ll2xz(lon, lat):
    return (lon - LON0) * M_LON, -(lat - LAT0) * M_LAT


def xz2ll(x, z):
    return LON0 + x / M_LON, LAT0 - z / M_LAT


X0, Z0 = ll2xz(W, N)   # 北西角
X1, Z1 = ll2xz(E, S)   # 南東角
