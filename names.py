"""Fetch the sheet index, place names, huts and a simple coastline for the map screens."""
import collections, gzip, json, os
from art import everything, fetch, get
from linz import API, call
from shapely.geometry import mapping, shape

os.makedirs("art", exist_ok=True)
for q in ("topo50 map sheets", "geographic names", "place names gazetteer", "huts", "topo 1:50k building points", "track centrelines", "saddle points"):
    st, d, _ = call("GET", f"{API}/layers/?q={q.replace(' ', '%20')}&page_size=8")
    print("search", q, st, [(i["id"], i["title"]) for i in d or []] if isinstance(d, list) else str(d)[:200], flush=True)


def layer(i, name, keep=None):
    f = fetch(dict(service="WFS", version="2.0.0", request="GetFeature", typeNames=f"layer-{i}", outputFormat="json", srsName="EPSG:2193"))
    if not f:
        print(name, i, "nothing"); return
    print(name, i, len(f), f[0]["geometry"]["type"], json.dumps(f[0]["properties"], ensure_ascii=False)[:900], flush=True)
    for k in f[0]["properties"]:
        c = collections.Counter(str(x["properties"].get(k)) for x in f)
        if 1 < len(c) < 400:
            print("   ", k, c.most_common(60), flush=True)
    r = []
    for x in f:
        if not x["geometry"]:
            continue
        g = shape(x["geometry"])
        r.append([list(map(round, g.bounds)) if g.geom_type.endswith("Polygon") else [round(g.centroid.x), round(g.centroid.y)], x["properties"]])
    gzip.open(f"art/{name}.json.gz", "wt").write(json.dumps(r, ensure_ascii=False))


for i, n in json.load(open("run/names.json")).items():
    try:
        layer(i, n)
    except Exception as e:
        print(n, type(e).__name__, str(e)[:200], flush=True)
land = [g if g.is_valid else g.buffer(0) for g in everything(51153)]
out = [mapping(g.simplify(300)) for g in land if g.area > 1.5e6]
lakes = [g for g in everything(50293) if g.area > 8e6]
json.dump({"land": out, "lake": [mapping(g.simplify(200)) for g in lakes]}, gzip.open("art/nz.json.gz", "wt"))
print("land", len(out), "lakes", len(lakes))
