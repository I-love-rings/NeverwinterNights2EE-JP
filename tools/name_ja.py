# 名前単位の訳（work/out_names）から、本文の翻訳で用語として示す対応表 work/name_ja.json を作る。
# 固有名詞・ルール用語になりやすい分類だけを入れる（配置物の内部名・サウンドセット・ロード画面などは入れない）。
import glob, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, 'work')
KEEP = ('feat', 'spells', 'ITEM_NAME', 'CREATURE_NAME', 'CREATURE_LASTNAME', 'JOURNAL_QUEST_TITLE', 'ARE/Name', 'classes',
        'nwn2_deities', 'baseitems', 'domains', 'racialsubtypes', 'WMP/Points', 'GIT/Creature', 'UTM/LocName',
        'GIT/StoreList', 'poison', 'racialtypes', 'skills', 'cls_feat', 'GIT/Door', 'UTP/LocName', 'GIT/Placeable')


def main():
    src = {}
    for p in glob.glob(os.path.join(W, 'chunks_names', 'n*.jsonl')):
        for line in open(p, encoding='utf-8'):
            d = json.loads(line)
            src[d['u']] = d
    out = {}
    for p in sorted(glob.glob(os.path.join(W, 'out_names', 'n*_p*.jsonl'))):
        for line in open(p, encoding='utf-8'):
            if not line.strip():
                continue
            d = json.loads(line)
            s = src.get(d['u'])
            if not s:
                continue
            en, ja = s['en'].strip(), (d.get('ja') or '').strip()
            if not ja or ja == en or len(en) < 4 or not re.search('[A-Z]', en) or re.search(r'[{}|\n<]', en):
                continue
            if re.search(r'\d$', en) or not any(s['c'].startswith(k) for k in KEEP):
                continue
            out[en] = ja
    json.dump(out, open(os.path.join(W, 'name_ja.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
    print(len(out), 'entries')


if __name__ == '__main__':
    main()
