# ツールセットの訳（work/out_ts/t00_p*.jsonl）を、アセンブリ・リソース・キーごとの表 work/ts_build.tsv にする。
#   assembly<TAB>resource<TAB>key<TAB>訳（\t \n \r \\ をエスケープ）
import glob, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ts_units import un, selected, W


def esc(s):
    return s.replace('\\', '\\\\').replace('\t', '\\t').replace('\n', '\\n').replace('\r', '\\r')


def main():
    en2u = {}
    for line in open(os.path.join(W, 'ts_units.jsonl'), encoding='utf-8'):
        d = json.loads(line)
        en2u[d['en']] = d['u']
    tr = {}
    for p in sorted(glob.glob(os.path.join(W, 'out_ts', 't00_p*.jsonl'))):
        for line in open(p, encoding='utf-8'):
            if line.strip():
                d = json.loads(line)
                if d.get('ja'):
                    tr[d['u']] = d['ja']
    n = miss = 0
    with open(os.path.join(W, 'ts_build.tsv'), 'w', encoding='utf-8', newline='\n') as fp:
        for line in open(os.path.join(W, 'ts_strings.tsv'), encoding='utf-8'):
            asm, res, k, v = line.rstrip('\n').split('\t')
            k2, v2 = un(k), un(v)
            if not selected(res, k2, v2):
                continue
            ja = tr.get(en2u.get(v2))
            if ja is None:
                miss += 1
                continue
            if ja == v2:
                continue
            fp.write('\t'.join((asm, res, k, esc(ja))) + '\n')
            n += 1
    print(n, 'entries', miss, 'missing')


main()
