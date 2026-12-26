"""Turn entry.json and the photos in img/ into building-a-day.epub, and add the building to views.json (for the iPad widget).
Usage: python3 build.py        Also keeps a copy in books/ and lists it in books.json (for the reader's map).  Needs Pillow. Photos are cropped, greyed and shrunk for a 480 x 800 e-ink screen.

entry.json:
{ "day": 43, "slug": "salk-institute", "name": "Salk Institute", "architects": "Louis Kahn", "year": "1965", "place": "La Jolla, California",
  "lat": 32.8872, "lng": -117.2529,
  "term": "Served and servant spaces",
  "facts": [["Where","..."],["Architect","..."],["Engineer","..."],["Built","..."],["Movement","..."]],
  "oneline": "...",
  "cover": "a.jpg",
  "lead": {"img": "a.jpg", "cap": "..."},
  "chapters": [{"title": "The problem", "blocks": ["paragraph, <b> and <i> allowed", {"img": "b.jpg", "cap": "..."}]}],
  "words": [["Term", "definition"]], "think": "a question", "credits": ["line", "line"],
  "views": {"plans": "https://page-with-the-plans", "photos": [["a1/File_name.jpg", "what it shows", 1024], ["b2/Other.jpg", "what it shows"]]} }
"""
import html, json, re, sys, zipfile, xml.dom.minidom as dom
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter
OLD = len(sys.argv) > 1          # python3 build.py some-entry.json: only the kept copy, today's book stays as it is
E = json.loads(Path(sys.argv[1] if OLD else 'entry.json').read_text())
OUT, VIEWS = Path('/tmp/old.epub' if OLD else 'building-a-day.epub'), Path('views.json')
if not all(isinstance(E.get(k), (int, float)) for k in ('lat', 'lng')): sys.exit('STOP: entry.json needs lat and lng (numbers, 4 decimals), the position of the building itself')
def font(size, k=''):
    for f in (f'/usr/share/fonts/truetype/dejavu/DejaVuSerifCondensed{k}.ttf', f'/usr/share/fonts/truetype/dejavu/DejaVuSerif{k}.ttf', f'/usr/share/fonts/truetype/liberation/LiberationSerif-{ {"": "Regular", "-Bold": "Bold", "-Italic": "Italic"}[k]}.ttf'):
        if Path(f).exists(): return ImageFont.truetype(f, size)
    return ImageFont.load_default(size)
def grey(name):
    i = ImageOps.exif_transpose(Image.open(Path('img') / name))
    if i.mode in ('RGBA', 'LA', 'P'):
        i = i.convert('RGBA'); w = Image.new('RGBA', i.size, 'white'); w.alpha_composite(i); i = w
    i = ImageOps.autocontrast(i.convert('L'), cutoff=1)
    m = sum(k * v for k, v in enumerate(i.histogram())) / (i.width * i.height)   # lift dark photos: e-ink greys are dark
    g = 0.75 if m < 110 else 0.88 if m < 140 else 1
    return i.point([int(255 * (v / 255) ** g) for v in range(256)])
sharp = lambda i: i.filter(ImageFilter.UnsharpMask(1.2, 110, 2))
def figure(name):
    i = grey(name); h = min(620, round(i.height * 460 / i.width)); w = round(i.width * h / i.height)
    return sharp(i.resize((min(w, 460), h), Image.LANCZOS))
def wrap(d, t, f, w):
    o, l = [], ''
    for x in t.split():
        if l and d.textlength(l + ' ' + x, font=f) > w: o.append(l); l = x
        else: l = (l + ' ' + x).strip()
    return o + [l]
