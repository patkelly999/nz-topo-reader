"""One run: small books for the buildings that were in the atlas before the daily book began (atlas.json)."""
import hashlib, json, os, subprocess, sys, time, urllib.parse, urllib.request
os.makedirs('img', exist_ok=True)
def get(f, out):
    h = hashlib.md5(f.encode()).hexdigest(); q = urllib.parse.quote(f); base = 'https://upload.wikimedia.org/wikipedia/commons/'
    for u in (f'{base}thumb/{h[0]}/{h[:2]}/{q}/1280px-{q}', f'{base}thumb/{h[0]}/{h[:2]}/{q}/960px-{q}', f'{base}{h[0]}/{h[:2]}/{q}', f'{base}thumb/{h[0]}/{h[:2]}/{q}/500px-{q}'):
        for t in range(4):
            try:
                r = urllib.request.Request(u, headers={'User-Agent': 'BuildingADayAtlas/1.0 (https://github.com/patkelly999/nz-topo-reader)'})
                b = urllib.request.urlopen(r, timeout=60).read(30_000_000); open('img/' + out, 'wb').write(b); time.sleep(2); return True
            except urllib.error.HTTPError as e:
                time.sleep(2)
                if e.code != 429: break
                time.sleep(15 * (t + 1))
            except Exception: time.sleep(5)
    return False
bad = []
for r in json.load(open('atlas.json')):
    d = r['d']; ph = [p for p in r['ph'] if get(p['file'], p['img'])]
    if len(ph) < len(r['ph']): bad.append((d['name'], len(ph), len(r['ph'])))
    if not ph: print('NO PHOTOS', d['name']); continue
    pic = lambda i: [{'img': ph[i]['img'], 'cap': ph[i]['cap']}] if len(ph) > i else []
    c = r['ctx']; place = f"{d['city']}, {d['country']}"
    e = dict(day=int(float(d['day'])), slug=r['slug'], name=d['name'], architects=d['architects'], year=str(d['year']), place=place, lat=d['lat'], lng=d['lng'], term=d['word'],
        facts=[['Where', place], ['Architects', d['architects']], ['Built', str(d['year'])]], cover=ph[0]['img'], lead={'img': ph[0]['img'], 'cap': ph[0]['cap']},
        chapters=[{'title': 'The building', 'blocks': c[:1] + pic(1) + c[1:]}, {'title': 'What it changed', 'blocks': r['eff'] + pic(2)}] + ([{'title': 'In the drawings', 'blocks': r['dr'] + pic(3)}] if r['dr'] else []),
        words=[[d['word'][:1].upper() + d['word'][1:], d['wordDef']]], credits=['Photos, via Wikimedia Commons: ' + '; '.join(p['by'] for p in ph) + '. Cropped and converted to greyscale.'] + ['Plans and sections: ' + x['url'] for x in r['links']])
    json.dump(e, open('/tmp/e.json', 'w'), ensure_ascii=False)
    x = subprocess.run([sys.executable, 'build.py', '/tmp/e.json'], capture_output=True, text=True); print(x.stdout.strip(), x.stderr[-300:], flush=True)
print('missing photos', bad)
