"""Use native-speaker recordings from hugolpz/audio-cmn (CC-BY-SA; syllables: Chen Wang, HSK words: Yue Tan).
- web/pinyin_audio.json: {"ma1": data-uri} for every chart syllable+tone that has a recording
- data/human_words.json: {"词": path} for vocab words that have a recording (used by build_packs.py)"""
import json, base64, os, sys
root = sys.argv[1]  # .../audio-cmn-master/24k-abr
P = json.load(open('web/pinyin.json'))
pa = {}
for s in set(P['grid'].values()):
    for t in range(1, 5):
        f = f"{root}/syllabs/cmn-{s.replace('ü', 'v')}{t}.mp3"
        if os.path.exists(f):
            pa[f'{s}{t}'] = 'data:audio/mpeg;base64,' + base64.b64encode(open(f, 'rb').read()).decode()
json.dump(pa, open('web/pinyin_audio.json', 'w'))
L = json.load(open('web/lessons.json'))
hw = {}
for l in L:
    for w in l['vocab']:
        f = f"{root}/hsk/cmn-{w['zh']}.mp3"
        if os.path.exists(f): hw[w['zh']] = os.path.abspath(f)
json.dump(hw, open('data/human_words.json', 'w'), ensure_ascii=False)
print(len(pa), 'syllable-tones;', len(hw), 'vocab words with native recordings')
