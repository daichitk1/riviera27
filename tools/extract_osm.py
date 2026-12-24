"""OSMのpbfから、海岸線・桟橋・モナコの建物・灯台などを抜き出す → data/work/osm.json (経度緯度)"""
import osmium, json, os
from geo_common import *

BB = (W - 0.02, S - 0.01, E + 0.02, N)
MC = (7.4020, 43.7235, 7.4460, 43.7535)


def inb(lon, lat, b):
    return b[0] <= lon <= b[2] and b[1] <= lat <= b[3]


out = dict(coast=[], pier=[], beach=[], marina=[], bldg=[], part=[], poi=[], road=[], area=[], rail=[])
seen = set()


class H(osmium.SimpleHandler):
    def node(self, n):
        t = n.tags
        if not len(t) or not n.location.valid():
            return
        lon, lat = n.location.lon, n.location.lat
        if not inb(lon, lat, BB):
            return
        if ("man_made" in t and t["man_made"] in ("lighthouse", "beacon", "tower", "flagpole")) or "seamark:type" in t or "place" in t or t.get("tourism") in ("museum", "attraction", "viewpoint") or "historic" in t:
            k = ("n", n.id)
            if k not in seen:
                seen.add(k)
                out["poi"].append(dict(id=n.id, t=dict((a.k, a.v) for a in t), p=[lon, lat]))

    def way(self, w):
        t = w.tags
        if not len(t):
            return
        try:
            g = [[round(n.lon, 7), round(n.lat, 7)] for n in w.nodes if n.location.valid()]
        except Exception:
            return
        if len(g) < 2:
            return
        if not any(inb(a, b, BB) for a, b in g):
            return
        k = ("w", w.id)
        if k in seen:
            return
        seen.add(k)
        d = dict(id=w.id, t=dict((a.k, a.v) for a in t), g=g)
        mm = t.get("man_made", "")
        if t.get("natural") == "coastline":
            out["coast"].append(d)
        if mm in ("pier", "breakwater", "groyne", "quay", "jetty"):
            out["pier"].append(d)
        if t.get("natural") == "beach":
            out["beach"].append(d)
        if t.get("leisure") in ("marina", "stadium", "swimming_pool") or t.get("harbour"):
            out["marina"].append(d)
        if mm in ("lighthouse", "beacon", "tower") or "seamark:type" in t or t.get("tourism") in ("museum", "attraction") or "historic" in t or t.get("amenity") == "place_of_worship":
            out["poi"].append(dict(id=w.id, t=d["t"], g=g))
        if "highway" in t and t["highway"] in ("motorway", "trunk", "primary", "secondary", "tertiary", "residential", "unclassified") and inb(*g[0], MC):
            out["road"].append(d)
        if "railway" in t and t["railway"] == "rail":
            out["rail"].append(d)

    def area(self, a):
        t = a.tags
        isb, isp = "building" in t, "building:part" in t
        mm = t.get("man_made", "")
        other = mm in ("pier", "breakwater", "quay") and not a.from_way()
        if not (isb or isp or other):
            return
        try:
            rings = []
            for o in a.outer_rings():
                outer = [[round(n.lon, 7), round(n.lat, 7)] for n in o]
                inner = [[[round(n.lon, 7), round(n.lat, 7)] for n in i] for i in a.inner_rings(o)]
                rings.append([outer] + inner)
        except Exception:
            return
        if not rings:
            return
        lon, lat = rings[0][0][0]
        if (isb or isp) and not inb(lon, lat, MC):
            return
        if not inb(lon, lat, BB):
            return
        k = ("a", a.id)
        if k in seen:
            return
        seen.add(k)
        d = dict(id=a.id, t=dict((x.k, x.v) for x in t), r=rings)
        out["bldg" if isb else "part" if isp else "area"].append(d)


for f in ("monaco.osm.pbf", "am.osm.pbf"):
    H().apply_file(os.path.join(RAW, f), locations=True, idx="flex_mem")
json.dump(out, open(os.path.join(WORK, "osm.json"), "w"), ensure_ascii=False)
print({k: len(v) for k, v in out.items()})
for p in out["poi"]:
    t = p["t"]
    if t.get("man_made") == "lighthouse" or "light" in t.get("seamark:type", "") or t.get("place") in ("village", "town", "city"):
        print(t.get("name"), "|", t.get("man_made"), t.get("seamark:type"), t.get("height"), p.get("p") or p["g"][0], {k: v for k, v in t.items() if "light" in k and ("colour" in k or "period" in k or "character" in k or "height" in k)})
