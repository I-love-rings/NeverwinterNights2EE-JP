# 文字列（ファイル位置）や RVA への RIP 相対参照を探し、周辺を逆アセンブルする
# 使い方: xref.py exe 0xFILEOFF[,..] [ctx] [--rva]
import sys, struct, pefile, capstone
import numpy as np

pe = pefile.PE(sys.argv[1], fast_load=True)
data = open(sys.argv[1], 'rb').read()
base = pe.OPTIONAL_HEADER.ImageBase
args = [a for a in sys.argv[2:] if not a.startswith('--')]
isrva = '--rva' in sys.argv
text = [s for s in pe.sections if s.Name.startswith(b'.text')][0]
tstart = text.PointerToRawData; tsize = text.SizeOfRawData; trva = text.VirtualAddress
tb = data[tstart:tstart + tsize]
arr = np.frombuffer(tb, dtype=np.uint8)
n = len(tb) - 4
d32 = (arr[0:n].astype(np.int64) | (arr[1:n+1].astype(np.int64) << 8) | (arr[2:n+2].astype(np.int64) << 16) | (arr[3:n+3].astype(np.int64) << 24))
d32 = np.where(d32 >= 2**31, d32 - 2**32, d32)
pos = np.arange(n, dtype=np.int64)
dest = trva + pos + 4 + d32
targets = []
for x in args[0].split(','):
    v = int(x, 16)
    if isrva:
        targets.append(v - base if v >= base else v)
    else:
        targets.append(pe.get_rva_from_offset(v))
ctx = int(args[1]) if len(args) > 1 else 0
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
for t in targets:
    # 末尾に即値が付く命令のため +0..+4 の揺れも許す
    for adj in (0, 1, 2, 4):
        hits = np.nonzero(dest + adj == t)[0]
        for h in hits:
            r = trva + int(h)
            print('== target rva %x  ref at va %x (adj %d)' % (t, base + r, adj))
            if ctx:
                st = r - ctx
                code = tb[st - trva: r - trva + ctx]
                for ins in md.disasm(code, base + st):
                    print('  %x: %s %s' % (ins.address, ins.mnemonic, ins.op_str))
