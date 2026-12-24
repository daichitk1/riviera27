// 航行距離場・水深・波の遮蔽。PNG の RG に 16bit 値が入っている。
export class Grid {
  constructor(meta, rgba) { Object.assign(this, meta); const n = this.w * this.h, d = this.d = new Float32Array(n), s = rgba.length / n; for (let i = 0; i < n; i++) d[i] = (rgba[i * s] * 256 + rgba[i * s + 1]) * meta.scale + meta.off; }
  has(x, z) { const u = (x - this.x0) / this.res, v = (z - this.z0) / this.res; return u > 1 && v > 1 && u < this.w - 1 && v < this.h - 1; }
  at(x, z) {
    const u = Math.min(this.w - 1.001, Math.max(0, (x - this.x0) / this.res - 0.5)), v = Math.min(this.h - 1.001, Math.max(0, (z - this.z0) / this.res - 0.5));
    const i = u | 0, j = v | 0, a = u - i, b = v - j, d = this.d, w = this.w, k = j * w + i;
    return (d[k] * (1 - a) + d[k + 1] * a) * (1 - b) + (d[k + w] * (1 - a) + d[k + w + 1] * a) * b;
  }
}
export class Nav {
  constructor(meta, imgs) {
    this.meta = meta; const g = meta.grids;
    this.sea = new Grid(g.sea, imgs.sea); this.herc = new Grid(g.herc, imgs.herc); this.dep = new Grid(g.depth, imgs.depth); this.shl = new Grid(g.shelter, imgs.shelter);
    this.extra = [];          // 試験や演出で足す動く障害物 {x,z,r}
  }
  // 最も近い陸・桟橋・係留艇・障害物までの距離(m)。内側は負
  dist(x, z) {
    let d = this.herc.has(x, z) ? this.herc.at(x, z) : this.sea.has(x, z) ? this.sea.at(x, z) : 3000;
    for (const e of this.extra) d = Math.min(d, Math.hypot(x - e.x, z - e.z) - e.r);
    return d;
  }
  grad(x, z, e = 3) { const a = this.dist(x + e, z) - this.dist(x - e, z), b = this.dist(x, z + e) - this.dist(x, z - e), n = Math.hypot(a, b) || 1; return [a / n, b / n]; }
  depth(x, z) { return this.dep.has(x, z) ? this.dep.at(x, z) : 800; }
  shelter(x, z) { return this.shl.has(x, z) ? this.shl.at(x, z) : 1; }
}
