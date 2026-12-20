# TLK V3.0 の読み書き（NWN2）
import struct

HDR = 20
ENT = 40

def read_tlk(path):
    d = open(path, 'rb').read()
    assert d[:8] == b'TLK V3.0', d[:8]
    lang, cnt, off = struct.unpack_from('<III', d, 8)
    ents = []
    for i in range(cnt):
        fl, snd, vv, vp, o, l, sl = struct.unpack_from('<I16sIIIIf', d, HDR + i * ENT)
        txt = d[off + o: off + o + l] if (fl & 1) else b''
        ents.append({'flags': fl, 'sound': snd, 'vv': vv, 'vp': vp, 'slen': sl, 'raw': txt})
    return lang, ents

def write_tlk(path, lang, ents):
    cnt = len(ents)
    off = HDR + cnt * ENT
    hdr = bytearray(b'TLK V3.0' + struct.pack('<III', lang, cnt, off))
    table = bytearray()
    blob = bytearray()
    for e in ents:
        raw = e['raw']
        fl = e['flags']
        if raw:
            fl |= 1
        table += struct.pack('<I16sIIIIf', fl, e['sound'], e['vv'], e['vp'], len(blob) if raw else 0, len(raw), e['slen'])
        blob += raw
    open(path, 'wb').write(bytes(hdr) + bytes(table) + bytes(blob))
