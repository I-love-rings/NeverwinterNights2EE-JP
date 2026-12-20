# 2DA V2.0 を読み、strref らしき列を集めて文脈に加える
# 使い方: twoda.py gamedir out.json
import sys, os, re, json, zipfile, collections


def parse(text):
    lines = [l for l in text.replace('\r', '').split('\n')]
    i = 0
    while i < len(lines) and not lines[i].strip().startswith('2DA'):
        i += 1
    i += 1
    # 既定値行やの空行を飛ばす
    while i < len(lines) and (not lines[i].strip() or lines[i].strip().startswith('DEFAULT')):
        i += 1
    if i >= len(lines):
        return [], []
    cols = lines[i].split()
    rows = []
    for l in lines[i + 1:]:
        if not l.strip():
            continue
        toks = re.findall(r'"[^"]*"|\S+', l)
        rows.append(toks)
    return cols, rows


KEYS = ('name', 'desc', 'str', 'plural', 'lower', 'short', 'text', 'tip', 'message', 'feat', 'title', 'noun', 'adjective')
EXCL = ('label', 'resref', 'icon', 'script', 'model', 'file', 'tag', 'sound', 'vfx', 'texture', 'constant', 'impact', 'prereq', 'req',
        'portrait', 'anim', 'type', 'skin', 'appearance', 'master', 'id', 'reqfeat', 'successor', 'category')


def main():
    g, out = sys.argv[1], sys.argv[2]
    tables = {}
    for z in ['2da.zip', '2da_x1.zip', '2da_x2.zip']:
        zf = zipfile.ZipFile(os.path.join(g, 'data', z))
        for n in zf.namelist():
            if n.lower().endswith('.2da'):
                tables[os.path.basename(n).lower()] = zf.read(n).decode('latin-1')
    ctx = collections.defaultdict(list)
    for fn, text in sorted(tables.items()):
        cols, rows = parse(text)
        for ci, c in enumerate(cols):
            cl = c.lower()
            if not any(k in cl for k in KEYS) or any(cl.startswith(e) or cl == e for e in EXCL):
                continue
            for r in rows:
                if ci + 1 >= len(r):
                    continue
                v = r[ci + 1]
                if re.fullmatch(r'\d+', v):
                    n = int(v)
                    if 0 < n < 300000 or n >= 0x01000000:
                        lab = r[1] if len(r) > 1 else ''
                        tag = '2DA %s.%s row=%s(%s)' % (fn[:-4], c, r[0], lab[:30])
                        if len(ctx[n]) < 4:
                            ctx[n].append(tag)
    json.dump({str(k): v for k, v in ctx.items()}, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
    print(len(ctx), 'strrefs from', len(tables), 'tables')


main()
