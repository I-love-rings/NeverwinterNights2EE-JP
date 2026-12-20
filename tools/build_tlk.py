# 訳を英語の TLK に差し込んで、日本語の TLK を作る。
#   入力: work/units.jsonl（原文と参照先）、work/out/*.jsonl（本文の訳）、work/out_names/*.jsonl（名前の訳）、
#         work/fixes.json（手直し。あれば最優先）、work/keep_english.json（英語のまま残す参照先）
#   出力: build/nwn2jp/tlk.tsv（対象<TAB>行番号<TAB>訳。DLL が実行時にユーザーの英語の TLK に当てる。
#         配布物に原作の文章を入れないため、TLK そのものは配らない）
#         work/tlk_check/（確認用に作った TLK。配布しない）、work/build_tlk_report.txt（訳のない単位など）
import glob, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tlk import read_tlk, write_tlk

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, 'work')
G = r'C:\Program Files (x86)\Steam\steamapps\common\NWN2 Enhanced Edition'
SRCS = [
    ('d', G + r'\localization\english\dialog.tlk', 'dialog.tlk', r'lang\dialog.tlk'),
    ('e', G + r'\localization\english\dialogee.tlk', 'dialogee.tlk', r'lang\dialogee.tlk'),
    ('w', G + r'\tlk\westgate.tlk', r'tlk\westgate.tlk', r'lang\tlk\westgate.tlk'),
]


def esc(t):
    return t.replace('\\', '\\\\').replace('\t', '\\t').replace('\r', '\\r').replace('\n', '\\n')


def load_jsonl(pattern):
    out = {}
    for p in sorted(glob.glob(pattern)):
        for line in open(p, encoding='utf-8'):
            line = line.strip()
            if line:
                d = json.loads(line)
                if d.get('ja'):
                    out[d['u']] = d['ja']
    return out


def main(outdir=None):
    outdir = outdir or os.path.join(W, 'tlk_check')
    tr = load_jsonl(os.path.join(W, 'out_names', '*.jsonl'))
    # 途中版：訳出中のチャンクは NWN2JP_EXCLUDE=c134,c137 のように外す（形式チェック前の下書きを入れない）
    ex = {c.strip() for c in os.environ.get('NWN2JP_EXCLUDE', '').split(',') if c.strip()}
    for p in sorted(glob.glob(os.path.join(W, 'out', 'c*.jsonl'))):
        if os.path.basename(p).split('_')[0] not in ex:
            tr.update(load_jsonl(p))
    fixes = {}
    p = os.path.join(W, 'fixes.json')
    if os.path.exists(p):
        fixes = {int(k): v for k, v in json.load(open(p, encoding='utf-8')).items() if not k.startswith('_')}
    tr.update(fixes)
    keep = {k for k in json.load(open(os.path.join(W, 'keep_english.json'), encoding='utf-8')) if not k.startswith('_')}
    refmap = {}
    missing = []
    total = 0
    for line in open(os.path.join(W, 'units.jsonl'), encoding='utf-8'):
        d = json.loads(line)
        total += 1
        ja = tr.get(d['u'])
        if ja is None:
            missing.append(d['u'])
            continue
        for r in d['refs']:
            if r not in keep:
                refmap[r] = ja
    os.makedirs(os.path.join(outdir, 'tlk'), exist_ok=True)
    rep = []
    tsv = ['# TLK の行の差し替え（tools/build_tlk.py で生成）。対象<TAB>行番号<TAB>訳']
    for key, src, dst, target in SRCS:
        lang, ents = read_tlk(src)
        n = 0
        for i, e in enumerate(ents):
            ja = refmap.get('%s:%d' % (key, i))
            if ja is not None:
                e['raw'] = ja.encode('utf-8')
                tsv.append('%s\t%d\t%s' % (target, i, esc(ja)))
                n += 1
        write_tlk(os.path.join(outdir, dst), lang, ents)
        rep.append('%s: %d / %d エントリを差し替え' % (dst, n, len(ents)))
    tp = os.path.join(ROOT, 'build', 'nwn2jp', 'tlk.tsv')
    open(tp, 'w', encoding='utf-8', newline='\n').write('\n'.join(tsv) + '\n')
    rep.append('tlk.tsv: %d 行、%d バイト' % (len(tsv) - 1, os.path.getsize(tp)))
    rep.append('訳のない単位: %d / %d' % (len(missing), total))
    rep.append('先頭 50 件: %s' % missing[:50])
    open(os.path.join(W, 'build_tlk_report.txt'), 'w', encoding='utf-8').write('\n'.join(rep) + '\n')
    print('\n'.join(rep[:5]))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else None)
