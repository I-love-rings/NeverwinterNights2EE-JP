# 翻訳エージェントが書き出した新しい用語（work/out/c*_terms.tsv）を集め、
# 同じ英語に違う訳が付いたもの・用語集と違うものを work/terms_conflicts.txt に書き出す。
import collections, glob, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, 'work')


def norm(en):
    return re.sub(r'^(the|a|an)\s+', '', en.strip(), flags=re.I).lower()


gl = {}
for line in open(os.path.join(ROOT, 'text', '用語集_NWN2.tsv'), encoding='utf-8'):
    c = line.rstrip('\n').split('\t')
    if len(c) >= 2 and c[0] and not c[0].startswith('#'):
        gl.setdefault(norm(c[0]), c[1])

terms = collections.defaultdict(lambda: collections.defaultdict(list))
for p in sorted(glob.glob(os.path.join(W, 'out', 'c*_terms.tsv'))):
    ch = os.path.basename(p)[:4]
    for line in open(p, encoding='utf-8-sig'):
        c = line.rstrip('\n').split('\t')
        if len(c) < 2 or not c[0].strip() or c[0].startswith('#') or c[0] in ('英語', 'en'):
            continue
        terms[norm(c[0])][c[1].strip()].append(ch)

out = []
for en in sorted(terms):
    v = terms[en]
    g = gl.get(en)
    if len(v) > 1 or (g and any(k != g for k in v)):
        out.append('%s\t用語集=%s\t%s' % (en, g or '-', '  '.join('%s[%s]' % (k, ','.join(chs)) for k, chs in v.items())))
open(os.path.join(W, 'terms_conflicts.txt'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print('用語', len(terms), '食い違い', len(out))
