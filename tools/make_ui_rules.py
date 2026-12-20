# UI XML の置換表 nwn2jp\ui.tsv を作る。
# 原本の XML を読み、訳す属性ごとに「その要素の中で一意な検索文字列」を作り、件数を確かめる。
import os, re, sys

GAME = r'C:\Program Files (x86)\Steam\steamapps\common\NWN2 Enhanced Edition'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (原本の場所, 置換表での対象, 要素の name（無ければ None）, 原文, 訳文)
OPT = [
    ('SAVES_SETTINGS_TEXT', 'Saves Settings', 'セーブの設定'),
    ('CHECK_SWITCH_SAVES_PARENT_PATH_TEXT', 'Switch Saves Parent Path', 'セーブの保存先を切り替える'),
    ('UISCALE_TEXT', 'UI SCALE', 'UI の大きさ'),
    ('EEUISCALE_TEXT', 'EE UI SCALE', 'EE UI の大きさ'),
    ('CONTROL_FONT_SCALE_TEXT', 'CONTROL FONT SCALE', '操作画面の文字の大きさ'),
    ('DIALOG_FONT_SCALE_TEXT', 'DIALOG FONT SCALE', '会話の文字の大きさ'),
    ('FORCE_EE_UI_OPTIONS_TEXT', 'FORCE EE UI', 'EE UI を常に使う'),
    ('CHECK_FORCE_EE_UI_TEXT', 'FORCE EE UI', 'EE UI を常に使う'),
    ('PLAYER_NAME_EDIT_TEXT', 'PLAYER NAME', 'プレイヤー名'),
    ('MOVEMENT_SENSETIVITY_TEXT', 'Movement sensetivity', '移動の感度'),
    ('CAMERA_SENSETIVITY_TEXT', 'Camera sensetivity', 'カメラの感度'),
    ('GAMEPAD_INVERSION_TEXT', 'Axis Inversion on controller', 'コントローラーの軸の反転'),
    ('CHECK_GAMEPAD_X_INVERSION_TEXT', 'X-Axis inversion on controller', 'コントローラーの X 軸を反転'),
    ('CHECK_GAMEPAD_Y_INVERSION_TEXT', 'Y-Axis inversion on controller', 'コントローラーの Y 軸を反転'),
    ('MISC_OPTIONS_LANGUAGE', 'Language', '言語'),
]
ITEMS = []
for f in ('optionscreen.xml', 'optionscreen_dbg.xml'):
    for n, en, ja in OPT:
        if not (f.endswith('_dbg.xml') and n in ('EEUISCALE_TEXT', 'CONTROL_FONT_SCALE_TEXT', 'DIALOG_FONT_SCALE_TEXT')):
            ITEMS.append(('ui\\default\\' + f, n, en, ja))
ITEMS += [
    (r'ui\default\optionscreen_dbg.xml', None, 'DEBUG OPTIONS', 'デバッグ設定'),
    (r'ui\default\modsscreen.xml', 'DOWNLOAD', 'Download', 'ダウンロード'),
    (r'ui\default\modsscreen.xml', 'DELETE', 'Delete', '削除'),
    (r'ui\default\modsscreen.xml', 'TITLE', 'MODS', 'MOD'),
    (r'ui\default\modsscreen.xml', 'STATUS', 'Not Installed', '未インストール'),
    (r'ui\default\partychat.xml', 'speakername', 'Speaker Name', '話者名'),
    (r'ui\default\partychat_ol.xml', 'speakername', 'Speaker Name', '話者名'),
    (r'ui\default\playermenu_popup.xml', 'CHAT_TOGGLE_BUTTON', 'Player Chat', 'プレイヤー・チャット'),
    (r'ui\default\worldmapnx2.xml', 'MARKET_OPEN', 'Market', '市場'),
    (r'ui\default\enhanced\ee_eulascreen.xml', 'TITLE_TEXT', 'EULA', '使用許諾契約'),
    (r'ui\default\enhanced\ee_cheatmenu.xml', 'COLLAPSE_PROMPT', 'UNEXPAND', '折りたたむ'),
    (r'ui\default\enhanced\ee_give_spell_cheat.xml', 'COLLAPSE_PROMPT', 'COLLAPSE', '折りたたむ'),
    (r'ui\default\enhanced\ee_give_spell_cheat.xml', 'RM_PROMPT', 'REMOVE SPELL', '呪文を外す'),
]
for f in ('ee_character_creation.xml', 'ee_ig_character_creation.xml', 'ee_levelup.xml'):
    ITEMS.append(('ui\\default\\enhanced\\' + f, '*', 'DETAILS', '詳細'))

