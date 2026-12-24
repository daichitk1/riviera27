"""公開データの取得。 使い方: python tools/fetch_data.py [dem|ortho|osm|bdtopo|far|sea|all]

出典:
  OpenStreetMap (ODbL)                … 海岸線、港の形、モナコの建物、灯台
  IGN LiDAR HD / BD ORTHO / BD TOPO   … Licence Ouverte 2.0。標高、航空写真、フランス側の建物、道路、鉄道
  EMODnet Bathymetry (CC BY 4.0)      … 水深
  AWS Terrain Tiles                   … 遠景の山
  Open-Meteo Marine (CC BY 4.0)       … 波浪・海流・風
"""
import sys, os, io, json, math, time, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from geo_common import *

np.set_printoptions(suppress=True, precision=2)


def get(url, data=None, tries=5, timeout=90):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:
            err = e
            time.sleep(1.5 * (k + 1))
    raise RuntimeError(f"{url[:140]} -> {err}")


WMS = "https://data.geopf.fr/wms-r/wms?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS={l}&STYLES=normal&CRS=EPSG:4326&BBOX={s:.8f},{w:.8f},{n:.8f},{e:.8f}&WIDTH={wd}&HEIGHT={ht}&FORMAT={f}"


def wms_grid(layer, res, kind, name, tile=1500):
    """ローカル座標で res(m) の格子を WMS から組み立てる"""
    nx, nz = int(round((X1 - X0) / res)), int(round((Z1 - Z0) / res))
    out = os.path.join(RAW, name)
    if os.path.exists(out):
        print("cached", name); return
    if kind == "bil":
        arr = np.full((nz, nx), np.nan, np.float32)
    else:
        arr = np.zeros((nz, nx, 3), np.uint8)
    jobs = [(i, j) for j in range(0, nz, tile) for i in range(0, nx, tile)]

    def one(job):
        i, j = job
        w_, h_ = min(tile, nx - i), min(tile, nz - j)
        x0, z0 = X0 + i * res, Z0 + j * res
        lon0, lat1 = xz2ll(x0, z0)
        lon1, lat0 = xz2ll(x0 + w_ * res, z0 + h_ * res)
        fm = "image/x-bil;bits=32" if kind == "bil" else "image/jpeg"
        u = WMS.format(l=layer, s=lat0, w=lon0, n=lat1, e=lon1, wd=w_, ht=h_, f=urllib.parse.quote(fm))
        b = get(u)
        if kind == "bil":
            a = np.frombuffer(b, "<f4").reshape(h_, w_).copy()
            a[a < -60] = np.nan
            arr[j:j + h_, i:i + w_] = a
        else:
            from PIL import Image
            arr[j:j + h_, i:i + w_] = np.asarray(Image.open(io.BytesIO(b)).convert("RGB"))
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(one, jobs))
    np.save(out, arr)
    print(name, arr.shape, f"{time.time() - T0:.0f}s")


def dem():
    with ThreadPoolExecutor(3) as ex:
        fs = [
            ex.submit(wms_grid, "IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93", 2.0, "bil", "mnt2.npy"),
            ex.submit(wms_grid, "IGNF_LIDAR-HD_MNS_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93", 2.0, "bil", "mns2.npy"),
            ex.submit(wms_grid, "ELEVATION.ELEVATIONGRIDCOVERAGE.HIGHRES", 4.0, "bil", "rge4.npy"),
        ]
        [f.result() for f in fs]


def ortho():
    wms_grid("ORTHOIMAGERY.ORTHOPHOTOS.BDORTHO", 1.0, "jpg", "ortho1.npy", tile=2000)


OVERPASS = ["https://overpass.kumi.systems/api/interpreter", "https://overpass.private.coffee/api/interpreter"]


def osm():
    bb = f"{S - 0.01},{W - 0.02},{N},{E + 0.02}"
    mc = "43.7235,7.4020,43.7535,7.4460"
    qs = {
        "osm_coast.json": f"""[out:json][timeout:60];(way["natural"="coastline"]({bb});way["man_made"~"breakwater|pier|groyne|quay|jetty"]({bb});relation["man_made"~"breakwater|pier|quay"]({bb});way["natural"="beach"]({bb});way["leisure"="marina"]({bb});way["natural"="cliff"]({bb}););out body geom;""",
        "osm_bldg_mc.json": f"""[out:json][timeout:90];(way["building"]({mc});relation["building"]({mc});way["building:part"]({mc}););out body geom;""",
        "osm_poi.json": f"""[out:json][timeout:60];(node["man_made"~"lighthouse|beacon"]({bb});way["man_made"~"lighthouse|beacon|tower"]({bb});node["seamark:type"]({bb});way["seamark:type"]({bb});node["tourism"~"museum|attraction|viewpoint"]({bb});way["tourism"~"museum|attraction"]({bb});way["historic"]({bb});relation["historic"]({bb});node["place"]({bb});way["amenity"="place_of_worship"]({bb});way["leisure"="stadium"]({bb});way["aeroway"]({bb});node["aeroway"]({bb}););out body geom;""",
        "osm_road_mc.json": f"""[out:json][timeout:60];way["highway"~"primary|secondary|tertiary|residential|trunk"]({mc});out body geom;""",
    }

    def one(it):
        k, q = it
        p = os.path.join(RAW, k)
        if os.path.exists(p):
            print("cached", k); return
        last = None
        for h in OVERPASS:
            try:
                b = get(h, data=urllib.parse.urlencode({"data": q}).encode(), tries=2, timeout=100)
                n = len(json.loads(b)["elements"])
                if n == 0: raise RuntimeError("0 elements " + b[:200].decode())
                open(p, "wb").write(b); print(k, n, h.split("/")[2]); return
            except Exception as e:
                last = e
        print("FAILED", k, last)
    with ThreadPoolExecutor(2) as ex:
        list(ex.map(one, qs.items()))


