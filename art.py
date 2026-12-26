"""Fetch contours, water and rivers around a few places, for sleep screens. run/art.json: {name: [lat, lon, half width m, half height m]}"""
import gzip, json, math, os, urllib.error, urllib.parse, urllib.request
from linz import HOST, KEY

LAYERS = {"contour": 50768, "coast": 50258, "lake": 50293, "river": 50327, "riverpoly": 50328, "ice": 50287}


def nztm(lat, lon):
    a, f, k0, fe, fn, l0 = 6378137.0, 1 / 298.257222101, .9996, 1600000, 10000000, math.radians(173)
    p, l = math.radians(lat), math.radians(lon)
    e2 = f * (2 - f); n = a / math.sqrt(1 - e2 * math.sin(p) ** 2); t = math.tan(p) ** 2; c = e2 / (1 - e2) * math.cos(p) ** 2; A = (l - l0) * math.cos(p)
    m = a * ((1 - e2 / 4 - 3 * e2**2 / 64 - 5 * e2**3 / 256) * p - (3 * e2 / 8 + 3 * e2**2 / 32 + 45 * e2**3 / 1024) * math.sin(2 * p) + (15 * e2**2 / 256 + 45 * e2**3 / 1024) * math.sin(4 * p) - 35 * e2**3 / 3072 * math.sin(6 * p))
    x = fe + k0 * n * (A + (1 - t + c) * A**3 / 6 + (5 - 18 * t + t * t + 72 * c) * A**5 / 120)
    y = fn + k0 * (m + n * math.tan(p) * (A * A / 2 + (5 - t + 9 * c + 4 * c * c) * A**4 / 24))
    return x, y


def get(layer, box):
    q = dict(service="WFS", version="2.0.0", request="GetFeature", typeNames=f"layer-{layer}", outputFormat="json", srsName="EPSG:2193",
             cql_filter="bbox(shape,%f,%f,%f,%f)" % (box[1], box[0], box[3], box[2]))
    for flip in (0, 1):
        if flip:
            q["cql_filter"] = "bbox(shape,%f,%f,%f,%f)" % box
        try:
            with urllib.request.urlopen(f"{HOST}/services;key={KEY}/wfs?" + urllib.parse.urlencode(q), timeout=280) as r:
                d = json.load(r)
        except urllib.error.HTTPError as e:
            print("  layer", layer, "HTTP", e.code, e.read()[:200].decode(errors="replace").replace(KEY, "[key]")); continue
        except Exception as e:
            print("  layer", layer, type(e).__name__); continue
        if d.get("features"):
            return d["features"]
    return []


if __name__ == "__main__":
    os.makedirs("art", exist_ok=True)
    for name, (lat, lon, w, h) in json.load(open("run/art.json")).items():
        x, y = nztm(lat, lon)
        o = {"centre": [x, y]}
        for k, l in LAYERS.items():
            f = get(l, (x - w, y - h, x + w, y + h))
            o[k] = [{"g": i["geometry"], "e": (i["properties"] or {}).get("elevation")} for i in f]
        print(name, round(x), round(y), {k: len(v) for k, v in o.items() if k != "centre"}, flush=True)
        gzip.open(f"art/{name}.json.gz", "wt").write(json.dumps(o))
