"""maps.py export | convert <shard> <shards> | pack
run/maps.json: {"sheets": "all"} or {"sheets": ["CF10", "BY20"]}. An optional "export" is the
number of an export already at LINZ, used while LINZ still keeps it."""
import json, os, re, struct, subprocess, sys, time, zipfile
from linz import API, KEY, call, open_export

NAME, LAYER = "nz-topo-reader all sheets", 50767
CONF = json.load(open("run/maps.json"))
WANT = CONF["sheets"]
ROWS = "AS AT AU AV AW AX AY AZ".split() + [p + c for p in "BC" for c in "ABCDEFGHJKLMNPQRSTUVWXYZ"]


def sheets(z):
    """Sheet code -> file in the zip. A file with no code in its name keeps its own name."""
    d = {}
    for i in z.infolist():
        if i.filename.lower().endswith((".tif", ".tiff")):
            b = os.path.basename(i.filename).rsplit(".", 1)[0]
            m = re.search(r"(?<![A-Z])([ABC][A-Z]\d\d)(?!\d)", b.upper())
            k = m[1] if m else b
            d[k if k not in d else b] = i.filename
    return d


def export():
    pinned = CONF.get("export")
    st, d, _ = call("GET", f"{API}/exports/{pinned}/") if pinned else (0, None, None)
    if st == 200 and d.get("state") in ("processing", "complete"):
        return wait(pinned)
    print("Pinned export:", pinned, st, (d or {}).get("state"))
    st, d, _ = call("GET", f"{API}/exports/?page_size=100")
    print("Exports at LINZ:", st, [(e["id"], e["name"], e["state"]) for e in d] if st == 200 else "")
    mine = [e for e in d if e["name"] == NAME and e["state"] in ("processing", "complete")] if st == 200 else []
    if mine:
        eid = max(e["id"] for e in mine)
        print("Using export already at LINZ:", eid)
    else:
        st, d, _ = call("POST", f"{API}/exports/", {"name": NAME, "crs": "EPSG:2193",
            "formats": {"raster": "image/tiff;subtype=geotiff"}, "items": [{"item": f"{API}/layers/{LAYER}/"}]})
        if st != 201:
            sys.exit(f"LINZ refused the export: {st} {json.dumps(d)[:500]}")
        eid = d["id"]
        print("Asked LINZ for the whole country:", eid)
    wait(eid)


def wait(eid):
    last = None
    for _ in range(330):
        st, d, _ = call("GET", f"{API}/exports/{eid}/")
        now = (d or {}).get("state"), (d or {}).get("progress")
        if now != last:
            print(time.strftime("%H:%M"), *now, flush=True)
            last = now
        if now[0] not in (None, "processing"):
            break
        time.sleep(60)
    if last[0] != "complete":
        sys.exit(f"The export is '{last[0]}'. Run this again to pick it up.")
    z = open_export(eid)
    s = sheets(z)
    size = {i.filename: i.file_size for i in z.infolist()}
    with open("sheets.md", "w") as f:
        f.write(f"# {len(s)} sheet files\n\n" + "\n".join(f"- {k}: {v} ({size[v]:,} bytes)" for k, v in sorted(s.items())) + "\n")
        f.write("\nOther files: " + ", ".join(sorted(n for n in size if n not in s.values() and not n.endswith((".tfw", ".xml")))[:40]) + "\n")
    n = len(s) if WANT == "all" else len(WANT)
    with open(os.environ["GITHUB_OUTPUT"], "a") as f:
        f.write(f"export={eid}\nshards={json.dumps(list(range(min(20, n))))}\n")


def convert(shard, shards):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    z = open_export(os.environ["EXPORT"])
    s = sheets(z)
    todo = sorted(s) if WANT == "all" else WANT
    os.makedirs("out", exist_ok=True)
    os.makedirs("info", exist_ok=True)
    failed = 0
    for k in todo[shard::shards]:
        try:
            with z.open(s[k]) as a, open("sheet.tif", "wb") as b:
                while d := a.read(1 << 22):
                    b.write(d)
            im = Image.open("sheet.tif")
            px, tp = im.tag_v2[33550][0], im.tag_v2[33922]
            info = {"file": k, "E": tp[3], "N": tp[4], "px": px, "size": im.size, "mode": im.mode, "compression": im.info.get("compression")}
            col, row = (tp[3] - 1228000) / 24000 + 10, (6234000 - tp[4]) / 36000
            if 0 <= round(row) < len(ROWS):
                info["code"] = f"{ROWS[round(row)]}{round(col):02d}"
                info["on_grid"] = abs(col - round(col)) < .001 and abs(row - round(row)) < .001
            out = f"out/Topo50 {k}.xtch"
            r = subprocess.run([sys.executable, "convert.py", "sheet.tif", out, f"Topo50 {k}"], capture_output=True, text=True)
            if r.returncode:
                raise RuntimeError(r.stderr[-400:])
            info["bytes"] = os.path.getsize(out)
            if WANT != "all" or not info.get("on_grid") or os.path.basename(s[k]) != f"{k}.tif":
                preview(out, f"info/{k}.png")
        except Exception as e:
            failed += 1
            info = {"file": k, "error": f"{type(e).__name__}: {e}"[:500]}
        json.dump(info, open(f"info/{k}.json", "w"))
        print(json.dumps(info), flush=True)
    if failed:
        print(f"::warning::{failed} sheets failed")


def preview(path, png):
    """The index page and two map pages, read back from the finished file."""
    import numpy as np
    from PIL import Image
    d = open(path, "rb").read()
    n, pt = struct.unpack_from("<H", d, 6)[0], struct.unpack_from("<Q", d, 24)[0]
    o = Image.new("L", (1460, 800), 128)
    for x, p in enumerate((n - 1, 44, 45)):
        a = struct.unpack_from("<Q", d, pt + 16 * p)[0] + 22
        b = np.unpackbits(np.frombuffer(d, np.uint8, 96000, a)).reshape(2, 480, 800)
        v = (b[0] * 2 + b[1]).T[:, ::-1]
        o.paste(Image.fromarray(np.array([255, 85, 170, 0], np.uint8)[v]), (x * 490, 0))
    o.save(png)


def pack():
    """One zip for each part of the country, each under GitHub's 2 GB limit."""
    os.makedirs("zips", exist_ok=True)
    f = sorted(os.listdir("out"))
    zs, n, size = None, 0, 0
    for x in f:
        s = os.path.getsize("out/" + x)
        if zs is None or size + s > 1.8e9:
            if zs: zs.close()
            n, size = n + 1, 0
            zs = zipfile.ZipFile(f"zips/Topo50-part-{n}.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=6)
        zs.write("out/" + x, x)
        size += s
    if zs: zs.close()
    for x in sorted(os.listdir("zips")):
        print(x, os.path.getsize("zips/" + x))


if __name__ == "__main__":
    if sys.argv[1] != "pack" and not KEY:
        sys.exit("No key. Add the repository secret LINZ_API_KEY.")
    {"export": export, "pack": pack}[sys.argv[1]]() if len(sys.argv) == 2 else convert(int(sys.argv[2]), int(sys.argv[3]))
