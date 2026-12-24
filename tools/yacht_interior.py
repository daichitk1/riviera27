# build_yacht.py から読み込まれる: 主甲板の室内と下部デッキ
yawT = lambda yaw: rot("y", -yaw)


def curtain(g, x, z0, z1, y0, y1, folds, amp=.032, m="sheer", ax="z"):
    n = folds * 8; t = np.linspace(0, 1, n + 1); a = np.sin(t * folds * 2 * np.pi) * amp; w = z0 + (z1 - z0) * t + np.sin(t * folds * 4 * np.pi) * amp * .25; V = []
    for y, k in ((y1, .75), (lerp(y0, y1, .5), .95), (y0, 1.1)): V.append(np.stack([x + a * k, np.full(n + 1, y), w] if ax == "z" else [w, np.full(n + 1, y), x + a * k], 1))
    put(g, m, np.concatenate(V), grid(3, n + 1), lm=.4, smooth=75, UV=np.stack([np.tile(t * abs(z1 - z0) * 1.6, 3), np.repeat([y1, lerp(y0, y1, .5), y0], n + 1)], 1))


def books(g, x, y, z, yaw, cols):
    T = yawT(yaw); h = y
    for i, (c, w, d, t) in enumerate(cols):
        with tint(c): V, F, N = rbox(-w / 2, w / 2, 0, t, -d / 2, d / 2, .003, 1); put(g, "solid", V, F, N, T=T @ rot("y", i * 7), at=(x, h, z), lm=.4)
        with tint("f1ece0"): V, F, N = rbox(-w / 2 + .004, w / 2 + .001, .003, t - .003, -d / 2 + .004, d / 2 - .004, .001, 1); put(g, "solid", V, F, N, T=T @ rot("y", i * 7), at=(x, h, z), lm=.2)
        h += t


def handle(g, p, d, L=.13, m="bronze"):          # 取っ手: p 中心, d=(向きx,z)
    d = np.array([d[0], 0, d[1]], float); s = np.cross([0, 1, 0], d); a, b = p + s * L / 2, p - s * L / 2; tube(g, m, [a, a + d * .03, b + d * .03, b], .006, 7, lm=.2)


# ---- 床・天井 ----
wellR = sbox(-2.66, -2.97, -1.72, -.35)
slab("sal", "oak", sbox(-2.65, -1.525, 2.0, 7.965).difference(wellR), M - .02, M, bottom=False); slab("sal", "oak", Polygon([(-2.65, -1.942), (2.0, -1.942), (2.0, -3.4), (float(xs_(-4.6)) - .05, -4.6), (float(xp_(-4.6)) + .05, -4.6), (-2.65, -3.6)]).difference(wellR), H - .02, H, bottom=False)
for k, (za, zb_) in enumerate(((-1.5, -1.70), (-1.685, -1.885))): y = M + .1 * (k + 1); bx("sal", "oak", -1.70, 1.99, y - .1, y, zb_, za, .008, 2, grain="x"); bx("sal", "lampH", -1.6, 1.9, y - .035, y - .028, za, za + .003, .001, lm=.1)
bx("sal", "oak", -1.70, 1.99, H - .1, H, -1.95, -1.87, .008, 2, grain="x"); bx("sal", "lampH", -1.6, 1.9, H - .035, H - .028, -1.871, -1.867, .001, lm=.1)
slab("sal", "walnut", Polygon([(-1.485, M - .02), (-1.485, M + .106), (-1.670, M + .106), (-1.670, M + .206), (-1.855, M + .206), (-1.855, H + .004), (-1.92, H + .004), (-1.92, M - .02)]), -1.735, -1.699, plane="zy", bev=.003, grain="z")      # 段の左端をふさぐ板。階段の吹き抜けから下がのぞいて見えないようにする
tray = rrect(-1.35, 1.0, 1.5, 6.9, .1); per = sbox(-2.66, -.95, 2.01, 7.97); lo, hi = 3.565, 3.64
slab("sal", "ceil", per.difference(tray), lo + .02, lo, lm=.9); slab("sal", "ceil", tray.buffer(.12), hi + .008, hi, lm=1.0, bottom=False)
bx("sal", "ceil", -2.66, 2.01, lo - .002, 3.592, -.962, -.948, .002, 1, lm=.4)      # 操縦席の天井との境
c = np.array(tray.buffer(.10).exterior.coords); [put("sal", "ceil", np.array([[a[0], lo + .02, a[1]], [b[0], lo + .02, b[1]], [b[0], hi, b[1]], [a[0], hi, a[1]]]), np.array([[0, 1, 2], [0, 2, 3]]), N=np.tile([-(a[0] + b[0]) / 2 - .175, 0, 4.2 - (a[1] + b[1]) / 2], (4, 1)) * [1, 0, .3], lm=.4) for a, b in zip(c[:-1], c[1:])]
c = np.array(tray.buffer(.060).exterior.coords)[:-1]; V, F, UV = sweep(np.stack([c[:, 0], np.full(len(c), lo + .0228), c[:, 1]], 1), np.array([[-.008, -.0025], [.008, -.0025], [.008, .0025], [-.008, .0025]]), closed=True); put("sal", "lampS", V, F, UV=UV, lm=.1)
for x in np.linspace(-1.35, 1.0, 4)[1:-1]: ribbon("sal", [(x, hi, 1.5 - .1), (x, hi, 7.0)], (0, -1, 0), .012, "seam", .0008)
for z in np.linspace(1.5, 6.9, 7)[1:-1]: ribbon("sal", [(-1.45, hi, z), (1.1, hi, z)], (0, -1, 0), .012, "seam", .0008)
for z in (.4, 2.1, 3.9, 5.6, 7.2): [spot("sal", "lampS", x, lo, z) for x in (-2.15, 1.5)]
for z in (3.0, 5.4): [spot("sal", "lampS", x, hi, z) for x in (-.75, .4)]
u = np.linspace(1, 0, 50); slab("sal", "suede", Polygon([(-2.66, -.90), (2.01, -.90), (2.01, -3.42)] + [(float(q[0]), float(q[2])) for q in ws(u, vt(u), -.016)] + [(-2.66, -3.42)]).buffer(0), 3.598, 3.59, lm=.9)
for x in (-.15, .95, 1.6): spot("sal", "lampH", x, 3.59, -2.3)
bx("sal", "dark", .35, 1.55, 3.52, 3.592, -3.62, -3.34, .02, 2); [bx("sal", "blk", x - .04, x + .04, 3.512, 3.522, -3.55, -3.42, .006, 1, lm=.2) for x in (.5, .7, .9, 1.1, 1.3)]
# 巾木・窓台・壁の革張り
for sx, x in ((1, 2.0), (-1, -2.65)):
    for a, b in (((-3.4, -1.9), (2.8, 7.95)) if sx > 0 else ((3.6, 3.98), (7.32, 7.95))): bx("sal", "walnut", *sorted((x, x - sx * .014)), (H if b < 0 else M), (H if b < 0 else M) + .08, a, b, .004)
