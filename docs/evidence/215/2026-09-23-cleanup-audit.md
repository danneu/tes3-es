# Cleanup audit, 2026-09-23

Read-only audit of the defects no gate models. Nothing in src/, terms/ or
the docs was edited. Source data: tmp/aligned.tsv, rebuilt from the current
src/ with `python3 scripts/align.py`. `just align` failed at first because the
.esm files had moved from the MW_DATA default; the audit used the
tmp/en/*.json converted on Sep 12. The default now points at
~/Documents/morrowind-goty/Data Files, and a full `just align` from the ESMs
gives the same 44970 fields, so the audit data stands.

The per-class sections below were written by four subagents. Their helper
scripts and raw hit lists are in scratch/20260923-audit-parts/work/.

## Ranking by player visibility

| Rank | Finding | Class | Count | Route |
|---|---|---|---|---|
| 1 | "la Libro de planos de Kagrenac" in main-quest dialogue | 5 | 15 lines | script sweep |
| 2 | Vivec signposts disagree with the cell names and the prose; birthsign "El Lord" | 1 | about 5 records | owner decision, then sweep |
| 3 | One NPC says the same English line two ways; settled decisions regressed (sneeze, "De acuerdo" against DECISIONS 132(2), 56(4), 194(2)) | 2 | 115 groups, 450 records | sweep for the regressions, workflow batch for the rest |
| 4 | Topic ids `Mara` and `guar` paint links inside "maravilla" and "guardia", a gap in the collision tool | 7 | about 86 + about 213 lines (guar overcounted) | tool fix, then owner decision |
| 5 | Other agreement errors ("las penumbra alada", "Los ghoul"), "Valbrandr draugr" health bar, Boderi "el cantinero" | 5, 3, 2 | about 8 | script sweep |
| 6 | Names over 31 characters | 6 | 2 | hand fix (DECISIONS 25, 157(5)) |
| 7 | English-style passive "ser + participle + por" and "asumir que" | 4 | 108 + 10 records (94 in books) | books join the pass 6 book queue; about 18 dialogue lines go in a workflow batch |
| 8 | Dialogue that adds content the English lacks | 6 | about 12 | workflow batch |
| 9 | Stale tooling: dead allow and exception rows, citations of deleted scripts, ratchet header | 8 | about 90 rows | script sweep and owner decisions |

Left alone on purpose:
- About 550 twin groups where different NPCs word the same lore line slightly differently. Players effectively never notice them.
- The topic-id hits already accepted by DECISIONS 206(2) and 206(3).
- The stale variety-keep rows kept by TOOLING 181(3).

## Three items to do first

1. **One script sweep for the mechanical errors.** No judgment is needed for:
   - the Kagrenac article (15 lines)
   - the other agreement errors
   - "Draugr de Valbrandr"
   - Boderi Farano
   - the regressions of DECISIONS 56(4), 132(2) and 194(2)
   - the 20 twin groups that differ only by punctuation or accents

   Run checks.sh, then make one commit per concern.
2. **Owner decisions, one at a time, then a second sweep:**
   - the Vivec signposts (recommendation: follow the cells, "Canton Extranjero" and "Sala de la Justicia")
   - "El Lord"
   - "Tanto diabolico" against "Tanto Maligno"
   - capitalisation of epithets such as "Diosa de la Belleza"
3. **Fix scripts/topic_collisions.py, then decide `Mara` and `guar`:**
   - add non-word topic ids to the candidate list
   - honour the cell filter
   - prune its 445 stale rows
   - make `just topic-collisions` work without the ESMs

   Then recount `Mara` and `guar` and put their renames to the owner.

Next, and optional: a ratchet gate for one speaker saying a line two ways,
added before the class 2 workflow batch so the drift cannot grow back.

---

# Audit classes 1-2: glossary gaps and divergent twins (2026-09-23)

Read-only. Source: `tmp/aligned.tsv` as built; scripts and raw output in
`scratch/20260923-audit-parts/work/` (`audit12.py` -> `class1.tsv`,
`class2.tsv`; `names_in_prose.py` -> `class1b.tsv`). Speaker filters come
from the Spanish plugins (last plugin wins).

## Class 1: glossary gaps (names)

Count: 413 English record names (name and rank_names fields, all types except
dialogue and cells) occur in 2+ records with no matching form in
`terms/core/collection.json`. **0 of them have 2+ Spanish renderings**, not
even a case or accent split. Every repeated name renders one way (DECISIONS 11
and the pass 7 closing, DECISIONS 159, hold). So the gap is paperwork:
these names have no term entry, but no record disagrees.

Names quoted in prose: see "Class 1b" below.

Recommended fix: none needed for consistency. Optional: a script that
generates term entries for the 413 so later edits are checked. That is a
script sweep, but DECISIONS 159 limited pass 7's terms to the name families it
reviewed. Adding them is an owner decision, and a low-value one.

Player visibility: nil for record-to-record names. Class 1b is where the
visible gaps are.

### Class 1b: untermed names quoted in prose (`class1b.tsv`)

Names checked: those of 2+ words, capitalized, whose Spanish differs from the
English, excluding Npc/Cell names. 312 of them are quoted in 2+ prose
records. For **71**, at least one prose record does not carry the record's
Spanish name. Many of these are inflection or paraphrase noise. The real
findings are these:

- **Vivec signposts disagree with the cells and all prose.** The Activators `Ex_V_sign_fq_01` "Barrio extranjero", `Ex_V_sign_hallj_01` "Sala de justicia" and the Hall of Wisdom sign "Sala de sabiduría" contradict every prose mention. Prose uses "Cantón Extranjero" (163 prose records, including bk_guide_to_vivec, bk_charterfg and bk_chartermg), "Sala de la Justicia" (67) and "Sala de la Sabiduría" (52), and so do the cell names (`1386_Vivec_Sala_de_la_Justicia`, `1388_Vivec_Sala_de_la_Sabiduría`). The signs are the outlier. Fix: script sweep of the sign Activator names to the cell names (DECISIONS 14 precedent: a place follows its cell name). High visibility: every player in Vivec reads them.
- **Devil Tanto.** The weapon `devil tanto` is "Tanto diabólico", but the quest topic is "Tanto Maligno de Anareren" and the 9 prose lines follow the topic. Fix: owner decision, since renaming the topic goes through `rename_topic.py`. Recommend the item follow the topic (keep "Tanto maligno"), because the topic already links in 9 lines.
- **Mage Ring / Thief Ring / Feather Ring and the Ring of Sanguine ... family.** The item names say "Anillo del mago" and "Anillo del ladrón"; the 20 prose lines say "anillo de mago" and "anillo de ladrón". Fix: script sweep of the two item names to "Anillo de mago/ladrón". Medium visibility.
- **Birthsigns The Lord / The Lady.** The Birthsign `Trollkin` name is "El Lord"; prose says "el Señor" (12 of 13). "The Lady" is "La Doncella" in 13 of 14 records. Fix: owner decision on "El Lord", which reads as an untranslated English word (recommend "El Señor"). Visible at character creation, so every player sees it.
- "Telvanni Sorcerer": the banner Activator reads "Brujo Telvanni" and prose reads "hechicero Telvanni" (7 of 8). Low visibility; a sweep of the banner name.

Class 1 routing: the signpost, ring and banner fixes are script sweeps (about 6
records plus terms entries); Devil Tanto and El Lord are owner decisions.

## Class 2: identical English, different Spanish (twins)

Count: 802 twin groups (identical English `text`/`description`) whose
Spanish differs, covering 3117 records. Classified by `audit12.py`:

| class | groups | records | verdict |
|---|---|---|---|
| drift (real wording differences) | 671 | 2274 | findings; see below |
| bark-short (one- or two-word sounds: Grunt., Groan., Hiss., Arrgh!) | 53 | 528 | mostly deliberate: DECISIONS 194(1) says sibling bark sounds are "varied across sibling records". Skipped, except the sneeze (example 1) |
| punct/case/accent only | 20 | 109 | findings; mechanical |
| gender, sex filter differs | 37 | 83 | genuine variants, no action |
| gender, no sex filter | 7 | 43 | mostly genuine (item gender via ItemType, female speaker by id); 1 error (example 3) |
| faction article (del/de la %Faction by speaker faction) | 7 | 66 | genuine: the article agrees with the faction, which the fac= filter fixes |
| book copies (_open, _oh, _01 variants of one book) | 7 | 14 | findings: DECISIONS 11 intent (copies carry the same Spanish) |

Within drift: 115 groups (450 records) have **one speaker saying the same
English line two ways**. A player who repeats the choice or reloads will
notice these. 103 groups are journal entries or quest-flagged lines.

### Ten clearest examples

1. **Sneeze contradicts DECISIONS 194(2)**, which says the sneeze is "¡Ah... ah... AH... ACHÍS!" in every one of its twins. "Ah... ah... AH... CHOOOO!" (31 records, Bloodmoon Nords) has 4 renderings: "¡Ah... ah... AH... ACHÍS!" (majority), "Ah... ah... AH... CHIIIIS!" (1110872801380812237), "¡...CHIIIIS!" (2440412797555026052, 2994694242423829522), "Ah... ah... AH... CHHHÍSSSS!" (28285631464613210, 342815413258226002). Fix: script sweep to the decided form.
2. **"Very well. Here you are." contradicts DECISIONS 132(2)**, which says all 17 Carnius Magius twins are "Muy bien. Aquí tienes.". The Spanish plugin `0649_certificado_de_acciones.json` has 10 "De acuerdo. Aquí tienes." against 7 "Muy bien." (for example 11141560120211131 and 1457521156191643948). All are spk=Carnius Magius, Choice+ItemType+JournalType. The Stalhrim smith twins (`0703`, `0665`) also read "De acuerdo". Fix: script sweep to the decided form.
3. **Wrong gender for Boderi Farano**. EN "Boderi Farano, the publican of the Ald Skar Inn, says that Hassour Zainsubani has many books..." is "la cantinera" in 1982929070831125925 (A1_11_ZainsubaniGift) but "el cantinero" in 2922011857243218023 (A1_11_ZainsubaniInformant, journal index 10). The NPC `boderi farano` wears common_skirt_02, and this is a main-quest journal line. Fix: one-record edit to "la cantinera".
4. **"Very well. Carry on." contradicts DECISIONS 56(4)** ("Muy bien. Continúa." stays). Synnolian Tunifus has 7 twins split between "Muy bien. Continúa." and "De acuerdo. Continúa." (10439145182973510307, 29129127681147515714). Iulus Truptor's "Very well. Carry on, %Rank %PCName." has "Muy bien. Continúa" once (17675110116214571) and "De acuerdo. Adelante" in the rest (201286021843730032...). Fix: script sweep to "Muy bien. Continúa".
5. **Cured Sixth House sleepers**. "I feel as though I've just awakened from a dream... a terrible dream of the Sixth House." (31 records, JournalType) splits "Me siento como si acabara de despertar de un sueño... un sueño terrible" against "Siento como si... un terrible sueño" (115955880100468559 Rararyn Radarys, 133891350336551420 Dravasa Andrethi). The same speaker, Dravasa, appears on both sides. The companion line "Thank you again. I will tell everyone I know how you have saved my life." (30) splits the same way (outlier 1708521252295971279 Dralas Gilu). A player curing several sleepers sees both. Fix: sweep to the majority; the minority wordings are the calque-ish ones.
6. **Same-NPC expulsion and refusal lines**. Odral Helvi's "I don't think so. You've been expelled..." has 4 renderings ("Te han expulsado / Has sido expulsado / Te expulsaron"; 107868896148242806, 2481256501198818341, 29410575965254179). Aengoth's "You've been kicked out of the Guild" has 3 (165721352238421558, 206262335923150218, 3222036221572711362). Eno Hlaalu's Thread line splits "¿Vas a devolver este Hilo?" / "¿Devolverás...?" (18857239281542421776, 22 records). "Has sido expulsado" is the passive DECISIONS 63/66 moved away from. Fix: workflow batch over the 115 same-speaker groups, one pick per group.
7. **Charity-drive quest (Imperial Cult donations)**. "You have my contribution." (17) splits "Ya tienes" / "Aquí tienes mi contribución" (1162730702777717250 against 1800732087214763933). "It's a worthy cause. Sorry, but this is all I can afford." (11) splits "Es una causa loable... ofrecerte" / "Es una buena causa... me puedo permitir" (12644875293254562 against 12743296872533228986). "...such a worthy cause" splits "loable" / "noble". One quest, many donors in a row, so this is highly visible to anyone doing it. Fix: workflow batch (pick one reading per line).
8. **Mechanical slips inside the punct/case class** (20 groups): missing accents "donde" (3534229361829120414), "que tipo" (1509213898217617999, 2938231681156227809), "Cual" (917422659579428547), "Como estás" (3126826091133031655); "¿...cara?." (2169071376711768); "Grrrr!" without ¡ (10819118262520816930, 32137175498021017); "¡Oh, OTRA VEZ no" without ! (23341237522718923254); double space before "guardia rojo" (110741572178082253); "medio-muerto" (27191425523200831); missing vocative comma "¡Hola %PCName!" (1096389554765712). Fix: script sweep to the correct twin. Each case is unambiguous.
9. **Casing drift in a proper-noun epithet**. "Dibella, the Goddess of Beauty..." (6) reads "la Diosa de la Belleza" in some twins and "la diosa de la belleza" in others. Also "Caramillo Dorado" against "Caramillo dorado" (31027150472080526793) in the martial-arts societies line. Fix: owner call on the epithet casing (DECISIONS 30/46 lean toward lower case), then a sweep.
10. **Book copies differ**. `sc_icarianflight` "DESDE LA TIERRA HASTA EL AIRE...Y VOLVER." against `sc_savagetyranny` "DE LA TIERRA AL ÉTER... Y DE REGRESO." (the same English heading; "Aether" is éter). `bk_briefhistoryofwood` and `_01` differ in whitespace and "¡La Madera". Five more pairs differ deeper in the body (`bookskill_destruction5`/`_open`, `bk_corpsepreperation1_c`/`_o`, `bk_briefhistoryempire2`/`_oh`, `bk_bartendersguide`/`_01`, `bk_aedra_tarer_unique`/`bk_aedraanddaedra`). Fix: when the books pass reaches each pair, the reviewed copy overwrites the other. That is a script sweep, but only after the books run, since the book-unit dedupe already treats them as one unit.

Also seen, and lower value: "What can I do for you, %PCRank?" (17) has 3
wordings split by faction ("¿En qué puedo servirte / ayudarte / Qué puedo
hacer por ti"). These could be deliberate register; owner call. Worded
barks such as "Get out of here!" (23, 5 wordings) and "Go ahead." (12) sit
outside 194(1), which covers sounds only, but variety across different
races' generic barks is harmless.

### Recommended fix and routing

- Script sweeps (majority or decided form, full-text match so twins move together, with `spell-nofix.txt`/`variety-keep.txt` records excluded): examples 1, 2, 3, 4, 8. About 60 records. Cheap and certain.
- Workflow batch (`translate-batches`, Opus writer): the 115 same-speaker drift groups (450 records) plus the journal and quest twins. The brief: "pick one rendering per group, prefer the one already matching the brief; no new wording unless every candidate is wrong". A `batch.py` unit per twin group, with the twins listed. Examples 5, 6 and 7 fall here.
- Owner decisions: epithet casing (9); whether faction-split greetings (%PCRank) keep their variety; whether to extend the conventions rule ("identical English and filters get identical Spanish", STATUS conventions) into a gate. A `dupes`-style ratchet on same-speaker twin divergence would stop regressions like 132(2) and 56(4) returning.
- Leave alone: the 53 bark-sound groups (DECISIONS 194(1)), gender and faction-article variants, and cross-speaker drift in long lore lines (about 450 groups). These are different NPCs saying the same thing a little differently, which a player almost never compares.

Player visibility: the same-speaker and quest-sequence groups (about 120
groups) are noticeable to a careful player. The sleepers, the donation quest
and Carnius's certificate purchases repeat the line in close succession. The
Boderi gender slip is in the main-quest journal, so every player gets it, but
only a Spanish reader who knows she is a woman spots it. The rest of the drift
is effectively invisible.
# Audit classes 3 and 4 (2026-09-23)

Source: tmp/aligned.tsv (as built), src/ speaker ids. Script:
scratch/20260923-audit-parts/work/audit34.py; raw hits in work/same.tsv,
fw.tsv, calq.tsv, drift.tsv. Read-only; nothing in src/ touched.

## Class 3 -- untranslated or half-translated fields

Count: 1 real player-visible defect. Everything else is settled or invisible.

- Spanish == English: 1999 rows. 1854 Npc names (Orc gro-/gra- names,
  Dunmer names), 59 Creature names (Dagoth X, unique names), 33 GameSettings
  (key captions, summon ids: DECISIONS 12), Magic Cards / Daedric cipher
  books, faction names (Morag Tong, Camonna Tong), Latin (Ordo Legionis,
  Sanies Lupinus, Hypha Facia: spell-allow.txt), Feyfolken I-III. All
  legitimate.
- English function words in Spanish outside topic ids / cell names: 0 real
  hits. The 54 raw fw.tsv hits are artifacts of stripping names as
  substrings; re-checking against the full text leaves only test_stats.
  A second sweep for 40 English words that are not Spanish homographs (please,
  sir, yes, but, when, they, would, ...) also found 0.
- Mixing languages mid-sentence: 0 found.

Examples (all there are):

1. Creature draugr_valbrandr name "Valbrandr draugr" (EN "Valbrandr draugr").
   DEFECT: English word order, shown on the health bar/tooltip. All 11 dialogue
   and journal mentions and the live topic say "draugr de Valbrandr"
   (Bloodmoon 24_Dialogue/0678_draugr_de_Valbrandr.json, BM_Ingmar). Fix:
   name -> "Draugr de Valbrandr". One field; no owner call needed (the
   topic and run 45, DECISIONS around line 1294, already settle the form).
2. Spell bm_frstgnt "Karstaag Resists1", bm_huntresist/bm_spdresist/
   bm_strresist "Hircine Resists1": hidden creature abilities, kept English
   by DECISIONS 152 (terms hircine-resists1.spell). Skip.
3. Activator test_stats "I setup your stats and stuff"; Npc bm_snowarmortest,
   bm_snowarmortest_2, chappy_test_guy: developer test records, DECISIONS 12. Skip.
4. DialogueInfo 27661591012577050 / 29197327062101525619 / 550913398236279689 /
   9903305412148016881 "MARK/CHAPPY/KEN/GAVIN: Tribunal Dialogs Above": dev
   separator lines, never spoken. Skip.
5. DialogueInfo 127211162923816113, 32015794050111807 "Var var var.": same in
   EN; placeholder. Skip.
6. Class noble description "NPC Noble": NPC-only class, description never
   shown to the player. Optional cosmetic ("Noble (PNJ)"), not worth a row.
7. GameSetting skeyname_* (31 rows: "Numpad 7", "Scroll Lock", "Left Win"...):
   DECISIONS 12 allowlists key captions. Skip.
8. GameSetting smagicgoldensaintid / smagicwingedtwilightid: engine ids,
   DECISIONS 12. Skip.

Recommended work: one-field fix of draugr_valbrandr (script-free hand edit,
or fold into the next names run). Not a sweep, not a batch, no owner decision.
Visibility: medium-low -- one Bloodmoon quest creature, seen in combat.

## Class 4 -- calques and GUIDELINES violations outside `just variety`

- vosotros outside variety-keep.txt: 0 (`just variety`: 0 hits; note it
  reports 10 stale keep lines for the 36 Lessons, a bookkeeping item for
  whoever owns variety-keep.txt, not a translation defect).
- usted/tu drift within one speaker: 0. There is no "usted" in any
  DialogueInfo text at all, so no speaker can drift (DECISIONS 1/39 tu rule
  holds). Book address follows DECISIONS 42 and was not re-audited.
- Named calques: "hacer sentido" 0, "tomar lugar" 0 ("tener lugar" hits are
  correct Spanish), "en orden a" 0, "aplicar para" 0, "es por eso que" 0,
  "en adicion" 0, "eventualmente" 0, "hacer una decision" 0.
- English-style passive "ser + participio + por": 108 records, 94 of them
  books (the parked 579-unit book queue of pass 6), 14 dialogue lines.
- "asumir que" (anglicism for "suponer"): 10 records, all books.
- "en un buen tiempo" for "in the foreseeable future": 3 dialogue lines
  (meaning drift: reads "in a good while / in nice weather").

Ten clearest examples:

1. DialogueInfo 1512523839214441360 "Mi esposo fue asesinado por un
   legionario" (EN "My husband was murdered by a legionnaire") -> "A mi esposo
   lo mato un legionario".
2. DialogueInfo 13612846372145457 "¡Mi esposa ha sido secuestrada por
   cultistas!" -> "¡Unos cultistas secuestraron a mi esposa!".
3. DialogueInfo 2250155891410418152, 2416015606243707519, 2463537441079428065
   "Ya has sido adoptado por la Casa Hlaalu/Telvanni/Redoran" -> "Ya te
   adopto la Casa ..." (also fixes the gendered "adoptado").
4. DialogueInfo 3099267392146519194 "tu cuerpo ha sido infectado por estos
   hombres lobo"; 5459204642516532497 "has sido infectado por esos hombres
   lobo" -> "estos hombres lobo te infectaron".
5. DialogueInfo 1185872371301211199, 1399923207767522057, 970914471146520824
   "no creo que consiga mas en un buen tiempo" (EN "in the foreseeable
   future") -> "en mucho tiempo" / "por ahora".
6. Book bk_diary_sailor "Mi tripulacion y yo fuimos sorprendidos por una
   terrible tormenta" (EN "My crew and I were caught ...") -- the exact
   GUIDELINES "fuimos tomados por sorpresa" pattern -> "nos sorprendio".
7. Book bk_nerano "fuimos asaltados por ese bastardo Goris" (EN "we were
   raided by that bastard Goris") -> "ese bastardo de Goris nos asalto".
8. Book bk_dagoth_urs_plans "[Los siguientes documentos fueron preparados
   por eruditos del Templo ...]" -> "[Eruditos del Templo ... prepararon los
   siguientes documentos]".
9. Book bookskill_hand to hand4 "Uno debe asumir que durante sus meses
   juntos..." (EN "One must assume") -> "Cabe suponer que"; same family in
   bk_frontierconquestaccommodat, bk_affairsofwizards, bookskill_sneak2.
10. DialogueInfo 2449526353749510483 "Yo soy uno de los diversos maestros"
   (EN "I am one of several Masters") -> "Soy uno de los varios maestros"
   (pleonastic yo + "diversos" for "several").

Checked and dropped: "renombrado" for "renowned" (bk_briefhistoryempire1,
bookskill_illusion1, 2043809244472246) is correct Spanish (= celebre);
"conocido por" / "apreciado por" are idiomatic; "Yo" hits in contrastive
position (2315126544231858736 "Yo no. Yo soy demasiado lista") are correct.

Recommended work:
- Books (94 passive + 10 asumir): no new work; they belong to the parked
  pass 6 book queue (STATUS "Remaining units", brief
  scratch/20260909-books-brief.md). Add "ser+participio+por" and "asumir
  que" as explicit flags in that brief. Workflow batch (existing queue).
- Dialogue (14 passives + 3 "en un buen tiempo" + 1 pleonastic yo, about 18
  lines): one small workflow batch against the prose brief; the list is
  work/calq.tsv filtered to DialogueInfo. Not a script sweep (each needs a
  restructure, GUIDELINES "No calques"). No owner decision needed.
- vosotros / usted: nothing to do.

Visibility: dialogue items are medium (Casa adoption lines are seen by every
player who joins a House; the others are quest/NPC-specific); book items
are low per record but the passive is the most common residual calque in
the books.
# Audit classes 5-7: agreement, length, topic-id hygiene

Read-only audit, 2026-09-23, against the working tree at 4755100c and tmp/aligned.tsv.
The helper scripts and raw outputs are in `scratch/20260923-audit-parts/work/`:
`agree.py`/`agree.tsv`, `length.py`/`length.log`, `added.py`/`added.tsv`,
`tc_summary.py`, `prefix_scan.py`/`prefix_scan.tsv`, `tc_forced.py`/`tc-forced.tsv`,
`parity.py`, and `topic-collisions.tsv`. Note: `just topic-collisions` depends on `align`,
so it fails without the ESMs. I ran `scripts/topic_collisions.py` directly on the existing
tmp/aligned.tsv and tmp/en/*.json instead.

## 5. Gender and number agreement around quoted names

Method: for each item or creature name, I took the gender and number of its head noun
from a majority vote (at least 80 percent) of the determiners in front of that noun across
all prose. Then I flagged every prose occurrence of the full name where the determiner
before it disagreed. The script found 44 hits. After I discarded false positives
(invariable loan plurals such as "los guar", "los daedroth", "los ogrim", "los riekling",
"el dreugh"; ambiguous or wrong-voted heads "esa azucar", "esta hacha", "El tenedor";
and "una liche" for Gedna Relvel, who is female), **21 clear errors** remain.

The clearest examples:

1. Book `Libro de planos de Kagrenac` (EN "Kagrenac's Planbook"): prose says
   "la Libro de planos de Kagrenac" in **15 DialogueInfo lines**. Examples are
   1131224627208315493, 11608262112405915076, 1246726461338024716, 14822647249226838,
   1826012570144795897, 19308297451500115388, 198538714199875256, 3941129251677917359,
   522617362283137940 and 678691301388722624. The book was renamed "Libro de planos"
   (DECISIONS 157(1)), but the article left over from the old feminine title was never
   updated. This is on the main quest line (Yagrum Bagarn).
2. Creature "Penumbra alada" (Winged Twilight): three lines say "las penumbra alada" /
   "Las penumbra alada" (104962581127730046, 14011281241423210826, 1972225609398918055)
   and should read "penumbras aladas", which other lines already use.
3. Creature "Centurion arana": bk_seniliasreport says "la centurion arana". Should be
   "el centurion arana".
4. Creature "Ghoul de ceniza": "Los ghoul de ceniza" (218151329596498534,
   50787675809429573), while the corpus elsewhere uses "los ghouls". The plural should be
   made consistent.

Recommended fix: a script sweep of the literal strings ("la Libro de planos" -> "el Libro
de planos", with "de la"/"a la" -> "del"/"al"; "penumbra alada" plurals; "la centurion
arana"; "Los ghoul de" -> "Los ghouls de"). These are four patterns with no judgment
involved. Tooling follow-up: re-run `agree.py` after any name rename, or fold it into lint.
Player visibility: **high** for Kagrenac (main-quest endgame, 15 lines) and low for the rest.

## 6. Length

### Names over 31 characters: 2

- Weapon `iron shardcleaver` "Partidora de hierro de esquirlas" (32, EN "Iron
  Shardcleaver").
- MiscItem `key_varostorage` "Llave almacen de taberna de Varo" (32, EN "Key to Varo
  Tradehouse Storage"). This name is also ungrammatical ("Llave almacen" has no "del"), and
  a tradehouse is not a "taberna" everywhere.

Fix: abbreviate by DECISIONS 25 (abbreviate, never re-word) and use the rungs in DECISIONS
157(5): for example "Llave del almacen, taberna Varo" or a shape the owner prefers. This is a
2-record hand fix. Visibility: low, since the engine truncates one character.

### Journal and message length outliers

Normalization: the median ES/EN ratio is 1.045 for journal entries (n=2441), 1.089 for
GameSettings (n=116) and 1.034 for dialogue (n=22365; English at least 40 characters). The
outlier threshold is 1.4 times the median.

- Journal: **3 outliers**, and all of them are natural expansion, not padding. The two
  Peakstar belt lines say "unos pantalones", and 3191612742353921129 is "las Cuotas del
  Gremio que debia Manwe". No action.
- GameSetting: **1**. snotifymessage33 is natural expansion. No action.
- Dialogue: **72 outliers**. Most are natural expansion ("Te doy la bienvenida",
  "Sea cual sea el problema en el que estes metido"). A sentence-count check (`added.py`,
  100 lines, mostly ellipsis noise) isolates the lines that **add content** the English
  does not have:
  1. 2852529902886128917 (Arethan Mandas): two whole sentences are appended that the
     English lacks ("Preferiria que curaran a Arethan Mandas de su locura... Quiza te
     convenga ir a Ebonheart y hablar con Llerar Mandas..."). It looks like merged text from
     another info.
  2. 23163320921639027638 (unirte a la Morag Tong): adds "Unirse a nosotros es lo que haria
     cualquiera en tu situacion" for "Join us." It also **mistranslates** "One of your
     exceptional talent cannot go unmastered" (= someone of your talent) as "Uno de tus
     excepcionales talentos".
  3. 1314914800327467708 (FG_Vas journal, EN "Daris Adram is dead."): adds "Ulyne Henim
     ya no luchara a mi lado."
  4. 5335322465444076: "recovering our embezzled funds" -> adds "encontrar a quien ha
     malversado fondos".
  5. 28110259223086024144: adds "si quieres liberar a algun esclavo".
  6. 1031031522181778313 (Greeting 1): adds "Pues habla conmigo".
  7. 493714766277457563 and 46104006318083458: add "Habla conmigo".
  8. 245803040437511662: adds ": un negocio pendiente".
  9. 176131432296532112: adds "el mismo frio" to "On or off the boat".
  10. 2398012492203493483: "Petty thieves aren't worth talking to" is padded to "no
      merecen que hable con ellos. Que tengas un buen dia".

Recommended fix: run a workflow batch over the ~12 added-content lines with the brief "say
what the English says". Item 1 and item 2 need `just ctx` first: item 1 may be deliberate
restoration of a filtered twin, and item 2 is a sense error. Visibility: medium. These are
quest and faction lines (Morag Tong join offer, Arethan Mandas), and the added sentence in
item 1 gives the player advice the English does not.

## 7. Topic-id hygiene (prefix links)

Engine: openmw f4bec41444214a7903bebd178389ca22ca13f646,
`apps/openmw/mwdialogue/keywordsearch.cpp:45-46`. A match needs one of "\n\r \t'\"(["
before it and nothing after, so an id links as the prefix of a longer word. It paints only
for NPCs who answer the topic, and it teaches the topic (DECISIONS 206 context).

`topic_collisions.py` count: **1551 hits on 95 topics**, 266 excused, **445 stale
exception rows** (worth a tooling look). Almost all prefix hits are inflections the owner
accepted in DECISIONS 206(3) and 163-era triage (guardia/guardias, Saludos, forasteros,
mercaderes, imperiales, and so on). Skipped per 206(3), including `ley` -> "leyenda" (16
lines): 206 rejected `la ley`, and the owner accepted `ley`. Skipped per 206(2)/E06: the
"Me encantaria" lines. E06 reworded only lines an `encantar` responder can actually speak;
the remaining ~19 are Service Refusal and named-NPC lines that the tool's loose
compatibility test (it ignores cell and rank) counts.

**New finding: the tool is blind to ids that are not dictionary words.** Its candidates are
only single words that hunspell accepts (`common_words`, topic_collisions.py:383-390). A
corpus-wide scan (`prefix_scan.py`) plus a forced run of the same engine model
(`tc_forced.py`) finds live Spanish topics that paint unrelated words:

1. `guar` (5 files of responders, including the Ashlanders faction, camp cells, Gudling and
   Briring): 380 speaker-compatible hits, of which 213 are Spanish-only (the English line
   has no "guar..." word). It paints "guardia", "guarnicion", "guarida", "guardo",
   "guardiana". Examples: 10287422524627363 "la guarida de Lord Irarak" (EN "lair");
   1020133381555830647 "Esto lo guardo" (EN keep); 1007510872923210445 "la guardiana"
   (EN Warden). This is an overcount: the tool ignores the cell filter on the camp
   responses, and the longer `guardia` topic wins where both are answered. Even so, every
   Ashlander has the topic.
2. `Mara` (Imperial Cult healers, monks and priests): 91 hits, 86 of them Spanish-only.
   "maravilloso", "maravilla" (1122615968128723072 "Maravilloso", EN "Wonderful";
   124808465796318850 "Eres una maravilla", EN "You are a wonder"). Any Cult priest who says
   "maravilloso" links to Mara and teaches the topic.
3. `Sud`: 10 hits, 5 of them Spanish-only ("sudoriental" in the Molag Mar lines
   1443918554799031772 and 16078193532418921314, and "sudor" in 2228820557922428365).
4. `Enamor` (the sword) prefixes "enamorado/enamoro" in 6 lines. The responders are Jim
   Stacey, Salyn and Allding, so real exposure is small.
5. Dictionary-word ids with unrelated-word prefixes that 206 did not rule on: `plata` ->
   "plataforma" (21565221076732445, 731756372583928808; the responders are Garothmuk and the
   dremora, so the line is probably unspeakable); `Imperio` -> "imperiosa"
   (952790252286025115); `Vos` -> "vosotros" (31776119681834815685, Dagoth Ulen);
   `preguntas` -> "preguntaste" (863816894142589888); `escapa` -> "escapar/escapan"
   (2371318541461129659, 2441142542640818872; the id "escapa" is itself a verb form).

Parity with English: `Shal`, `Suran`, `Stendarr`, `Nerevar`, `Corprus`, `Hlormar`,
`Nchuleft`, `Aldmeri` and `Odai` over-link identically in English, so no action is needed.

Recommendations:
- Tooling (TOOLING entry, script sweep): make `topic_collisions.py` candidates include
  every single-word id whose prefix hits land on dictionary words, not only ids that are
  words themselves. Honor `speaker_cell` in `compatible()`, since the guar camp responses
  are cell-scoped. Prune the 445 stale exception rows.
- Owner decision, one at a time, under DECISIONS 64/206 policy:
  - `Mara`: recommend qualifying the id to "la diosa Mara". The option rejected is
    accepting it, because the hits are unrelated words, not inflections. The one response
    text ("Mara, Diosa del Amor...") would need to carry the phrase.
  - `guar`: recommend a compatibility-correct recount first. If the Ashlander exposure is
    real, qualify the id as "pieles de guar" (the topic is the stolen-hides quest, and
    every response speaks of "pieles de guar"). The option rejected is leaving it.
  - `escapa` -> a noun form ("huida", or "modo de escapar" if that topic exists).
- Hand rewording (1-line each): the `Sud`, `plata`, `Imperio`, `Vos` and `preguntas`
  strays, but only where a responder can actually speak the line.

Visibility: `Mara` and `guar` are medium. They create false links and teach stray topics
across common lines for whole classes of NPCs. The rest are low.

## Summary table

| Class | Count | Fix | Kind |
|---|---|---|---|
| 5 agreement | 21 clear (15 Kagrenac) | literal string replacement | script sweep |
| 6 names >31 | 2 | abbreviate per DECISIONS 25/157(5) | hand (2 records) |
| 6 added content | ~12 lines (of 72 outliers) | restore to the English | workflow batch |
| 7 prefix ids | 1551 tool hits (mostly accepted per 206); ~500 new hits from ids the tool cannot see (guar, Mara, Sud, Enamor) | tool candidates, cell filter; Mara/guar ids | tooling sweep + owner decision |
# Audit class 8 -- stale tooling (2026-09-23, HEAD 4755100c, read-only)

Method: gated keep files were measured by running their checkers
(`just _coverage _dupes _topic-graph _links _topics _lint` against the existing
tmp/aligned.tsv; `just align` was not run). Ungated lists were measured with
scratch scripts that reuse the checkers' own code: `8_spellcheck.py` runs
spell.py's tokenizer and hunspell on each spell-nofix record with the row
removed, and `8_allow.py` is the infra-43 method applied to spell-allow.txt.
`8-spell-noskip.tsv` is `spell.py` run without `--skip`, and `8-variety.tsv`
is `variety.py`'s report. Script and recipe references were found by
searching every tracked file outside src/, scratch/ and references/. The
test suite was run: everything passes, and the tree is still clean.

## Counts per subclass

| Subclass | Stale | Notes |
|---|---|---|
| Gated keep files (coverage, dupes, link, topic-graph/topic-collisions-ok, term exceptions) | 0 | Every checker reports 0 stale, and checks.py fails on any stale row (TOOLING 181) |
| topics.tsv | 0 | 0 problems; 18 heuristic warnings, matching the ratchet |
| variety-keep.txt | 10 | Kept on purpose: TOOLING 181(3) and the owner call in STATUS "Open owner calls" (2026-09-11: 36 Lessons sermon protection) |
| spell-nofix.txt | 2 of 28 | Not covered by the owner call: STATUS says "all 28 rows stay" because each is "the only thing keeping those records quiet", and that is no longer true for these 2 |
| spell-allow.txt words | 37 unused + 6 hunspell now accepts | 43 in all. Growth since the infra-43 prune (261fcea4), mostly grunts removed by the voice-line rewrite (DECISIONS 195) |
| spell-allow.txt `id:` rows | 0 of 8 | Every listed record still has words hunspell rejects |
| ratchet.tsv | 1 | `lint.prose_issues` is 0, but the file's header says its rows "cannot be zero yet" |
| tables/case-exceptions.tsv | 5 | The `record` rows. No live script reads the `record` kind; ranks.py read it and was deleted (TOOLING 213) |
| Stale citations of deleted scripts in exception or doc files | 3 sites, 37 rows | tables/proper-nouns.tsv x36 cites scripts/demonyms.py, case-exceptions.tsv:84 cites ranks.py, and README.md:234/238 plus STATUS.md:170 mention "the book/case/rank scripts" |
| Justfile recipes nothing documents | 0 | `voice-progress` is in README.md:30-31, `l10n` is in TOOLING, and the `_*` recipes are internal |
| Scripts nothing calls | 0 fully orphaned; 3 done one-shots | Every script is at least named in a doc. gmst_case.py, spell_seed.py and voice_ui/backfill_voices.py are called by no recipe, script, hook or workflow, and their job is finished |
| Tests of deleted behavior | 0 | infra-50/TOOLING 213 already removed them. The full suite passes in the dev shell (PyYAML is in flake.nix, so the E06 import error is gone) |

## Ten clearest examples

1. **spell-nofix.txt `DialogueInfo:30296141122756419159`** ("deliberate slurred, hissing or drunken speech"). This is a Hit-topic grunt in `src/Espanol - Morrowind/31_Dialogue/3670_Hit.json`. With the row removed, spell.py's tokenizer and hunspell (after spell-allow) reject 0 words, so the row excuses nothing.
2. **spell-nofix.txt `DialogueInfo:32065163782607818`** ("deliberate misspelling"). This is Bloodmoon `tripulación me ha fallado`: "Yo... supongo que debería... bueno, ya sabes...". It contains no misspelled word, and 0 words are rejected.
3. **spell-allow.txt: grunts no record contains any more.** Examples: `aggggrr`, `agggh`, `aggghh`, `ahggg`, `arrghrrrrr`, `graaaggg`, `grarrgh`, `uaagg`, `uaggg`, `uoooooohhh`, `uuuuh`, `sssshhh`. None of them occurs in src/ or ini outside the skipped records.
4. **spell-allow.txt: real words no longer used.** `esperanzadoramente`, `evítame`, `vigilándome`, `vigílalo`, `hiélate`, `guardaviento`, `mareatripas`, `rollitos`, `kwamas`, `reaver(s)`, `scribby`, `ecdysiast`, and a GMST id fragment, `seffectsummonfabricant` (37 in all; full list from `8_allow.py`).
5. **spell-allow.txt: 6 rows hunspell accepts on its own.** `al`, `le`, `hambre`, `corpus`, `bipolar`, `serpiginosa`. They do occur, but es_ES already knows them, so the rows excuse nothing.
6. **tables/case-exceptions.tsv:84-88.** The `record keep` rows are `Book:bk_firmament` (its note says "scripts/ranks.py skips the whole record") and `Birthsign:Elfborn|Fay|Hara|Warwyrd`. `sentence_case.read_exceptions` handles only the `type`, `name` and `regex` kinds, and `gmst_case` handles only `gmst`. Nothing live reads `record`.
7. **ratchet.tsv `lint prose_issues 0`.** L02 (a4236c67) closed all 50. The row now works as a hard gate, but the header says "counts ... that cannot be zero yet ... None of them is a gate", and the note says "pass 6 lowers this". The row and its framing no longer describe the tree.
8. **tables/proper-nouns.tsv:27 and 772-807.** 36 demonym rows plus the header say "scripts/demonyms.py does the prose". That script was deleted in b9e3024c (TOOLING 213). The rows are still live for `sentence_case.py --demonyms`; only the citation is stale.
9. **README.md:234 and 238, and STATUS.md:170.** The protection-list table says spell-nofix/variety-keep records are never rewritten by "the book scripts, the case scripts", and STATUS adds "rank scripts". The book, rank and dialogue-case scripts are gone. infra-50 flagged this for the orchestrator, but it was never edited.
10. **Done one-shot scripts that nothing invokes.**
    - `scripts/gmst_case.py`: DECISIONS 184 is applied and there is no recipe. Its tests still pass.
    - `scripts/spell_seed.py`: named only in TOOLING (the hunspell `-l` entry).
    - `scripts/voice_ui/backfill_voices.py`: TOOLING 172(5) says it "resolved" the 32 manual entries, 29 of which are done (infra-33).
    - These are the same kind of script TOOLING 213 retired.

## Deliberate keeps (not findings)

- **TOOLING 181(3)** and the STATUS owner call (2026-09-11) keep the 10 stale `variety-keep.txt` rows as sermon protection.
- **TOOLING 181** also rejects deleting or gating on stale spell-nofix and variety-keep rows ("an owner call, in STATUS"). This is why examples 1 and 2 need the owner, not a sweep.
- **TOOLING 213** keeps `tables/book-sections.tsv` as the record of the heading rulings (its script is gone) and keeps `docs/rank-words.md` because GUIDELINES cites it.
- **TOOLING 160** keeps `terms/legacy/*` as provenance. `tests/test_legacy_ledger.py` guards them, and that test is live.

## Recommended fixes

| Item | Fix | Kind |
|---|---|---|
| spell-nofix: 2 rows | Owner call: delete both, or record that they stay as registry protection. STATUS's claim that each row is "the only thing keeping those records quiet" is currently false for them | owner decision |
| spell-allow: 43 rows | Re-run the infra-43 prune (`8_allow.py` is the method), then confirm `just spell` still reports 0 | script sweep |
| case-exceptions `record` rows | Delete rows 84-88, or reword them as policy notes. TOOLING 213 retired their reader | script sweep (one commit); an owner nod if the birthsign notes are to stay as rationale |
| ratchet `lint.prose_issues` | Two options: (a) make it a real 0-gate in checks.py and drop the row, or (b) keep the row and reword the header. (a) needs a TOOLING entry | owner decision (tooling) |
| demonyms.py / ranks.py / "book/case/rank scripts" citations | Edit the 36 proper-nouns notes, case-exceptions:84, README:234/238 and STATUS:170. Subagents may not edit README, so the orchestrator does that part | script sweep for the tables; orchestrator for README |
| gmst_case.py, spell_seed.py, backfill_voices.py | Retire them the way TOOLING 213 did (keep gmst_case if a future GMST import is expected) | owner decision |

## Owner decisions taken 2026-09-23

1. Vivec signs follow the cells: ex_v_sign_fq_01 "Cuartel Extranjero", ex_v_sign_hallj_01 "Sala de la Justicia", ex_v_sign_hallw_01 "Sala de la Sabiduría" (DECISIONS 14). The class 1b claim of "Cantón Extranjero" was wrong.
2. Birthsign trollkin: "El Señor" (name, description, the prose straggler).
3. devil tanto: item renamed "Tanto maligno" to match the topic and journal.
4. Divine epithets: RAE split, lower case in apposition, capital when standing for the name; about 20 lines, reviewed batch.
5. Same-speaker twin drift: new ratchet metric in checks.sh now, gate at 0 later.
6. spell-nofix.txt: keep row 24 (Esstúpido), drop row 29; STATUS note to 27.
7. lint.prose_issues becomes a lint gate; its ratchet row is deleted.
8. Retire gmst_case.py, spell_seed.py, voice_ui/backfill_voices.py with a TOOLING entry.

Still open: Mara and guar topic renames, after topic_collisions.py is fixed and recounted.
