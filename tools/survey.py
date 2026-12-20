# キャンペーンとモジュールの GFF を調べ、埋め込み文字列（strref でなく本文を持つ LocString）を数える
# 使い方: survey.py out.tsv <path...>   path は .mod/.hak/.erf か、キャンペーンのフォルダ
import sys, os, struct, collections
sys.path.insert(0, os.path.dirname(__file__))
import gff, erf

out = open(sys.argv[1], 'w', encoding='utf-8', newline='\n')
stats = collections.Counter()


def scan_gff(container, name, ext, data):
    try:
        ftype, ver, root = gff.read(data)
    except Exception as ex:
        stats['gff_error'] += 1
        return
    for p, f in gff.walk(root):
        if f[1] == gff.CEXOLOCSTRING:
            ls = f[2]
            if ls.subs:
                for sid, s in ls.subs:
                    t = s.decode('utf-8', 'replace')
                    if t.strip():
                        stats['embedded_' + ext] += 1
                        out.write('%s\t%s.%s\t%s\t%d\t%d\t%s\n' % (container, name, ext, p, ls.strref if ls.strref != 0xFFFFFFFF else -1, sid,
                                                                t.replace('\\', '\\\\').replace('\t', '\\t').replace('\r', '\\r').replace('\n', '\\n')))
            if ls.strref != 0xFFFFFFFF:
                stats['strref_' + ('custom' if ls.strref & 0x01000000 else 'base')] += 1


for path in sys.argv[2:]:
    if os.path.isdir(path):
        for fn in sorted(os.listdir(path)):
            base, _, ext = fn.rpartition('.')
            ext = ext.lower()
            if ext in erf.GFF_EXT:
                scan_gff(os.path.basename(path), base, ext, open(os.path.join(path, fn), 'rb').read())
    else:
        e = erf.Erf(path)
        with open(path, 'rb') as fh:
            for ent in e.entries:
                ext = erf.RESTYPES.get(ent[1], str(ent[1]))
                if ext in erf.GFF_EXT:
                    fh.seek(ent[2][0])
                    scan_gff(os.path.basename(path), ent[0], ext, fh.read(ent[2][1]))
        for lid, s in e.lang_strings:
            if s.strip():
                stats['erf_desc'] += 1
                out.write('%s\t(erf)\t(desc)\t-1\t%d\t%s\n' % (os.path.basename(path), lid, s.decode('utf-8', 'replace').replace('\r', '\\r').replace('\n', '\\n')))
    print(path, dict(stats), flush=True)
