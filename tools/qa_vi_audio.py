"""QA Vietnamese clips with Whisper; regenerate short ones (<=3 words) that are not recognised, up to 4 tries."""
import json, re, os, torch, numpy as np, soundfile as sf, difflib
from transformers import pipeline
from omnivoice import OmniVoice
man = json.load(open('web/audio.json'))
norm = lambda s: re.sub(r'[^\w\s]', ' ', s.lower()).split()
asr = pipeline('automatic-speech-recognition', model='openai/whisper-large-v3-turbo', device='cuda:0', torch_dtype=torch.float16)
def ok(t, f):
    out = asr(f, generate_kwargs={'language': 'vi'})['text']
    a, b = norm(t), norm(out)
    return difflib.SequenceMatcher(None, a, b).ratio() >= 0.75, out
short = [(k[2:], f) for k, f in man.items() if k.startswith('v|') and len(norm(k[2:])) <= 3]
bad = [(t, f) for t, f in short if not ok(t, 'web/' + f)[0]]
print(len(short), 'short clips,', len(bad), 'not recognised', flush=True)
if bad:
    m = OmniVoice.from_pretrained('k2-fsa/OmniVoice', device_map='cuda:0', dtype=torch.float16)
    pr = m.create_voice_clone_prompt(ref_audio='web/audio/_ref_vi.wav', ref_text='Xin chào các bạn, hôm nay chúng ta cùng học tiếng Trung nhé.')
    still = []
    for t, f in bad:
        for k in range(4):
            a = m.generate(text=t + ('.' if k % 2 else ''), voice_clone_prompt=pr, num_step=32, speed=0.9)[0]
            a = np.concatenate([np.zeros(2400, dtype=a.dtype), a, np.zeros(4800, dtype=a.dtype)])
            sf.write('web/' + f, a, 24000, format='MP3')
            good, out = ok(t, 'web/' + f)
            if good: break
        else: still.append((t, out))
    print('fixed', len(bad) - len(still), '; still bad', len(still), still[:20])
