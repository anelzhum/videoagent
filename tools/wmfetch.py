"""Медленно качает фото с Wikimedia Commons: python3 wmfetch.py jobs.txt outdir
jobs.txt: строки  имя|запрос|сколько"""
import json, os, sys, time, urllib.parse, subprocess
UA = "videoagent-research/0.1 (educational)"
jobs, out = sys.argv[1], sys.argv[2]
def get(url, path=None):
    for i in range(6):
        cmd = ['curl', '-s', '-L', '-A', UA, '-w', '%{http_code}', '-o', path or '/dev/stdout', url]
        r = subprocess.run(cmd, capture_output=True, text=path is None)
        code = (r.stdout[-3:] if path is None else r.stdout.decode()[-3:]) if r.stdout else '000'
        if code == '200':
            return r.stdout[:-3] if path is None else True
        time.sleep(15 * (i + 1))
    return None
meta = {}
for line in open(jobs):
    if not line.strip(): continue
    name, q, n = line.strip().split('|'); n = int(n)
    os.makedirs(f'{out}/{name}', exist_ok=True)
    api = ('https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrnamespace=6&gsrlimit=20'
           '&prop=imageinfo&iiprop=size|url|extmetadata&iiurlwidth=1600&gsrsearch=' + urllib.parse.quote(q + ' filetype:bitmap'))
    txt = get(api); time.sleep(8)
    if not txt: print('FAIL search', q, flush=True); continue
    pages = sorted(json.loads(txt).get('query', {}).get('pages', {}).values(), key=lambda p: p.get('index', 99))
    got = 0
    for p in pages:
        ii = p['imageinfo'][0]
        if ii['width'] < 900 or ii['height'] < 700: continue
        lic = ii.get('extmetadata', {}).get('LicenseShortName', {}).get('value', '')
        fn = f"{out}/{name}/{q.replace(' ', '_')[:30]}_{got}.jpg"
        if get(ii.get('thumburl') or ii['url'], fn):
            meta[fn] = dict(title=p['title'], license=lic, url=ii.get('descriptionurl'))
            got += 1; print('ok', fn, lic, flush=True)
        time.sleep(10)
        if got >= n: break
    json.dump(meta, open(f'{out}/meta.json', 'w'), ensure_ascii=False, indent=1)
