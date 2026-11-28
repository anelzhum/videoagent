"""Каталог чистых планов: режет каждый исходник по склейкам, выкидывает размытые/тёмные/короткие куски,
пишет segs.json и листы-раскадровки seg_N.jpg с подписями «<последние 4 цифры id>.<номер> <длина>».
Запуск: python3 -I tools/segments.py <папка с mp4> <папка вывода>.  Нужен opencv-python-headless.

Split every raw clip into clean shots (scene cuts), drop blurry/short ones, write catalog + labeled sheets."""
import glob, json, os, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw

raw = sys.argv[1]; out = sys.argv[2]
os.makedirs(out, exist_ok=True)
cat = {}
if os.path.exists(f'{out}/segs.json'):
    cat = json.load(open(f'{out}/segs.json'))
for f in sorted(glob.glob(f'{raw}/*.mp4')):
    vid = os.path.basename(f)[:-4]
    if vid in cat: continue
    cap = cv2.VideoCapture(f); fps = cap.get(cv2.CAP_PROP_FPS) or 30
    prev = None; frames = []; i = 0
    while True:
        ok, fr = cap.read()
        if not ok: break
        if i % 2 == 0:
            small = cv2.resize(fr, (90, 160)); g = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
            sharp = cv2.Laplacian(cv2.resize(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY), (270, 480)), cv2.CV_64F).var()
            hist = cv2.calcHist([small], [0, 1, 2], None, [8, 8, 8], [0, 256] * 3).flatten(); hist /= hist.sum() + 1e-9
            diff = 0 if prev is None else 0.5 * np.abs(hist - prev).sum()
            frames.append((i / fps, diff, sharp, g.mean())); prev = hist
        i += 1
    cap.release()
    # cut where histogram jumps
    cuts = [0.0] + [t for t, d, s, m in frames if d > 0.22] + [i / fps]
    segs = []
    for a, b in zip(cuts, cuts[1:]):
        inner = [(t, s, m) for t, d, s, m in frames if a + 0.12 <= t <= b - 0.12]
        if len(inner) < 4: continue
        sh = [s for t, s, m in inner]; br = [m for t, s, m in inner]
        # keep longest run of sharp, non-dark frames
        thr = max(40.0, 0.45 * np.median(sh))
        run, runs = [], []
        for t, s, m in inner:
            if s >= thr and m > 18: run.append(t)
            else:
                runs.append(run); run = []
        runs.append(run)
        for r in runs:
            if r and r[-1] - r[0] >= 0.6:
                segs.append([round(r[0], 2), round(r[-1], 2)])
    cat[vid] = segs
    print(vid, len(segs), flush=True)
json.dump(cat, open(f'{out}/segs.json', 'w'), indent=1)
# sheets: one thumb per segment, labeled vid-index
items = [(v, k, s) for v, ss in cat.items() for k, s in enumerate(ss)]
tw, th = 135, 240
for n in range(0, len(items), 60):
    chunk = items[n:n + 60]
    sheet = Image.new('RGB', (tw * 12, (th + 16) * ((len(chunk) + 11) // 12)), 'black'); d = ImageDraw.Draw(sheet)
    for j, (v, k, (a, b)) in enumerate(chunk):
        mid = (a + b) / 2
        p = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(mid), '-i', f'{raw}/{v}.mp4', '-frames:v', '1',
                            '-vf', f'scale={tw}:{th}:force_original_aspect_ratio=increase,crop={tw}:{th}', '-f', 'image2pipe',
                            '-vcodec', 'png', '-'], capture_output=True).stdout
        x, y = (j % 12) * tw, (j // 12) * (th + 16)
        try:
            import io; sheet.paste(Image.open(io.BytesIO(p)), (x, y + 16))
        except Exception: pass
        d.text((x + 2, y + 2), f'{v[-4:]}.{k} {b - a:.1f}s', fill='yellow')
    sheet.save(f'{out}/seg_{n // 60}.jpg')
print(len(items), 'segments')
