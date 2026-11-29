import json, sys, glob, os
SEL = {
 'mourinho': ['p:og2','9314.0','p:og4','p:og3','9314.2','9314.4','9314.7','9314.8','9314.9','p:José_Mourinho_0','9314.10','9314.11','9314.1','9314.3','9314.5','9314.6'],
 'klopp': ['p:og10','p:og6','p:og7','4065.0','4065.1','8561.1','p:og11','8257.0','4065.2','8561.4','5328.1','7601.0','7601.5','5328.7','7601.7','7601.13','4065.6','2705.0'],
 'ancelotti': ['p:og15','4768.4','4768.1','3504.1','4768.5','8336.0','4768.3','0352.1','4768.0','4768.7','3504.3','3504.4','4768.8'],
 'shomurodov': ['p:og21','5729.1','p:og19','5729.0','5729.9','p:og20','5729.10','5729.12','p:og22','5729.11','5729.13','5729.16','5729.18','5729.19','5729.20','5729.22'],
 'dimaria': ['p:coal_hands0','p:og43','9157.4','7527.5','p:coal_sacks','7527.6','p:og44','9157.2','7527.4','9157.3','p:og49','7527.9','7527.10','7527.0','7527.3','7527.7','7527.1','7527.2'],
 'mane': ['p:boy','1285.1','p:og35','5473.10','5473.15','1285.2','0293.4','5473.9','0293.7','1285.3','5473.16','p:village@8','p:hospital_v@8','1285.0'],
 'vardy': ['p:og30','c8417:45.92-46.88','c8417:47.2-48.4','c8417:49.76-50.88','c8417:13.84-14.88','4336.4','4336.6','4336.7','4336.8','c5862:15-19.5','8518.3','8518.9','8518.10','c5862:52-57','8518.7','8518.8','c5862:90-95'],
 'lukaku': ['8774.8','p:milk_pour','8774.9','8774.11','8774.12','p:og40','8465.6','8465.8','8774.6','8774.5','8465.9','8465.10','8774.19','p:og37','8774.25','8465.11','8774.33','8774.35','8774.28','8774.36','8774.29'],
}
for h, items in SEL.items():
    segs = json.load(open(f'{h}/segs/segs.json')); full = {v[-4:]: v for v in segs}
    out = []
    for it in items:
        if it.startswith('p:'):
            nm, _, at = it[2:].partition('@'); o = {'photo': f'pics/{nm}.jpg'}
            if at: o['at'] = int(at)   # закреплено за фразой N
            out.append(o); continue
        if it.startswith('c'):
            name, frm = it.split(':')
            if '-' in frm: a_, b_ = map(float, frm.split('-'))
            else: a_, b_ = float(frm), float(frm) + 4.0
            out.append({'clip': f'raw/{name}.mp4', 'from': a_, 'to': b_}); continue; continue
        off = 0.0
        if '+' in it: it, o = it.split('+'); off = float(o)
        v4, k = it.split('.'); vid = full[v4]; a, b = segs[vid][int(k)]; a += off
        out.append({'clip': f'raw/{vid}.mp4', 'from': a, 'to': b, 'src': f'https://www.tiktok.com/video/{vid}'})
    json.dump(out, open(f'{h}/sources.json', 'w'), indent=1); print(h, len(out))
