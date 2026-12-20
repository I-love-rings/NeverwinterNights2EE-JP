# ツールセットのリソース文字列（work/ts_strings.tsv）から、訳す対象を選んで work/ts_units.jsonl を作る。
#   {"u": 番号, "c": 文脈（リソース名:キー、3 件まで）, "en": 原文}
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, 'work')

SKIP_SUF = {'Name', 'Type', 'Parent', 'ZOrder', 'AccessibleName', 'AccessibleDescription', 'Font', 'Size', 'Location',
            'Anchor', 'Dock', 'ImeMode', 'RightToLeft', 'Margin', 'Padding', 'TabIndex', 'Icon', 'Image'}
KEEP_SUF = {'Text', 'ToolTipText', 'HeaderText', 'ToolTip', 'Title', 'CaptionTitle', 'SubTitle', 'Filter', 'HelpString',
            'Caption', 'Description'}


def un(s):
    return re.sub(r'\\([tnr\\])', lambda m: {'t': '\t', 'n': '\n', 'r': '\r', '\\': '\\'}[m.group(1)], s)


def selected(res, k, v):
    if k.startswith('>>'):
        return False
    suf = k.rsplit('.', 1)[-1] if '.' in k else ''
    if suf in SKIP_SUF:
        return False
    if not re.search('[A-Za-z]{2,}', v):
        return False
    if suf and suf not in KEEP_SUF and not re.match(r'Items\d*$', suf) and not suf.startswith('Button'):
        return False
    # QWhale エディタの構文スタイル名などは設定に保存される名前なので訳さない
    if res == 'QWhale.Common.Consts.resources' and k.endswith('Name'):
        return False
    # 識別子らしいもの（空白なしの CamelCase・末尾数字のコントロール名・アンダースコア入り）
    if ' ' not in v and re.fullmatch(r'[a-z]+[A-Z0-9][A-Za-z0-9]*|[A-Za-z]+\d+|[A-Za-z_]+_[A-Za-z0-9_]+', v):
        return False
    return True


def main():
    units = {}
    for line in open(os.path.join(W, 'ts_strings.tsv'), encoding='utf-8'):
        asm, res, k, v = line.rstrip('\n').split('\t')
        k, v = un(k), un(v)
        if not selected(res, k, v):
            continue
        u = units.setdefault(v, {'en': v, 'ctx': []})
        if len(u['ctx']) < 3:
            u['ctx'].append('%s:%s' % (res.replace('.resources', '').split('.')[-1], k[:60]))
    with open(os.path.join(W, 'ts_units.jsonl'), 'w', encoding='utf-8') as fp:
        for i, u in enumerate(units.values()):
            fp.write(json.dumps({'u': i, 'c': ' | '.join(u['ctx']), 'en': u['en']}, ensure_ascii=False) + '\n')
    print(len(units), 'units', sum(len(u['en']) for u in units.values()), 'chars')


if __name__ == '__main__':
    main()
