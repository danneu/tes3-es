"""Seed layers/core/tables/player-sex-reviewed.tsv from the A380 audit.

Rows: every slice line (twin if confirmed, else none), the verified critic
and grep misses from dropped.jsonl (twin), the scan's current candidates
(twin, source scan) and the player-sex-keep rulings (none, source keep).
The hash is review_hash of the text the reader judged; a line whose text
changed since is reported.
"""
import glob
import json
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, '/Users/dan/Code/tes3-es')
from tools.layout import tree  # noqa: E402
from tools.checks import player_sex_scan as pss  # noqa: E402
from tools.checks import player_sex_review as review  # noqa: E402
from tools.tree import align, keeps  # noqa: E402

AUD = '/Users/dan/Code/tes3-es/tmp/audit/ps/'
DROP_FROM_CONFIRMED: dict[str, str] = {}  # filled after review
if len(sys.argv) > 1:
    DROP_FROM_CONFIRMED = json.load(open(sys.argv[1]))


def one_line(text: str) -> str:
    return re.sub(r'\s+', ' ', text or '').strip()


def bucket(shape: str) -> str:
    s = shape.lower()
    for key, name in (('choice', 'choice label'), ('plural', 'plural incl. player'),
                      ('pair', 'plural incl. player'), ('tú y yo', 'plural incl. player'),
                      ('relative', 'relative'), ('bless', 'blessing'),
                      ('%pcrace', 'pcrace'), ('third person', 'third person'),
                      ('title', 'title'), ('address', 'address'),
                      ('comparison', 'comparison or group'), ('como', 'comparison or group'),
                      ('uno de', 'comparison or group'), ('partitive', 'comparison or group'),
                      ('membership', 'comparison or group'), ('solo', 'solo'),
                      ('participle', 'participle'), ('adj', 'predicate adj'),
                      ('noun', 'predicate noun'), ('predicat', 'predicate noun')):
        if key in s:
            return name
    return 'other'


layout = tree()
# The live lines, by (plugin, id lower, topic lower).
live: dict[tuple[str, str, str], tuple[dict, str]] = {}
by_id: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
for directory in layout.plugin_dirs('core'):
    for path in sorted(directory.glob('*_Dialogue/*.json')):
        topic = ''
        for rec in align.read_json(str(path)):
            if rec.get('type') == 'Dialogue':
                topic = str(rec.get('id') or '')
            elif rec.get('type') == 'DialogueInfo' and not align.deleted(rec):
                key = (directory.name, str(rec['id']).lower(), topic.lower())
                live[key] = (rec, topic)
                by_id[str(rec['id']).lower()].append(key)


def current_hash(key: tuple[str, str, str]) -> str:
    rec, _topic = live[key]
    return review.review_hash(str(rec.get('text') or ''),
                              pss.choices(str(rec.get('script_text') or '')))


slices = []
for p in sorted(glob.glob(AUD + 'slice-[0-9][0-9][0-9].jsonl')):
    slices += [json.loads(line) for line in open(p)]
dropped = {(x['id']): x for x in map(json.loads, open(AUD + 'dropped.jsonl'))}
confirmed = json.load(open(AUD + 'confirmed.json'))
refuted = {x['id']: x for x in json.load(open(AUD + 'refuted.json'))}
conf_by: dict[tuple[str, str], dict] = {}
conf_id: dict[str, list[dict]] = defaultdict(list)
for x in confirmed:
    conf_by[(x['id'], x['topic'].lower())] = x
    conf_id[x['id']].append(x)

rows: dict[tuple[str, str, str], review.Row] = {}
report = Counter()
changed: list[str] = []
used_conf: set[int] = set()


def add(key, kind, h, verdict, source, words='', shape='', note=''):
    rec, topic = live[key]
    assert key not in rows, key
    rows[key] = review.Row(key[0], str(rec['id']), topic, kind, h, verdict, source,
                           one_line(words), one_line(shape), one_line(note))
    report[(verdict, source)] += 1


