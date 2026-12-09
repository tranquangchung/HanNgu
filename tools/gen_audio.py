"""Generate Mandarin audio for every study item with OmniVoice.

Usage: .toolchain/omni/bin/python tools/gen_audio.py web/lessons.json web/audio
Writes <out>/<voice>_<id>.mp3 and <out>/../audio.json  ({"f|你好": "audio/f_0001.mp3", ...}).
Already generated clips are kept (manifest is reused), so the script can be re-run after data changes.
"""
import json, os, sys, hashlib, re
import numpy as np, soundfile as sf, torch
from omnivoice import OmniVoice

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
man_path = os.path.join(os.path.dirname(out.rstrip('/')), 'audio.json')
manifest = json.load(open(man_path)) if os.path.exists(man_path) else {}
L = json.load(open(src))

# ---- collect (voice, text) items -------------------------------------------
items = []  # (voice, text, speed)
def add(v, t, speed=1.0):
    t = (t or '').strip()
    if t and (v, t, speed) not in items:
        items.append((v, t, speed))
for l in L:
    for w in l['vocab'] + l.get('proper', []):
        add('f', w['zh'].replace('……', '').replace('...', ''), 0.85)
    for d in l['dialogs']:
        sp = []
        for x in d['lines']:
            if x['s'] not in sp: sp.append(x['s'])
            add('fm'[sp.index(x['s']) % 2], x['zh'])
    for x in l.get('patterns', []): add('f', x['zh'])
    for g in l['grammar']:
        for x in g.get('examples', []): add('f', x['zh'])

# dictionary words (tap-a-word popup) without a native recording
if os.path.exists('data/dict_tts_todo.json'):
    for w in json.load(open('data/dict_tts_todo.json')): add('f', w, 0.85)

REDO = set(sys.argv[3:])  # texts to regenerate
todo = [it for it in items if f'{it[0]}|{it[1]}' not in manifest or it[1] in REDO or (re.search(r'\d{3,}', it[1]) and '--digits' in REDO)]
print(f'{len(items)} items, {len(todo)} to generate', flush=True)
if not todo: sys.exit()

DEV = os.environ.get('OMNI_DEVICE', 'cuda:0')
STEPS = 32
if not DEV.startswith('cuda'): torch.set_num_threads(int(os.environ.get('OMNI_THREADS', '96')))
model = OmniVoice.from_pretrained('k2-fsa/OmniVoice', device_map=DEV, dtype=torch.float16 if DEV.startswith('cuda') else torch.float32)

# ---- fixed reference voices (voice design once, then clone for consistency) --
REF = {'f': ('female, young adult, moderate pitch', '大家好，欢迎学习汉语。我们一起说普通话。'),
       'm': ('male, young adult, moderate pitch', '你好，我是你的汉语老师，我们开始上课吧。')}
prompts = {}
for v, (ins, txt) in REF.items():
    ref = os.path.join(out, f'_ref_{v}.wav')
    if not os.path.exists(ref):
        a = model.generate(text=txt, instruct=ins)[0]
        sf.write(ref, a, 24000)
    prompts[v] = model.create_voice_clone_prompt(ref_audio=ref, ref_text=txt)

DIG = '零幺二三四五六七八九'
def tts_text(t):
    t = t.replace('（0）', '').replace('(0)', '')
    # numbers with 3+ digits (rooms, phones, classes) are read digit by digit, 1 -> yāo
    t = re.sub(r'\d{3,}', lambda m: ''.join(DIG[int(c)] for c in m.group()), t)
    return t

def fname(v, t):
    return f'{v}_{hashlib.md5(t.encode()).hexdigest()[:10]}.mp3'

for n, (v, t, speed) in enumerate(todo, 1):
    a = model.generate(text=tts_text(t), voice_clone_prompt=prompts[v], speed=speed, num_step=STEPS)[0]
    if len(a) < 24000 * 0.25:  # empty/too short output: retry with a full stop
        a = model.generate(text=tts_text(t) + '。', voice_clone_prompt=prompts[v], speed=speed, num_step=STEPS)[0]
    a = np.concatenate([np.zeros(2400, dtype=a.dtype), a, np.zeros(4800, dtype=a.dtype)])  # pad 0.1s / 0.2s
    fn = fname(v, t)
    sf.write(os.path.join(out, fn), a, 24000, format='MP3')
    manifest[f'{v}|{t}'] = 'audio/' + fn
    if n % 50 == 0 or n == len(todo):
        json.dump(manifest, open(man_path, 'w'), ensure_ascii=False, indent=0)
        print(f'{n}/{len(todo)}', flush=True)
