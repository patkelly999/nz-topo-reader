"""Small client for the LINZ Data Service. The key is only ever sent to LINZ."""
import io, json, os, time, urllib.error, urllib.request

HOST = "https://data.linz.govt.nz"
API = HOST + "/services/api/v1.x"
KEY = os.environ.get("LINZ_KEY", "").strip()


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
    return r.status, data, r.headers


def file_address(export):
    """A fresh signed address for a finished export. Never print it."""
    st, _, h = call("GET", f"{API}/exports/{export}/download/")
    if not h.get("Location"):
        raise OSError(f"LINZ gave no file address ({st})")
    return h["Location"]


class Remote(io.RawIOBase):
    """A finished export read through HTTP range requests, so single sheets can be taken out of the zip."""
    def __init__(self, address):
        self.address, self.url, self.pos = address, address(), 0
        self.size = int(self._get(0, 0)[1].split("/")[1])

    def _get(self, a, b):
        for n in range(6):
            try:
                with urllib.request.urlopen(urllib.request.Request(self.url, headers={"Range": f"bytes={a}-{b}"}), timeout=120) as r:
                    if r.status != 206:
                        raise OSError("no partial downloads")
                    d = r.read()
                    if len(d) != b - a + 1:
                        raise OSError("short read")
                    return d, r.headers["Content-Range"]
            except Exception as e:
                if n == 5:
                    raise OSError("download failed: " + type(e).__name__) from None
                time.sleep(2 ** n)
                self.url = self.address()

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
        b[:n] = self._get(self.pos, self.pos + n - 1)[0]
        self.pos += n
        return n


def open_export(export):
    import zipfile
    return zipfile.ZipFile(io.BufferedReader(Remote(lambda: file_address(export)), 8 << 20))
