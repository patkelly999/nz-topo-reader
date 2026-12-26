"""Ask the LINZ Data Service how the Topo50 layer can be exported, and request one small sample.

Writes report.md. This repository is public, so the report holds no key, no download
address and no account details.
"""
import io, json, os, struct, time, urllib.error, urllib.request, zipfile

HOST = "https://data.linz.govt.nz"
API = HOST + "/services/api/v1.x"
LAYER = 50767
KEY = os.environ.get("LINZ_KEY", "").strip()
out = ["# LINZ check", ""]


def say(*a):
    line = " ".join(str(x) for x in a)
    if KEY:
        line = line.replace(KEY, "[key]")
    print(line, flush=True)
    out.append(line + "  ")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def call(method, url, body=None):
    """Return (status, json or None, headers). Never follows a redirect, so the key stays with LINZ."""
    if not url.startswith(HOST + "/"):
        raise ValueError("refusing to send the key to another host")
    req = urllib.request.Request(url, method=method, data=None if body is None else json.dumps(body).encode())
    req.add_header("Authorization", "key " + KEY)
    req.add_header("Accept", "application/json")
    if body is not None:
        req.add_header("Content-Type", "application/json")
    try:
        r = urllib.request.build_opener(NoRedirect).open(req, timeout=60)
    except urllib.error.HTTPError as e:
        r = e
    raw = r.read()
    try:
        data = json.loads(raw)
    except ValueError:
        data = None
    if r.status in (401, 403):
        say("Refused:", method, url[len(API):], "| the key needs:", r.headers.get("Accepted-OAuth-Scopes"),
            "| it has:", r.headers.get("OAuth-Scopes"))
    return r.status, data, r.headers


class Remote(io.RawIOBase):
    """A file read through HTTP range requests, so one sheet can be taken out of a large zip."""
    def __init__(self, url):
        self.url, self.pos = url, 0
        r = self._get(0, 0)
        self.size = int(r.headers["Content-Range"].split("/")[1])

    def _get(self, a, b):
        r = urllib.request.urlopen(urllib.request.Request(self.url, headers={"Range": f"bytes={a}-{b}"}), timeout=120)
        if r.status != 206:
            raise OSError("the server does not support partial downloads")
        return r

    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.pos

    def seek(self, o, w=0):
        self.pos = o + (0, self.pos, self.size)[w]
        return self.pos

    def readinto(self, b):
        n = min(len(b), self.size - self.pos)
        if n <= 0:
            return 0
        d = self._get(self.pos, self.pos + n - 1).read()
        b[:len(d)] = d
        self.pos += len(d)
        return len(d)


def body(fmt, **item):
    return {"name": "nz-topo-reader", "crs": "EPSG:2193", "formats": fmt,
            "items": [{"item": f"{API}/layers/{LAYER}/", **item}]}


def main():
    if not KEY:
        say("No key found. Add a repository secret named LINZ_API_KEY.")
        return
    st, d, _ = call("GET", f"{API}/layers/{LAYER}/")
    say("Layer:", st, (d or {}).get("title"), "| kind:", (d or {}).get("kind"))
    if st != 200:
        say("Reply:", json.dumps(d)[:400])
    d = d or {}
    kind = d.get("kind") or "raster"
    say("Layer data:", json.dumps({k: v for k, v in (d.get("data") or {}).items() if k != "fields"})[:1500])

    st, d, _ = call("OPTIONS", f"{API}/exports/")
    fm = ((d or {}).get("actions") or {}).get("POST", {}).get("formats")
    say("Formats:", st, json.dumps(fm)[:2500])

    for sub in ("", "tiles/"):
        if sub:
            st, d, _ = call("GET", f"{API}/layers/{LAYER}/{sub}")
            say("Sheet list:", st, json.dumps(d)[:1200])

    fmt = {kind: "image/tiff;subtype=geotiff"}
    st, d, _ = call("POST", f"{API}/exports/validate/", body(fmt))
    say("Whole country:", st, json.dumps(d)[:2000])

    # A small box inside sheet CF10 (Winton), clockwise.
    w, e, s, n = 168.25, 168.35, -46.20, -46.12
    req = body(fmt)
    req["extent"] = {"type": "Polygon", "coordinates": [[[w, s], [w, n], [e, n], [e, s], [w, s]]]}
    st, d, _ = call("POST", f"{API}/exports/validate/", req)
    say("Sample:", st, json.dumps(d)[:1200])
    if st != 200 or not d.get("is_valid"):
        return
    st, d, _ = call("POST", f"{API}/exports/", req)
    say("Sample requested:", st, (d or {}).get("state") or json.dumps(d)[:600])
    if st != 201:
        return
    eid = d["id"]
    for _ in range(80):
        time.sleep(15)
        st, d, _ = call("GET", f"{API}/exports/{eid}/")
        if (d or {}).get("state") not in (None, "processing"):
            break
    say("Sample state:", (d or {}).get("state"))
    if (d or {}).get("state") != "complete":
        return
    st, _, h = call("GET", f"{API}/exports/{eid}/download/")
    if not h.get("Location"):
        say("Download reply:", st, "without a file address")
        return
    f = io.BufferedReader(Remote(h["Location"]), 1 << 20)
    say("Partial downloads work. Zip size:", f.raw.size)
    for i in zipfile.ZipFile(f).infolist():
        say("-", i.filename, i.file_size, "bytes, zipped", i.compress_size)


try:
    main()
except Exception as e:            # an address can hold a signature: name the error only
    say("Stopped:", type(e).__name__, getattr(e, "code", ""))
finally:
    open("report.md", "w").write("\n".join(out) + "\n")
