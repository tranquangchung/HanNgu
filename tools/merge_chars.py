"""Merge data/chars_*.json into web/chars.json; report stroke counts that differ from Unihan kTotalStrokes.
Unihan counts 艹/辶/阝 the traditional way (4/4/3), so differences only on chars with those components are expected."""
import json, glob, sys
uni = sys.argv[1]
S = {}
for line in open(uni, encoding='utf-8'):
    if '\tkTotalStrokes\t' in line:
        cp, _, v = line.rstrip('\n').split('\t')
        S[chr(int(cp[2:], 16))] = int(v.split()[0])   # first value = simplified/China
C = {}
for f in sorted(glob.glob('data/chars_*.json')):
    C.update(json.load(open(f)))
fixed = []
for c, d in C.items():
    if c in S and d.get('strokes') != S[c]:
        fixed.append(f"{c}:{d.get('strokes')}/unihan {S[c]}")
json.dump(C, open('web/chars.json', 'w'), ensure_ascii=False)
print(len(C), 'chars; differ from Unihan (expected for 艹/辶/阝 components):', len(fixed)); print(' '.join(fixed))
