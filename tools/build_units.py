# 翻訳単位（英文の重複を除いたもの）を作る
# 出力: work/units.jsonl  {"u": 単位番号, "en": 英文, "refs": ["d:123","w:45",...], "ctx": [...]}
import sys, os, json, re, collections
sys.path.insert(0, os.path.dirname(__file__))
from tlk import read_tlk

G = sys.argv[1]
W = os.path.join(os.path.dirname(__file__), '..', 'work')

ctx = json.load(open(os.path.join(W, 'context.json'), encoding='utf-8'))['ctx']
ctx2 = json.load(open(os.path.join(W, 'ctx_2da.json'), encoding='utf-8'))

srcs = [
    ('d', G + '/localization/english/dialog.tlk', 0),
    ('e', G + '/localization/english/dialogee.tlk', 0),
    ('w', G + '/tlk/westgate.tlk', 0x01000000),
]
units = collections.OrderedDict()   # en -> unit
order = []
for key, path, base in srcs:
    _, ents = read_tlk(path)
    for i, e in enumerate(ents):
        raw = e['raw']
        if not raw.strip():
            continue
        en = raw.decode('utf-8', 'replace')
        # 中身が {…} の注記だけの行は画面に出ないので訳さない
        if re.fullmatch(r'\s*(\{[^{}]*\}\s*)+', en):
            continue
        u = units.get(en)
        if u is None:
            u = {'en': en, 'refs': [], 'ctx': []}
            units[en] = u
        u['refs'].append('%s:%d' % (key, i))
        ref = base + i
        if key == 'e':
            ref = i
        for t in ctx.get(str(ref), []) + ctx2.get(str(ref), []):
            if t not in u['ctx'] and len(u['ctx']) < 4:
                u['ctx'].append(t)

out = open(os.path.join(W, 'units.jsonl'), 'w', encoding='utf-8', newline='\n')
n = 0
chars = 0
for i, (en, u) in enumerate(units.items()):
    u = dict(u=i, **u)
    out.write(json.dumps(u, ensure_ascii=False) + '\n')
    n += 1
    chars += len(en)
print('units', n, 'chars', chars)
