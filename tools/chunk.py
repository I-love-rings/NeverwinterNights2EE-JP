# 本文の翻訳単位を、会話ファイル順・分類順にまとめてチャンクに分ける。
#   work/chunks/cNNN.jsonl : 1 行 1 単位 {"u": 番号, "c": 文脈, "en": 原文}
#   work/chunks/cNNN.md    : そのチャンクに出る話者の口調と用語
# 使い方: python chunk.py [目標文字数]
import json, os, re, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, 'work')
T = os.path.join(ROOT, 'text')
TARGET = int(sys.argv[1]) if len(sys.argv) > 1 else 70000


def load_glossary():
    """英語 → (日本語, 備考) 。共通用語集、NWN2 用語集、名前単位の訳の順に読む（後のものは上書きしない）。"""
    g = {}

    def add(en, ja, note=''):
        en = en.strip()
        if len(en) < 3 or not ja.strip():
            return
        g.setdefault(en, (ja.strip(), note.strip()))

    shared = r'D:\日本語化パッチ\Neverwinter Nights シリーズ共通用語集.md'
    for line in open(shared, encoding='utf-8'):
        if not line.startswith('|') or line.startswith('|---') or '| 英語 |' in line:
            continue
        cols = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cols) < 3:
            continue
        en, ja = cols[0], cols[1]
        ens = [re.sub(r'\s*\(.*?\)', '', e).strip() for e in en.split(' / ')]
        jas = [re.sub(r'（.*?）', '', j).strip() for j in ja.split('／')]
        if len(ens) == len(jas):
            for e, j in zip(ens, jas):
                add(e, j, cols[3] if len(cols) > 3 else '')
        else:
            add(ens[0], ja, cols[3] if len(cols) > 3 else '')
    p = os.path.join(T, '用語集_NWN2.tsv')
    if os.path.exists(p):
        for i, line in enumerate(open(p, encoding='utf-8')):
            cols = line.rstrip('\n').split('\t')
            if i == 0 or len(cols) < 2:
                continue
            add(cols[0], cols[1], (cols[3] if len(cols) > 3 else ''))
    p = os.path.join(W, 'name_ja.json')       # 名前単位の訳（特技・呪文・品物・クリーチャー名など）
    if os.path.exists(p):
        for en, ja in json.load(open(p, encoding='utf-8')).items():
            add(en, ja)
    return g


def ctx_short(ctx):
    for c in ctx:
        m = re.match(r'NPC dlg=(\S+) spk=([^#\s]*)', c)
        if m:
            return 'dlg:' + m.group(1), 'N:' + (m.group(2) or '?')
        m = re.match(r'PC dlg=(\S+)', c)
        if m:
            return 'dlg:' + m.group(1), 'P'
    if not ctx:
        return 'none', ''
    c = ctx[0]
    if c.startswith('2DA '):
        tab = c.split()[1]
        return 'cat:2DA ' + tab.split('.')[0], '2DA:' + tab
    k = c.split()[0].split('/')[0]
    return 'cat:' + k, c.split(' ')[0]


