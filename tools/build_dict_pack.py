"""web/packs/dict.json: audio for the tap-a-word dictionary.
chars -> native syllable recording (audio-cmn, Chen Wang, CC-BY-SA) chosen by the char's main pinyin;
words -> native HSK recording (audio-cmn, Yue Tan, CC-BY-SA) if available, else OmniVoice clip from audio.json."""
import json, os, base64, shutil, sys
SYL = sys.argv[1]  # .../24k-abr/syllabs
g = json.load(open('data/gloss.json')); M = json.load(open('web/audio.json'))
MARK = dict(zip('āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜ', [(v, t) for v in 'aeiouü' for t in (1, 2, 3, 4)]))
def numbered(py):
    py = py.split('/')[0].strip().lower(); t = 5; s = ''
    for ch in py:
        if ch in MARK: s += MARK[ch][0]; t = MARK[ch][1]
        else: s += ch
    return s.replace('ü', 'v') + str(t)
b64 = lambda f: 'data:audio/mpeg;base64,' + base64.b64encode(open(f, 'rb').read()).decode()
os.makedirs('web/audio/human/syl', exist_ok=True)
pack, miss = {}, []
for c, (py, hv, vi) in g['chars'].items():
    n = numbered(py); f = f'{SYL}/cmn-{n}.mp3'
    if os.path.exists(f):
        dst = f'web/audio/human/syl/cmn-{n}.mp3'; shutil.copy(f, dst); pack['f|' + c] = b64(dst)
    elif 'f|' + c in M: pack['f|' + c] = b64('web/' + M['f|' + c])  # e.g. neutral-tone particles: OmniVoice
    else: miss.append(c + ':' + n)
for w in g['words']:
    h = f'web/audio/human/cmn-{w}.mp3'
    if os.path.exists(h): pack['f|' + w] = b64(h)
    elif 'f|' + w in M: pack['f|' + w] = b64('web/' + M['f|' + w])
    else: miss.append(w)
json.dump(pack, open('web/packs/dict.json', 'w'), ensure_ascii=False)
print(len(pack), 'clips; missing', len(miss), miss[:30])