slab("sal", "walnut", Polygon([(2.0, -3.4), (1.986, -3.4), (float(xs_(-4.0)) - .064, -4.0), (float(xs_(-4.0)) - .05, -4.0)]), H, H + .08)
for a, b in ((4.48, 7.69), (.22, 4.32)): y = 2.075 if a > 4 else 2.295; bx("sal", "walnut", 1.90 if a > 4 else 1.94, 2.0, y - .028, y, a, b, .008, 2)
bx("sal", "walnut", -2.65, -2.52, 2.105, 2.133, 3.70, 7.69, .008, 2)
for z in np.arange(3.0, 4.9, .62): pad("sal", "leather", (1.985, 1.86, z + .3), (.60, .03, .40), T=rot("y", 0) @ rot("z", 90) @ rot("y", 90), r=.012, crown=.004, inset=.03, seam2=False)
for z in (7.72, 4.40): curtain("sal", 1.90, z - .11, z + .11, 2.08, 3.55, 4)
for z in (7.74, 3.67): curtain("sal", -2.55, z - .10, z + .10, 2.14, 3.55, 4)
curtain("sal", 7.90, -2.60, -2.25, M + .02, 3.55, 6, ax="x"); curtain("sal", 7.90, 1.62, 1.88, M + .02, 3.55, 5, ax="x")
for x in (-2.62, 1.97): tube("sal", "steel", [(x + (.07 if x < 0 else -.07), 3.555, .3), (x + (.07 if x < 0 else -.07), 3.555, 7.9)], .008, 6)

# ---- ラウンジ ----
sofa_z("sal", "fabric", -2.63, -1.72, 4.0, 7.3, M, 3, back=-1, hs=.42, base="walnut")
for z, a, m, y in ((4.42, 14, "navyf", .65), (4.80, -9, "linen", .63), (6.52, 8, "linen", .64), (6.92, -13, "navyf", .66)): pad("sal", m, (-2.28, M + y, z), (.43, .13, .43), T=rot("y", 90) @ rot("z", a) @ rot("x", -64), r=.062, seam=False)
slab("sal", "rug", rrect(-1.70, .55, 4.15, 7.25, .03), M, M + .012, bev=.004, lm=1); 
slab("sal", "walnut", rrect(-1.15, -.45, 4.9, 6.4, .12), M + .335, M + .375, bev=.014, lm=1.3)
q = np.array(rrect(-1.02, -.58, 5.10, 6.20, .10).exterior.coords)[:-1]; tube("sal", "bronze", np.stack([q[:, 0], np.full(len(q), M + .02), q[:, 1]], 1), .010, 8, closed=True); [tube("sal", "bronze", [(x, M + .02, z), (x, M + .335, z)], .010, 8) for x in (-1.02, -.58) for z in (5.22, 6.08)]
books("sal", -.88, M + .375, 5.25, 14, [("23405e", .24, .31, .032), ("d9d2c2", .22, .29, .026)]); slab("sal", "leather", rrect(-1.02, -.60, 5.75, 6.12, .04), M + .375, M + .387, bev=.004)
lathe("sal", "gel", [(0, 0), (.05, 0), (.07, .05), (.062, .12), (.035, .16), (.04, .175), (.032, .172), (.03, .15), (0, .15)], (-.72, M + .387, 5.90), 28); 
for i in range(26): a, b = rng.uniform(0, 6.28), rng.uniform(10, 48); L = rng.uniform(.16, .30); T = rot("y", math.degrees(a)) @ rot("z", b); P = np.array([[0, .15 + L * t, 0] for t in np.linspace(0, 1, 3)]) @ T.T + [-.72, M + .387, 5.90]; tube("sal", "leaf", P, .0018, 4, lm=.05); [put("sal", "leaf", np.array([[-.010, 0, 0], [0, .003, .036], [.010, 0, 0], [0, .003, -.012]]) * 1.1, np.array([[0, 1, 2], [0, 2, 3]]), T=T @ rot("x", rng.uniform(-80, 80)) @ rot("y", rng.uniform(0, 360)), at=np.array([0, .15 + L * t, 0]) @ T.T + [-.72, M + .387, 5.90], UV=np.array([[0, .5], [.5, 1], [1, .5], [.5, 0]]), lm=.2) for t in (.5, .65, .8, .92, 1)]
bx("sal", "blk", 1.60, 1.98, M, M + .05, 5.05, 7.35, .004, lm=.3); bx("sal", "walnut", 1.56, 2.0, M + .05, M + .46, 5.02, 7.38, .006, 2, sub=(1, 1, 3)); slab("sal", "marble", rrect(1.535, 2.0, 5.0, 7.4, .015), M + .46, M + .485, bev=.008)
for z in np.arange(5.08, 7.35, .058): bx("sal", "walnut", 1.546, 1.562, M + .075, M + .44, z - .019, z + .019, .005, 2, grain="y", lm=.7)
lathe("sal", "bronze", [(0, 0), (.075, 0), (.075, .012), (.02, .03), (.016, .10), (.045, .16), (.05, .20), (.03, .26), (.012, .30), (.012, .40)], (1.77, M + .485, 7.08), 26); lathe("sal", "lampSs", [(.155, .30), (.11, .52)], (1.77, M + .485, 7.08), 30, lm=.3); lathe("sal", "lampSs", [(.10, .515), (.150, .305)], (1.77, M + .485, 7.08), 30, lm=.1)
books("sal", 1.76, M + .485, 5.55, 80, [("8a4b2e", .23, .30, .03), ("e8e3d6", .21, .28, .034), ("2d4a52", .19, .26, .022)]); lathe("sal", "bronze", [(0, 0), (.05, 0), (.05, .02), (.012, .03), (.012, .09)], (1.78, M + .485, 6.25), 20)
a = np.linspace(0, 6.283, 40)[:-1]; tube("sal", "bronze", np.stack([1.78 + .02 * np.sin(2 * a), M + .485 + .20 + .11 * np.sin(a), 6.25 + .11 * np.cos(a)], 1), .014, 10, closed=True, lm=.5)
def tub(g, x, z, y, yaw, m="leather", col="b88c5c"):
    T = yawT(yaw); at = (x, y, z); lathe(g, "walnut", [(.0, 0), (.27, 0), (.28, .015), (.28, .06), (.24, .075)], at, 32)
    with tint(col):
        a = np.radians(np.linspace(-28, 208, 34)); R_ = .345; P = np.stack([R_ * np.cos(a), np.zeros(34), R_ * np.sin(a)], 1); hh = 1 + .32 * np.clip(np.sin(a), 0, 1) ** 1.2; V, F, UV = sweep(P @ T.T + np.array(at) + [0, .40, 0], np.array(rrect(-.05, .05, -.26, .26, .048, 5).exterior.coords)[:-1], fixed=True, scale=np.stack([np.ones(34), hh], 1)); put(g, m, V, F, UV=UV, lm=.8); pad(g, m, np.array(at) + T @ np.array([0, .34, -.03]), (.56, .17, .58), T=T, r=.07)
        lathe(g, m, [(.0, .075), (.30, .075), (.32, .10), (.32, .26), (.30, .275), (.0, .275)], at, 32)
        for s in (-1, 1): Q = np.stack([(R_ + s * .051) * np.cos(a[2:-2]), .40 + .22 * hh[2:-2], (R_ + s * .051) * np.sin(a[2:-2])], 1); ribbon(g, Q @ T.T + np.array(at), np.stack([s * np.cos(a[2:-2]), 0 * a[2:-2], s * np.sin(a[2:-2])], 1) @ T.T)
