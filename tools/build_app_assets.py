"""Build android/app/src/main/assets/www: same page and data as the web preview, but audio packs hold
relative mp3 paths ("audio/f_x.mp3") instead of base64, and only referenced mp3 files are copied."""
import json, os, shutil, re
W, OUT = 'web', 'android/app/src/main/assets/www'
# syllable mp3s of the audio-cmn project (24k-abr/syllabs); set AUDIO_CMN_SYLLABS to its path
SYL = os.environ.get('AUDIO_CMN_SYLLABS', 'audio-cmn/24k-abr/syllabs')
shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT + '/packs'); os.makedirs(OUT + '/audio')
for f in ['index.html', 'lessons.json', 'chars.json', 'gloss.json', 'pinyin.json']: shutil.copy(f'{W}/{f}', OUT)
L = json.load(open(f'{W}/lessons.json')); M = json.load(open(f'{W}/audio.json'))
H = json.load(open('data/human_words.json')); G = json.load(open('data/gloss.json'))
used = set()
def ref(path):  # path relative to web/ -> copy into assets, return relative url
    used.add(path); return path
for l in L:
    texts = [w['zh'] for w in l['vocab'] + l.get('proper', [])] + [x['zh'] for d in l['dialogs'] for x in d['lines']]
    texts += [x['zh'] for x in l.get('patterns', [])] + [x['zh'] for g in l['grammar'] for x in g.get('examples', [])]
    vis = [x['vi'] for d in l['dialogs'] for x in d['lines']] + [x['vi'] for x in l.get('patterns', [])] + [w['vi'] for w in l['vocab']]
    pack = {}
    for w in l['vocab']:
        if w['zh'] in H: pack['f|' + w['zh']] = ref(H[w['zh']])
    for raw in texts:
        # the page strips "……" before looking a clip up, but dialog clips were
        # generated from the raw text: accept either key, store the stripped one
        t = raw.replace('……', '').replace('...', '').strip()
        for v in 'fm':
            k = f'{v}|{t}'
            src = next((x for x in (k, f'{v}|{raw.strip()}') if x in M), None)
            if src and k not in pack: pack[k] = ref(M[src])
    for t in vis:
        k = 'v|' + t.strip()
        if k in M: pack[k] = ref(M[k])
    json.dump(pack, open(f'{OUT}/packs/{l["id"]}.json', 'w'), ensure_ascii=False)
# dictionary pack (same choice logic as tools/build_dict_pack.py)
MARK = dict(zip('āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜ', [(v, t) for v in 'aeiouü' for t in (1, 2, 3, 4)]))
def numbered(py):
    py = py.split('/')[0].strip().lower(); t = 5; s = ''
    for ch in py:
        if ch in MARK: s += MARK[ch][0]; t = MARK[ch][1]
        else: s += ch
    return s.replace('ü', 'v') + str(t)
os.makedirs(f'{W}/audio/human/syl', exist_ok=True)
def syl(n):
    dst = f'audio/human/syl/cmn-{n}.mp3'
    if not os.path.exists(f'{W}/{dst}') and os.path.exists(f'{SYL}/cmn-{n}.mp3'): shutil.copy(f'{SYL}/cmn-{n}.mp3', f'{W}/{dst}')
    return dst if os.path.exists(f'{W}/{dst}') else None
d = {}
for c, (py, hv, vi) in G['chars'].items():
    p = syl(numbered(py))
    if p: d['f|' + c] = ref(p)
    elif 'f|' + c in M: d['f|' + c] = ref(M['f|' + c])
for w in G['words']:
    h = f'audio/human/cmn-{w}.mp3'
    if os.path.exists(f'{W}/{h}'): d['f|' + w] = ref(h)
    elif 'f|' + w in M: d['f|' + w] = ref(M['f|' + w])
# every lesson's vocab too: a word tapped in lesson 9 (e.g. 银行) may be taught in lesson 3,
# whose pack is not loaded
for l in L:
    for w in l['vocab'] + l.get('proper', []):
        z = w['zh'].replace('……', '').replace('...', '').strip(); k = 'f|' + z
        if k in d: continue
        if z in H: d[k] = ref(H[z])
        elif k in M: d[k] = ref(M[k])
json.dump(d, open(f'{OUT}/packs/dict.json', 'w'), ensure_ascii=False)
# pinyin chart
P = json.load(open(f'{W}/pinyin.json')); pa = {}
for s_ in set(P['grid'].values()):
    for t in range(1, 5):
        p = syl(s_.replace('ü', 'v') + str(t))
        if p: pa[f'{s_}{t}'] = ref(p)
json.dump(pa, open(f'{OUT}/pinyin_audio.json', 'w'))
for p in used:
    os.makedirs(os.path.dirname(f'{OUT}/{p}'), exist_ok=True); shutil.copy(f'{W}/{p}', f'{OUT}/{p}')
size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(OUT) for f in fs)
print(len(used), 'audio files;', round(size / 1e6, 1), 'MB of assets')
