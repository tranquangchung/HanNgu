"""Vietnamese meaning audio (for the background playlist) with OmniVoice -> web/audio/vi_<hash>.mp3, manifest keys 'v|<text>' in web/audio.json.
A Vietnamese reference voice is made once with auto voice, then cloned for consistency."""
import json, os, hashlib, torch, numpy as np, soundfile as sf
from omnivoice import OmniVoice
L = json.load(open('web/lessons.json')); man = json.load(open('web/audio.json'))
texts = []
for l in L:
    for d in l['dialogs']: texts += [x['vi'] for x in d['lines']]
    texts += [x['vi'] for x in l.get('patterns', [])] + [w['vi'] for w in l['vocab']]
texts = [t for t in dict.fromkeys(t.strip() for t in texts) if t and 'v|' + t not in man]
print(len(texts), 'to generate', flush=True)
m = OmniVoice.from_pretrained('k2-fsa/OmniVoice', device_map='cuda:0', dtype=torch.float16)
ref, rt = 'web/audio/_ref_vi.wav', 'Xin chào các bạn, hôm nay chúng ta cùng học tiếng Trung nhé.'
if not os.path.exists(ref):
    sf.write(ref, m.generate(text=rt, instruct='female, young adult, moderate pitch')[0], 24000)
pr = m.create_voice_clone_prompt(ref_audio=ref, ref_text=rt)
for n, t in enumerate(texts, 1):
    a = m.generate(text=t, voice_clone_prompt=pr, num_step=32)[0]
    a = np.concatenate([np.zeros(2400, dtype=a.dtype), a, np.zeros(4800, dtype=a.dtype)])
    fn = 'vi_' + hashlib.md5(t.encode()).hexdigest()[:10] + '.mp3'
    sf.write('web/audio/' + fn, a, 24000, format='MP3'); man['v|' + t] = 'audio/' + fn
    if n % 100 == 0 or n == len(texts):
        json.dump(man, open('web/audio.json', 'w'), ensure_ascii=False, indent=0); print(n, flush=True)