for x in slices:
    key = (x['plugin'], x['id'].lower(), x['topic'].lower())
    if key not in live:
        report['slice line gone'] += 1
        continue
    h = review.review_hash(x['spanish'], x['choices'])
    if h != current_hash(key):
        changed.append(x['id'])
    c = conf_by.get((x['id'], x['topic'].lower()))
    if c is None and len(conf_id.get(x['id'], [])) == 1 and len(by_id[x['id'].lower()]) == 1:
        c = conf_id[x['id']][0]  # the reader misnamed the topic
    if c is not None and x['id'] in DROP_FROM_CONFIRMED:
        used_conf.add(id(c))
        add(key, x['type'], h, 'none', 'audit', note='Confirmed by the audit, dropped in A380: '
            + DROP_FROM_CONFIRMED[x['id']])
        continue
    if c is not None:
        used_conf.add(id(c))
        add(key, x['type'], h, 'twin', 'audit', c['words'], bucket(c['shape']),
            c['why'])
    else:
        r = refuted.get(x['id'])
        add(key, x['type'], h, 'none', 'audit',
            note=('Refuted: ' + r['reason']) if r else '')

missing = [x['id'] for x in confirmed if id(x) not in used_conf]
print('confirmed not placed:', missing)

# The critic and grep misses, verified in A380.
MISSES: list[tuple[str, str, str, str, str]] = []  # id, source, words, shape, note


def fam(ids, source, words, shape, note):
    for i in ids.split():
        MISSES.append((i, source, words, shape, note))


fam('8553112497534039 20968120092397631075', 'critic', 'Quieto', 'address',
    'Combat bark to the player ("Hold still!"); a woman is "¡Quieta ahí!".')
fam('6569258142954216586 14942865529457136 3304238363064113841 1729614941100921641 '
    '147916041823015525 120776412849729460 12960262872995410926 3358803196207360 '
    '2044613801192021207', 'critic', 'Este', 'third person',
    '"This warmblood" names the player; she is "Esta sangre caliente".')
fam('1423940912733117866', 'grep', 'Essste', 'third person',
    'The hissing copy of "This warmblood has questions?"; she is "Esssta sangre caliente". '
    'Found by the A380 family check.')
fam('14499195548012823 14753192282223119115 7108303583246417591 723524461063115955 '
    '3832193392770124935 3101466857030583 14470139071812215298 885081952991516541',
    'critic', 'Este', 'third person',
    '"This smoothskin" names the player; she is "Esta piel blanda".')
fam('22441162102881616285 25452327382832225722 119269155873312410 3264230011190871618 '
    '16151254433197817560 16713203031206831881 72319162433229979 3077315737420626181 '
    '1892247277856284 2928126952220522831 738812454229655135 895812509125915722 '
    '203212317953911370 12228140602307028587 1089623381171965918 1197250772200016685 '
    '90297357539423 597812270100249693', 'critic', '', 'third person',
    'A greeting filtered on the player\'s race names her in the third person ("What does '
    'the <race> need?"); she is "la <race>" ("la orca", DECISIONS 390(5)).')
fam('20232273883020722173 162591321721447775 284002876026778570 304593918629620760 '
    '143751281768653257 2893224705169618488 2833324059153279948 12935114581274510019 '
    '10551299274409739 2293985641696011860 17728235652627711086 14841300061475926632 '
    '168220012108815561 439812449101442290 12435165231480619032 248461581209125571 '
    '239342046282283942 294142138358414014', 'critic', '', 'third person',
    '"Can the <race> speak?" names the player by her race; she is "la <race>".')
fam('2529620357142683859 24369105881973822311 463301150181606 1683727766101113432 '
    '3076216628551522148 1756530893588219335 2404124879250084401 161562812084069292 '
    '306968993834226116 10783322393003021689', 'critic', 'Un', 'third person',
    '"<Race>?" labels the player by her race; she is "¿Una <race>?".')
fam('2959622333042417858 14640937459912507', 'critic', 'Un turista', 'third person',
    '"A tourist" is the player; she is "Una turista".')
fam('2368673641568818966 3662322260259291', 'grep', 'Otro turista', 'third person',
    '"Another tourist" is the player; she is "Otra turista". Found by the A380 family check.')
