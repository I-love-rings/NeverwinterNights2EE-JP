# 用語集の候補を作る
#  1) 名前の単位（人物名・品物名・区域名・クエスト名・呪文名・特技名など、短いもの）
#  2) 会話に出てくる固有名詞らしい語（文中の大文字始まりの語・連語）と用例
import sys, os, json, re, collections
W = os.path.join(os.path.dirname(__file__), '..', 'work')

NAME_TAGS = ('CREATURE_NAME', 'CREATURE_LASTNAME', 'ITEM_NAME', 'ARE/Name', 'JOURNAL_QUEST_TITLE', 'UTM/LocName',
             'WMP/Points', 'UTP/LocName', 'GIT/Door', 'UTD/LocName', 'GIT/StoreList', 'GIT/Creature', 'GIT/Placeable')
NAME_2DA_COLS = ('.name ', '.feat ', '.plural', '.lower', '.short', '.namestr', '.strref ')

units = [json.loads(l) for l in open(os.path.join(W, 'units.jsonl'), encoding='utf-8')]
names = []
for u in units:
    en = u['en']
    if len(en) > 60 or '\n' in en:
        continue
    tags = ' '.join(u['ctx'])
    is_name = any(t.startswith(NAME_TAGS) for t in u['ctx'])
    if not is_name:
        for t in u['ctx']:
            if t.startswith('2DA'):
                low = t.lower() + ' '
                if any(c in low for c in NAME_2DA_COLS):
                    is_name = True
    if is_name and len(en.split()) <= 8:
        names.append({'u': u['u'], 'en': en, 'ctx': u['ctx'][:2]})

json.dump(names, open(os.path.join(W, 'name_units.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('name units', len(names))

# 固有名詞らしい語
STOP = set('''I A The An And But Or If When What Who Why How Where Yes No Oh Well So We You He She It They This That These Those
My Your His Her Our Their Its Not Do Does Did Is Are Was Were Be Been Have Has Had Will Would Shall Should Can Could May Might
Must Let Then There Here Now Just Very Please Thank Thanks Ah Hmm Hm Hey Okay OK All Any Some Every Each Perhaps Maybe Indeed
Good Great Fine Sir Lady Lord Master Mistress Then Still Even Only Also After Before Once While Though Although Because Since
Until Unless Into Onto Upon With Without Within From For Of In On At By To As Up Down Out Over Under Again Never Always Often
Sometimes Ha Hah Uh Um Er Aye Nay Ye Yer Bah Pah Ugh Huh Wait Look See Come Go Get Take Give Tell Ask Leave Stop Help Kill
Continue Back Attack Fight Run Lie Bluff Diplomacy Intimidate Success Failure Lore Appraise Perform Spellcraft Taunt Influence
Gain Loss Mr Mrs What's I'm I'll I've I'd It's That's There's You're You'll We're We'll They're Don't Can't Won't Isn't Aren't
Doesn't Didn't Wasn't Weren't Haven't Hasn't Shouldn't Wouldn't Couldn't Let's Who's He's She's Here's Where's How's'''.split())

phr = collections.Counter()
ex = {}
for u in units:
    en = re.sub(r'\{[^{}]*\}', ' ', u['en'])
    en = re.sub(r'<[^<>]*>', ' ', en)
    for sent in re.split(r'(?<=[.!?:"])\s+|\n', en):
        toks = re.findall(r"[A-Za-z][A-Za-z'\-]*", sent)
        i = 1
        while i < len(toks):
            t = toks[i]
            if t[0].isupper() and t not in STOP and not t.isupper():
                j = i
                seq = [t]
                while j + 1 < len(toks) and (toks[j + 1][0].isupper() or toks[j + 1] in ('of', 'the')) and toks[j + 1] not in STOP:
                    j += 1
                    seq.append(toks[j])
                while seq and seq[-1] in ('of', 'the'):
                    seq.pop()
                p = ' '.join(seq)
                phr[p] += 1
                if p not in ex and len(sent) < 200:
                    ex[p] = sent.strip()
                i = j + 1
            else:
                i += 1

nameset = set(n['en'] for n in names)
cands = [(p, c) for p, c in phr.items() if c >= 3 and p not in nameset]
cands.sort(key=lambda x: -x[1])
with open(os.path.join(W, 'propernoun_cands.tsv'), 'w', encoding='utf-8', newline='\n') as f:
    for p, c in cands:
        f.write('%s\t%d\t%s\n' % (p, c, ex.get(p, '')))
print('proper noun candidates', len(cands))