tub("sal", 1.35, 3.75, M, 235)

# ---- 食堂とキッチン ----
slab("sal", "walnut", rrect(.62, 1.42, .55, 2.55, .10), M + .705, M + .75, bev=.016, lm=1.4)
for z in (1.05, 2.05): slab("sal", "bronze", rrect(.86, 1.18, z - .16, z + .16, .03), M, M + .014, bev=.004, lm=.4); bx("sal", "bronze", .985, 1.055, M + .01, M + .705, z - .09, z + .09, .008, 2, lm=.4)
sofa_z("sal", "leather", 1.50, 2.0, .35, 2.75, M, 3, back=1, hs=.46, hb_=.84, arm=False, base="walnut")
def chair(g, x, z, y, yaw, m="fabric"):
    T = yawT(yaw); at = np.array([x, y, z]); pad(g, m, at + T @ np.array([0, .435, 0]), (.46, .08, .45), T=T, r=.035, inset=.03, seam2=False); bx(g, "walnut", -.21, .21, .375, .40, -.20, .20, .006, 1, T=T, at=at, lm=.4)
    for a, b in ((-1, -1), (1, -1), (-1, 1), (1, 1)): V, F, UV = sweep(np.array([[a * .19, .39, b * .17], [a * .205, 0, b * .205]]) @ T.T + at, circle(.017, 10), scale=np.array([[1.15, 1.15], [.62, .62]])); put(g, "walnut", V, F, UV=UV[:, ::1], lm=.3)
    a = np.radians(np.linspace(25, 155, 15)); P = np.stack([.27 * np.cos(a), np.full(15, .70), .02 + .22 * np.sin(a)], 1); V, F, UV = sweep(P @ T.T + at, np.array(rrect(-.022, .022, -.13, .13, .02, 4).exterior.coords)[:-1], fixed=True); put(g, m, V, F, UV=UV, lm=.7)
    for s in (0, -1): V, F, UV = sweep(np.array([[.20 * (1 + 2 * s), .39, .17], [.225 * (1 + 2 * s), .62, .135]]) @ T.T + at, circle(.014, 8)); put(g, "walnut", V, F, UV=UV, lm=.2)
chair("sal", .32, 1.05, M, 90); chair("sal", .32, 2.05, M, 90)
lathe("sal", "gel", [(.03, 0), (.12, .004), (.18, .045), (.20, .085), (.19, .085), (.11, .018), (0, .014)], (1.02, M + .75, 1.55), 30)
with tint("e8b820"):
    for i in range(7): a = i * .98; lathe("sal", "solid", [(0, -.036), (.02, -.03), (.034, 0), (.02, .03), (.006, .042), (0, .044)], (1.02 + .085 * math.cos(a) * (i < 6), M + .80 + .05 * (i == 6), 1.55 + .085 * math.sin(a) * (i < 6)), 12, T=rot("x", 75) @ rot("z", 50 * i), lm=.3)
for z in (1.05, 2.05):
    lathe("sal", "gel", [(0, 0), (.085, 0), (.135, .012), (.138, .016), (.09, .006), (0, .005)], (.80, M + .75, z), 30, lm=.5); lathe("sal", "glass", [(0, 0), (.032, .001), (.004, .008), (.0035, .075), (.03, .10), (.037, .14), (.030, .19)], (1.06, M + .75, z + .22), 22, lm=.1)
    with tint("e9e4d8"): bx("sal", "solid", .74, .86, M + .757, M + .772, z - .035, z + .035, .005, 2, lm=.3)
