# MotB・SoZ の時計（ginc_time の GetClockDisplay）の表示を日本語の並びにする書き換え表を作る
#   build\nwn2jp\ncs.tsv : 対象<TAB>位置<TAB>元のバイト（16 進）<TAB>新しいバイト（16 進）
# 実行時に version.dll がユーザーの原本の .ncs に当てる（配布物に原作のスクリプトは入れない）。
# 元のバイトが一つでも合わなければ、そのファイルは書き換えない。
#
# 英語：「Day - Hour: 8」「Hammer 6, 1376」「The Year of ...」
# 日本語：「昼 8時」「1376年ハマーの月6日」「…の年」
#   時刻：" - " を消す、"Hour:"（201139）をつなぐ文を消す、時の数字のあとに「時」をつなぐ
#   日付：表示形式を M_D_Y_TEXT(1) から Y_M_D_TEXT(5) にし、年のあとを「年」、月の名前のあとを「の月」、日の数字のあとに「日」
import os, struct, sys
sys.path.insert(0, os.path.dirname(__file__))
from ncs_dis import parse, size, JUMPS

G = r'C:\Program Files (x86)\Steam\steamapps\common\NWN2 Enhanced Edition'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'build', 'nwn2jp', 'ncs.tsv')
TARGETS = [
    r'campaigns\neverwinter nights 2 campaign_x1\k_mod_hb.ncs',
    r'campaigns\neverwinter nights 2 campaign_x1\k_mod_pc_loaded.ncs',
    r'campaigns\neverwinter nights 2 campaign_x2\gui_enc_ignore.ncs',
    r'campaigns\neverwinter nights 2 campaign_x2\gui_market_accept.ncs',
    r'campaigns\neverwinter nights 2 campaign_x2\k_mod_hb.ncs',
    r'campaigns\neverwinter nights 2 campaign_x2\k_mod_pc_loaded.ncs',
    r'campaigns\neverwinter nights 2 campaign_x2\nx2_ol_client_enter.ncs',
]
ACT_INTTOSTRING, ACT_GETSTRBYSTRREF = 92, 239

def consts(s): b = s.encode('utf-8'); return bytes([4, 5]) + struct.pack('>H', len(b)) + b
def consti(v): return bytes([4, 3]) + struct.pack('>i', v)
ADDSS = bytes([0x14, 0x23])

def is_(ins, op, t=None): return ins[0] == op and (t is None or ins[1] == t)
def is_const_s(ins, s): return ins == consts(s)
def is_action(ins, a): return ins[0] == 5 and struct.unpack_from('>H', ins, 2)[0] == a