BOOT = r'ui\default\enhanced\bootscreen\ee_bootscreen.xml'   # 言語フォルダの版（DLL は lang\ を外して引く）
BOOT_SRC = r'localization\english\ui\default\enhanced\bootscreen\ee_bootscreen.xml'
BOOT_T = [
    ('WARNING! POTENTIAL PHOTOSENSITIVITY TRIGGERS.\r\nREAD BEFORE PLAYING.',
     '警告：光過敏性発作を起こすおそれがあります。\r\nプレイする前にお読みください。'),
    ('This game contains sequences of rapidly flashing lights and patterns which may affect players with photosensitive epilepsy or other photosensitive conditions.',
     'このゲームには、すばやく点滅する光や模様の場面があり、光過敏性てんかんなど光に敏感な体質の方に影響を与えるおそれがあります。'),
    ('If you have an epileptic condition or have had seizures of any kind, consult your physician prior to playing.',
     'てんかんの持病がある方や、これまでに発作を起こしたことがある方は、プレイする前に医師に相談してください。'),
    ('Safety Precautions:', '安全のために：'),
    ('If you experience dizziness, altered vision, eye or muscle twitches, loss of awareness, disorientation, any involuntary movement, or convulsions while playing, IMMEDIATELY discontinue play and consult a doctor.',
     'プレイ中に、めまい、視覚の異常、目や筋肉のけいれん、意識の喪失、見当識の喪失、意図しない体の動き、ひきつけなどが起きたときは、ただちにプレイをやめて医師の診察を受けてください。'),
    ('Play in a well-lit room and take regular breaks', '明るい部屋でプレイし、定期的に休憩してください'),
    ('Avoid playing when you are tired or need sleep', '疲れているときや眠いときはプレイを控えてください'),
    ('By playing the game, you acknowledge and accept the risks related to photosensitive triggers and agree that Aspyr Media is not liable for any health reactions that may occur as a result of playing this game.',
     'このゲームをプレイすることで、光過敏性の誘因にかかわる危険を理解して受け入れ、このゲームのプレイによって生じうる健康上の反応について Aspyr Media が責任を負わないことに同意したものとみなされます。'),
    ('DUNGEONS & DRAGONS is a trademark of Wizards of the Coast LLC and is used with permission.',
     'DUNGEONS & DRAGONS は Wizards of the Coast LLC の商標であり、許諾を得て使用しています。'),
]

# 日本語向けの配置調整（会話・読み込み中のヒントの長文を左寄せにする）
LAYOUT = [
    (r'ui\default\enhanced\ee_cutscene.xml',
     'name="toplistboxtext" align="center"', 'name="toplistboxtext" align="left"'),
    (r'ui\default\enhanced\ee_cutscene.xml',
     'name="bottomlistboxtext" align="center"', 'name="bottomlistboxtext" align="left"'),
    (r'ui\default\enhanced\ee_loading_area.xml',
     "sizetofit=true align=center color='E6E4D0'", "sizetofit=true align=left color='E6E4D0'"),
    (r'ui\default\enhanced\ee_loading_module.xml',
     "sizetofit=true align=center color='E6E4D0'", "sizetofit=true align=left color='E6E4D0'"),
    # ゲーム中のロード画面の見出し（幅 167 では「ゲームを読み込む」が入らない）。タイトル画面の ee_pregame_loadmenu.xml と同じく幅を文字に合わせる
    (r'ui\default\enhanced\ee_loadmenu.xml',
     'name="TITLE_TEXT" strref="6496" x="ALIGN_CENTER" y="ALIGN_CENTER" width="167" height="28"',
     'name="TITLE_TEXT" strref="6496" x="ALIGN_CENTER" y="ALIGN_CENTER" width="DYNAMIC" height="DYNAMIC"'),
]


def esc(s):
    return s.replace('\\', '\\\\').replace('\t', '\\t').replace('\r', '\\r').replace('\n', '\\n')


def main():
    rows, bad = [], 0
    cache = {}

    def src(target):
        p = os.path.join(GAME, BOOT_SRC if target == BOOT else target)
        if p not in cache:
            cache[p] = open(p, 'rb').read().decode('utf-8', 'replace')
        return cache[p]

    for target, name, en, ja in ITEMS:
        s = src(target)
        if name == '*':
            q = re.search(r'text\s*=\s*(["\'])%s\1' % re.escape(en), s).group(0)
            finds = [(q, q.replace(en, ja))]
        else:
            finds = []
            for m in re.finditer(r'text\s*=\s*(["\'])%s\1' % re.escape(en), s):
                a = s.rfind('<', 0, m.start()); b = s.find('>', m.end())
                el = s[a:b]
                nm = re.search(r'name\s*=\s*["\']?([\w]+)', el)
                if name and (not nm or nm.group(1) != name):
                    continue
                if nm and nm.start() < m.start() - a:
                    f = el[nm.start():m.end() - a]
                else:
                    f = el[m.start() - a:(nm.end() if nm else m.end() - a)]
                finds.append((f, f.replace(m.group(0), m.group(0).replace(en, ja))))
        if not finds:
            print('見つからない:', target, name, en); bad += 1
        for f, r in finds:
            if s.count(f) == 0:
                print('件数 0:', target, f); bad += 1
            rows.append((target, f, r))
    s = src(BOOT)
    for en, ja in BOOT_T:
        if s.count(en) != 1:
            print('ブート画面 件数', s.count(en), en[:40]); bad += 1
        rows.append((BOOT, en, ja))
    t2 = r'ui\default\enhanced\ee_bootscreen.xml'
    en = 'DUNGEONS &amp; DRAGONS is a trademark of Wizards of the Coast LLC and is used with permission.'
    if src(t2).count(en) != 1:
        print('旧ブート画面 件数', src(t2).count(en)); bad += 1
    rows.append((t2, en, BOOT_T[-1][1].replace('&', '&amp;')))
    for target, f, r in LAYOUT:
        if src(target).count(f) != 1:
            print('配置 件数', src(target).count(f), target, f); bad += 1
        rows.append((target, f, r))
    # 重複を除く
    seen, out = set(), []
    for r in rows:
        if r not in seen:
            seen.add(r); out.append(r)
    path = os.path.join(ROOT, 'text', 'ui.tsv')
    with open(path, 'w', encoding='utf-8', newline='\n') as fp:
        fp.write('# UI XML の置換表（対象\\t原文\\t訳文）。tools\\make_ui_rules.py で作る。\n')
        for t, f, r in out:
            fp.write('%s\t%s\t%s\n' % (t, esc(f), esc(r)))
    print(len(out), '行', '問題', bad)


main()