bx("sal", "blk", -2.62, -2.08, M, M + .09, .74, 2.83, .004, lm=.3); bx("sal", "lacq", -2.65, -2.035, M + .09, M + .885, .725, 2.85, .004, sub=(1, 1, 3)); slab("sal", "marble", sbox(-2.65, .70, -2.0, 2.85), M + .885, M + .92, bev=.008, lm=1.2); bx("sal", "marble", -2.65, -2.632, M + .92, 2.60, .72, 2.85, .002)
for i in range(4): z = .725 + 2.125 * i / 4; bx("sal", "lacq", -2.036, -2.018, M + .10, M + (.87 if i != 1 else .60), z + .003, z + 2.125 / 4 - .003, .004, 2, grain="y", lm=.8); tube("sal", "bronze", [(-2.005, M + (.80 if i != 1 else .55), z + .12), (-2.005, M + (.80 if i != 1 else .55), z + .41)], .006, 6)
bx("sal", "lacq", -2.036, -2.018, M + .61, M + .87, 1.259, 1.784, .004, 2, lm=.8); tube("sal", "bronze", [(-2.005, M + .80, 1.38), (-2.005, M + .80, 1.67)], .006, 6)
slab("sal", "blk", rrect(-2.56, -2.12, 1.02, 1.56, .02), M + .92, M + .926, bev=.002); slab("sal", "steel", rrect(-2.50, -2.13, 1.95, 2.40, .04).difference(rrect(-2.485, -2.145, 1.965, 2.385, .035)), M + .919, M + .923); bx("sal", "steel", -2.485, -2.145, M + .77, M + .772, 1.965, 2.385, .0005, lm=.3)
for a, b, c_, d in ((-2.485, -2.485, 1.965, 2.385), (-2.145, -2.145, 1.965, 2.385), (-2.485, -2.145, 1.965, 1.965), (-2.485, -2.145, 2.385, 2.385)): V = np.array([[a, M + .77, c_], [b, M + .77, d], [b, M + .92, d], [a, M + .92, c_]]); put("sal", "steel", V, np.array([[0, 1, 2], [0, 2, 3]]), N=np.tile(np.array([-2.315, 0, 2.175]) - V.mean(0) * [1, 0, 1], (4, 1)), lm=.2)
tube("sal", "steel", [(-2.55, M + .92, 2.17), (-2.55, M + 1.18, 2.17), (-2.50, M + 1.25, 2.17), (-2.40, M + 1.25, 2.17), (-2.36, M + 1.20, 2.17), (-2.36, M + 1.14, 2.17)], .011, 9, sm=.02); lathe("sal", "steel", [(.022, 0), (.022, .02), (.012, .025), (.012, .05), (0, .052)], (-2.55, M + .92, 2.30), 12)
bx("sal", "dark", -2.58, -2.28, M + .92, M + 1.20, 2.52, 2.72, .02, 3, lm=.5); bx("sal", "steel", -2.30, -2.18, M + .92, M + .945, 2.54, 2.70, .005, 1, lm=.3); tube("sal", "steel", [(-2.27, M + 1.10, 2.62), (-2.22, M + 1.10, 2.62), (-2.20, M + 1.06, 2.62)], .009, 7)
slab("sal", "oak", rrect(-2.50, -2.18, .74, .98, .02), M + .92, M + .94, bev=.004)
with tint("c98f4e"): V, F, N = rbox(-.11, .11, 0, .075, -.045, .045, .036, 4, (3, 1, 1), (0, .012, 0)); put("sal", "solid", V, F, T=rot("y", 60), at=(-2.34, M + .94, .86), lm=.4)
bx("sal", "lampS", -2.63, -2.60, 2.612, 2.620, .85, 2.75, .002, lm=.1); bx("sal", "walnut", -2.65, -2.50, 2.62, 2.65, .74, 2.84, .006, 2)
bx("sal", "blk", -2.62, -2.08, M, M + .09, 2.87, 3.53, .004, lm=.3); bx("sal", "walnut", -2.65, -2.02, M + .09, M + 2.0, 2.855, 3.55, .006, 2, grain="y", sub=(1, 3, 1)); 
for y0, y1, m in ((.10, .88, "walnut"), (.90, 1.36, "blk"), (1.38, 1.99, "walnut")): bx("sal", m, -2.022, -2.004, M + y0, M + y1, 2.862, 3.543, .005, 2, grain="y", lm=.8)
tube("sal", "steel", [(-1.985, M + 1.30, 2.95), (-1.985, M + 1.30, 3.46)], .009, 8); [tube("sal", "bronze", [(-1.99, M + a, 3.48), (-1.99, M + b, 3.48)], .006, 6) for a, b in ((.45, .80), (1.45, 1.75))]
# ---- 内階段 ----
n = 11; rise, run = (M - LO) / n, 2.6 / n; gl = lambda z: M + (M - LO) / 2.6 * (z + .35)
for i in range(n - 1): y = M - rise * (i + 1); z1 = -.35 - run * i; bx("sal", "oak", -2.65, -1.735, y - .035, y, z1 - run - .012, z1 + .012, .010, 2, grain="x"); bx("sal", "panel", -2.65, -1.735, y, y + rise - (.035 if i else .018), z1 - .004, z1 + .004, .001, lm=.4); (bx("sal", "lampL", -2.35, -2.05, y + .08, y + .088, z1 - .007, z1 - .004, .001, lm=.1) if i % 2 == 1 else None)
bx("sal", "panel", -2.65, -1.735, LO, LO + rise, -.35 - run * 10 - .004, -.35 - run * 10 + .004, .001, lm=.4)
under = Polygon([(-.20, LO), (-.20, 1.40), (-.35, 1.40), (-2.95, LO)]); slab("low", "walnut", under, -1.735, -1.70, plane="zy", grain="y"); st_ = Polygon([(-.33, gl(-.33) - .02), (-.33, M + .0), (-2.97, M), (-2.97, LO - .0), (-2.90, LO)]); slab("sal", "panel", Polygon([(-.20, LO), (-.20, M), (-3.98, M), (-3.98, LO)]), -2.68, -2.655, plane="zy", bottom=False)
bx("sal", "walnut", -1.735, -1.70, 1.350, M + .004, -2.97, -.30, .005, 2); bx("sal", "walnut", -1.735, -1.70, M, H + .004, -2.98, -1.9, .005, 2); bx("sal", "walnut", -2.65, -1.70, 1.38, H + .004, -3.0, -2.965, .005, 2, grain="x"); bx("sal", "panel", -2.65, -1.70, 1.36, H - .02, -2.966, -2.955, .001, lm=.4)
slab("glass", "glass", Polygon([(-.40, M + .03), (-.40, M + .90), (-1.45, M + .90), (-2.05, H + .90), (-2.93, H + .90), (-2.93, H + .03), (-1.95, H + .03), (-1.85, M + .03)]), -1.722, -1.712, plane="zy", lm=.1); slab("glass", "glass", rrect(-2.62, -1.76, H + .03, H + .90, .01), -2.987, -2.977, plane="xy", lm=.1)
tube("sal", "walnut", [(-1.717, M + .93, -.36), (-1.717, M + .93, -1.45), (-1.717, H + .93, -2.05), (-1.717, H + .93, -2.98), (-2.62, H + .93, -2.98)], .022, 10, lm=.6); tube("sal", "walnut", [(-2.60, gl(-.3) + .92, -.3), (-2.60, gl(-2.9) + .92, -2.9)], .018, 10, lm=.5)
slab("glass", "glass", Polygon([(-.40, 1.36), (-2.90, 1.36), (-2.90, LO + .06), (-.40, gl(-.40) + .02)]), -1.722, -1.712, plane="zy", lm=.1)

