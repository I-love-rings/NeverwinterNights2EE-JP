# 訳文の形式チェック。
#   python check.py               全チャンク
#   python check.py c010 c011     指定チャンクだけ
# 訳は work/out/<chunk>*.jsonl（{"u": 番号, "ja": 訳}）。名前単位は work/out_names/*.jsonl。
# 結果は work/check/<chunk>.txt と標準出力の集計。
import glob, json, os, re, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, 'work')

GENDER = re.compile(r'<[A-Za-z ]+/[A-Za-z ]+>')
TOKEN = re.compile(r'<[^<>\n]{1,40}>')
BRACE = re.compile(r'\{[^{}]*\}')
LEAD = re.compile(r'^((?:\s*\|[^|]*\|)+)')
NOTE = re.compile(r'\|[^|\n]*\|')
FMT = re.compile(r'%[-+#0]*\d*(?:\.\d+)?[dsifxXcu](?![a-z])')   # 「2% chance」のような文中の % は書式指定子とみなさない
EN_RUN = re.compile(r"[A-Za-z][A-Za-z'’-]+(?:[ ,][A-Za-z][A-Za-z'’-]+){2,}")
ALLOWED_EN = re.compile(r'^(?:[A-Z]{1,4}|[A-Z][a-z]?\d*|x\d+|d\d+|vs|OK|GP|HP|AC|DC|XP|CR|SR|DR|BAB|DM|PC|NPC|MOD|EE|UI)$')
HEAD_NG = set('、。，．・：；？！ー）」』】〕〉》ぁぃぅぇぉっゃゅょァィゥェォッャュョ')
TAIL_NG = set('（「『【〔〈《')
DAY_TOKENS = re.compile(r'<(day/night|quarterday|QuarterDay|Day/Night)>', re.I)


def strip_markup(s):
    s = BRACE.sub(' ', s)
    s = LEAD.sub(' ', s)
    s = NOTE.sub(' ', s)   # 文中の | … |（制作者の注記。表示されない）
    s = TOKEN.sub(' ', s)
    return s


def check_pair(en, ja):
    errs = []
    if ja is None or ja == '':
        return ['訳なし'] if en.strip() else []
    if BRACE.findall(en) != BRACE.findall(ja):
        a, b = collections.Counter(BRACE.findall(en)), collections.Counter(BRACE.findall(ja))
        if a != b:
            errs.append('{…} が原文と違う')
        else:
            pass  # 順序だけの違いは許す
    m1, m2 = LEAD.match(en), LEAD.match(ja)
    if m1 and (not m2 or m1.group(1).strip() != m2.group(1).strip()):
        errs.append('行頭の | … | が原文と違う')
    te = collections.Counter(t.lower() for t in TOKEN.findall(BRACE.sub('', en)) if not GENDER.fullmatch(t) and not DAY_TOKENS.fullmatch(t))
    tj = collections.Counter(t.lower() for t in TOKEN.findall(BRACE.sub('', ja)))
    for t in list(tj):
        if GENDER.fullmatch(t) or DAY_TOKENS.fullmatch(t):
            errs.append('性別・時刻トークンが残っている %s' % t)
            del tj[t]
    if te != tj:
        miss = te - tj; extra = tj - te
        errs.append('タグ・トークンが違う 不足%s 余分%s' % (dict(miss), dict(extra)))
    if collections.Counter(FMT.findall(en)) != collections.Counter(FMT.findall(ja)):
        errs.append('書式指定子が違う')
    if en.count('\n') != ja.count('\n'):
        errs.append('改行の数が違う（原文 %d、訳 %d）' % (en.count('\n'), ja.count('\n')))
    vis = strip_markup(ja)
    for m in EN_RUN.finditer(vis):
        errs.append('英語が残っている: %s' % m.group(0)[:50])
        break
    if re.search(r'[ぁ-んァ-ン一-龥]', vis) is None and re.search(r'[A-Za-z]{4,}', strip_markup(en)) and re.search(r'[A-Za-z]{4,}', vis):
        if vis.strip() == strip_markup(en).strip():
            errs.append('未訳（原文のまま）')
    if '...' in vis or '．．．' in vis:
        errs.append('「...」が残っている')
    for line in ja.split('\n')[1:]:
        l2 = LEAD.sub('', BRACE.sub('', line)).lstrip()
        if l2 and l2[0] in HEAD_NG:
            errs.append('行頭禁則: %s' % l2[:10])
            break
    for line in ja.split('\n')[:-1]:
        l2 = line.rstrip()
        if l2 and l2[-1] in TAIL_NG:
            errs.append('行末禁則: %s' % l2[-10:])
            break
    return errs


def load_out(paths):
    out = {}
    dup = []
    for p in paths:
        for i, line in enumerate(open(p, encoding='utf-8')):
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except Exception as e:
                dup.append('%s:%d JSON エラー %s' % (os.path.basename(p), i + 1, e))
                continue
            k = d.get('u', d.get('k'))
            if k in out and out[k] != d.get('ja'):
                dup.append('%s:%d 重複 u=%s' % (os.path.basename(p), i + 1, k))
            out[k] = d.get('ja')
    return out, dup


def check_chunk(name):
    cdir, odir = {'n': ('chunks_names', 'out_names'), 't': ('chunks_ts', 'out_ts'), 'e': ('chunks_emb', 'out_emb')}.get(name[0], ('chunks', 'out'))
    src = [json.loads(l) for l in open(os.path.join(W, cdir, name + '.jsonl'), encoding='utf-8')]
    paths = sorted(glob.glob(os.path.join(W, odir, name + '_p*.jsonl')))
    out, probs = load_out(paths)
    rep = list(probs)
    nerr = 0
    for d in src:
        ja = out.get(d['u'])
        errs = check_pair(d['en'], ja)
        if name.startswith('t'):   # ツールセットのメニューは ... を残す決まり
            errs = [e for e in errs if not e.startswith('「...」')]
        if errs:
            nerr += 1
            rep.append('u=%d %s\n  EN: %s\n  JA: %s' % (d['u'], ' / '.join(errs), d['en'][:300].replace('\n', '\\n'), (ja or '')[:300].replace('\n', '\\n')))
    extra = set(out) - set(d['u'] for d in src)
    if extra:
        rep.append('チャンクにない番号: %s' % sorted(extra)[:20])
    os.makedirs(os.path.join(W, 'check'), exist_ok=True)
    open(os.path.join(W, 'check', name + '.txt'), 'w', encoding='utf-8').write('\n'.join(rep) + '\n')
    done = sum(1 for d in src if out.get(d['u']))
    return len(src), done, nerr


def main():
    names = sys.argv[1:] or sorted(os.path.basename(p)[:-6] for p in glob.glob(os.path.join(W, 'chunks', 'c*.jsonl')) + glob.glob(os.path.join(W, 'chunks_names', 'n*.jsonl')))
    tot = [0, 0, 0]
    for n in names:
        a, b, c = check_chunk(n)
        tot[0] += a; tot[1] += b; tot[2] += c
        if b:
            print('%s 単位 %d 訳済み %d 問題 %d' % (n, a, b, c))
    print('合計 単位 %d 訳済み %d 問題 %d' % tuple(tot))


if __name__ == '__main__':
    main()
