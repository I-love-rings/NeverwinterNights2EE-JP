# モジュール・キャンペーンに直接埋め込まれた（TLK を使わない）表示文字列の一覧を作る。
# 出力 work/embedded_units.jsonl : {"k": 通し番号, "target": gff.tsv の対象, "res": リソース名, "path": フィールド, "en": 原文}
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, 'work')

# 置換する公式モジュール（ほかは英語のまま。理由は README とレビュー結果に書く）
MODULES = {'0100_uninvitedguests.mod', 't_x2.mod', 'westgate_ar1500.mod', 'westgate_ar1600.mod',
           'westgate_ar1700.mod', 'westgate_ar1800.mod'}


def visible(text):
    return bool(re.sub(r'\{[^}]*\}', '', text).strip())


def main():
    out = []
    seen = set()
    for fn in ('survey_campaigns.tsv', 'survey_modules.tsv'):
        for line in open(os.path.join(W, fn), encoding='utf-8'):
            cont, res, path, strref, sid, text = line.rstrip('\n').split('\t')[:6]
            text = text.replace('\\r', '\r').replace('\\n', '\n')
            if not visible(text) or 'PlacedFXList' in path:
                continue
            if res == 'campaign.cam':
                target = 'campaigns\\%s\\campaign.cam' % cont
                res = ''
            elif cont in MODULES:
                if cont != '0100_uninvitedguests.mod':
                    if 'Mod_Name' in path or 'GroupCollection' in path or ('EnvironmentList' in path and path.endswith('LocName')):
                        continue
                target = 'modules\\' + cont
            else:
                continue
            key = (target, res.lower(), path)
            if key in seen:
                continue
            seen.add(key)
            out.append({'k': len(out), 'target': target, 'res': res.lower(), 'path': path, 'strref': int(strref), 'en': text})
    # 作成済みキャラクター（localvault の .bic）の紹介文。名前は英語のまま残す
    import sys, glob
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gff
    G = r'C:\Program Files (x86)\Steam\steamapps\common\NWN2 Enhanced Edition'
    for p in sorted(glob.glob(os.path.join(G, 'localvault', '*.bic'))):
        t, v, root = gff.read(open(p, 'rb').read())
        for path, fl in gff.walk(root):
            if fl[1] != 12 or path in ('/FirstName', '/LastName'):
                continue
            subs = dict(fl[2].subs)
            if 0 in subs and visible(subs[0].decode('utf-8', 'replace')):
                out.append({'k': len(out), 'target': 'localvault\\' + os.path.basename(p).lower(), 'res': '', 'path': path,
                            'strref': fl[2].strref, 'en': subs[0].decode('utf-8', 'replace')})
    with open(os.path.join(W, 'embedded_units.jsonl'), 'w', encoding='utf-8') as fp:
        for o in out:
            fp.write(json.dumps(o, ensure_ascii=False) + '\n')
    print(len(out), 'entries,', len(set(o['en'] for o in out)), 'unique texts')


main()
