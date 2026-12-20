# VA から逆アセンブル。文字列参照には中身を注記する
# 使い方: dis.py exe VA_start length
import sys, re, pefile, capstone
pe = pefile.PE(sys.argv[1], fast_load=True)
data = open(sys.argv[1], 'rb').read()
base = pe.OPTIONAL_HEADER.ImageBase
va = int(sys.argv[2], 16); ln = int(sys.argv[3], 0)
off = pe.get_offset_from_rva(va - base)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
md.detail = False

def peek(target):
    try:
        o = pe.get_offset_from_rva(target - base)
    except Exception:
        return ''
    b = data[o:o + 80]
    m = re.match(rb'[\x20-\x7e]{3,}', b)
    if m:
        return ' ; "%s"' % m.group().decode()
    if len(b) > 6 and b[1] == 0 and b[3] == 0:
        try:
            s = b.decode('utf-16le', 'ignore').split('\x00')[0]
            if len(s) >= 3:
                return ' ; L"%s"' % s
        except Exception:
            pass
    return ''

for ins in md.disasm(data[off:off + ln], va):
    note = ''
    m = re.search(r'\[rip ([+-]) 0x([0-9a-f]+)\]', ins.op_str)
    if m:
        d = int(m.group(2), 16) * (1 if m.group(1) == '+' else -1)
        t = ins.address + ins.size + d
        note = ' ; ->%x' % t + peek(t)
    elif ins.mnemonic in ('call', 'jmp') and ins.op_str.startswith('0x'):
        note = ''
    print('%x: %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, note))
