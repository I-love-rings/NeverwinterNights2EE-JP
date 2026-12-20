# GFF V3.2 の読み書き（NWN2）
# 読んだ木を書き戻すと、元と同じ意味のファイルになる（並びは作り直す）
import struct

BYTE, CHAR, WORD, SHORT, DWORD, INT, DWORD64, INT64, FLOAT, DOUBLE, \
    CEXOSTRING, RESREF, CEXOLOCSTRING, VOID, STRUCT, LIST, ORIENTATION, VECTOR = range(18)

SIMPLE = {BYTE: '<B', CHAR: '<b', WORD: '<H', SHORT: '<h', DWORD: '<I', INT: '<i', FLOAT: '<f'}


class Struct:
    __slots__ = ('stype', 'fields')

    def __init__(self, stype=0, fields=None):
        self.stype = stype
        self.fields = fields if fields is not None else []  # [label, type, value]

    def get(self, label, default=None):
        for f in self.fields:
            if f[0] == label:
                return f[2]
        return default

    def find(self, label):
        for f in self.fields:
            if f[0] == label:
                return f
        return None


class LocString:
    __slots__ = ('strref', 'subs')

    def __init__(self, strref=0xFFFFFFFF, subs=None):
        self.strref = strref
        self.subs = subs if subs is not None else []  # [(id, bytes)]  id = lang*2+gender

    def __repr__(self):
        return 'LocString(%d, %r)' % (self.strref if self.strref != 0xFFFFFFFF else -1, self.subs)


def read(data):
    ftype = data[0:4]
    ver = data[4:8]
    if ver != b'V3.2' or len(data) < 56:
        raise ValueError('not GFF V3.2')
    (so, sc, fo, fc, lo, lc, fdo, fds, fio, fis, lio, lis) = struct.unpack_from('<12I', data, 8)
    labels = [data[lo + i * 16: lo + i * 16 + 16].rstrip(b'\0').decode('latin-1') for i in range(lc)]

    def rfield(fi):
        t, li, dv = struct.unpack_from('<III', data, fo + fi * 12)
        lab = labels[li]
        if t in SIMPLE:
            raw = struct.pack('<I', dv)
            v = struct.unpack_from(SIMPLE[t], raw)[0]
        elif t == DWORD64:
            v = struct.unpack_from('<Q', data, fdo + dv)[0]
        elif t == INT64:
            v = struct.unpack_from('<q', data, fdo + dv)[0]
        elif t == DOUBLE:
            v = struct.unpack_from('<d', data, fdo + dv)[0]
        elif t == CEXOSTRING:
            n = struct.unpack_from('<I', data, fdo + dv)[0]
            v = data[fdo + dv + 4: fdo + dv + 4 + n]
        elif t == RESREF:
            n = data[fdo + dv]
            v = data[fdo + dv + 1: fdo + dv + 1 + n]
        elif t == CEXOLOCSTRING:
            tot, ref, cnt = struct.unpack_from('<III', data, fdo + dv)
            p = fdo + dv + 12
            subs = []
            for _ in range(cnt):
                sid, n = struct.unpack_from('<II', data, p)
                subs.append((sid, data[p + 8: p + 8 + n]))
                p += 8 + n
            v = LocString(ref, subs)
        elif t == VOID:
            n = struct.unpack_from('<I', data, fdo + dv)[0]
            v = data[fdo + dv + 4: fdo + dv + 4 + n]
        elif t == STRUCT:
            v = rstruct(dv)
        elif t == LIST:
            n = struct.unpack_from('<I', data, lio + dv)[0]
            idx = struct.unpack_from('<%dI' % n, data, lio + dv + 4)
            v = [rstruct(i) for i in idx]
        elif t == ORIENTATION:
            v = struct.unpack_from('<4f', data, fdo + dv)
        elif t == VECTOR:
            v = struct.unpack_from('<3f', data, fdo + dv)
        else:
            raise ValueError('unknown field type %d' % t)
        return [lab, t, v]

    def rstruct(si):
        st, dv, n = struct.unpack_from('<III', data, so + si * 12)
        s = Struct(st)
        if n == 1:
            s.fields.append(rfield(dv))
        elif n > 1:
            idx = struct.unpack_from('<%dI' % n, data, fio + dv)
            for fi in idx:
                s.fields.append(rfield(fi))
        return s

    return ftype, ver, rstruct(0)


