# 見直し（用語の統一）：手順書の「決まった名前」と食い違う訳を、原文にその語がある単位に限って置き換える。
#   python tools/review_terms.py        … 置き換え候補を数えるだけ（work/review/terms_dry.tsv）
#   python tools/review_terms.py apply  … work/out・work/out_names を書き換え、記録を work/review/terms_applied.tsv に残す
# 規則：(原文の正規表現, [直す前の表記...], 直した後の表記)。直す前の表記は訳の中の部分文字列。
import json, glob, os, re, sys

W = os.path.join(os.path.dirname(__file__), '..', 'work')
R = [
    (r'Harborman', ['港の住人(?!たち)'], 'ハーバーマン'),
    (r'Harbormen', ['港の住人たち', '港の住人'], 'ハーバーメン'),
    (r'^(?!.*Forgotten Realms).*\bthe Realms', ['フォーゴトン・レルム', 'レルムズ', 'レルム'], 'フェイルーン'),
    (r'Reverend Judge', ['司祭判事'], '判事殿'),
    (r'Oleff', ['オレフ'], 'オーレフ'),
    (r'(?i)^(?!.*(?:demon|devil)).*\bfiends?\b(?!ish)', ['悪鬼'], 'フィーンド'),
    (r'(?i)\bred wizards?\b', ['赤い魔術師'], 'レッド・ウィザード'),
    (r'Poruset', ['ポルセット'], 'ポーラセット'),
    (r'Golden Lady', ['黄金の淑女'], '黄金の貴婦人'),
    (r'(?i)\bduergar', ['デュガー', 'デュルガー', 'デュエルガー', 'デゥエルガル', 'ダーガー'], 'ドゥエルガル'),
    (r'(?i)\bgr[ae]y dwar', ['灰色ドワーフ', '灰色のドワーフ'], 'グレイ・ドワーフ'),
    (r'Adreum', ['アドレウ(?!ム)'], 'アドレウム'),
    (r"Sa'Sani", ['サ・サーニ嬢', 'サ・サーニ夫人'], 'レディ・サ・サーニ'),
    (r'\bTarsakh\b', ['ターサク'], 'タルサク'),
    (r'(?<!War)\bHammer\b(?! of)', ['ハンマー(?=の?月|月)'], 'ハマー'),
    (r'(?i)\bbard(?:ic)? (?:song|music)', ['バードの歌', 'バードの音楽'], '呪歌'),
    (r'^(?!.*Mighty Rage).*Greater Rage', ['強激怒', '上級激怒'], '大激怒'),
    (r'^(?!.*Greater Rage).*Mighty Rage', ['(?<!強)大激怒'], '強激怒'),
    (r'(?i)Descriptors?(?:\(s\))?:', ['(?<=\n)(?:分類|特性)(?=[:：])', '^(?:分類|特性)(?=[:：])'], '補足説明'),
    (r'(?i)Components?(?:\(s\))?:', ['(?<=\n)要素(?=[:：])', '^要素(?=[:：])'], '構成要素'),
    (r'Spell Resistance: *Yes', ['(?<=呪文抵抗[:：])あり', '(?<=呪文抵抗[:：] )あり'], '可'),
    (r'Spell Resistance: *No', ['(?<=呪文抵抗[:：])なし', '(?<=呪文抵抗[:：] )なし'], '不可'),
    (r'(?i)\bhuge\b', ['特大'], '超大'),
    (r'(?i)^(?=.{0,60}$)(?=.*(?:trap|trigger)).*\b(?:minor|weak)\b', ['（弱）', '\\(弱\\)'], '（軽度）'),
    (r'(?i)^(?=.{0,60}$)(?=.*(?:trap|trigger)).*\baverage\b', ['（中）', '（普通）', '\\(中\\)'], '（並）'),
    (r'(?i)^(?=.{0,60}$)(?=.*(?:trap|trigger)).*\baverage\b', ['^普通の'], '並の'),
    (r'(?i)^(?=.{0,60}$)(?=.*(?:trap|trigger)).*\bstrong\b', ['（強）', '\\(強\\)'], '（強力）'),
    (r'(?i)^(?=.{0,60}$)(?=.*(?:trap|trigger)).*\bfatal\b', ['（致命的）'], '（致命）'),
    (r'(?i)^(?=.{0,60}$)(?=.*(?:trap|trigger)).*\bfatal\b', ['^致命的な'], '致命の'),
    (r'(?i)^(?=.{0,60}$)(?=.*(?:trap|trigger)).*\bdeadly\b', ['（危険）', '（致命的）', '（致命）'], '（致死）'),
    (r'(?i)^(?=.{0,60}$)(?=.*(?:trap|trigger)).*\bdeadly\b', ['^致命的な'], '致死の'),
    (r'Mystic Theurge', ['ミスティック・シ(?!ーアージ)[ァ-ヶー]+'], 'ミスティック・シーアージ'),
    (r'Myth Drannor', ['ミス・ドラノール', 'ミス・ドラノー'], 'ミス・ドラナー'),
    (r'High Captain', ['大船長', '高位隊長', '筆頭隊長', '最高船長'], 'ハイ・キャプテン'),
    (r"Cat's Grace", ['キャッツ・グレース'], 'キャッツ・グレイス'),
    (r'(?i)low[- ]light vision', ['微光視覚', 'ロー・ライト・ヴィジョン', 'ローライト・ビジョン', '暗所視', '低照度視覚', '微光視'], '夜目'),
    (r'Innate Level', ['(?<=\n)呪文レベル(?=[:：])', '^呪文レベル(?=[:：])'], '固有レベル'),
    (r'(?i)Area of Effect ?/ ?Target', ['効果範囲／目標', '効果範囲/目標'], '効果範囲／対象'),
    (r'(?i)Descriptors?(?:\(s\))?:', ['(?<=\n)識別子(?=[:：])', '^識別子(?=[:：])'], '補足説明'),
    (r'Imaskar', ['イマスカー(?!リ)'], 'イマスカーリ'),
    (r'Thaymount', ['セイ山脈'], 'セイマウント'),
    (r'(?i)\billithid', ['精神喰らい'], 'イリシッド'),
    (r'(?i)^(?!.*ghoul).*\bghasts?\b', ['グール'], 'ガースト'),
    (r'(?i)perfected holy water', ['完成聖水'], '極上聖水'),
    (r'(?i)magic missile', ['魔法の矢'], 'マジック・ミサイル'),
    (r'Harvest Fair', ['収穫祭'], 'ハーヴェスト祭'),
    (r'Market Triangle', ['マーケット・トライアングル'], '市場三角区'),
    (r'Efrem the Stag', ['(?<!牡)鹿のエフレム'], '牡鹿のエフレム'),
    (r"Tempest'?s Fury", ['テンペスト・フューリー'], '嵐の怒り'),
    (r'Lothario', ['ロタリオ'], 'ロサリオ'),
    (r'(?i)countersong', ['対抗の歌', '(?<!呪)対抗歌'], '対抗呪歌'),
    (r'Issani', ['イサーニ'], 'エサーニ'),
    (r'Fihelis', ['フィヘリス'], 'ファイリス'),
    (r'(?i)third crusade', ['第三十字軍'], '第三次十字軍'),
    (r'(?i)spirit core', ['霊の核'], '霊核'),
    (r'Captain Fennesh', ['フェネシュ船長'], 'フェネシュ隊長'),
    (r'Lady Aribeth', ['アリベス卿', 'アリベス嬢'], 'レディ・アリベス'),
    (r"J'Nah", ['ジェナ(?!ー)'], 'ジェイナ'),
    (r'Neverwinter Nights 2', ['ネヴァーウィンター・ナイツ 2', 'ネヴァーウィンター・ナイツ　2'], 'ネヴァーウィンター・ナイツ2'),
    (r'Nurik', ['ニューリック'], 'ニューリク'),
    (r'\bThay', ['サイ(?=の|人|・|$)'], 'セイ'),
    (r'Ivarr', ['(?<!ア)イヴァー'], 'アイヴァー'),
    (r'Ruathym', ['ルアーシム'], 'ルーアシム'),
    (r'(?i)quickbar', ['クイックバー'], 'ホットバー'),
    (r'(?i)^(?!.*frenzied).*\bberserk', ['バーサーカー'], '狂戦士'),
    (r'Sea Reaver Scythe', ['シー・リーヴァー・サイズ'], 'シー・リーヴァーの大鎌'),
    (r'(?i)\bscythe', ['サイズ'], '大鎌'),
    (r'\bKana\b', ['(?<![ァ-ヶー・])カナ(?![ァ-ヶー])'], 'カーナ'),
    (r'(?i)threshold compass', ['境界のコンパス'], '境界の羅針盤'),
    (r'(?i)frost weapon', ['氷の武器'], '冷気の武器'),
    (r'Zerthimon', ['ゼルシモン'], 'ザーサモン'),
    (r'Shaundakul', ['シャウンダクル'], 'ショーンダクル'),
    (r'Arvahn', ['アーヴァン(?!ー)'], 'アーヴァーン'),
    (r'Yusev', ['ユセヴ'], 'ユーセヴ'),
    (r'\bLarim\b', ['ラリム'], 'レアレム'),
    (r'Triath', ['トライアス'], 'トリアス'),
    (r'Zokan Thunderer', ['雷鳴を轟かすものゾーカン'], '雷鳴のゾーカン'),
    (r"(?i)blacksmith's workbench", ['鍛冶屋の作業台'], '鍛冶の作業台'),
    (r'\bVolo\b', ['ヴォロ(?!サンプ|マー|ー)'], 'ヴォーロ'),
    (r'Iltkazar', ['イルトカザール'], 'イルトカザー'),
    (r'Alagondar', ['アラゴナー'], 'アラゴンダー'),
    (r'Fort Locke', ['フォート・ロック'], 'ロック砦'),
    (r'Morninglord', ['モーニングロード'], '暁の主'),
    (r"Nas'Sirin", ['ナ・シリン'], 'ナス・シリン'),
    (r'\bMarkus\b', ['マーカス'], 'マルクス'),
    (r'(?i)^(?!.*(?:\bhells?\b|infernal)).*\bAbyss\b', ['(?<!九層)地獄(?!界)'], 'アビス'),
    (r'Wailing Death', ['嘆きの死病'], '嘆きの死'),
    (r'Wailing Wench', ['泣き女亭'], '泣き女の酒場'),
    (r'Many-Starred', ['星々の外套'], '満天の外套'),
    (r'Mulsantir', ['ムルサンティア'], 'マルサンティア'),
    (r'(?i)^(?!.*(?:conjur|summon)).*\bevocation', ['召喚術'], '力術'),
    (r'All-Seeing', ['すべてを見る者'], '全てを見る者'),
    (r'(?i)\bvampires?\b(?! ?(?:touch|ic))', ['ヴァンパイア(?!・)'], '吸血鬼'),
    (r'(?i)spirit[- ]?eat', ['霊喰い', '霊喰らい'], '魂喰らい'),
    (r'\bthe Three\b', ['三柱の女神', '三柱'], '三女神'),
    (r'(?i)\bbarrows?\b', ['塚山', '(?<![墳])塚'], '墳墓'),
    (r'\bVault\b', ['下層地下聖所', '下層収蔵庫'], '下層宝物庫'),
    (r'\bVault\b', ['地下聖所', '収蔵庫', '地下墓所'], '宝物庫'),
    (r"(?i)death god's vault|dead god's vault", ['死の神の宝物庫'], '死せる神の宝物庫'),
    (r'(?i)^(?!.*(?:devil|fiend|demonolog|evil)).*\bdemon(s|ess|esses)?\b', ['悪魔'], 'デーモン'),
    (r'Academy', ['ネヴァーウィンター・アカデミー', 'ネヴァーウィンターアカデミー', 'ネヴァーウィンター学院'], 'ネヴァーウィンター士官学校'),
    (r'(?<!Thayan )Academy(?! of Shapers)', ['アカデミー'], '士官学校'),
    (r'Katalmach', ['カタルマッハ'], 'カタルマク'),
    (r'Logram', ['ローグリム'], 'ログラム'),
    (r'Bonegnasher', ['ボーングナッシャー'], 'ボーンナッシャー'),
    (r'Kaleil|Kaelil', ['ケイリル'], 'カレイル'),
    (r'Merdelain', ['メルデレイン', 'メルデライン'], 'メアデレイン'),
    (r'[Bb]ladeling', ['ブレイドリング'], 'ブレードリング'),
    (r'Sunken Flagon', ['サンケン・フラゴン'], '沈んだ大杯亭'),
    (r'Cyran', ['サイラン', 'シラン(?!ス)'], 'シーラン'),
    (r'Solace Glade', ['ソレイス空き地', 'ソレイスの空き地'], '安らぎの草地'),
    (r'Cloaktower', ['外套の塔'], 'クロークタワー'),
    (r'[Bb]last [Gg]lobe', ['ブラストグローブ', 'ブラスト・グローブ'], '爆裂球'),
    (r'[Bb]aatezu', ['バアトゥ', 'バアテズ', 'バーテズ(?!ゥ)'], 'バーテズゥ'),
    (r'Host ?[Tt]ower', ['(秘術の)?ホストタワー', '(秘術の)?ホスト・タワー'], '秘術の主塔'),
    (r'Silken Sisters', ['シルケン・シスターズ'], '絹の姉妹'),
    (r'Kaji', ['カージ'], 'カジ'),
    (r'Gannayev', ['ガンナイェフ'], 'ガナイエフ'),
    (r'[Zz]erth', ['ザース'], 'ゼルス'),
    (r'Weeping Willow', ['泣き柳亭'], 'しだれ柳亭'),
    (r'Smite Infidel', ['異教徒を討つ一撃'], '異教徒への一撃'),
    (r'Mystic Theurge', ['ミスティック・シューリジ'], 'ミスティック・シーアージ'),
    (r'[Ee]rinyes', ['エリニュエス'], 'エリニュス'),
    (r'Yusev', ['ユーセフ'], 'ユーセヴ'),
    (r'Frost Weapon', ['氷結の武器'], '冷気の武器'),
    (r'Chok(e|ing) Powder', ['咳き込みの粉'], '窒息の粉'),
    (r'Elk [Tt]ribe', ['ヘラジカ族'], 'エルク族'),
    (r'Zokan', ['ゾカン'], 'ゾーカン'),
    (r'Ulfang', ['ウルファン(?!グ)'], 'ウルファング'),
    (r'Myth Drannor', ['ミス・ドラノア'], 'ミス・ドラナー'),
    (r'Threshold Compass', ['境界のコンパス'], '境界の羅針盤'),
    (r'Song Path', ['歌の小道'], '歌の道'),
    (r'Hollows', ['ホロウズ'], 'ホローズ'),
    (r'Alchemical Silver', ['錬金銀'], '錬金術銀'),
    (r'Hotbar|Quick ?[Bb]ar', ['クイックバー', 'クイック・バー'], 'ホットバー'),
    (r'High Captain', ['筆頭隊長'], 'ハイ・キャプテン'),
    (r'Hin Fist', ['ヒン拳の手袋', 'ハーフリングの拳の手袋'], 'ヒンの拳の手袋'),
    (r'Magic Missile', ['魔法の矢'], 'マジック・ミサイル'),
    (r'Fireball', ['火球'], 'ファイアーボール'),
    (r"Fox's Cunning", ['狐の狡知'], 'フォクシズ・カニング'),
    (r'Improved Knockdown', ['上級転倒'], '転倒強化'),
    (r'the Track', ['追跡亭'], '競走場'),
    (r'Camp Routine', ['野営作法'], '野営の心得'),
    (r'Superior Flank', ['優れた挟撃'], '上級挟撃'),
    (r'[Dd]ark [Dd]warf|[Dd]ark [Dd]warves', ['暗黒ドワーフ'], 'ダーク・ドワーフ'),
    (r'Hide Boots', ['革のブーツ'], '獣皮のブーツ'),
    (r'Waverender', ['波裂き', 'ウェーブレンダー'], '波砕き'),
    (r'Lady of the Deeps', ['深海の淑女'], '深淵の貴婦人'),
    (r'Illusk|Ilusk', ['イルスク'], 'イラスク'),
    (r'Bitch Queen', ['雌犬女王'], '性悪女王'),
    (r'[Ss]pirit-?[Ee]ater', ['霊喰らい'], '魂喰らい'),
    (r'[Oo]rglash', ['オーグラシュ'], 'オーグラッシュ'),
    (r'^(?!.*[Tt]he Many\b).*One of Many', ['多なる者(?!たち)'], '多なる一者'),
    (r'[Dd]evil', ['デヴィル'], 'デビル'),
    (r'Imaskari', ['イマスカリ'], 'イマスカーリ'),
    (r'Double Eagle', ['『ダブル・イーグル』号'], 'ダブル・イーグル号'),
    (r'Avernus', ['アヴァーナス'], 'アヴェルヌス'),
    (r'Shadow Reaver', ['影の刈り手'], 'シャドウ・リーヴァー'),
    (r'Still Lord', ['静止の主'], '静かなる主'),
    (r'Red ?[Ff]allow', ['レッドフォローズ・ウォッチ', 'レッドフォロー・ウォッチ'], 'レッド・ファロー・ウォッチ'),
    (r'Gann-of-Dreams', ['夢のガン'], '夢歩きのガン'),
    (r'Angh?arradh', ['アンガラッド'], 'アンガーラス'),
    (r'Planetar', ['プラネターア'], 'プラネター'),
    (r'Captain Fennesh', ['フェネシュ船長'], 'フェネシュ隊長'),
    (r'[Tt]rade [Bb]ars', ['交易バー'], '交易用延べ棒'),
    (r'\bMajor\b', ['最上級'], '中級'),
    (r'Innate Level', ['生得レベル'], '固有レベル'),
    (r'Descriptor', ['デスクリプター'], '補足説明'),
]
# MotB のサフィーヤの学院（造り手と縛り手の学院）を指す Academy。士官学校にしない
SHAPERS = {81100, 86332, 86751, 90302, 90309, 100403, 103785}
# ネヴァーウィンターの Academy なのに「学院」と訳した単位（カーラ・シドニー・ガリウスほか）
NWACAD = {65937, 40446, 40964, 50808, 48787, 49468, 49475, 58406, 58408, 61124, 61126, 61129, 61131, 61148,
          61152, 61160, 61185, 61186, 61189, 61196, 61204, 61251, 61256, 73924, 38830, 38828}
