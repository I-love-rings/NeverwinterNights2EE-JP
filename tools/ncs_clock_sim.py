# 時計の文字列（ginc_time の GetClockDisplay）を NCS のまま動かして、書き換えの前後で何が出るかを見る（確かめ用）
#   python tools\ncs_clock_sim.py 原本.ncs 書き換え後.ncs
import struct, sys
sys.path.insert(0, __import__('os').path.dirname(__file__))
from ncs_dis import parse

EN = {0: 'Bad Strref', 201139: 'Hour:', 201101: 'Hammer', 201108: 'Kythorn', 201120: 'The Year of the Bent Blade', 201143: 'Day', 201140: 'Night'}
JA = {0: '', 201139: '時刻：', 201101: 'ハマー', 201108: 'カイソーン', 201120: '曲がった刃の年', 201143: '昼', 201140: '夜'}
TIME2DA = {8: '201143', 23: '201140'}

def run(b, start, args, tlk):
    L = parse(b); idx = {o: i for i, (o, _) in enumerate(L)}
    st = list(args); calls = []; ip = start
    def cells(n): return n // 4
    while True:
        ins = L[idx[ip]][1]; op, t = ins[0], ins[1]; nxt = ip + len(ins)
        if op == 2: st.append('' if t == 5 else 0)
        elif op == 4:
            st.append(ins[4:].decode('utf-8') if t == 5 else struct.unpack_from('>i', ins, 2)[0])
        elif op == 3:
            off, sz = struct.unpack_from('>iH', ins, 2); s = len(st) + off // 4; st.extend(st[s:s + cells(sz)])
        elif op == 1:
            off, sz = struct.unpack_from('>iH', ins, 2); s = len(st) + off // 4; n = cells(sz); st[s:s + n] = st[-n:]
        elif op == 27: n = cells(-struct.unpack_from('>i', ins, 2)[0]); del st[len(st) - n:]
        elif op == 33:
            sz, ko, ks = struct.unpack_from('>HHH', ins, 2); top = st[len(st) - cells(sz):]; del st[len(st) - cells(sz):]
            st.extend(top[cells(ko):cells(ko) + cells(ks)])
        elif op == 5:
            a, n = struct.unpack_from('>H', ins, 2)[0], ins[4]
            if a == 92: v = str(st.pop())
            elif a == 239: s = st.pop(); st.pop(); v = tlk.get(s, '?%d' % s)
            elif a == 710: col = st.pop(); tab = st.pop(); row = st.pop(); v = TIME2DA[row]
            elif a == 232: v = int(st.pop())
            else: raise Exception('action %d' % a)
            st.append(v)
        elif op == 20: y = st.pop(); x = st.pop(); st.append(x + y)
        elif op in (11, 12): y = st.pop(); x = st.pop(); st.append(int((x == y) == (op == 11)))
        elif op == 34: st.append(int(not st.pop()))
        elif op in (31, 37):
            v = st.pop()
            if (v == 0) == (op == 31): nxt = ip + struct.unpack_from('>i', ins, 2)[0]
        elif op == 29: nxt = ip + struct.unpack_from('>i', ins, 2)[0]
        elif op == 30: calls.append(nxt); nxt = ip + struct.unpack_from('>i', ins, 2)[0]
        elif op == 32:
            if not calls: return st
            nxt = calls.pop()
        else: raise Exception('op %d at %x' % (op, ip))
        ip = nxt

def clock_start(b):
    L = parse(b)
    c = next(i for i in range(len(L) - 4) if L[i][1][:2] == b'\x04\x05' and L[i][1][4:] == b'\n' and L[i + 1][1][:2] == b'\x02\x05'
             and L[i + 2][1][:2] == b'\x04\x03' and L[i + 4][1][0] == 0x1E)
    i = c
    while L[i - 1][1][0] != 0x20: i -= 1
    return L[i][0]

if __name__ == '__main__':
    for path, tlk in ((sys.argv[1], EN), (sys.argv[2], JA)):
        b = open(path, 'rb').read(); s = clock_start(b)
        for y, mo, d, h, only in ((1376, 1, 6, 8, 0), (1376, 6, 20, 23, 0), (1380, 6, 20, 23, 0), (1376, 1, 6, 8, 1)):
            # 引数：bTimeOnly、struct CTimeDate（年・月・日・時・分・秒・ミリ秒）、戻り値の場所が下
            st = run(b, s, ['', only, y, mo, d, h, 0, 0, 0], tlk)
            print(repr(st[0]))
        print()
