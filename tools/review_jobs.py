# 対訳チェックのジョブを作る。
#   python tools/review_jobs.py
# 出力：work/review/jobs/cNNN.md（本文）、work/review/jobs/nNNa.md・nNNb.md（名前。1000 単位ずつ）
# 各単位は「@番号 〔文脈〕」と EN / JA。用語集の語が原文にあるのに訳にないとき「注意:」行を付ける。
# 同じ原文・同じ訳の単位はジョブの中で 1 回だけ載せる（取り込み時に同じ原文・同じ訳の全単位に当てる）。
import json, glob, os, re

B = os.path.join(os.path.dirname(__file__), '..')
W = os.path.join(B, 'work')
OUT = os.path.join(W, 'review', 'jobs')
STOP = {'Lord', 'Lady', 'Gate', 'Will', 'Heal', 'Wizard', 'Druid', 'Ranger', 'Dragon', 'Elemental', 'Story Step',
        'Fighter', 'Rogue', 'Cleric', 'Paladin', 'Monk', 'Bard', 'Sorcerer', 'Barbarian', 'Warlock', 'Master', 'Sir',
        'Madam', 'Captain', 'Knight', 'Elf', 'Dwarf', 'Human', 'Gnome', 'Halfling', 'Orc', 'Spirit', 'Shadow', 'Undead'}
NOTE = re.compile(r'\{[^{}]*\}|^\|[^|]*\||\|\s*SCRIPTER:[^|]*\|')
KANA = re.compile(r'[ァ-ヶー]')


def load_out(pat):
    d = {}
    for p in sorted(glob.glob(pat)):
        for l in open(p, encoding='utf-8'):
            if l.strip():
                x = json.loads(l)
                d[x['u']] = x['ja']
    return d


def strip_paren(s):
    return re.sub(r'（[^）]*）|\([^)]*\)', '', s).strip()


def glossary():
    """(英語, [訳の形...]) の一覧。カタカナを含む訳か、2 語以上の大文字始まりの英語に絞る。"""
    g = []
    for l in open(os.path.join(B, 'text', '用語集_NWN2.tsv'), encoding='utf-8'):
        f = l.rstrip('\n').split('\t')
        if len(f) < 2 or f[0] == 'en':
            continue
        g.append((f[0], f[1]))
    for l in open(os.path.join(B, '..', 'Neverwinter Nights シリーズ共通用語集.md'), encoding='utf-8'):
        if not l.startswith('|'):
            continue
        f = [x.strip() for x in l.strip().strip('|').split('|')]
        if len(f) < 2 or f[0] in ('英語', 'en', '') or set(f[0]) <= set('-: '):
            continue
        for e in f[0].split(' / '):
            g.append((e.strip(), f[1]))
    # 手順書の「決まった名前」
    t = open(os.path.join(B, 'text', '翻訳手順_本文.md'), encoding='utf-8').read()
    m = re.search(r'決まった名前[^：]*：(.*)', t)
    if m:
        for part in re.split(r'、|。', m.group(1)):
            mm = re.match(r'\s*([A-Za-z][A-Za-z\' \-]+?)(?:（[^）]*）)?＝([^（、。]+)', part)
            if mm:
                g.append((mm.group(1).strip(), mm.group(2).strip()))
    res = {}
    for e, j in g:
        e = strip_paren(e)
        if not e or len(e) < 4:
            continue
        words = e.split()
        if not e[:1].isupper() or e in STOP:
            continue
        if not (KANA.search(j) or (len(words) >= 2 and all(w[:1].isupper() for w in words if w.isalpha()))):
            continue
        forms = [strip_paren(x) for x in re.split(r'／|/|、', j) if strip_paren(x)]
        if forms:
            res.setdefault(e, set()).update(forms)
    return res


def main():
    os.makedirs(OUT, exist_ok=True)
    units = {}
    for l in open(os.path.join(W, 'units.jsonl'), encoding='utf-8'):
        d = json.loads(l)
        units[d['u']] = d
    ja_body = load_out(os.path.join(W, 'out', 'c*.jsonl'))
    ja_name = load_out(os.path.join(W, 'out_names', '*.jsonl'))
    g = glossary()
    keys = sorted(g, key=len, reverse=True)
    rx = re.compile(r'(?<![A-Za-z])(' + '|'.join(re.escape(k) for k in keys) + r')(?![A-Za-z])')
    norm = lambda s: s.replace('・', '').replace(' ', '')

    def notes(en, ja):
        n = []
        seen = set()
        for m in rx.finditer(NOTE.sub(' ', en)):
            k = m.group(1)
            if k in seen:
                continue
            seen.add(k)
            if not any(norm(f) in norm(ja) for f in g[k]):
                n.append('用語集「%s＝%s」が訳にない' % (k, '／'.join(sorted(g[k]))))
        if re.search(r'half-brother', en):
            n.append('half-brother は「異母」「異父」「腹違い」を使わず中立に（手順書）')
        if re.search(r'\bStun(ned)?\b', en) and '朦朧' in ja and re.search(r'\bDaze', en) is None:
            n.append('状態の Stunned は「気絶」、Dazed が「朦朧」（共通用語集）。台詞の比喩なら無視')
        if re.search(r'\bDazed?\b', en) and re.search(r'放心|呆然|幻惑', ja):
            n.append('状態の Dazed は「朦朧」（共通用語集）。台詞の比喩なら無視')
        if ja == en:
            n.append('原文のまま（識別子なら正しい）')
        return n[:6]

    def write(name, title, header, seq, ja):
        lines = ['# %s 対訳チェック' % title, '']
        if header:
            lines += [header.rstrip(), '']
        lines += ['## 本文', '']
        seen = set()
        n = 0
        for x in seq:
            if x.get('grp'):
                lines += ['', '### ' + x['grp'], '']
            u = x['u']
            en = units[u]['en'] if u in units else x['en']
            j = ja.get(u)
            if j is None:
                continue
            if (en, j) in seen:
                continue
            seen.add((en, j))
            if j == en and not re.search(r'[a-z]{3,} [a-z]{3,}', en):
                continue  # 識別子・数字など英語のまま残したもの
            n += 1
            lines.append('@%d 〔%s〕' % (u, x.get('c', '')))
            lines.append('EN: ' + en.replace('\n', '\\n'))
            lines.append('JA: ' + j.replace('\n', '\\n'))
            for t in notes(en, j):
                lines.append('注意: ' + t)
            lines.append('')
        open(os.path.join(OUT, name + '.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))
        return n

    total = 0
    for p in sorted(glob.glob(os.path.join(W, 'chunks', 'c*.jsonl'))):
        c = os.path.basename(p)[:4]
        seq = [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
        md = open(os.path.join(W, 'chunks', c + '.md'), encoding='utf-8').read()
        header = md[md.find('## 話者'):] if '## 話者' in md else ''
        header = header.replace('## 用語（このチャンクに出るもの。必ずこの訳に合わせる）',
                                '## 用語（チャンク作成時のもの。手順書の「決まった名前」と食い違うときは手順書が正）')
        k = write(c, c, header, seq, ja_body)
        total += k
    for p in sorted(glob.glob(os.path.join(W, 'chunks_names', 'n*.jsonl'))):
        c = os.path.basename(p)[:3]
        seq = [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
        for i in range(0, len(seq), 1000):
            k = write(c + 'abcdefgh'[i // 1000], c, '', seq[i:i + 1000], ja_name)
            total += k
    print('ジョブ', len(glob.glob(os.path.join(OUT, '*.md'))), '件、載せた単位', total)


main()