def main():
    names = set(x['u'] for x in json.load(open(os.path.join(W, 'name_units.json'), encoding='utf-8')))
    prof = json.load(open(os.path.join(W, 'speaker_profiles.json'), encoding='utf-8'))
    sexes, spnames = {}, {}
    for line in open(os.path.join(W, 'speakers.tsv'), encoding='utf-8'):
        cols = line.rstrip('\n').split('\t')
        if len(cols) >= 4 and cols[1] != '?':
            spnames.setdefault(cols[1], cols[2])
            if cols[3] in ('0', '1'):
                sexes.setdefault(cols[1], '男' if cols[3] == '0' else '女')
    groups = collections.defaultdict(list)
    for line in open(os.path.join(W, 'units.jsonl'), encoding='utf-8'):
        d = json.loads(line)
        if d['u'] in names:
            continue
        g, c = ctx_short(d['ctx'])
        key = min(int(r[2:]) + (0 if r[0] == 'd' else 0x01000000 if r[0] == 'w' else 0) for r in d['refs'])
        groups[g].append((key, d['u'], c, d['en']))

    def gorder(g):
        kind = 0 if g.startswith('dlg:') else 1 if g.startswith('cat:') else 2
        return (kind, g)

    gloss = load_glossary()
    gl_keys = sorted(gloss, key=len, reverse=True)
    gl_re = re.compile(r'(?<![A-Za-z])(' + '|'.join(re.escape(k) for k in gl_keys) + r')(?![A-Za-z])') if gl_keys else None
    odir = os.path.join(W, 'chunks')
    os.makedirs(odir, exist_ok=True)
    chunks, cur, size = [], [], 0
    for g in sorted(groups, key=gorder):
        items = sorted(groups[g])
        for it in items:
            if size >= TARGET and (cur and cur[-1][0] != g or size >= TARGET * 1.3):
                chunks.append(cur); cur, size = [], 0
            cur.append((g,) + it)
            size += len(it[3])
    if cur:
        chunks.append(cur)
    index = []
    for n, ch in enumerate(chunks):
        name = 'c%03d' % n
        with open(os.path.join(odir, name + '.jsonl'), 'w', encoding='utf-8') as fp:
            last = None
            for g, key, u, c, en in ch:
                o = {'u': u, 'c': c, 'en': en}
                if g != last:
                    o['grp'] = g
                    last = g
                fp.write(json.dumps(o, ensure_ascii=False) + '\n')
        # 見出し：話者と用語
        tags = collections.Counter()
        dlgs = []
        for g, key, u, c, en in ch:
            if g.startswith('dlg:') and g not in dlgs:
                dlgs.append(g)
            if c.startswith('N:'):
                tags[(c[2:], g[4:])] += 1
        lines = ['# %s（%d 単位、%d 字）' % (name, len(ch), sum(len(x[4]) for x in ch)), '']
        if dlgs:
            lines += ['## 話者', '話者タグ「?」は会話ファイルの持ち主の台詞です（下の「持ち主」を参照）。', '']
            done = set()
            for (t, dlg), cnt in tags.most_common():
                pt = t if t in prof else None
                if t == '?':
                    continue
                if pt and pt not in done:
                    p = prof[pt]
                    if p.get('same_as') and p['same_as'] in prof:
                        p = dict(prof[p['same_as']], **{k: v for k, v in p.items() if v})
                    lines.append('- `%s` %s（%s）一人称「%s」、主人公へ「%s」。%s 例：%s%s' % (
                        t, p.get('name_en', ''), p.get('gender', '?'), p.get('first_person', ''), p.get('second_person', ''),
                        p.get('style', ''), p.get('example_ja', ''), ('　※' + p['note']) if p.get('note') else ''))
                    done.add(pt)
                elif not pt and t not in done:
                    pat = next((x for x in prof.get('_patterns', []) if re.search(r'(^|_)(?:' + x['match'] + r')(_|\d|$)', t.lower())), None)
                    if pat:
                        sx = sexes.get(t, '')
                        lines.append('- `%s` %s 端役%s 一人称「%s」、%s' % (t, spnames.get(t, ''), ('（' + sx + '）') if sx else '', pat.get('first_person', ''), pat.get('style', '')))
                    else:
                        sx = sexes.get(t, '')
                        lines.append('- `%s` %s 人物表になし。%s原文から口調を判断（一人称「私」、中立の常体が既定）' % (t, spnames.get(t, ''), ('性別は' + sx + '。') if sx else ''))
                    done.add(t)
            unk = prof.get('_unknown', {})
            owners = [d[4:] for d in dlgs if any(x[3] == 'N:?' and x[0] == d for x in ch)]
            if owners:
                lines += ['', '持ち主（話者「?」）：' + unk.get('rule', ''), '会話ファイル：' + '、'.join(owners[:60])]
                for k, v in unk.get('special', {}).items():
                    if any(k.split('*')[0].split(' ')[0] in o for o in owners):
                        lines.append('- %s：%s' % (k, v))
        text = '\n'.join(x[4] for x in ch)
        if gl_re:
            used = collections.Counter(m.group(1) for m in gl_re.finditer(text))
            if used:
                lines += ['', '## 用語（このチャンクに出るもの。必ずこの訳に合わせる）', '']
                for en in sorted(used, key=lambda k: (-used[k], k))[:400]:
                    ja, note = gloss[en]
                    lines.append('- %s → %s%s' % (en, ja, ('（' + note[:60] + '）') if note else ''))
        open(os.path.join(odir, name + '.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
        index.append({'chunk': name, 'units': len(ch), 'chars': sum(len(x[4]) for x in ch), 'groups': len(set(x[0] for x in ch))})
    json.dump(index, open(os.path.join(odir, 'index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(len(chunks), 'chunks', sum(x['units'] for x in index), 'units', sum(x['chars'] for x in index), 'chars')


main()
