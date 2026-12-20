# strref ごとの文脈（どの会話の誰の台詞か、品物名か、日誌かなど）を集める
# 使い方: context.py out.json <campaign dir | .mod> ...
import sys, os, json, collections
sys.path.insert(0, os.path.dirname(__file__))
import gff, erf

NOREF = 0xFFFFFFFF
ctx = collections.defaultdict(list)      # strref -> [tag]
creatures = {}                            # tag(lower) -> {name_ref, gender, conv}
dlg_owner = collections.defaultdict(set)  # dlg resref -> creature tags
dlgs = []                                 # (container, name, root)


def add(ref, tag):
    if ref != NOREF and ref is not None:
        l = ctx[ref]
        if tag not in l and len(l) < 6:
            l.append(tag)


def ref_of(v):
    return v.strref if isinstance(v, gff.LocString) else None


def handle(container, name, ext, data):
    try:
        _, _, root = gff.read(data)
    except Exception:
        return
    src = '%s/%s.%s' % (container, name, ext)
    if ext == 'dlg':
        dlgs.append((src, name.lower(), root))
        return
    if ext == 'utc':
        tag = (root.get('Tag') or b'').decode('latin-1').lower()
        fn = ref_of(root.get('FirstName'))
        ln = ref_of(root.get('LastName'))
        g = root.get('Gender')
        conv = (root.get('Conversation') or b'').decode('latin-1').lower()
        if tag:
            creatures.setdefault(tag, {'fn': fn, 'ln': ln, 'g': g, 'conv': conv})
        if conv:
            dlg_owner[conv].add(tag)
        add(fn, 'CREATURE_NAME g=%s' % g)
        add(ln, 'CREATURE_LASTNAME')
        add(ref_of(root.get('Description')), 'CREATURE_DESC')
        return
    if ext == 'uti':
        add(ref_of(root.get('LocalizedName')), 'ITEM_NAME')
        add(ref_of(root.get('Description')), 'ITEM_DESC_UNIDENTIFIED')
        add(ref_of(root.get('DescIdentified')), 'ITEM_DESC')
        return
    if ext == 'jrl':
        for cat in root.get('Categories') or []:
            add(ref_of(cat.get('Name')), 'JOURNAL_QUEST_TITLE')
            for e in cat.get('EntryList') or []:
                add(ref_of(e.get('Text')), 'JOURNAL_ENTRY')
        return
    if ext in ('are', 'ifo', 'cam'):
        for p, f in gff.walk(root):
            if f[1] == gff.CEXOLOCSTRING:
                add(f[2].strref, '%s%s' % (ext.upper(), p))
        return
    # 置物・扉・トリガー・店など
    for p, f in gff.walk(root):
        if f[1] == gff.CEXOLOCSTRING:
            add(f[2].strref, '%s%s' % (ext.upper(), p.split('[')[0]))


def scan(path):
    if os.path.isdir(path):
        for fn in sorted(os.listdir(path)):
            base, _, ext = fn.rpartition('.')
            ext = ext.lower()
            if ext in erf.GFF_EXT:
                handle(os.path.basename(path), base, ext, open(os.path.join(path, fn), 'rb').read())
    else:
        e = erf.Erf(path)
        with open(path, 'rb') as fh:
            for ent in e.entries:
                ext = erf.RESTYPES.get(ent[1], '')
                if ext in erf.GFF_EXT:
                    fh.seek(ent[2][0])
                    handle(os.path.basename(path), ent[0], ext, fh.read(ent[2][1]))
    print('scanned', path, len(ctx), flush=True)


for p in sys.argv[2:]:
    scan(p)


def speaker_label(tag):
    c = creatures.get(tag.lower())
    if not c:
        return tag
    return '%s#%s/g%s' % (tag, c['fn'] if c['fn'] not in (None, NOREF) else '-', c['g'])


for src, name, root in dlgs:
    owners = sorted(dlg_owner.get(name, []))
    owner = speaker_label(owners[0]) if owners else '?'
    for e in root.get('EntryList') or []:
        sp = (e.get('Speaker') or b'').decode('latin-1')
        who = speaker_label(sp) if sp else owner
        add(ref_of(e.get('Text')), 'NPC dlg=%s spk=%s' % (name, who))
    for r in root.get('ReplyList') or []:
        add(ref_of(r.get('Text')), 'PC dlg=%s' % name)

json.dump({'ctx': {str(k): v for k, v in ctx.items()},
           'creatures': creatures}, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False)
print('done', len(ctx))
