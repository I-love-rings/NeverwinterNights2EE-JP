# 対訳チェックの直しを work/fixes.json にまとめる（build_tlk.py が最優先で使う）。
#   python tools/review_merge.py
# 入力：work/review/out/*.jsonl（担当の直し）、work/review/rejected.json（取り込まない番号）、
#       work/review/manual.json（手で書いた訳。担当の直しより優先）
# 同じ原文・同じ旧訳の単位には、同じ直しを当てる。
# 出力：work/fixes.json、work/review/merge_log.tsv（ジョブ・番号・種類・理由・旧訳・新訳）
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from review_terms import term_fix

W = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'work')


def load(p, default):
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else default


def main():
    en = {}; refs = {}
    for l in open(os.path.join(W, 'units.jsonl'), encoding='utf-8'):
        d = json.loads(l); en[d['u']] = d['en']; refs[d['u']] = d['refs']
    ja = {}
    for p in sorted(glob.glob(os.path.join(W, 'out_names', '*.jsonl'))) + sorted(glob.glob(os.path.join(W, 'out', 'c*.jsonl'))):
        for l in open(p, encoding='utf-8'):
            if l.strip():
                x = json.loads(l); ja[x['u']] = x['ja']
    same = {}
    for u, j in ja.items():
        same.setdefault((en.get(u), j), []).append(u)
    rej = {int(k) for k in load(os.path.join(W, 'review', 'rejected.json'), {}) if not str(k).startswith('_')}
    man = {int(k): v for k, v in load(os.path.join(W, 'review', 'manual.json'), {}).items() if not k.startswith('_')}
    fixes, log = {}, []
    for p in sorted(glob.glob(os.path.join(W, 'review', 'out', '*.jsonl'))):
        job = os.path.basename(p)[:-6]
        for l in open(p, encoding='utf-8'):
            if not l.strip():
                continue
            x = json.loads(l)
            u = x['u']
            if u in rej or u not in ja:
                continue
            # 担当は一括直しの前の訳を見ていることがある。用語の規則を当て直し、今の訳と同じなら捨てる
            new = term_fix(u, en.get(u, ''), refs.get(u), x['ja'])
            # 担当が CRLF を LF にしてしまうことがある。原文・今の訳が CRLF なら戻す
            if '\r\n' in (en.get(u, '') + ja[u]) and '\r' not in new:
                new = new.replace('\n', '\r\n')
            if new == ja[u]:
                continue
            for v in same.get((en.get(u), ja[u]), [u]):
                if v in rej:
                    continue
                fixes[v] = new
                log.append((job, v, x.get('type', ''), x.get('why', ''), ja[v], new))
    for u, v in man.items():
        fixes[u] = v
        log.append(('manual', u, '手修正', '', ja.get(u, ''), v))
    out = {'_': '対訳チェックの直し（tools/review_merge.py が作る。手で書き換えない）'}
    out.update({str(k): fixes[k] for k in sorted(fixes)})
    json.dump(out, open(os.path.join(W, 'fixes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    with open(os.path.join(W, 'review', 'merge_log.tsv'), 'w', encoding='utf-8') as f:
        for r in log:
            f.write('\t'.join(str(c).replace('\r', '\\r').replace('\n', '\\n').replace('\t', ' ') for c in r) + '\n')
    from collections import Counter
    print('直し', len(fixes), '単位', dict(Counter(r[2] for r in log)))


main()