fam('254416073409812717', 'grep', 'otro turista maleducado', 'third person',
    '"another ill-mannered tourist" is the player; she is "otra turista maleducada". '
    'Found by the A380 family check.')
fam('17311307841996924105 28553105861991622585', 'critic', 'uno, encantador', 'predicate adj',
    'A reputation bark about the player phrased with "one"; for her "una ... encantadora".')
fam('727731433219128689 25762287431657027264', 'critic', 'muerto', 'address',
    'A low-health bark to the player ("Half-dead thing!"); she is "¡Medio muerta!".')
fam('140702321059695555 20039323266725704 3251413082970814218 30574481017472787 '
    '31720300371177622304 1853255142486131232 2968517341260345072 189539317100891637 '
    '2211382833189414648', 'critic', 'ladrón', 'third person',
    'A Thief bark: the thief is the player, so she is "ladrona".')
fam('467367331887231260 564528474115875775 152681301860292172 1428931586148709630 '
    '2654439602245224760', 'grep', 'juntos', 'plural incl. player',
    'A female speaker and the player: with a female player both are women, "juntas". '
    'A male speaker\'s "juntos" stays.')
fam('15651222572413527697', 'critic', 'Un argoniano, un argoniano, cliente', 'third person',
    'A race-filtered greeting about the player; she is "¡Una argoniana! ... a una '
    'argoniana... de clienta".')
fam('25981129832825824463', 'critic', 'Otro, estúpido', 'address',
    'Said to a Redoran player; she is "Otra Redoran estúpida". "Redoran" is a House, '
    'not a rank.')
fam('25636243622046123625', 'critic', 'encantador', 'address',
    'Sarcasm at the player after a failed Admire; she is "Qué encantadora".')

RACE_RE = re.compile(r'\b(?:el|al) ([a-zéó]+(?: rojo)?)')
for iid, source, words, shape, note in MISSES:
    x = dropped[iid]
    key = (x['plugin'], iid.lower(), x['topic'].lower())
    if not words:
        words = 'el ' + RACE_RE.search(x['spanish']).group(1)
    h = review.review_hash(x['spanish'], x['choices'])
    if h != current_hash(key):
        changed.append(iid)
    add(key, x['type'], h, 'twin', source, words, shape, note)

# The scan's current candidates: read by the runs that added their rules.
found = pss.scan('core', set())
for c in found.candidates:
    key = (c.plugin, c.male_id.lower(), c.topic.lower())
    rules = sorted({h.split(':', 1)[0] for h in c.hits + c.choice_hits})
    words = '; '.join(h.split(':', 1)[1].replace(' [choice]', '') for h in c.hits + c.choice_hits)
    shape = review.CHOICE_SHAPE if not c.hits else 'scan rule ' + ', '.join(rules)
    add(key, c.kind, current_hash(key), 'twin', 'scan', words, shape,
        'Flagged by the scan\'s rules (' + ', '.join(rules) + ') and read by the run that '
        'added them (STATUS A373-A379).')

# The keep rulings: a line the scan would flag that a run ruled stays.
kept = keeps.read(str(layout.place('core', 'player-sex-keep')), pss.KEEP_COLUMNS)
for row in kept.rows.values():
    keys = by_id.get(row.key[0], [])
    if len(keys) != 1:
        report['keep row not one line'] += 1
        print('keep row skipped:', row.values[0], len(keys))
        continue
    rec, _t = live[keys[0]]
    if pss.tests_pc_sex(rec):
        report['keep row on a split line'] += 1
        print('keep row on a split line:', row.values[0])
        continue
    kind = str((rec.get('data') or {}).get('dialogue_type') or '')
    add(keys[0], kind, current_hash(keys[0]), 'none', 'keep', note=row.note)

order = sorted(rows.values(), key=lambda r: (r.plugin, r.type, r.topic.lower(), int(r.id)
                                             if r.id.isdigit() else 0, r.id))
review.write(str(layout.place('core', 'player-sex-reviewed')), order)
print(report)
print('judged text changed since:', len(changed), changed[:20])
