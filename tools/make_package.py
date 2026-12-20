# 配布物を package\ に組み立て、dist\ に zip を作る。
#   package\README.txt, install.bat, uninstall.bat（make_bats.py）
#   package\game\version.dll
#   package\game\nwn2jp\nwn2jp.ini, ui.tsv, gff.tsv, tlk.tsv（訳の表。TLK などは実行時にユーザーの原本から作る）
#   package\game\ja\*.resources.dll, package\game\nwn2toolset\Plugins64\ja\*.resources.dll
# フォント・原作のファイル・テスト用のものは入れない。
import os, shutil, subprocess, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, 'build')
P = os.path.join(ROOT, 'package')
G = os.path.join(P, 'game')

INI = """[nwn2jp]
; 0 にすると、パッチを入れたまま英語で遊べます。
Enable=1
; 1 にすると、nwn2jp\\nwn2jp.log（ツールセットは nwn2jp_toolset.log）に動作の記録を書き出します。
Log=0
; ツールセット（NWN2 Toolset）で、訳した TLK を見せるか（0 で見せない）。
Toolset=1
; ゲームのフォルダの localization\\japanese にある別の日本語化を使わないか（1 で使わない）。
BypassJapaneseFolder=1
; フォント。ファイル名を書くと、nwn2jp\\fonts、ユーザーのフォントフォルダ、C:\\Windows\\Fonts の順に探します。
; FontBold が空なら FontRegular を太字にも使います。FontFace は TTC（.ttc）から取り出す書体の名前です。
FontRegular=BIZ-UDMinchoM.ttc
FontBold=
FontFace=BIZ UDPMincho Medium
; 1 にすると、フォントのヒンティング（字ごとの線の位置合わせ）を使います。0 のままなら使いません
; （BIZ UDP明朝では、使うと大きさによって「ロ」の上の線などが消えるため）。
Hinting=0
"""

FORBID_EXT = ('.ttf', '.ttc', '.otf', '.log', '.pdb', '.lib', '.exp')


def copytree(src, dst):
    for dp, dn, fn in os.walk(src):
        dn[:] = [d for d in dn if d.lower() not in ('cache', 'fonts')]
        for f in fn:
            if f.lower().endswith(FORBID_EXT):
                continue
            s = os.path.join(dp, f)
            d = os.path.join(dst, os.path.relpath(s, src))
            os.makedirs(os.path.dirname(d), exist_ok=True)
            shutil.copy2(s, d)


def main():
    need = [os.path.join(B, 'version.dll'), os.path.join(B, 'nwn2jp', 'gff.tsv'), os.path.join(ROOT, 'text', 'ui.tsv'),
            os.path.join(B, 'nwn2jp', 'tlk.tsv'), os.path.join(B, 'toolset', 'ja', 'NWN2Toolset64.resources.dll')]
    miss = [n for n in need if not os.path.exists(n)]
    if miss:
        sys.exit('足りないもの:\n  ' + '\n  '.join(miss))
    if os.path.isdir(G):
        shutil.rmtree(G)
    os.makedirs(os.path.join(G, 'nwn2jp'))
    shutil.copy2(os.path.join(B, 'version.dll'), G)
    copytree(os.path.join(B, 'nwn2jp'), os.path.join(G, 'nwn2jp'))
    shutil.copy2(os.path.join(ROOT, 'text', 'ui.tsv'), os.path.join(G, 'nwn2jp', 'ui.tsv'))
    open(os.path.join(G, 'nwn2jp', 'nwn2jp.ini'), 'wb').write(INI.replace('\n', '\r\n').encode('utf-8'))
    copytree(os.path.join(B, 'toolset'), G)
    subprocess.check_call([sys.executable, os.path.join(ROOT, 'tools', 'make_bats.py'), P])
    # README は CRLF・UTF-8（BOM 付き：メモ帳以外でも文字化けしないように）
    r = open(os.path.join(P, 'README.txt'), encoding='utf-8-sig').read().replace('\r\n', '\n')
    open(os.path.join(P, 'README.txt'), 'wb').write(b'\xef\xbb\xbf' + r.replace('\n', '\r\n').encode('utf-8'))

    # 検査：フォント・テスト用のもの・原作のファイルが入っていないか
    bad = []
    for dp, dn, fn in os.walk(P):
        for f in fn:
            if f.lower().endswith(FORBID_EXT) or 'test' in f.lower():
                bad.append(os.path.join(dp, f))
    if os.path.isdir(os.path.join(G, 'nwn2jp', 'files')):
        bad.append('nwn2jp\\files（原作のデータを含むファイルは配らない）')
    dll = open(os.path.join(G, 'version.dll'), 'rb').read()
    if b'NWN2JP_TEST' in dll or b'test\\game' in dll:
        bad.append('version.dll にテスト用の文字列')
    if bad:
        sys.exit('入れてはいけないもの:\n  ' + '\n  '.join(bad))

    os.makedirs(os.path.join(ROOT, 'dist'), exist_ok=True)
    zp = os.path.join(ROOT, 'dist', 'NWN2EE_JP_v1.0.1.zip')
    with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for dp, dn, fn in os.walk(P):
            for f in sorted(fn):
                s = os.path.join(dp, f)
                z.write(s, os.path.relpath(s, P))
    n = sum(len(fn) for _, _, fn in os.walk(P))
    print('ok', zp, os.path.getsize(zp), 'bytes', n, 'files')


main()
