# ilasm で作った署名なしのサテライトアセンブリを、親アセンブリと同じ公開キーの「遅延署名」の形にする。
#   python ts_sign.py <dll> <親アセンブリ名>
# - .il に書いた「.assembly extern <親> { .publickey = (...) }」の公開キーの blob を、Assembly 表の PublicKey に付け替える
# - .il の .data に置いた 128 バイトの目印を 0 で埋め、CLI ヘッダーの StrongNameSignature にその場所を書く
# 暗号サービス（CSP）を使わないので、署名の鍵の入れ物を作れない環境でも組み立てられる。
import struct, sys

MARK = bytes([0xA5, 0x5A]) * 64

T = {0x00: 'u2 S G G G', 0x01: 'C:RS S S', 0x02: 'u4 S S C:TDR T:04 T:06', 0x03: 'T:04', 0x04: 'u2 S B', 0x05: 'T:06',
     0x06: 'u4 u2 u2 S B T:08', 0x07: 'T:08', 0x08: 'u2 u2 S', 0x09: 'T:02 C:TDR', 0x0A: 'C:MRP S B', 0x0B: 'u2 C:HC B',
     0x0C: 'C:HCA C:CAT B', 0x0D: 'C:HFM B', 0x0E: 'u2 C:HDS B', 0x0F: 'u2 u4 T:02', 0x10: 'u4 T:04', 0x11: 'B',
     0x12: 'T:02 T:14', 0x13: 'T:14', 0x14: 'u2 S C:TDR', 0x15: 'T:02 T:17', 0x16: 'T:17', 0x17: 'u2 S B',
     0x18: 'u2 T:06 C:HS', 0x19: 'T:02 C:MDR C:MDR', 0x1A: 'S', 0x1B: 'B', 0x1C: 'u2 C:MF S T:1A', 0x1D: 'u4 T:04',
     0x1E: 'u4 u4', 0x1F: 'u4', 0x20: 'u4 u2 u2 u2 u2 u4 B S S', 0x21: 'u4', 0x22: 'u4 u4 u4',
     0x23: 'u2 u2 u2 u2 u4 B S S B', 0x24: 'u4 T:23', 0x25: 'u4 u4 u4 T:23', 0x26: 'u4 S B', 0x27: 'u4 u4 S S C:IMP',
     0x28: 'u4 u4 S C:IMP', 0x29: 'T:02 T:02', 0x2A: 'u2 u2 C:TMD S', 0x2B: 'C:MDR B', 0x2C: 'T:2A C:TDR'}
CODED = {'TDR': (2, [2, 1, 0x1B]), 'HC': (2, [4, 8, 0x17]),
         'HCA': (5, [6, 4, 1, 2, 8, 9, 0xA, 0, 0xE, 0x17, 0x14, 0x11, 0x1A, 0x1B, 0x20, 0x23, 0x26, 0x27, 0x28, 0x2A, 0x2C, 0x2B]),
         'HFM': (1, [4, 8]), 'HDS': (2, [2, 6, 0x20]), 'MRP': (3, [2, 1, 0x1A, 6, 0x1B]), 'HS': (1, [0x14, 0x17]),
         'MDR': (1, [6, 0xA]), 'MF': (1, [4, 6]), 'IMP': (2, [0x26, 0x23, 0x27]), 'CAT': (3, [6, 0xA]),
         'RS': (2, [0, 0x1A, 0x23, 1]), 'TMD': (1, [2, 6])}


def main(path, parent):
    d = bytearray(open(path, 'rb').read())
    pe = struct.unpack_from('<I', d, 0x3C)[0]
    nsec = struct.unpack_from('<H', d, pe + 6)[0]
    opt = pe + 24
    magic = struct.unpack_from('<H', d, opt)[0]
    ddir = opt + (96 if magic == 0x10B else 112)
    secs = []
    so = opt + struct.unpack_from('<H', d, pe + 20)[0]
    for i in range(nsec):
        vs, va, rs, ro = struct.unpack_from('<IIII', d, so + i * 40 + 8)
        secs.append((va, max(vs, rs), ro))

    def off(rva):
        for va, sz, ro in secs:
            if va <= rva < va + sz:
                return rva - va + ro
        raise ValueError(hex(rva))

    def rva_of(o):
        for va, sz, ro in secs:
            if ro <= o < ro + sz:
                return o - ro + va
        raise ValueError(hex(o))

    cli = off(struct.unpack_from('<I', d, ddir + 14 * 8)[0])
    md_rva, md_size = struct.unpack_from('<II', d, cli + 8)
    md = off(md_rva)
    vlen = struct.unpack_from('<I', d, md + 12)[0]
    p = md + 16 + vlen + 2
    nstreams = struct.unpack_from('<H', d, p)[0]
    p += 2
    streams = {}
    for _ in range(nstreams):
        so_, ss = struct.unpack_from('<II', d, p)
        e = d.index(b'\0', p + 8)
        name = d[p + 8:e].decode()
        streams[name] = (md + so_, ss)
        p = p + 8 + ((e - (p + 8)) // 4 + 1) * 4
    tb = streams['#~'][0]
    hs = d[tb + 6]
    valid = struct.unpack_from('<Q', d, tb + 8)[0]
    p = tb + 24
    rows = {}
    for i in range(64):
        if valid >> i & 1:
            rows[i] = struct.unpack_from('<I', d, p)[0]
            p += 4
    sz = {'u2': 2, 'u4': 4, 'S': 4 if hs & 1 else 2, 'G': 4 if hs & 2 else 2, 'B': 4 if hs & 4 else 2}

    def colsize(c):
        if c in sz:
            return sz[c]
        if c.startswith('T:'):
            return 2 if rows.get(int(c[2:], 16), 0) < 0x10000 else 4
        bits, tabs = CODED[c[2:]]
        return 2 if max(rows.get(t, 0) for t in tabs) < (1 << (16 - bits)) else 4

    pos = {}
    for t in sorted(rows):
        cols = [(c, colsize(c)) for c in T[t].split()]
        pos[t] = (p, cols, sum(s for _, s in cols))
        p += rows[t] * pos[t][2]

    def rd(o, s):
        return struct.unpack_from('<H' if s == 2 else '<I', d, o)[0]

    def wr(o, s, v):
        struct.pack_into('<H' if s == 2 else '<I', d, o, v)

    def cell(t, r, ci):
        base, cols, rsz = pos[t]
        return base + r * rsz + sum(s for _, s in cols[:ci]), cols[ci][1]

    def string(i):
        o = streams['#Strings'][0] + i
        return d[o:d.index(b'\0', o)].decode()

    key = None
    for r in range(rows.get(0x23, 0)):
        if string(rd(*cell(0x23, r, 6))) == parent:
            key = rd(*cell(0x23, r, 5))
    if key is None:
        raise SystemExit('AssemblyRef %s が見つからない' % parent)
    o, s = cell(0x20, 0, 5)
    wr(o, s, rd(o, s) | 1)                      # PublicKey フラグ
    o, s = cell(0x20, 0, 6)
    wr(o, s, key)                               # 公開キーの blob
    o, s = cell(0x20, 0, 0)
    wr(o, s, 0x8004)                            # SHA1
    m = d.find(MARK)
    if m < 0 or d.find(MARK, m + 1) >= 0:
        raise SystemExit('署名欄の目印が見つからない')
    d[m:m + 128] = bytes(128)
    struct.pack_into('<II', d, cli + 32, rva_of(m), 128)   # StrongNameSignature（フラグは立てない＝遅延署名）
    open(path, 'wb').write(d)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
