# 対訳チェックの返事（work/review/out/<job>.jsonl）を調べる。
#   python tools/review_check.py c050        … 1 ジョブ
#   python tools/review_check.py             … 全部
# 1 行 1 件 {"u": 番号, "type": 種類, "why": 理由, "ja": 直した全文}。
# 調べること：JSON、番号がそのジョブにあるか、type、形式チェック（check.py と同じ）で新しい問題が増えていないか。
import glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from check import check_pair

W = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'work')
TYPES = {'意味', '抜け', '付け足し', '口調', '話者', '用語', '部品', '表記'}


def job_units(job):
    t = open(os.path.join(W, 'review', 'jobs', job + '.md'), encoding='utf-8').read()
    return {int(m.group(1)) for m in re.finditer(r'^@(\d+) ', t, re.M)}


def cur_ja():
    d = {}
    for p in sorted(glob.glob(os.path.join(W, 'out_names', '*.jsonl'))) + sorted(glob.glob(os.path.join(W, 'out', 'c*.jsonl'))):
        for l in open(p, encoding='utf-8'):
            if l.strip():
                x = json.loads(l)
                d[x['u']] = x['ja']
    return d


def check_job(job, en, ja):
    p = os.path.join(W, 'review', 'out', job + '.jsonl')
    if not os.path.exists(p):
        return None
    ok = job_units(job)
    probs, n = [], 0
    for i, l in enumerate(open(p, encoding='utf-8')):
        if not l.strip():
            continue
        try:
            x = json.loads(l)
        except Exception as e:
            probs.append('%d 行目 JSON エラー %s' % (i + 1, e)); continue
        n += 1
        u = x.get('u')
        if u not in ok:
            probs.append('u=%s このジョブにない番号' % u); continue
        if x.get('type') not in TYPES:
            probs.append('u=%s type が決まりにない: %s' % (u, x.get('type')))
        if not x.get('why'):
            probs.append('u=%s why がない' % u)
        new = x.get('ja') or ''
        if new == ja.get(u):
            probs.append('u=%s 今の訳と同じ（直していない）' % u)
        before = set(check_pair(en[u], ja.get(u)))
        after = [e for e in check_pair(en[u], new) if e not in before]
        if after:
            probs.append('u=%s 形式: %s' % (u, ' / '.join(after)))
        if new != new.strip() and ja.get(u, '') == ja.get(u, '').strip():
            probs.append('u=%s 先頭か末尾に空白' % u)
    return n, probs


def main():
    en = {}
    for l in open(os.path.join(W, 'units.jsonl'), encoding='utf-8'):
        d = json.loads(l); en[d['u']] = d['en']
    ja = cur_ja()
    jobs = sys.argv[1:] or sorted(os.path.basename(p)[:-6] for p in glob.glob(os.path.join(W, 'review', 'out', '*.jsonl')))
    tot = 0
    for j in jobs:
        r = check_job(j, en, ja)
        if r is None:
            print(j, '返事なし'); continue
        n, probs = r
        tot += len(probs)
        print('%s 直し %d 件 問題 %d' % (j, n, len(probs)))
        for x in probs[:40]:
            print('  ' + x)
    print('問題 合計', tot)


if __name__ == '__main__':
    main()