def wfs(layer, name, props=None, page=1000):
    p = os.path.join(RAW, name)
    if os.path.exists(p):
        print("cached", name); return
    base = ("https://data.geopf.fr/wfs/ows?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=" + layer +
            f"&BBOX={S},{W},{N},{E},urn:ogc:def:crs:EPSG::4326&SRSNAME=EPSG:4326")
    hits = get(base + "&RESULTTYPE=hits").decode()
    n = int(hits.split('numberMatched="')[1].split('"')[0])
    q = base + "&OUTPUTFORMAT=application/json&SORTBY=cleabs" + (f"&PROPERTYNAME={props}" if props else "")
    with ThreadPoolExecutor(6) as ex:
        parts = list(ex.map(lambda s: json.loads(get(f"{q}&COUNT={page}&STARTINDEX={s}"))["features"], range(0, n, page)))
    fe = [f for a in parts for f in a]
    json.dump(fe, open(p, "w"))
    print(name, n, len(fe), f"{time.time() - T0:.0f}s")


def bdtopo():
    with ThreadPoolExecutor(4) as ex:
        fs = [ex.submit(wfs, "BDTOPO_V3:batiment", "bd_batiment.json"),
              ex.submit(wfs, "BDTOPO_V3:troncon_de_route", "bd_route.json"),
              ex.submit(wfs, "BDTOPO_V3:troncon_de_voie_ferree", "bd_rail.json"),
              ex.submit(wfs, "BDTOPO_V3:zone_de_vegetation", "bd_veg.json"),
              ex.submit(wfs, "BDTOPO_V3:construction_ponctuelle", "bd_ponct.json"),
              ex.submit(wfs, "BDTOPO_V3:construction_lineaire", "bd_lin.json"),
              ex.submit(wfs, "BDTOPO_V3:construction_surfacique", "bd_surf.json")]
        for f in fs:
            try: f.result()
            except Exception as e: print("ERR", e)


def far():
    """遠景: 西はエステレル、東はイタリア国境の先、北はメルカントゥール"""
    p = os.path.join(RAW, "far.npz")
    if os.path.exists(p):
        print("cached far"); return
    from PIL import Image
    z = 11
    n = 2 ** z
    def tx(lon): return (lon + 180) / 360 * n
    def ty(lat): return (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    w, s, e, nn = 6.60, 43.25, 8.35, 44.35
    x0, x1, y0, y1 = int(tx(w)), int(tx(e)), int(ty(nn)), int(ty(s))
    A = np.zeros(((y1 - y0 + 1) * 256, (x1 - x0 + 1) * 256), np.float32)
    def one(t):
        x, y = t
        im = np.asarray(Image.open(io.BytesIO(get(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"))).convert("RGB")).astype(np.float32)
        A[(y - y0) * 256:(y - y0 + 1) * 256, (x - x0) * 256:(x - x0 + 1) * 256] = im[..., 0] * 256 + im[..., 1] + im[..., 2] / 256 - 32768
    with ThreadPoolExecutor(12) as ex:
        list(ex.map(one, [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]))
    np.savez_compressed(p, a=A, z=z, x0=x0, y0=y0)
    print("far", A.shape, A.min(), A.max())


def sea():
    p = os.path.join(RAW, "emodnet.tif")
    if not os.path.exists(p):
        u = ("https://ows.emodnet-bathymetry.eu/wcs?service=WCS&version=2.0.1&request=GetCoverage&CoverageId=emodnet__mean&format=image/tiff"
             f"&subset=Lat({S - 0.05},{N})&subset=Long({W - 0.05},{E + 0.05})")
        b = get(u); open(p, "wb").write(b); print("emodnet", len(b), b[:4])
    p = os.path.join(RAW, "sea_state.json")
    if not os.path.exists(p):
        out = {}
        for tag, a, b in [("2026-06", "2026-06-15", "2026-06-28"), ("2026-09", "2026-09-10", "2026-09-24")]:
            m = json.loads(get(f"https://marine-api.open-meteo.com/v1/marine?latitude=43.67&longitude=7.38&hourly=wave_height,wave_direction,wave_period,wind_wave_height,wind_wave_period,wind_wave_direction,swell_wave_height,swell_wave_direction,swell_wave_period,ocean_current_velocity,ocean_current_direction,sea_surface_temperature&start_date={a}&end_date={b}&timezone=Europe%2FParis"))
            w = json.loads(get(f"https://archive-api.open-meteo.com/v1/archive?latitude=43.67&longitude=7.38&hourly=wind_speed_10m,wind_direction_10m,temperature_2m,relative_humidity_2m,cloud_cover&wind_speed_unit=ms&start_date={a}&end_date={b}&timezone=Europe%2FParis"))
            out[tag] = {"marine": m, "wind": w}
        json.dump(out, open(p, "w")); print("sea_state ok")


if __name__ == "__main__":
    T0 = time.time()
    what = sys.argv[1:] or ["all"]
    fns = dict(dem=dem, ortho=ortho, osm=osm, bdtopo=bdtopo, far=far, sea=sea)
    for k in (fns if "all" in what else what):
        try: fns[k]()
        except Exception as e: print("ERR", k, repr(e)[:400])
    print(f"done {time.time() - T0:.0f}s")