SKIP = {14532}
# 人物の肩書きの Commander（指揮官 → 司令官）。投石機の指揮官などの種別名はそのまま
COMMANDER = {31671, 32312, 32321, 32327, 32328, 32333, 32338, 32340, 34535, 34596, 14950, 15040}
DEMON = re.compile(r'(?i)\bdemons?\b')
DEVIL = re.compile(r'(?i)\bdevils?\b')
WATCH = re.compile(r'\bWatch(man|men)?\b|\b[Tt]he watch\b|\bwatch(man|men)\b')  # Adventurer's Academy（別の学校）。今の訳のまま
CR = [(re.compile(e, re.S), [re.compile(w) for w in ws], r) for e, ws, r in R]

def term_fix(u, e, refs, ja, tag='', log=None):
    """一単位の訳に用語の規則を当てる（review_merge.py からも使う）"""
    if log is None:
        log = []
    for ce, cws, r in CR:
        if u in SKIP and 'Academy' in ce.pattern:
            continue
        if u in SHAPERS and 'Academy' in ce.pattern:
            r = '学院'
        if not ce.search(e):
            continue
        for cw in cws:
            if cw.search(ja):
                new = cw.sub(r, ja)
                if new != ja:
                    log.append((tag, u, cw.pattern, r, ja, new))
                    ja = new
    if u in COMMANDER and '指揮官' in ja:
        new = ja.replace('指揮官', '司令官')
        log.append((tag, u, '指揮官', '司令官', ja, new)); ja = new
    if WATCH.search(e):
        # Watch：MoW（westgate.tlk）は市警備隊、ほか（本編ほか）は衛兵隊
        if refs and all(r.startswith('w:') for r in refs):
            pairs = [('(?<!市)(衛兵隊|警備隊)', '市警備隊')]
        else:
            pairs = [('市警備隊|警備隊', '衛兵隊'), ('警備兵', '衛兵')]
        for a, b in pairs:
            new = re.sub(a, b, ja)
            if new != ja:
                log.append((tag, u, a, b, ja, new)); ja = new
    # 影響力の札の書式（文体ガイド：[Xの影響力 +1]、[影響力上昇：X]）
    for a, b in [(r'\[([ァ-ヶー・]+)(?:の|\u3000|)影響力 ?([+-]\d)\]', r'[\1の影響力 \2]'),
                 (r'\[影響力(上昇|低下|失敗)：多なる者\]', r'[影響力\1：多なる一者]')]:
        new = re.sub(a, b, ja)
        if new != ja:
            log.append((tag, u, a, b, ja, new)); ja = new
    # demon と devil が並ぶ文：「悪魔」がどちらを指すかを相方の訳語から決める
    if DEMON.search(e) and DEVIL.search(e) and '悪魔' in ja:
        if 'デビル' in ja and 'デーモン' not in ja:
            pairs = [('(?<!大)悪魔', 'デーモン')]
        elif 'デーモン' in ja and 'デビル' not in ja:
            pairs = [('(?<!大)悪魔', 'デビル')]
        elif '魔神' in ja and 'デビル' not in ja and 'デーモン' not in ja:
            pairs = [('悪魔', 'デーモン'), ('魔神', 'デビル')]
        else:
            pairs = []
        for a, b in pairs:
            new = re.sub(a, b, ja)
            if new != ja:
                log.append((tag, u, a, b, ja, new)); ja = new
    if u in NWACAD and '学院' in ja:
        new = ja.replace('学院', '士官学校')
        log.append((tag, u, '学院', '士官学校', ja, new))
        ja = new
    return ja


