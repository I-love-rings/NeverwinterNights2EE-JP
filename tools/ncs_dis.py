# NCS（NWScript のコンパイル済みスクリプト）を命令の列に分ける・表示する
import struct, sys
NAMES = {1:'CPDOWNSP',2:'RSADD',3:'CPTOPSP',4:'CONST',5:'ACTION',6:'LOGANDII',7:'LOGORII',8:'INCORII',9:'EXCORII',
 10:'BOOLANDII',11:'EQUAL',12:'NEQUAL',13:'GEQ',14:'GT',15:'LT',16:'LEQ',17:'SHLEFTII',18:'SHRIGHTII',19:'USHRIGHTII',
 20:'ADD',21:'SUB',22:'MUL',23:'DIV',24:'MOD',25:'NEG',26:'COMP',27:'MOVSP',28:'STORE_STATEALL',29:'JMP',30:'JSR',31:'JZ',
 32:'RETN',33:'DESTRUCT',34:'NOT',35:'DECISP',36:'INCISP',37:'JNZ',38:'CPDOWNBP',39:'CPTOPBP',40:'DECIBP',41:'INCIBP',
 42:'SAVEBP',43:'RESTOREBP',44:'STORE_STATE',45:'NOP',66:'T'}
JUMPS = {29, 30, 31, 37}
def size(b, i):
    op, t = b[i], b[i+1]
    if op in (1, 3, 38, 39): return 8
    if op == 4:
        if t == 5: return 4 + struct.unpack_from('>H', b, i+2)[0]
        return 6
    if op == 5: return 5
    if op in (11, 12) and t == 0x24: return 4
    if op in (27, 29, 30, 31, 37, 35, 36, 40, 41): return 6
    if op == 33: return 8
    if op == 44: return 10
    if op == 66: return 5
    return 2
def parse(b):
    assert b[:8] == b'NCS V1.0', 'not ncs'
    out = []; i = 8
    while i < len(b):
        n = size(b, i); out.append((i, b[i:i+n])); i += n
    assert i == len(b)
    return out
def text(i, ins):
    op, t = ins[0], ins[1]; s = f'{i:6x} {NAMES.get(op, hex(op))}.{t:02x}'
    if op == 4 and t == 5: s += ' ' + repr(ins[4:].decode('utf-8', 'replace'))
    elif op == 4: s += ' ' + str(struct.unpack_from('>i', ins, 2)[0])
    elif op == 5: s += ' act=%d argc=%d' % (struct.unpack_from('>H', ins, 2)[0], ins[4])
    elif op in JUMPS: s += ' -> %x' % (i + struct.unpack_from('>i', ins, 2)[0])
    elif op in (1, 3, 38, 39): s += ' %d,%d' % struct.unpack_from('>iH', ins, 2)
    elif op in (27, 35, 36, 40, 41): s += ' %d' % struct.unpack_from('>i', ins, 2)[0]
    return s
if __name__ == '__main__':
    b = open(sys.argv[1], 'rb').read()
    for i, ins in parse(b): print(text(i, ins))
