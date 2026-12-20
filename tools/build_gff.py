# 埋め込み文字列の訳（work/out_emb/e00_p*.jsonl）から、DLL の差し替え規則 build/nwn2jp/gff.tsv を作る。
#   対象<TAB>リソース<TAB>フィールド<TAB>訳文（フィールドと訳文は \\ \t \n \r をエスケープ）
# work/fixes_emb.json（{"英語": "訳"}）があれば最優先で使う。
# 仲間の使い魔の名前（FamiliarName。TLK を使わない CExoString）は、ゲームの data\templates*.zip の元データを調べて規則を足す。
import glob, json, os, zipfile

import gff

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, 'work')
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\NWN2 Enhanced Edition'
# 使い魔を呼べる仲間（Safiya・Qara・Sand）の使い魔の名前。Kaji は会話の訳（カジ）に合わせる
FAMILIAR = {'Kaji': 'カジ', 'Tamin': 'タミン', 'Jaral': 'ジャラル'}


def familiar_rows():
    rows = []
    for zn in ('templates.zip', 'templates_x1.zip', 'templates_x2.zip'):
        z = zipfile.ZipFile(os.path.join(GAME, 'data', zn))
        for n in z.namelist():
            if not n.lower().endswith('.utc'):
                continue
            d = z.read(n)
            if b'FamiliarName' not in d:
                continue
            v = gff.read(d)[2].get('FamiliarName')
            v = v.decode('utf-8') if isinstance(v, bytes) else v
            if v in FAMILIAR:
                rows.append('\t'.join(('data\\' + zn, n.lower(), '/FamiliarName', FAMILIAR[v])))
    return rows


def esc(s):
    return s.replace('\\', '\\\\').replace('\t', '\\t').replace('\n', '\\n').replace('\r', '\\r')


def main():
    units = [json.loads(l) for l in open(os.path.join(W, 'chunks_emb', 'e00.jsonl'), encoding='utf-8')]
    tr = {}
    for p in sorted(glob.glob(os.path.join(W, 'out_emb', 'e00_p*.jsonl'))):
        for line in open(p, encoding='utf-8'):
            if line.strip():
                d = json.loads(line)
                tr[d['u']] = d['ja']
    en2ja = {u['en']: tr[u['u']] for u in units if tr.get(u['u'])}
    fx = os.path.join(W, 'fixes_emb.json')
    if os.path.exists(fx):
        en2ja.update(json.load(open(fx, encoding='utf-8')))
    rows, miss = [], set()
    for line in open(os.path.join(W, 'embedded_units.jsonl'), encoding='utf-8'):
        d = json.loads(line)
        ja = en2ja.get(d['en'])
        if ja is None:
            miss.add(d['en'][:40])
            continue
        if ja == d['en']:
            continue
        rows.append('\t'.join((d['target'], d['res'], esc(d['path']), esc(ja))))
    fam = familiar_rows()
    print(len(fam), 'familiar rules')
    rows += fam
    out = os.path.join(ROOT, 'build', 'nwn2jp', 'gff.tsv')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w', encoding='utf-8', newline='\n') as fp:
        fp.write('# 埋め込み文字列の差し替え規則（tools/build_gff.py で生成）\n')
        fp.write('\n'.join(rows) + '\n')
    print(len(rows), 'rules,', len(miss), 'untranslated')
    for m in sorted(miss)[:10]:
        print('  未訳:', m)


if __name__ == '__main__':
    main()