def main():
    apply = len(sys.argv) > 1 and sys.argv[1] == 'apply'
    en = {}; refs = {}
    for l in open(os.path.join(W, 'units.jsonl'), encoding='utf-8'):
        d = json.loads(l); en[d['u']] = d['en']; refs[d['u']] = d['refs']
    os.makedirs(os.path.join(W, 'review'), exist_ok=True)
    log = []
    files = sorted(glob.glob(os.path.join(W, 'out', 'c*.jsonl'))) + sorted(glob.glob(os.path.join(W, 'out_names', '*.jsonl')))
    for p in files:
        lines = open(p, encoding='utf-8').read().split('\n')
        changed = False
        for i, l in enumerate(lines):
            if not l.strip():
                continue
            d = json.loads(l)
            e = en.get(d['u'], '')
            ja = term_fix(d['u'], e, refs.get(d['u']), d['ja'], os.path.basename(p), log)
            if ja != d['ja']:
                d['ja'] = ja
                lines[i] = json.dumps(d, ensure_ascii=False)
                changed = True
        if apply and changed:
            open(p, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))
    name = 'terms_applied.tsv' if apply else 'terms_dry.tsv'
    with open(os.path.join(W, 'review', name), 'w', encoding='utf-8') as f:
        for x in log:
            f.write('\t'.join(str(v).replace('\n', '\\n') for v in x) + '\n')
    from collections import Counter
    c = Counter((x[2], x[3]) for x in log)
    for k, v in c.most_common():
        print(v, k[0], '→', k[1])
    print('合計', len(log), '件', '（書き換えた）' if apply else '（数えただけ）')

if __name__ == '__main__':
    main()
