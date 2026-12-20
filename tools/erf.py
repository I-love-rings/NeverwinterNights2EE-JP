# ERF / MOD / HAK（V1.0・V1.1）の読み書き
import struct

# よく使うリソース型
RESTYPES = {
    1: 'bmp', 3: 'tga', 4: 'wav', 6: 'plt', 7: 'ini', 10: 'txt', 2002: 'mdl', 2009: 'nss', 2010: 'ncs',
    2012: 'are', 2013: 'set', 2014: 'ifo', 2015: 'bic', 2016: 'wok', 2017: '2da', 2022: 'txi',
    2023: 'git', 2025: 'uti', 2027: 'utc', 2029: 'dlg', 2030: 'itp', 2032: 'utt', 2033: 'dds',
    2035: 'uts', 2036: 'ltr', 2037: 'gff', 2038: 'fac', 2040: 'ute', 2042: 'utd', 2044: 'utp',
    2045: 'dft', 2046: 'gic', 2047: 'gui', 2051: 'utm', 2052: 'dwk', 2053: 'pwk', 2056: 'jrl',
    2058: 'utw', 2060: 'ssf', 2064: 'ndb', 2065: 'ptm', 2066: 'ptt', 3000: 'trn', 3001: 'trx',
    3002: 'trn', 3003: 'zip', 3004: 'utr', 3005: 'uen', 3006: 'ult', 3007: 'sef', 3008: 'pfx',
    3009: 'cam', 3010: 'lfx', 3011: 'bfx', 3012: 'upe', 3013: 'ros', 3014: 'rst', 3015: 'ifx',
    3016: 'pfb', 3017: 'zip', 3018: 'wmp', 3019: 'bbx', 3020: 'tfx', 3021: 'wlk', 3022: 'xml',
    3023: 'scc', 3033: 'ptx', 3034: 'ltx', 3035: 'trx', 4000: 'mdb', 4001: 'mda', 4002: 'spt',
    4003: 'gr2', 4004: 'fxa', 4005: 'fxe', 4007: 'jpg', 4008: 'pwc',
}
EXT2TYPE = {}
for k, v in RESTYPES.items():
    EXT2TYPE.setdefault(v, k)

GFF_EXT = {'are', 'ifo', 'git', 'uti', 'utc', 'dlg', 'itp', 'utt', 'uts', 'gff', 'fac', 'ute', 'utd',
           'utp', 'gic', 'utm', 'jrl', 'utw', 'ult', 'upe', 'utr', 'uen', 'cam', 'wmp', 'ssf', 'bic', 'ptm', 'ptt'}


class Erf:
    def __init__(self, path=None):
        self.ftype = b'MOD '
        self.ver = b'V1.1'
        self.lang_strings = []  # [(lang, bytes)]
        self.desc_strref = 0xFFFFFFFF
        self.build = (0, 0)
        self.entries = []  # [name(str), type(int), (offset,size) or bytes]
        self.path = path
        if path:
            self._read(path)

    def _read(self, path):
        f = open(path, 'rb')
        h = f.read(160)
        self.ftype = h[0:4]
        self.ver = h[4:8]
        (lc, lsz, ec, loff, koff, roff, by, bd, dsr) = struct.unpack_from('<9I', h, 8)
        self.build = (by, bd)
        self.desc_strref = dsr
        f.seek(loff)
        ld = f.read(lsz)
        p = 0
        for _ in range(lc):
            lid, n = struct.unpack_from('<II', ld, p)
            self.lang_strings.append((lid, ld[p + 8:p + 8 + n]))
            p += 8 + n
        nlen = 32 if self.ver == b'V1.1' else 16
        ksz = nlen + 8
        f.seek(koff)
        kd = f.read(ec * ksz)
        f.seek(roff)
        rd = f.read(ec * 8)
        for i in range(ec):
            name = kd[i * ksz:i * ksz + nlen].split(b'\0')[0].decode('latin-1')
            rid, rtype, _ = struct.unpack_from('<IHH', kd, i * ksz + nlen)
            off, size = struct.unpack_from('<II', rd, i * 8)
            self.entries.append([name, rtype, (off, size)])
        f.close()

    def data(self, e):
        v = e[2]
        if isinstance(v, (bytes, bytearray)):
            return bytes(v)
        with open(self.path, 'rb') as f:
            f.seek(v[0])
            return f.read(v[1])

    def find(self, name, ext):
        t = EXT2TYPE[ext]
        for e in self.entries:
            if e[0].lower() == name.lower() and e[1] == t:
                return e
        return None

    def write(self, out):
        nlen = 32 if self.ver == b'V1.1' else 16
        ec = len(self.entries)
        ld = b''.join(struct.pack('<II', lid, len(s)) + s for lid, s in self.lang_strings)
        loff = 160
        koff = loff + len(ld)
        roff = koff + ec * (nlen + 8)
        doff = roff + ec * 8
        hdr = self.ftype + self.ver + struct.pack('<9I', len(self.lang_strings), len(ld), ec, loff, koff, roff,
                                                  self.build[0], self.build[1], self.desc_strref)
        hdr = hdr.ljust(160, b'\0')
        keys = bytearray()
        res = bytearray()
        src = open(self.path, 'rb') if self.path else None
        with open(out, 'wb') as o:
            o.write(hdr)
            o.write(ld)
            pos = doff
            sizes = []
            for i, e in enumerate(self.entries):
                keys += e[0].encode('latin-1').ljust(nlen, b'\0')[:nlen] + struct.pack('<IHH', i, e[1], 0)
                sz = len(e[2]) if isinstance(e[2], (bytes, bytearray)) else e[2][1]
                res += struct.pack('<II', pos, sz)
                pos += sz
            o.write(keys)
            o.write(res)
            for e in self.entries:
                if isinstance(e[2], (bytes, bytearray)):
                    o.write(e[2])
                else:
                    src.seek(e[2][0])
                    remaining = e[2][1]
                    while remaining:
                        chunk = src.read(min(remaining, 1 << 22))
                        o.write(chunk)
                        remaining -= len(chunk)
        if src:
            src.close()
