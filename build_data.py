"""Refresh site/trees.js with the citrus trees in Valencia's open tree inventory (CC BY 4.0). Run: python3 build_data.py"""
import base64, collections, concurrent.futures, datetime, gzip, hashlib, json, math, os, pathlib, re, sys, time, urllib.parse, urllib.request

API = 'https://geoportal.valencia.es/server/rest/services/OPENDATA/MedioAmbiente/MapServer/151/query?'
SCALE = 200_000  # 0.000005 degrees, about half a metre
CITRUS = ('citrus ', 'fortunella ')  # botanical names; Fortunella is kumquat
HEIGHTS = ['', '0–4 m', '4–8 m', '8–12 m', 'over 12 m']
REACH = ['', 'yes, probably', 'some of it', 'no, too high']  # can someone standing under the tree pick its fruit

def query(**params):
    url = API + urllib.parse.urlencode({'where': '1=1', 'f': 'json', **params})
    for attempt in range(4):
        try:
            data = json.load(urllib.request.urlopen(url, timeout=90))
            if 'error' in data: raise RuntimeError(data['error'])
            return data
        except Exception:
            if attempt == 3: raise
            time.sleep(2)

def page(offset):
    return query(outFields='objectid,idarbol,nom_botanico,nom_comu_c,lugar,altura,cruz', outSR=4326,
                 orderByFields='objectid', resultOffset=offset, resultRecordCount=2000)['features']

def clean(s): return re.sub(r'\s+', ' ', s or '').strip()
def height(s):
    s = clean(s)
    if s.startswith('>'): return 4
    return {'0': 1, '4': 2, '8': 3}.get(s[:1], 0)
def reach(tall, fork):  # an estimate; fork is the height band where the branches start, '<2.5', '2.5/4' or '>4'
    fork = clean(fork).replace(',', '.')
    if fork.startswith(('>', '2.5')): return 3
    if not tall or not fork.startswith(('<', '0 -')): return 0
    return 1 if tall == 1 else 2  # low branches: a small tree carries most fruit low, a tall one only some
def zigzag(values):
    out, prev = bytearray(), 0
    for v in values:
        d, prev = v - prev, v
        d = d * 2 if d >= 0 else -d * 2 - 1
        while d > 127: out.append(d & 127 | 128); d >>= 7
        out.append(d)
    return out
def cell(lat, lon):  # web-mercator zoom-15 tile, so nearby trees sit together
    s = math.sin(math.radians(lat)); n = 2 ** 15
    return int((.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n), int((lon + 180) / 360 * n)

total = query(returnCountOnly='true')['count']
with concurrent.futures.ThreadPoolExecutor(3) as pool:
    rows = [f for p in pool.map(page, range(0, total, 2000)) for f in p]
if len(rows) != total or len({f['attributes']['objectid'] for f in rows}) != total:
    sys.exit(f'Incomplete download ({len(rows)} of {total} rows); keeping the current map.')

unique = {}
for f in rows:
    if f.get('geometry'): unique[f['attributes']['idarbol'] or f['attributes']['objectid']] = f
trees, common = [], collections.defaultdict(collections.Counter)
for f in unique.values():
    a, g = f['attributes'], f['geometry']
    name = clean(a['nom_botanico'])
    if not name.lower().startswith(CITRUS): continue
    common[name][clean(a['nom_comu_c'])] += 1
    trees.append((g['y'], g['x'], name, clean(a['lugar']), height(a['altura']), 0, reach(height(a['altura']), a['cruz'])))
current = len(trees)

# The city's feed leaves out most parks and gardens. These files are fixed lists from earlier
# city releases, numbered as the page expects (1, 2); an entry gives way to a current citrus within 5 m,
# or to any other current entry within 2 m (neighbouring trees can stand 5 m apart).
def metres(lat, lon): return lat * 111132, lon * 111320 * math.cos(math.radians(39.47))
spots = collections.defaultdict(list)
for f in unique.values():
    y, x = metres(f['geometry']['y'], f['geometry']['x'])
    reach = 5 if clean(f['attributes']['nom_botanico']).lower().startswith(CITRUS) else 2
    spots[int(y // 5), int(x // 5)].append((y, x, reach))
STATIC = ['older_citrus.json', 'valenciaverde_citrus.json']
for origin, (lat, lon, name, usual, place) in [(n, t) for n, file in enumerate(STATIC, 1)
        for t in json.loads((pathlib.Path(__file__).parent / file).read_text())['trees']]:
    y, x = metres(lat, lon)
    if any(math.dist((y, x), s[:2]) <= s[2] for i in (-1, 0, 1) for j in (-1, 0, 1)
           for s in spots.get((int(y // 5) + i, int(x // 5) + j), ())): continue
    common[name][usual] += 1
    trees.append((lat, lon, name, place, 0, origin, 0))
trees.sort(key=lambda t: (cell(t[0], t[1]), t[3], t[0]))
species = sorted(common, key=lambda n: -sum(common[n].values()))
streets = list(dict.fromkeys(t[3] for t in trees))
si, ti = {n: i for i, n in enumerate(species)}, {n: i for i, n in enumerate(streets)}
body = b''.join(map(bytes, [
    zigzag(round(t[0] * SCALE) for t in trees), zigzag(round(t[1] * SCALE) for t in trees),
    zigzag(si[t[2]] for t in trees), zigzag(ti[t[3]] for t in trees), bytearray(t[4] for t in trees),
    bytearray(t[5] for t in trees), bytearray(t[6] for t in trees)]))
head = json.dumps({'n': len(trees), 'current': current, 'scale': SCALE, 'heights': HEIGHTS, 'reach': REACH, 'streets': streets,
    'species': [[n, common[n].most_common(1)[0][0]] for n in species]},
    ensure_ascii=False, separators=(',', ':')).encode()
packed = gzip.compress(len(head).to_bytes(4, 'little') + head + body, 9, mtime=0)
site = pathlib.Path(__file__).parent / 'site'
out = site / 'trees.js'

def tree_count(path):
    raw = gzip.decompress(base64.b64decode(path.read_text()[len('showTrees("'):-2]))
    return json.loads(raw[4:4 + int.from_bytes(raw[:4], 'little')])['n']

def write(path, text):  # never leaves a half-written file
    tmp = path.with_suffix('.tmp')
    tmp.write_text(text)
    os.replace(tmp, path)

# A sudden big drop is far more likely a fault at the source than felled trees.
before = tree_count(out) if out.exists() else 0
if len(trees) < before * .9 and '--force' not in sys.argv:
    sys.exit(f'Only {len(trees)} trees, was {before}; keeping the current map. Use --force to accept.')

text = 'showTrees("' + base64.b64encode(packed).decode() + '")'
changed = not out.exists() or out.read_text() != text
if changed: write(out, text)
# The address changes with the data, so browsers never pair a new page with old cached trees.
page_file = site / 'index.html'
html = page_file.read_text()
stamped = re.sub(r'trees\.js(\?v=\w+)?"', f'trees.js?v={hashlib.sha256(text.encode()).hexdigest()[:10]}"', html)
if stamped != html: write(page_file, stamped)
today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
write(site / 'checked.js', f'showChecked("{today}")')
print(f'{total} rows, {len(unique)} distinct, {len(trees)} citrus trees ({current} current, {len(trees) - current} older; was {before}), {len(species)} species, '
      f'{"updated" if changed else "no changes"}')
