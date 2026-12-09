"""Generate one clip per pinyin syllable+tone (via a common character) -> web/pinyin_audio.json {"ma1": "data:audio/mpeg;base64,..."}."""
import json, os, io, base64, torch, numpy as np, soundfile as sf
from omnivoice import OmniVoice
P = json.load(open('web/pinyin.json'))
out_path = 'web/pinyin_audio.json'
done = json.load(open(out_path)) if os.path.exists(out_path) else {}
todo = [(k, c) for k, c in P['chars'].items() if k not in done]
print(len(todo), 'to generate', flush=True)
m = OmniVoice.from_pretrained('k2-fsa/OmniVoice', device_map='cuda:0', dtype=torch.float16)
pr = m.create_voice_clone_prompt(ref_audio='web/audio/_ref_f.wav', ref_text='大家好，欢迎学习汉语。我们一起说普通话。')
for n, (k, c) in enumerate(todo, 1):
    a = m.generate(text=c, voice_clone_prompt=pr, speed=0.85)[0]
    if len(a) < 24000 * 0.25: a = m.generate(text=c + '。', voice_clone_prompt=pr, speed=0.85)[0]
    a = np.concatenate([np.zeros(2400, dtype=a.dtype), a, np.zeros(2400, dtype=a.dtype)])
    b = io.BytesIO(); sf.write(b, a, 24000, format='MP3')
    done[k] = 'data:audio/mpeg;base64,' + base64.b64encode(b.getvalue()).decode()
    if n % 100 == 0 or n == len(todo):
        json.dump(done, open(out_path, 'w')); print(n, flush=True)