def cover():
    c = Image.new('L', (480, 800), 0); c.paste(sharp(ImageOps.fit(grey(E['cover']), (480, 520), Image.LANCZOS)), (0, 0)); d = ImageDraw.Draw(c); y = 546
    for t, f, lh in (('Building a Day', font(42, '-Bold'), 52), (E['name'], font(26), 34), (f"{E['place']}, {E['year']}", font(20, '-Italic'), 28)):
        for l in wrap(d, t, f, 432)[:3]: d.text((26, y), l, font=f, fill=255); y += lh
        y += 6
    return c
ims = {'cover': cover()}
def fig(b):
    k = 'f' + re.sub(r'\W', '_', b['img']).lower()
    if k not in ims: ims[k] = figure(b['img'])
    c = html.escape(b['cap'], quote=True)
    return f'<div class="f"><img src="{k}.jpg" alt="{c}"/></div><p class="c">{c}</p>'
def para(t):
    t = html.escape(html.unescape(t), quote=False)
    return '<p>' + re.sub(r'&lt;(/?(?:b|i))&gt;', r'<\1>', t) + '</p>'
esc = lambda t: html.escape(t, quote=False)
def body(bs): return ''.join(para(b) if isinstance(b, str) else fig(b) for b in bs)
pages = [(E['name'], f"<h1>{esc(E['name'])}</h1><p class=\"m\">" + '<br/>'.join(f'<b>{esc(a)}:</b> {esc(b)}' for a, b in E['facts']) + '</p>' + fig(E['lead']) + (para('<b>In one line:</b> ' + E['oneline']) if E.get('oneline') else ''))]
pages += [(c['title'], f"<h2>{esc(c['title'])}</h2>" + body(c['blocks'])) for c in E['chapters']]
pages += [('Words to keep', '<h2>Words to keep</h2>' + ''.join(f'<p><b><i>{esc(a)}</i></b><br/>{esc(b)}</p>' for a, b in E['words']) + ('<h2>Think about it</h2>' + para(E['think']) if E.get('think') else ''))]
words = len(re.sub(r'<[^>]+>', ' ', ' '.join(b for _, b in pages)).split())
pages += [('Sources and credits', '<h2>Sources and credits</h2>' + ''.join(f'<p class="c">{esc(l)}</p>' for l in E['credits']))]
css = 'h1{font-size:1.4em;margin:0 0 .4em 0}h2{font-size:1.15em;margin:.6em 0 .4em 0}p{margin:0 0 .7em 0}.f{text-align:center;margin:0}.c{font-size:.85em}.m{margin-bottom:.6em}'
H = lambda t, b: f'<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.1//EN" "http://www.w3.org/TR/xhtml11/DTD/xhtml11.dtd">\n<html xmlns="http://www.w3.org/1999/xhtml"><head><title>{esc(t)}</title><link rel="stylesheet" type="text/css" href="s.css"/></head><body>{b}</body></html>'
uid, N, old = f"building-a-day-{E['day']}", range(len(pages)), OUT.stat().st_size if OUT.exists() else -1
import io
def jpg(i, q):
    b = io.BytesIO(); i.convert('L').save(b, 'JPEG', quality=q); return b.getvalue()