def edits_for(b):
    L = parse(b)
    pos = {o: k for k, (o, _) in enumerate(L)}
    ed = []   # (位置, 元, 新)
    # --- 時刻 ---
    k = [i for i, (o, ins) in enumerate(L) if ins == consti(201139)]
    assert len(k) == 1, 'Hour: の strref が一つでない'
    k = k[0]
    d = next(i for i in range(k, k + 30) if is_const_s(L[i][1], ' - '))
    ed.append((L[d][0], L[d][1], consts('')))
    # " - " の文の終わり（MOVSP）の次から、GetStringByStrRef(201139) をつなぐ文
    m = next(i for i in range(d, d + 8) if is_(L[i][1], 0x1B))
    st = L[m + 1:m + 8]
    assert is_(st[0][1], 3) and st[1][1] == consti(0) and is_(st[2][1], 3) and is_action(st[3][1], ACT_GETSTRBYSTRREF) \
        and st[4][1] == ADDSS and is_(st[5][1], 1) and is_(st[6][1], 0x1B), 'Hour: の文の形が違う'
    a, z = st[0][0], st[6][0] + len(st[6][1])
    ed.append((a, b[a:z], b''))
    h = next(i for i in range(m + 8, m + 20) if is_action(L[i][1], ACT_INTTOSTRING))
    assert L[h + 1][1] == ADDSS and L[h + 2][1] == ADDSS and is_const_s(L[h - 3][1], ' ')
    ed.append((L[h][0], L[h][1], L[h][1] + consts('時') + ADDSS))
    # --- 日付：GetClockDisplay の GetClockDisplayDate(r, M_D_Y_TEXT) ---
    c = [i for i in range(len(L) - 4) if is_const_s(L[i][1], '\n') and is_(L[i + 1][1], 2, 5) and L[i + 2][1] == consti(1)
         and is_(L[i + 3][1], 3) and is_(L[i + 4][1], 0x1E)]
    assert len(c) == 1, '日付の呼び出しが一つでない'
    c = c[0]
    ed.append((L[c + 2][0], consti(1), consti(5)))
    o, ins = L[c + 4]
    f = o + struct.unpack_from('>i', ins, 2)[0]          # GetClockDisplayDate
    fi = pos[f]
    s5 = next(i for i in range(fi, fi + 40) if L[i][1] == consti(5))
    assert is_(L[s5 + 1][1], 0x0B) and is_(L[s5 + 2][1], 0x25)
    y = L[s5 + 2][0] + struct.unpack_from('>i', L[s5 + 2][1], 2)[0]   # case Y_M_D_TEXT
    yi = pos[y]
    blk = L[yi:yi + 30]
    sp = [i for i, (_, x) in enumerate(blk) if is_const_s(x, ' ')]
    acts = [i for i, (_, x) in enumerate(blk) if is_action(x, ACT_INTTOSTRING)]
    jsr = [i for i, (_, x) in enumerate(blk) if is_(x, 0x1E)]
    jmp = next(i for i, (_, x) in enumerate(blk) if is_(x, 0x1D))
    # 年（IntToString）→ " " → 月の名前（JSR）→ " " → 日（IntToString）→ JMP
    assert len(acts) >= 2 and acts[0] < sp[0] < jsr[0] < sp[1] < acts[1] < jmp, '日付の形が違う'
    assert blk[acts[1] + 1][1] == ADDSS and is_(blk[acts[1] + 2][1], 1)
    ed.append((blk[sp[0]][0], consts(' '), consts('年')))
    ed.append((blk[sp[1]][0], consts(' '), consts('の月')))
    ed.append((blk[acts[1]][0], blk[acts[1]][1], blk[acts[1]][1] + consts('日') + ADDSS))
    ed.sort()
    # 跳び先が書き換える範囲の内側や、付け足す命令の直後に来ないこと
    tg = {o + struct.unpack_from('>i', x, 2)[0] for o, x in L if x[0] in JUMPS}
    for o, old, new in ed:
        assert not any(o < t < o + len(old) for t in tg), '跳び先が範囲の内側'
        if new.startswith(old) and len(new) > len(old): assert o + len(old) not in tg, '付け足しの直後が跳び先'
    return ed

def apply(b, ed):
    """実行時（nwn2jp.c の apply_ncs）と同じ書き換え。確かめ用"""
    L = parse(b)
    starts = {o for o, _ in L}
    for o, old, new in ed:
        assert o in starts and (o + len(old) in starts or o + len(old) == len(b)) and b[o:o + len(old)] == old
    def mp(o):
        n = o
        for e, old, new in ed:
            if e + len(old) <= o and not (e == o and len(old)): n += len(new) - len(old)
        return n
    out = bytearray(); p = 0
    for o, old, new in ed: out += b[p:o] + new; p = o + len(old)
    out += b[p:]
    for o, ins in L:
        if any(e <= o < e + len(old) for e, old, _ in ed): continue
        if ins[0] in JUMPS:
            t = o + struct.unpack_from('>i', ins, 2)[0]
            struct.pack_into('>i', out, mp(o) + 2, mp(t) - mp(o))
    struct.pack_into('>I', out, 9, len(out))
    return bytes(out)

if __name__ == '__main__':
    rows = ['# 時計の表示を日本語の並びにする（tools\\make_ncs.py が作る）。対象<TAB>位置<TAB>元<TAB>新（16 進）']
    for t in TARGETS:
        b = open(os.path.join(G, t), 'rb').read()
        ed = edits_for(b)
        for o, old, new in ed: rows.append(f'{t}\t{o}\t{old.hex()}\t{new.hex()}')
        nb = apply(b, ed); parse(nb)
        print(t, len(ed), '件', len(b), '->', len(nb))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'w', encoding='utf-8', newline='\n').write('\n'.join(rows) + '\n')
    print('ok', OUT)
