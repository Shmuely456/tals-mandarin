"""Builds dict/cedict.txt for the app's "paste a word list": simplified word, numbered pinyin, short English, 1 if a name.

Usage: python3 tools/build_dict.py <cedict_1_0_ts_utf-8_mdbg.txt.gz> dict/cedict.txt   (CC-CEDICT comes with tools/setup_tools.sh)
Words up to 4 characters; where a word has several readings, the common one (pypinyin's) wins, then not a name.
"""
import gzip, re, sys
from pypinyin import lazy_pinyin, Style
src, out = sys.argv[1], sys.argv[2]
entries = {}
bad = re.compile(r'^(surname |variant of|old variant|used in |see |\(old\)|Japanese variant|archaic|abbr\. for)', re.I)
for line in gzip.open(src, 'rt', encoding='utf-8'):
    if line.startswith('#'): continue
    m = re.match(r'(\S+) (\S+) \[([^\]]+)\] /(.*)/', line)
    if not m: continue
    simp, py, defs = m.group(2), m.group(3), m.group(4).split('/')
    if len(simp) > 4 or not re.fullmatch(r'[一-鿿]+', simp): continue
    senses = [re.sub(r'\s*\(Tw\)|\s*CL:\S+|\s*\(bound form\)\s*', '', d).strip() for d in defs]
    senses = [s for s in senses if s and not bad.match(s) and not s.startswith('classifier') and 'variant of' not in s]
    if not senses: continue
    short = []
    for s in senses:
        s = s.split(';')[0].strip()
        if len(s) > 32: s = s[:30].rsplit(' ', 1)[0] + '…'
        if s and s not in short: short.append(s)
        if len(short) == 2 or len(', '.join(short)) > 28: break
    eng = ', '.join(short)
    proper = py[:1].isupper()
    py = re.sub(r'u:', 'v', py.lower()).replace(' ', '')  # e.g. nu:3 er2 -> nv3er2
    common = ''.join(x.replace('ü', 'v') for x in lazy_pinyin(simp, style=Style.TONE3, neutral_tone_with_five=True))
    score = (py != common, proper, len(defs) and bad.match(defs[0]) is not None)  # pypinyin's usual reading first, then not a name
    if simp not in entries or score < entries[simp][0]:
        entries[simp] = (score, py, eng, proper)
with open(out, 'w', encoding='utf-8') as f:
    f.write('# From CC-CEDICT (https://cc-cedict.org, CC BY-SA 4.0), trimmed: word, pinyin, short English, 1 if a name\n')
    for k in sorted(entries):
        _, py, eng, proper = entries[k]
        f.write('%s\t%s\t%s%s\n' % (k, py, eng.replace('\t', ' '), '\t1' if proper else ''))
print(len(entries), 'entries')
