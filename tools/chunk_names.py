# 名前単位（特技・呪文・品物・クリーチャー・配置物・地域・クエスト名など）を分類ごとにまとめてチャンクにする。
#   work/chunks_names/nNN.jsonl : {"u": 番号, "c": 文脈, "en": 原文}
import json, os, re, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, 'work')
PER = 2000


def cat(ctx):
    if not ctx:
        return 'none', ''
    c = ctx[0]
    if c.startswith('2DA '):
        tab = c.split()[1]
        return '2DA ' + tab.split('.')[0], c[4:60]
    return c.split()[0], ' / '.join(x[:50] for x in ctx[:2])


def main():
    d = json.load(open(os.path.join(W, 'name_units.json'), encoding='utf-8'))
    groups = collections.defaultdict(list)
    for x in d:
        g, c = cat(x['ctx'])
        groups[g].append({'u': x['u'], 'c': c, 'en': x['en']})
    order = sorted(groups, key=lambda g: (0 if g.startswith('2DA') else 1, g))
    odir = os.path.join(W, 'chunks_names')
    os.makedirs(odir, exist_ok=True)
    chunks, cur = [], []
    for g in order:
        for it in sorted(groups[g], key=lambda i: (i['en'].lower(), i['u'])):
            if len(cur) >= PER:
                chunks.append(cur); cur = []
            cur.append(it)
    if cur:
        chunks.append(cur)
    for i, ch in enumerate(chunks):
        with open(os.path.join(odir, 'n%02d.jsonl' % i), 'w', encoding='utf-8') as fp:
            for it in ch:
                fp.write(json.dumps(it, ensure_ascii=False) + '\n')
    print(len(chunks), 'chunks', [len(c) for c in chunks])


main()