def write(q, pad=0):
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('mimetype', 'application/epub+zip', zipfile.ZIP_STORED)
        z.writestr('META-INF/container.xml', '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="O/c.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        z.writestr('O/s.css', css + ' ' * pad, zipfile.ZIP_STORED); z.writestr('O/cover.xhtml', H('Cover', '<div class="f"><img src="cover.jpg" alt="Cover"/></div>'))
        for i, (t, b) in enumerate(pages): z.writestr(f'O/p{i}.xhtml', H(t, b))
        for k, i in ims.items(): z.writestr(f'O/{k}.jpg', jpg(i, q), zipfile.ZIP_STORED)
        man = ''.join(f'<item id="p{i}" href="p{i}.xhtml" media-type="application/xhtml+xml"/>' for i in N) + ''.join(f'<item id="i_{k}" href="{k}.jpg" media-type="image/jpeg"/>' for k in ims)
        z.writestr('O/c.opf', f'<?xml version="1.0" encoding="utf-8"?><package xmlns="http://www.idpf.org/2007/opf" version="2.0" unique-identifier="u"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:opf="http://www.idpf.org/2007/opf"><dc:title>Building a Day: {esc(E["name"])}</dc:title><dc:creator>Building a Day</dc:creator><dc:language>en-AU</dc:language><dc:identifier id="u">{uid}</dc:identifier><meta name="cover" content="i_cover"/></metadata><manifest><item id="ncx" href="t.ncx" media-type="application/x-dtbncx+xml"/><item id="css" href="s.css" media-type="text/css"/><item id="cv" href="cover.xhtml" media-type="application/xhtml+xml"/>{man}</manifest><spine toc="ncx"><itemref idref="cv"/>' + ''.join(f'<itemref idref="p{i}"/>' for i in N) + '</spine><guide><reference type="cover" title="Cover" href="cover.xhtml"/></guide></package>')
        z.writestr('O/t.ncx', f'<?xml version="1.0" encoding="utf-8"?><ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><head><meta name="dtb:uid" content="{uid}"/></head><docTitle><text>Building a Day</text></docTitle><navMap>' + ''.join(f'<navPoint id="n{i}" playOrder="{i+1}"><navLabel><text>{esc(t)}</text></navLabel><content src="p{i}.xhtml"/></navPoint>' for i, (t, _) in enumerate(pages)) + '</navMap></ncx>')
for q in (82, 74, 64, 50):
    write(q)
    if OUT.stat().st_size < 450_000: break
if OUT.stat().st_size == old: write(q, 7)     # the reader tells a new book from the old one by its size
z = zipfile.ZipFile(OUT)
for n in z.namelist():
    if n.endswith(('xhtml', 'opf', 'ncx', 'xml')): dom.parseString(z.read(n))
size = OUT.stat().st_size
if size > 900_000: sys.exit(f'STOP: {size} bytes is too large for the reader (1 MB at most). Use fewer photos.')
if not OLD:
  v = json.loads(VIEWS.read_text()) if VIEWS.exists() else []
  v = [x for x in v if x['id'] != E['slug']]
  v.insert(0, {'id': E['slug'], 'day': E['day'], 'name': E['name'], 'architects': E['architects'], 'year': E['year'], 'place': E['place'], **E['views']})
  VIEWS.write_text(json.dumps(v[:20], ensure_ascii=False, indent=1))
Path('books').mkdir(exist_ok=True)
keep = f"{int(E['day']):03d}-{E['slug']}.epub"; (Path('books') / keep).write_bytes(OUT.read_bytes())
BOOKS = Path('books.json'); k = [x for x in (json.loads(BOOKS.read_text()) if BOOKS.exists() else []) if x['day'] != E['day']]
k.append({**{f: E[f] for f in ('day', 'slug', 'name', 'architects', 'year', 'place', 'term', 'lat', 'lng')}, 'file': keep, 'size': size})
BOOKS.write_text(json.dumps(sorted(k, key=lambda x: x['day']), ensure_ascii=False, indent=1))
# the same list as plain lines, for the reader's map: day, file, size, lat, lng, name, place, year, word
flat = lambda t: re.sub(r'\s+', ' ', re.sub(r'\s*\([^)]*\)', '', str(t))).strip()
Path('books.tsv').write_text(''.join('\t'.join(map(str, (x['day'], x['file'], x['size'], x['lat'], x['lng'], flat(x['name']), flat(x['place']), flat(x['year']), flat(x['term'])))) + '\n' for x in sorted(k, key=lambda x: x['day'])))
print(f"OK: day {E['day']}, {E['name']}: {words} words ({words/220:.1f} min), {len(ims)-1} pictures, {size} bytes")
if not OLD and not 1000 <= words <= 1500: print('CHECK: aim for 1,100 to 1,400 words, about 5 to 6 minutes')