# ---- 操縦席 ----
cp = Polygon([(-3.99, H), (-3.99, 2.36), (-3.93, 2.43), (-3.955, 2.475), (-4.33, 2.81), (-4.29, 2.875), (-4.36, 2.90), (-4.60, 2.885), (-4.62, H)]).buffer(-.008).buffer(.008); slab("sal", "dark", cp, -.98, 1.93, plane="zy", bev=.012, lm=1); bx("sal", "walnut", -.99, 1.94, H + .07, 2.33, -4.0, -3.965, .012, 2, grain="x", sub=(4, 1, 1)); bx("sal", "blk", -.96, 1.92, H, H + .07, -4.05, -3.98, .003, lm=.3); bx("sal", "lampH", -.9, 1.85, H + .058, H + .066, -3.985, -3.978, .001, lm=.1)
sa = math.atan2(2.81 - 2.475, 4.33 - 3.955); ax_y, ax_z = math.sin(sa), -math.cos(sa); nn_ = np.array([0, math.cos(sa), math.sin(sa)]); P0 = np.array([0, 2.475, -3.955])
def onpanel(u, v, o=0): return np.array([u, 0, 0]) + P0 + v * np.array([0, ax_y, ax_z]) + nn_ * o
TP = np.stack([[1, 0, 0], nn_, np.cross([1, 0, 0], nn_)], 1)
for k, x in enumerate((-.08, .42, .95, 1.48)):
    w, h = (.40, .25) if k == 0 else (.48, .30); V, F, N = rbox(-w / 2 - .012, w / 2 + .012, -.012, .010, -h / 2 - .012, h / 2 + .012, .008, 2); put("sal", "blk", V, F, N, T=TP, at=onpanel(x, .27), lm=.4); q = [onpanel(x + a * w / 2, .27 + b * h / 2, .0108) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; put("sal", "screen", q, [[0, 1, 2], [0, 2, 3]], N=np.tile(nn_, (4, 1)), UV=[[k / 4, 0], [(k + 1) / 4, 0], [(k + 1) / 4, 1], [k / 4, 1]], lm=.3)
for i in range(6):
    for j in range(2): V, F, N = rbox(-.017, .017, -.002, .010, -.025, .025, .004, 1); put("sal", "blk", V, F, N, T=TP, at=onpanel(-.82 + i * .075, .20 + j * .11), lm=.3); V, F, N = rbox(-.004, .004, .0095, .0108, -.003, .003, .0004, 1); put("sal", "lampH", V, F, N, T=TP, at=onpanel(-.82 + i * .075, .185 + j * .11), lm=.05)
ribbon("sal", [(x, 2.8985 - .0, -4.40) for x in np.linspace(-.95, 1.9, 40)], (0, 1, .0), .011); ribbon("sal", [(x, 2.736, -4.72) for x in np.linspace(-2.2, 1.7, 50)], (0, 1, 0))
lathe("sal", "blk", [(0, 0), (.075, 0), (.08, .02), (.07, .035), (.064, .035), (.062, .028), (0, .028)], (.95, 2.895, -4.47), 26); lathe("glass", "glass", [(.066, .032), (.062, .065), (.04, .088), (0, .096)], (.95, 2.895, -4.47), 24, lm=.1); lathe("sal", "gel", [(0, .03), (.052, .035), (.055, .045), (0, .05)], (.95, 2.895, -4.47), 24, lm=.2)
WP_ = np.array([.95, 2.40, -3.80]); WT = rot("x", -28); a = np.linspace(0, 2 * np.pi, 49)[:-1]; V, F, UV = sweep(np.stack([.195 * np.cos(a), .195 * np.sin(a), 0 * a], 1), circle(.0165, 12), closed=True, up=(0, 0, 1)); put("d_wheel", "dark", V, F, UV=UV, T=WT, at=WP_, lm=1); ribbon("d_wheel", np.stack([.179 * np.cos(np.r_[a, a[:1]]), .179 * np.sin(np.r_[a, a[:1]]), 0 * np.r_[a, 0]], 1) @ WT.T + WP_, np.stack([-np.cos(np.r_[a, a[:1]]), -np.sin(np.r_[a, a[:1]]), 0 * np.r_[a, 0]], 1) @ WT.T)
for q in (90, 210, 330): d = np.array([math.cos(math.radians(q)), math.sin(math.radians(q)), 0]); tube("d_wheel", "steel", np.array([d * .03 + [0, 0, -.02], d * .10 + [0, 0, -.014], d * .19]) @ WT.T + WP_, .010, 8, lm=.4)
lathe("d_wheel", "steel", [(0, 0), (.045, 0), (.05, .01), (.04, .022), (0, .026)], WP_ + WT @ [0, 0, -.034], 24, T=WT @ rot("x", 90)); tube("sal", "steel", [WP_ + WT @ [0, 0, -.03], WP_ + WT @ [0, 0, -.20]], .024, 12)
bx("sal", "blk", 1.50, 1.72, 2.445, 2.475, -4.06, -3.90, .012, 2, lm=.4)
for k, x in (("d_levP", 1.575), ("d_levS", 1.645)): tube(k, "steel", [(x, 2.47, -3.98), (x, 2.60, -3.98)], .009, 8, lm=.4); V, F, N = rbox(x - .022, x + .022, 2.585, 2.625, -4.005, -3.955, .012, 3); put(k, "dark", V, F, N, lm=.4)
bx("sal", "walnut", -2.65, -1.0, H + .07, H + .87, -4.60, -4.17, .008, 2, grain="x", sub=(3, 1, 1)); bx("sal", "blk", -2.6, -1.03, H, H + .07, -4.58, -4.2, .003, lm=.3); slab("sal", "dark", rrect(-2.65, -1.0, -4.62, -4.14, .015), H + .87, H + .90, bev=.008); [tube("sal", "bronze", [(x - .1, H + .72, -4.145), (x + .1, H + .72, -4.145)], .006, 6) for x in (-2.25, -1.42)]
with tint("e6ecee"): slab("sal", "chart", rrect(-2.35, -1.45, -4.56, -4.22, 0), H + .90, H + .902)
def pilot(x, z):
    T = np.eye(3); at = np.array([x, H, z]); lathe("sal", "steel", [(.20, 0), (.20, .012), (.06, .03), (.05, .06), (.05, .44), (.16, .47)], at, 28); pad("sal", "leather", at + [0, .555, -.02], (.56, .15, .52), r=.05, den=.05); bx("sal", "dark", x - .27, x + .27, H + .46, H + .49, z - .26, z + .22, .01, 2)
    B = rot("x", -82); pad("sal", "leather", at + [0, .87, .235], (.50, .11, .54), T=B, r=.045, chan=5); pad("sal", "leather", at + [0, 1.14, .275], (.40, .11, .18), T=B, r=.05, inset=.03, den=.03, seg=6)
    V, F, N = rbox(-.275, .275, -.115, -.045, -.34, .30, .03, 3, (4, 1, 4), (0, .010, 0)); put("sal", "dark", V, F, T=B, at=at + [0, .87, .235], lm=.6); [bx("sal", "dark", x + e_ * .268 - .022, x + e_ * .268 + .022, H + .60, H + 1.13, z + .16, z + .27, .02, 2, lm=.5, T=None) for e_ in (-1, 1)]
    for s in (-1, 1): pad("sal", "leather", at + [s * .305, .745, .0], (.075, .06, .36), r=.026, inset=.018, seam2=False, den=.03); tube("sal", "steel", [(x + s * .29, H + .50, z + .16), (x + s * .305, H + .72, z + .13)], .012, 8)
    tube("sal", "steel", [(x - .14, H + .20, z - .17), (x + .14, H + .20, z - .17)], .013, 8)
pilot(.95, -3.02); pilot(-.15, -3.02)
sofa_z("sal", "leather", 1.35, 2.0, -1.45, -.05, M, 2, back=1, hs=.44, hb_=.80, arm=False, base="walnut")

# ================= 下部 =================
zf, za = -3.97, -.25
slab("low", "oak", sbox(-2.66, zf, 1.34, -.2), LO - .02, LO, bottom=False); slab("low", "ceil", sbox(-2.66, zf, 1.36, za).difference(sbox(-2.70, -2.97, -1.72, -.34)), LCEIL + .02, LCEIL, bottom=False); slab("low", "rug", rrect(-.55, .55, -3.7, -.45, .02), LO, LO + .008, bev=.003)
W_ = lambda x0, x1, y0=LO, y1=LCEIL, h=None: sbox(x0, y0, x1, y1) if h is None else sbox(x0, y0, x1, y1).difference(sbox(*h)); dy = LO + 1.92
slab("low", "walnut", W_(-2.66, 1.36, h=(-.46, LO - 1, .46, dy)), zf - .02, zf, plane="xy", bottom=False, grain="y"); slab("low", "panel", W_(zf, za, h=(-2.27, LO - 1, -1.33, dy)), 1.36, 1.335, plane="zy", bottom=False); slab("low", "walnut", W_(-1.70, 1.36, h=(-.455, LO - 1, .455, dy + .005)), za + .01, za, plane="xy", bottom=False, grain="y")
def leaf(g, x0, x1, z, hs_, m="walnut"): bx(g, m, x0, x1, LO + .008, dy, z - .02, z + .02, .004, 1, grain="y", lm=.9); [bx(g, "bronze", x0 + .10, x1 - .10, LO + y, LO + y + .008, z + s * .0195 - .002, z + s * .0195 + .002, .001, lm=.2) for y in (.5, 1.45) for s in (-1, 1)]; [tube(g, "steel", [(hs_, LO + .98, z + s * .02), (hs_, LO + .98, z + s * .06), (hs_ - .11 * np.sign(hs_ - (x0 + x1) / 2), LO + .98, z + s * .06)], .009, 8) for s in (-1, 1)]
leaf("low", -.455, .455, zf - .005, .38); leaf("d_master", -.45, .45, -.2, .37)
bx("low", "walnut", 1.325, 1.355, LO + .008, dy, -2.265, -1.335, .004, 1, grain="y"); tube("low", "steel", [(1.325, LO + .98, -2.17), (1.285, LO + .98, -2.17), (1.285, LO + .98, -2.06)], .009, 8)
for (x0, x1, z, s) in ((-.46, .46, zf, 1), (-.46, .46, za, -1), (-.46, .46, -.15, 1)): [bx("low", "bronze", a - .02, a + .02, LO, dy + .02, z - .006, z + .006, .004, 1, lm=.3) for a in (x0, x1)]; bx("low", "bronze", x0, x1, dy, dy + .03, z - .006, z + .006, .004, 1, lm=.3)
for a in (-.452, .452): bx("low", "walnut", a - .008, a + .008, LO, dy, za, -.15, .002, lm=.3)
bx("low", "walnut", -.46, .46, dy, dy + .012, za, -.15, .002, lm=.3)
for z in (-2.27, -1.33): bx("low", "bronze", 1.321, 1.337, LO, dy + .02, z - .02, z + .02, .004, 1, lm=.3)
for x, z in ((.0, -3.4), (.0, -2.1), (.0, -.85), (-1.2, -3.4)): spot("low", "lampL", x, LCEIL, z, .032)
def art(g, c, w, h, face, k):
    r = {0: ([1, 0, 0], [0, 0, 1]), 180: ([-1, 0, 0], [0, 0, -1]), 270: ([0, 0, 1], [-1, 0, 0]), 90: ([0, 0, -1], [1, 0, 0])}[face]; u, n_ = np.array(r[0], float), np.array(r[1], float); c = np.array(c, float); q = [c + n_ * .022 + u * a * w / 2 + np.array([0, b * h / 2, 0]) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; put(g, "art", q, [[0, 1, 2], [0, 2, 3]], N=np.tile(n_, (4, 1)), UV=[[k / 3, 0], [(k + 1) / 3, 0], [(k + 1) / 3, 1], [k / 3, 1]], lm=.6)
    for a, b, s0, s1 in ((-1, 0, .014, h / 2 + .014), (1, 0, .014, h / 2 + .014), (0, -1, w / 2 + .014, .014), (0, 1, w / 2 + .014, .014)): p = c + u * a * (w / 2) + np.array([0, b * (h / 2), 0]) + n_ * .014; e = np.abs(u) * s0 + np.abs(n_) * .014 + np.array([0, s1, 0]); bx(g, "bronze", p[0] - e[0], p[0] + e[0], p[1] - e[1], p[1] + e[1], p[2] - e[2], p[2] + e[2], .003, 1, lm=.3)
art("low", (1.335, LO + 1.35, -3.15), .62, .78, 270, 0); art("low", (-1.62, LO + 1.35, zf), .70, .62, 0, 1)
# ---- 主寝室 ----
slab("low", "carpet", sbox(-2.56, -.2, 2.56, 5.02), LO - .02, LO, bottom=False, lm=1.1); wi = unary_union([Polygon([((z - 2.25) * 1.05 + 2.25, .62 + (y - .62) * 1.10) for z, y in w.exterior.coords]) for w in MW]); ms = sbox(-.16, LO, 5.02, LCEIL + .03)
for sx in (1, -1):
    x = sx * 2.53; slab("low", "panel", ms.difference(wi.buffer(.004)), x + sx * .02, x, plane="zy", bottom=False, lm=1.0)
    for w in MW:
        c = Polygon([((z - 2.25) * 1.05 + 2.25, .62 + (y - .62) * 1.10) for z, y in w.exterior.coords]); fr = c.buffer(.045).difference(c); slab("low", "walnut", fr, x, x - sx * .014, plane="zy", bottom=False, lm=.6)
    for z in (.44, 4.12): curtain("low", sx * 2.47, z - .13, z + .13, LO + .02, LCEIL - .06, 5)
    bx("low", "walnut", *sorted((x, x - sx * .014)), LO, LO + .07, .45, 4.98, .004)
slab("low", "panel", W_(-2.56, 2.56, h=(-.455, LO - 1, .455, dy + .005)), -.16, -.15, plane="xy", bottom=False); slab("low", "walnut", W_(-2.56, 2.56, y1=LCEIL + .03), 5.02, 5.0, plane="xy", bottom=False, grain="y")
t2 = rrect(-1.75, 1.75, .75, 4.35, .12); slab("low", "ceil", sbox(-2.56, -.2, 2.56, 5.02).difference(t2), 1.325, 1.305, lm=.9); slab("low", "ceil", t2.buffer(.1), 1.40, 1.392, bottom=False, lm=1.1); c = np.array(t2.buffer(.09).exterior.coords); [put("low", "ceil", np.array([[a[0], 1.325, a[1]], [b[0], 1.325, b[1]], [b[0], 1.392, b[1]], [a[0], 1.392, a[1]]]), np.array([[0, 1, 2], [0, 2, 3]]), N=np.tile([-(a[0] + b[0]) / 2, 0, 2.55 - (a[1] + b[1]) / 2], (4, 1)), lm=.3) for a, b in zip(c[:-1], c[1:])]
c = np.array(t2.buffer(.058).exterior.coords)[:-1]; V, F, UV = sweep(np.stack([c[:, 0], np.full(len(c), 1.3278), c[:, 1]], 1), np.array([[-.008, -.0025], [.008, -.0025], [.008, .0025], [-.008, .0025]]), closed=True); put("low", "lampL", V, F, UV=UV, lm=.1); [ribbon("low", [(-1.8, 1.392, z), (1.8, 1.392, z)], (0, -1, 0), .012, "seam", .0008) for z in (1.65, 2.55, 3.45)]; [spot("low", "lampL", x, 1.305, z, .03) for x in (-2.15, 2.15) for z in (1.0, 2.6, 4.2)]
bx("low", "leather", -.93, .93, LO + .05, LO + .27, 2.80, 4.95, .03, 3, sub=(3, 1, 3)); bx("low", "blk", -.86, .86, LO, LO + .05, 2.9, 4.9, .004, lm=.2); pad("low", "linen", (0, LO + .375, 3.92), (1.82, .24, 2.02), r=.07, crown=.012, seam=False)
nx, nz = 46, 44; X_, Z_ = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(0, 1, nz), indexing="ij"); ax_ = np.abs(X_); wv = .010 * np.sin(X_ * 9 + Z_ * 7) * np.sin(Z_ * 13 - X_ * 3) + .006 * np.sin(X_ * 23 + Z_ * 5); drop = .20 * ss(.90, 1.0, ax_) + .19 * ss(.075, 0.0, Z_); V = np.stack([X_ * (.99 - .02 * ss(.9, 1, ax_)) + 0 * Z_, LO + .535 + wv * (1 - ss(.86, .95, ax_)) - drop + .028 * ss(.95, .99, Z_), 2.735 + Z_ * 1.50], -1).reshape(-1, 3); F = grid(nx, nz); F = F if np.cross(V[F[0, 1]] - V[F[0, 0]], V[F[0, 2]] - V[F[0, 0]])[1] > 0 else F[:, [0, 2, 1]]; put("low", "linen", V, F, smooth=80, UV=np.stack([V[:, 0], V[:, 2]], 1), lm=1.1)
k = (V[:, 2] > 2.98) & (V[:, 2] < 3.62); 
with tint("ffffff"): z_ = Z_.ravel(); V2 = V.copy(); V2[:, 1] += .012; V2[:, 0] *= 1.006; F2 = F[(k[F]).all(1)]; put("low", "throw", V2, F2, smooth=80, UV=np.stack([V[:, 0], V[:, 2]], 1), lm=1)
for x in (-.46, .46): pad("low", "linen", (x, LO + .60, 4.62), (.70, .17, .44), T=rot("x", 22), r=.08, crown=.03, seam=False); pad("low", "navyf", (x, LO + .74, 4.80), (.56, .14, .46), T=rot("x", 62), r=.07, crown=.028, seam=False)
pad("low", "fabric", (0, LO + .78, 4.955), (3.10, .09, .98), T=rot("x", -90), r=.04, chan=15, lm=1); bx("low", "bronze", -1.56, 1.56, LO + 1.285, LO + 1.297, 4.93, 4.99, .003, 1, lm=.3)
for sx in (-1, 1):
    x = sx * 1.20; bx("low", "walnut", x - .245, x + .245, LO + .08, LO + .53, 4.46, 4.98, .008, 2, grain="x"); bx("low", "blk", x - .22, x + .22, LO, LO + .08, 4.5, 4.96, .003, lm=.2); bx("low", "blk", x - .24, x + .24, LO + .30, LO + .306, 4.455, 4.462, .001, lm=.1); [tube("low", "bronze", [(x - .07, LO + y, 4.445), (x + .07, LO + y, 4.445)], .005, 6) for y in (.42, .19)]
    lathe("low", "bronze", [(0, 0), (.06, 0), (.06, .01), (.014, .025), (.012, .17)], (x + sx * .02, LO + .53, 4.76), 22); lathe("low", "lampLs", [(.105, .13), (.085, .31)], (x + sx * .02, LO + .53, 4.76), 28, lm=.3); lathe("low", "lampLs", [(.08, .305), (.10, .135)], (x + sx * .02, LO + .53, 4.76), 28, lm=.1)
books("low", 1.10, LO + .53, 4.62, 24, [("6b7f74", .15, .21, .022)])
for x0, x1, md in ((-2.53, -1.42, 0), (1.27, 2.53, 1)):
    bx("low", "walnut", x0, x1, LO, LO + 1.93, -.148, .40, .005, 1, grain="y", sub=(2, 3, 1)); w = (x1 - x0) / 2
    for i in range(2): a = x0 + w * i; bx("low", "mirror" if md and i == 0 else "walnut", a + .004, a + w - .004, LO + .06, LO + 1.92, .40, .418, .004, 1, grain="y", lm=.8); xh = a + (w - .06 if i == 0 else .06); tube("low", "bronze", [(xh, LO + .80, .418), (xh, LO + .80, .445), (xh, LO + 1.12, .445), (xh, LO + 1.12, .418)], .006, 7)
slab("low", "walnut", rrect(2.04, 2.53, 1.2, 2.6, .03), LO + .725, LO + .755, bev=.009, lm=1.1); bx("low", "lacq", 2.09, 2.53, LO + .59, LO + .725, 1.24, 2.56, .005, 1); [bx("low", "bronze", 2.082, 2.09, LO + .655, LO + .663, z - .08, z + .08, .002, lm=.2) for z in (1.57, 2.23)]; [tube("low", "bronze", [(x, LO, z), (x, LO + .59, z)], .012, 10) for x in (2.12, 2.48) for z in (1.27, 2.53)]
lathe("low", "bronze", [(0, 0), (.06, 0), (.06, .012), (.008, .02), (.008, .10)], (2.36, LO + .755, 1.50), 20); a = np.linspace(0, 6.283, 33)[:-1]; T = rot("y", -70); tube("low", "bronze", np.stack([.105 * np.cos(a), .20 + .105 * np.sin(a), 0 * a], 1) @ T.T + [2.36, LO + .755, 1.50], .006, 7, closed=True); [disc("low", "mirror", np.array([0, .20, s * .003]) @ T.T + [2.36, LO + .755, 1.50], .10, 30, T @ [0, 0, s]) for s in (-1, 1)]
lathe("low", "glass", [(0, 0), (.028, 0), (.03, .05), (.012, .065), (.012, .08)], (2.30, LO + .755, 1.95), 16); lathe("low", "bronze", [(.014, .08), (.014, .10), (0, .102)], (2.30, LO + .755, 1.95), 14); lathe("low", "gel", [(0, 0), (.05, 0), (.055, .035), (.048, .035), (.044, .008), (0, .008)], (2.33, LO + .755, 2.25), 22)
lathe("low", "bronze", [(.17, 0), (.18, .01), (.18, .05), (.16, .06)], (1.66, LO, 1.9), 28); lathe("low", "fabric", [(.16, .06), (.195, .08), (.20, .30), (.205, .38), (.19, .44), (.12, .465), (0, .47)], (1.66, LO, 1.9), 34, lm=.8)
sofa_z("low", "fabric", -2.53, -1.75, .9, 2.8, LO, 2, back=-1, hs=.42, hb_=.75, base="walnut"); pad("low", "navyf", (-2.20, LO + .62, 2.48), (.40, .12, .40), T=rot("y", 90) @ rot("z", 12) @ rot("x", -64), r=.06, seam=False)
# ---- スイッチ ----
for s in J["SWITCHES"]:
    f = s["face"]; T = yawT(f); at = np.array([s["p"][0], s["y"], s["p"][1]]); g = "up" if s["y"] > 4.2 else "low" if s["y"] < 1.2 else "ext" if s.get("from") == "out" else "sal"; a, b = (.019, .011) if s.get("slim") else (.042, .026); V, F, N = rbox(-a, a, -.06, .06, -.008, .006, .004, 2); put(g, "steel", V, F, N, T=T, at=at, lm=.3); V, F, N = rbox(-b, b, -.04, .04, -.011, -.006, .003, 1); put(g, "gel", V, F, N, T=T, at=at, lm=.3)
