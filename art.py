"""Fetch contours, water and rivers around a few places, for sleep screens. run/art.json: {name: [lat, lon, metres per screen pixel]}"""
import gzip, json, math, os, re, urllib.error, urllib.parse, urllib.request
from shapely import clip_by_rect, set_precision
from shapely.geometry import mapping, shape
from linz import HOST, KEY

LAYERS = {"contour": 50768, "land": 51153, "lake": 50293, "river": 50327, "riverpoly": 50328, "ice": 50287}


def nztm(lat, lon):
    a, f, k0, fe, fn, l0 = 6378137.0, 1 / 298.257222101, .9996, 1600000, 10000000, math.radians(173)
    p, l = math.radians(lat), math.radians(lon)
    e2 = f * (2 - f); n = a / math.sqrt(1 - e2 * math.sin(p) ** 2); t = math.tan(p) ** 2; c = e2 / (1 - e2) * math.cos(p) ** 2; A = (l - l0) * math.cos(p)
    m = a * ((1 - e2 / 4 - 3 * e2**2 / 64 - 5 * e2**3 / 256) * p - (3 * e2 / 8 + 3 * e2**2 / 32 + 45 * e2**3 / 1024) * math.sin(2 * p) + (15 * e2**2 / 256 + 45 * e2**3 / 1024) * math.sin(4 * p) - 35 * e2**3 / 3072 * math.sin(6 * p))
    x = fe + k0 * n * (A + (1 - t + c) * A**3 / 6 + (5 - 18 * t + t * t + 72 * c) * A**5 / 120)
    y = fn + k0 * (m + n * math.tan(p) * (A * A / 2 + (5 - t + 9 * c + 4 * c * c) * A**4 / 24))
    return x, y


def fetch(q):
    try:
        with urllib.request.urlopen(f"{HOST}/services;key={KEY}/wfs?" + urllib.parse.urlencode(q), timeout=280) as r:
            return json.load(r).get("features") or []
    except urllib.error.HTTPError as e:
        t = re.sub(r"<[^>]*>|\s+", " ", e.read()[:3000].decode(errors="replace")).replace(KEY, "[key]")
        print("  HTTP", e.code, q["typeNames"], re.sub(" +", " ", t)[:300], flush=True)
    except Exception as e:
        print("  ", q["typeNames"], type(e).__name__, flush=True)
    return None


MODE = []


def get(layer, box):
    x0, y0, x1, y1 = map(round, box)
    ways = [{"bbox": f"{x0},{y0},{x1},{y1},EPSG:2193"}, {"bbox": f"{y0},{x0},{y1},{x1},EPSG:2193"},
            {"bbox": f"{y0},{x0},{y1},{x1},urn:ogc:def:crs:EPSG::2193"}, {"cql_filter": f"bbox(GEOMETRY,{y0},{x0},{y1},{x1})"}]
    for w in MODE or range(len(ways)):
        f = fetch(dict(service="WFS", version="2.0.0", request="GetFeature", typeNames=f"layer-{layer}", outputFormat="json", srsName="EPSG:2193", **ways[w]))
        if f:
            if not MODE:
                MODE.append(w); print("  way", w, "properties", list(f[0]["properties"]), str(f[0]["geometry"])[:120])
            return f
    return []


def everything(layer):
    f = fetch(dict(service="WFS", version="2.0.0", request="GetFeature", typeNames=f"layer-{layer}", outputFormat="json", srsName="EPSG:2193"))
    return [shape(i["geometry"]) for i in f or []]


def place(name, v, land):
    lat, lon, mpp = v[:3]
    w, h = 250 * mpp, 440 * mpp
    x, y = nztm(lat, lon)
    o = {"centre": [x, y], "mpp": mpp}
    for k, l in LAYERS.items():
        if k == "river" and mpp > 24:
            o[k] = []
            continue
        f = [(g, {}) for g in land] if k == "land" else [(shape(i["geometry"]), i["properties"] or {}) for i in get(l, (x - w, y - h, x + w, y + h))]
        o[k] = []
        for g, p in f:
            e = p.get("elevation")
            if k == "contour" and (e is None or mpp > 24 and e % 100):
                continue
            b = g.bounds
            if b[0] > x + w or b[2] < x - w or b[1] > y + h or b[3] < y - h:
                continue
            g = clip_by_rect(g if g.is_valid else g.buffer(0), x - w, y - h, x + w, y + h).simplify(mpp * .25)
            if not g.is_empty:
                o[k].append({"g": mapping(set_precision(g, 1)), "e": e, "n": p.get("name")})
    top = max(((c["e"], c["g"]) for c in o["contour"] if math.dist(shape(c["g"]).centroid.coords[0], (x, y)) < 2500), key=lambda t: t[0], default=(None, None))
    d = [round(a - b) for a, b in zip(shape(top[1]).centroid.coords[0], (x, y))] if top[1] else None
    print(name, round(x), round(y), {k: len(v) for k, v in o.items() if isinstance(v, list) and k != "centre"}, "top", top[0], "offset", d, flush=True)
    with gzip.open(f"art/{name}.json.gz", "wt") as f:
        f.write(json.dumps(o))


if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor
    os.makedirs("art", exist_ok=True)
    land = everything(LAYERS["land"])
    land = [g if g.is_valid else g.buffer(0) for g in land]
    print("islands", len(land), flush=True)
    get(LAYERS["contour"], (1765000, 5926000, 1767000, 5928000))
    with ThreadPoolExecutor(4) as ex:
        jobs = {n: ex.submit(place, n, v, land) for n, v in json.load(open("run/art.json")).items()}
    for n, j in jobs.items():
        if j.exception():
            print("FAILED", n, type(j.exception()).__name__, str(j.exception()).replace(KEY, "[key]")[:200])