def write(ftype, ver, root):
    structs = []   # (type, dataorofs, count)
    fields = []    # (type, labelidx, value)
    labels = []
    labmap = {}
    fdata = bytearray()
    findices = bytearray()
    lindices = bytearray()

    def lab(s):
        if s not in labmap:
            labmap[s] = len(labels)
            labels.append(s)
        return labmap[s]

    def wstruct(s):
        si = len(structs)
        structs.append(None)
        fis = [wfield(f) for f in s.fields]
        if len(fis) == 0:
            structs[si] = (s.stype, 0xFFFFFFFF, 0)
        elif len(fis) == 1:
            structs[si] = (s.stype, fis[0], 1)
        else:
            off = len(findices)
            findices.extend(struct.pack('<%dI' % len(fis), *fis))
            structs[si] = (s.stype, off, len(fis))
        return si

    def wfield(f):
        label, t, v = f
        fi = len(fields)
        fields.append(None)
        li = lab(label)
        if t in SIMPLE:
            raw = struct.pack(SIMPLE[t], v).ljust(4, b'\0')
            dv = struct.unpack('<I', raw)[0]
        elif t == DWORD64:
            dv = len(fdata); fdata.extend(struct.pack('<Q', v))
        elif t == INT64:
            dv = len(fdata); fdata.extend(struct.pack('<q', v))
        elif t == DOUBLE:
            dv = len(fdata); fdata.extend(struct.pack('<d', v))
        elif t == CEXOSTRING:
            dv = len(fdata); fdata.extend(struct.pack('<I', len(v)) + v)
        elif t == RESREF:
            dv = len(fdata); fdata.extend(bytes([len(v)]) + v)
        elif t == CEXOLOCSTRING:
            body = struct.pack('<II', v.strref, len(v.subs))
            for sid, s in v.subs:
                body += struct.pack('<II', sid, len(s)) + s
            dv = len(fdata); fdata.extend(struct.pack('<I', len(body)) + body)
        elif t == VOID:
            dv = len(fdata); fdata.extend(struct.pack('<I', len(v)) + v)
        elif t == STRUCT:
            dv = wstruct(v)
        elif t == LIST:
            # 先に子 struct を書き、索引を後で置く
            sis = [wstruct(c) for c in v]
            dv = len(lindices)
            lindices.extend(struct.pack('<I', len(sis)) + struct.pack('<%dI' % len(sis), *sis))
        elif t == ORIENTATION:
            dv = len(fdata); fdata.extend(struct.pack('<4f', *v))
        elif t == VECTOR:
            dv = len(fdata); fdata.extend(struct.pack('<3f', *v))
        else:
            raise ValueError(t)
        fields[fi] = (t, li, dv)
        return fi

    wstruct(root)
    sb = b''.join(struct.pack('<III', *s) for s in structs)
    fb = b''.join(struct.pack('<III', *f) for f in fields)
    lb = b''.join(l.encode('latin-1').ljust(16, b'\0')[:16] for l in labels)
    off = 56
    so = off; off += len(sb)
    fo = off; off += len(fb)
    lo = off; off += len(lb)
    fdo = off; off += len(fdata)
    fio = off; off += len(findices)
    lio = off; off += len(lindices)
    hdr = ftype + ver + struct.pack('<12I', so, len(structs), fo, len(fields), lo, len(labels),
                                    fdo, len(fdata), fio, len(findices), lio, len(lindices))
    return hdr + sb + fb + lb + bytes(fdata) + bytes(findices) + bytes(lindices)


def walk(s, path=''):
    """(path, field) を全部たどる"""
    for f in s.fields:
        p = path + '/' + f[0]
        yield p, f
        if f[1] == STRUCT:
            yield from walk(f[2], p)
        elif f[1] == LIST:
            for i, c in enumerate(f[2]):
                yield from walk(c, '%s[%d]' % (p, i))
