"""Cut small pieces of the original sheets, for trying drawing styles. run/samples.json: {"export": id, "places": {name: [E km, N km]}}"""
import json, os
from PIL import Image
from linz import open_export
from maps import ROWS, sheets

Image.MAX_IMAGE_PIXELS = None
c = json.load(open("run/samples.json"))
z = open_export(c["export"])
s = sheets(z)
os.makedirs("crops", exist_ok=True)
for name, (e, n) in c["places"].items():
    col, row = 10 + int((e - 1228) // 24), int((6234 - n) // 36)
    k = f"{ROWS[row]}{col:02d}"
    with z.open(s[k]) as f:
        im = Image.open(f)
        im.load()
    px, tp = im.tag_v2[33550][0], im.tag_v2[33922]
    x, y = (e * 1000 - tp[3]) / px, (tp[4] - n * 1000) / px
    w, h = im.size
    x0, y0 = int(min(max(x - 650, 0), w - 1300)), int(min(max(y - 1000, 0), h - 2000))
    im.convert("RGB").crop((x0, y0, x0 + 1300, y0 + 2000)).save(f"crops/{name}.png", optimize=True)
    print(name, k, x0, y0)
