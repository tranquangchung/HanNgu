"""Bundle each lesson's audio clips into web/packs/<id>.json ({"f|你好": "data:audio/mpeg;base64,..."})."""
import json, os, base64, sys
web = sys.argv[1] if len(sys.argv) > 1 else 'web'
L = json.load(open(f'{web}/lessons.json'))
M = json.load(open(f'{web}/audio.json'))
H = json.load(open('data/human_words.json')) if os.path.exists('data/human_words.json') else {}  # native recordings (audio-cmn, CC-BY-SA)
os.makedirs(f'{web}/packs', exist_ok=True)
for l in L:
    texts = [w['zh'] for w in l['vocab'] + l.get('proper', [])]
    texts += [x['zh'] for d in l['dialogs'] for x in d['lines']]
    texts += [x['zh'] for x in l.get('patterns', [])]
    texts += [x['zh'] for g in l['grammar'] for x in g.get('examples', [])]
    pack = {}
    for w in l['vocab']:  # vocab words: prefer native-speaker recording
        if w['zh'] in H:
            pack['f|' + w['zh']] = 'data:audio/mpeg;base64,' + base64.b64encode(open(f'{web}/{H[w["zh"]]}', 'rb').read()).decode()
    for t in texts:
        t = t.replace('……', '').replace('...', '').strip()
        for v in 'fm':
            k = f'{v}|{t}'
            if k in M and k not in pack:
                pack[k] = 'data:audio/mpeg;base64,' + base64.b64encode(open(f'{web}/{M[k]}', 'rb').read()).decode()
    json.dump(pack, open(f'{web}/packs/{l["id"]}.json', 'w'), ensure_ascii=False)
    print(l['id'], len(pack), 'clips')
