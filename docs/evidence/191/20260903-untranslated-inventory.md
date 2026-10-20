# Untranslated-English inventory: from word list to record work plan

Turns the ~389-word "Untranslated English, left for the translation-errors
pass" section of `spell-allow.txt` (lines 8137-8526) into a record-level plan
for ROADMAP pass 2.

Method: the 389 allowlist lines fold to 371 distinct case-insensitive words.
Every record in `src/` was tokenized with `scripts/spell.py`'s own
`record_texts` + `tokens` (same field coverage and same `spell-nofix.txt` /
`id:` skips as `just spell`), and every whole-word case-insensitive hit was
recorded and joined against `tmp/aligned.tsv` for the English master text.

Result: **334 fields in 317 records**, in 20 families. 369 of the 371 words
have at least one live hit; 2 do not (see "Stale entries" below).

Machine-readable appendix: `scratch/20260903-untranslated-records.tsv`
(columns `type, id, field, family, words, en_excerpt, es_excerpt`, excerpts
truncated to 80 chars, sorted by family).

Caveat: the survey ran against a snapshot of `src/` taken while another
worker was editing it, so a handful of rows may already be fixed.

## Family table

| Family | Records | Fields | Words | Recommendation |
| --- | ---: | ---: | ---: | --- |
| A-gs-ui-string -- Tribunal/Bloodmoon UI strings never translated | 13 | 13 | 45 | Translate by hand (short, mechanical) |
| B-gs-classname -- `sAcrobat`..`sWarrior` class labels | 16 | 16 | 16 | Scripted table from the matching `Class` records |
| C-gs-engine-id -- `sMagicBound*ID`, `sMagicFrostAtronachID` | 13 | 13 | 3 | **Never translate.** Move to permanent allowlist |
| D-gs-keyname -- `sKeyName_*` keyboard labels | 13 | 13 | 15 | Leave English; move to permanent allowlist |
| E-gs-loanword -- "master"/"plugins" inside translated messages | 3 | 3 | 2 | Deliberate loan; move to permanent allowlist |
| F-faction-rank -- Dark Brotherhood + Royal Guard ranks | 2 | 9 | 10 | Translate by hand (9 rank names) |
| G-topic-id -- untranslated Dialogue topic ids | 12 | 12 | 16 | Translate with `scripts/rename_topic.py` |
| H-name-leftover -- item/NPC/cell names with an English word left | 24 | 24 | 22 | Translate by hand + glossary entries |
| I-deliberate-name -- Argonian An-/On- names, Armun-An, Gravedigger | 9 | 9 | 3 | Deliberate proper nouns; permanent allowlist |
| J-dev-record -- `BM_snowarmortest*` editor test NPCs | 2 | 2 | 1 | Never player-visible; permanent allowlist |
| K-fully-untranslated -- dialogue lines where ES == EN | 11 | 11 | 86 | Translate by hand |
| L-english-clause -- Spanish text with the English source left inline | 19 | 19 | 148 | Hand edit: delete the duplicated English clause |
| M-stray-english -- one to three stray English words in Spanish prose | 45 | 46 | 39 | Translate by hand (39 distinct texts) |
| N-interjection -- `Growl!`, `*burp*`, `*gasp!*`, `Ouch`, `Hey`, `Scram` | 21 | 21 | 5 | Hand, but only 7 distinct strings |
| O1-miner-arobar -- the title "Miner Arobar" | 39 | 41 | 1 | One term decision, then `just replace` |
| O2-lords -- "lords"/"Lords" used as a Spanish word | 39 | 40 | 1 | One term decision, then `just replace` |
| O3-loanword-term -- other English terms used as Spanish | 29 | 31 | 21 | ~14 term decisions, then `just replace` |
| Q-in-world-language -- `bk_NGastaKvataKvakis_c/_o` (Esperanto cipher) | 2 | 2 | 1 | Bilingual on purpose; permanent allowlist |
| R-tokenizer-artifact -- "nor" from "nor-noroeste" | 3 | 3 | 1 | Not English at all; permanent allowlist |
| S-script-literal -- MessageBox/Choice literals in scripts | 3 | 6 | 15 | Translate by hand |

"Words" is the number of distinct allowlist words the family touches; a word
can touch several families, so the column sums to more than 371.

## Families in detail

### A -- GameSetting UI strings never translated (13 records, hand)

Bloodmoon/Tribunal additions that upstream simply skipped. All short.

- `GameSetting:sCompanionShare` -- EN `Companion Share` / ES `Companion Share`
- `GameSetting:sWerewolfRefusal` -- EN `You cannot do this as a werewolf.` / ES same
- `GameSetting:sLevitateDisabled` -- EN `Levitation magic does not work here.` / ES same
- `GameSetting:sCompanionWarningMessage` -- the longest, two sentences

Note `sWerewolfAlarmMessage` is the one case where ES differs from EN and is
still English: EN `You have been detected as a known werewolf.`, ES
`You have been detected changing from a werewolf state.` -- a Bloodmoon
variant, so translate from the Spanish sense, not the master.

Also in this family: `sDeleteNote`, `sProfitValue`, `sStrip`,
`sCompanionWarningButtonOne/Two`, `sTeleportDisabled`, `sWerewolfPopup`,
`sWerewolfRestMessage`.

### B -- GameSetting class names (16 records, scripted)

`sAcrobat`, `sAgent`, `sArcher`, `sBarbarian`, `sBard`, `sCrusader`,
`sHealer`, `sKnight`, `sMage`, `sMonk`, `sPilgrim`, `sRogue`, `sScout`,
`sSorceror`, `sThief`, `sWarrior` -- all still the English label.

The Spanish `Class` records already carry the translated names, so build the
replacement table from `tmp/aligned.tsv` (`Class:<id>` `name` field) rather
than inventing terms. One `just replace` TSV, 16 rows. The remaining class
GameSettings (`sBattlemage`, `sNightblade`, ...) are already translated, so
this also fixes an internal inconsistency.

### C -- GameSetting engine object ids (13 records, DO NOT TRANSLATE)

`sMagicBoundBattleAxeID` = `Bound_Battle_Axe`, ... `sMagicFrostAtronachID` =
`Atronach_Frost_summon`. These are **record ids the engine looks up**, not
display text. Translating them breaks every bound-weapon and summon spell.

Words `bound` and `frost` should be reclassified. `bound` occurs nowhere
else, so move it to the permanent section with a reason naming the hazard.

### D/E -- key labels and loanwords (16 records, allowlist)

`sKeyName_*` are hardware key captions (`Np Equals`, `Right Enter`,
`Play Pause`, `Web Fwd`, `Apps`, `Sleep`, `Wake`, `My Comp`, `Unlabeled`,
`Left Win`). Upstream left them; so does Bethesda's own Spanish build.
Recommend permanent allowlist.

`sChangedMastersMsg` / `sMissingMastersMsg` / `sLoadingMessage1` are
translated Spanish that keeps "master" and "plugins" as the standard
modding loanwords ("Los archivos master y plugins ..."). Permanent.

### F -- Faction rank names (2 factions, 9 rank names, hand)

- `Faction:Dark Brotherhood` ranks 0,1,2,4,6,8,9: `Apprentice`,
  `Journeyman`, `Operator`, `Executioner`, `Terminator`, `Dark Brother`,
  `Master Assassin` -- ranks 3,5,7 are already Spanish, so the faction is
  half-translated.
- `Faction:Royal Guard` ranks 0,1: `Guard`, `Captain`.

`Master Assassin` is already on the pass-2 list in
`scratch/20260903-glossary-report.md`. Do the whole faction in one go and
add the ranks to `glossary.tsv`.

### G -- Dialogue topic ids (12 topics, `rename_topic.py`)

`please the All-Maker`, `Thirsk, a History`, `Stalhrim armor`, `Orders`,
`Beds`, `Miner Arobar`, `Lords Daedra`, `Daédric`, `guard`,
`Anillo del Warlock`, `protect Barenziah`, `Living Gods`.

These are the words the player clicks, so they must be renamed with
`scripts/rename_topic.py` (which fixes `AddTopic` and the verbatim mentions
in dialogue text). Two of them are entangled with other families:
`Miner Arobar` with O1 and `Lords Daedra` / `Anillo del Warlock` with O2/O3
-- rename them in the same commit as the term decision, not before.

`Daédric` is a special case: the topic id is a Spanish-accented English word.
Decide `Daédrico` (matching the existing adjective usage) and rename.

### H -- Names with an English word left in (24 records, hand + glossary)

Examples:

- `Weapon:BM riekling sword_rusted` -- EN `Rusted Riekling Blade`, ES
  `Espada herrumbrada Rusted` (the English adjective was translated *and*
  left behind)
- `Creature:BM_riekling_mounted` -- EN `Riekling Raider`, ES `Raider Riekling`
- `Container:Contain_BM_fakerock` -- EN `Hollowed-Out Ice Rock`, ES identical
- `Armor:gondolier_helm` -- EN `Gondolier's Helm`, ES `Escudo de Gondolier`
  (also a type error: helm rendered as *escudo*; already on the pass-2 list)
- `Book:bk_Teran_invoice` -- EN `Invoice`, ES `Invoice`
- `MiscItem:key_viveclizardheadslave_01` -- EN `Lizard's Head Slave Key`,
  ES `Llave Esclavo Cabeza de Lizard`
- Cells: `Roca del Cuervo, North Storehouse`, `Vor Lair, Cámaras de Alta Vor`,
  `Torre de Tel Fyr, Salón de Onyx`, `Sotha Sil, Salón de Delirium` -- these
  are ids, so use `scripts/rename_cell.py`, never a plain edit.

`Npc:ken` (`Admiral Rolston`) and `Npc:miner arobar` (`Miner Arobar`) are
rank titles attached to a proper name, and belong with the O1 decision.

### I/J/Q/R -- deliberately English or not English at all (16 records)

- `I`: `Npc:An_Deesei`, `Npc:On_Wan`, `Npc:an-zaw`, `Npc:on-wazei` (Argonian
  naming convention), the four `bonemold_armun-an_*` armor pieces, and
  `Weapon:Gravedigger`. Per GUIDELINES, proper nouns stay English.
- `J`: `Npc:BM_snowarmortest`, `Npc:BM_snowarmortest_2` -- editor test NPCs,
  `Snow Bear armor test guy`. Consider an `id:` skip line instead of a word.
- `Q`: `Book:bk_NGastaKvataKvakis_c` / `_o` -- the Esperanto pastiche; the
  word `nature` is Esperanto text, not English.
- `R`: three dialogue lines saying `al nor-noroeste`; `nor` is a fragment of
  a Spanish compass compound, not a word.

### K -- fully untranslated dialogue (11 records, hand)

`ES == EN` after whitespace normalization. Two of them are `Growl!` (see N),
so 9 real lines. Highlights:

- `DialogueInfo:32184188552241815` -- `Fighters Guild: Remove the Heads of
  the Thieves Guild` (a quest title, so it shows in the journal index)
- `DialogueInfo:220066726164827524` -- the matching journal entry, three
  sentences
- `DialogueInfo:33331678365682641` -- Eydis Fire-Eye journal entry
- `DialogueInfo:3248520215213614558` -- a four-sentence NPC line
- `DialogueInfo:2995477702150928555` -- `Give %Name the skirt. Yes, %Name
  wears the skirt.` (placeholders must survive)
- `DialogueInfo:689659881434925` -- `Scram, f'lah.`

### L -- English source left inline next to its Spanish (19 records, hand)

The signature failure of this translation: the translator pasted the English
sentence in beside the finished Spanish and never deleted it. Example,
`Book:BookSkill_Heavy Armor2`:

> ... el reflejo de su ejército en las frías y azules aguas. **stared across
> the blue expanse of the lake, seeing his reflection and the reflection of
> his army in the cool blue waters.** Lo que no veía era ...

Same shape in `Book:BookSkill_Armorer4`, `BookSkill_Athletics4`,
`BookSkill_Athletics5`, `BookSkill_Alteration4`, `bookskill_long blade5`,
`bookskill_illusion5`, `BookSkill_Conjuration4`, `bk_poisonsong3`,
`bk_poisonsong7`, `bk_PostingOfTheHunt` (12 books) and in 7 dialogue lines
(`DialogueInfo:29718206762593111950`, `10949305162401027064`,
`2293815005305422806`, `193151661226903583`, `24464289543257920336`,
`1910962682869830156`, `3958100861845114812`).

This family accounts for 148 of the 371 words -- 40% of the list -- in only
19 records, so it is by far the best return per record. The work is mostly
*deleting* the English, but each one needs a read to confirm the Spanish
beside it is complete (in `bookskill_long blade5` the two are fused:
`... y anYour hands must be huge ...`, hence the bogus token `anYour`).

`Book:bk_Artifacts_Tamriel` is a variant: the artifact *headings* are still
English (`Spell Breaker`, `Ebony Mail`, `Staff of Magnus`, `Warlock's Ring`,
`Daedric Scourge`) while the bodies are Spanish and already use translated
names (`Rompe-Conjuros`, `malla de Ébano`). Fix the headings to match the
bodies and record the terms in `glossary.tsv`.

### M -- stray English words in Spanish prose (45 records, 39 distinct, hand)

Two shapes:

1. A conjunction or pronoun that survived: `Isobel and Fallaise` (3 records,
   same line), `Ethal Seloth and Idroso Vendu` (2), `Desde que my hijo`,
   `¡Buen día, madam!`, `Dí qué quieres, churl`, `Haz honor a ésta ciudad,
   stranger`, `es bueno para todos, eh, citizen?`, `Mmm... grief.`,
   `empieza a pick a balancearte`.
2. A journal/quest title where the English proper phrase was left:
   `Gremio de los Ladrones: Libera a New-Shoes Bragor`, `Casa Redoran: Shishi
   Report`, `Recovering Arrasanubes`, `Las Joyas de Aeta Wave-Breaker`,
   `Fighter's Guild: La deuda de Lirielle`, `Culto Imperial: El Pergamino de
   Fiercely Roasting`.

Plus book-internal names that are genuinely proper nouns and should probably
move to the permanent allowlist rather than be translated: `Straw` (the
stable boy in the five `bk_realbarenziah*` volumes, 5 records), `Bloody`
(`Hloggar the Bloody`, `writ_Hloggar`), `Buoyant` (`Buoyant Armiger`,
`bk_Dagoth_Urs_Plans` -- though the same term is `Boyante Armiger` elsewhere,
so this one is a glossary divergence, not a proper noun), `Demure`
(`BookSkill_Mercantile3`, quoted dialogue), `Fourth` (a section heading in
`bookskill_light armor4` where the other headings are Spanish -- translate),
`Zero` (`Templo Zero`), `bluff` (`las tierras junto al rio bluff`).

Decide these individually; do not batch-translate them.

### N -- interjections and noises (21 records, 7 distinct strings)

- `Growl!` / `¡Growl!` -- 17 records (2 fully English, 15 already wrapped in
  Spanish exclamation marks). One decision, e.g. `¡Grrr!`, then a scripted
  replace.
- `*burp*` / `*¡Burp!*` -- 3 records in the Thirsk mead hall.
- `*gasp!*` -- 1 record (`DialogueInfo:1680795301035110486`; note the same
  line already renders `*cough!*` as `*cof!*` and another `*gasp!*` as
  `*ahh!*`, so only one instance was missed).
- `Ouch.`, `Hey, mira.`, `Scram, f'lah.` -- 1 each.

Cheap and high-visibility; the Thirsk lines are in `spell-nofix.txt`-adjacent
drunken-speech territory, so check the `_note`s before editing.

### O1 -- "Miner Arobar" (39 records, 41 fields, one decision)

`Miner` is a House Redoran rank/title, not a first name; the English masters
use it as `Miner Arobar's Support`, and the Spanish keeps `Miner Arobar` in
39 records: the NPC name, the dialogue topic, ~15 journal entries and ~22
dialogue lines. Decide once (`Minero Arobar`, or keep it as a proper title
and move `Miner` to the permanent allowlist), then:

1. `scripts/rename_topic.py "Miner Arobar" "<new>"` for the topic, and
2. `just replace` for the rest, and
3. a `glossary.tsv` line either way.

### O2 -- "lords" used as a Spanish word (39 records, 40 fields)

`los Lords Daédricos`, `los lords de clan`, `los lords mago Telvanni`, `los
Altos Lords Daedra`, plus the topic `Lords Daedra`. Spanish has `señores`
and the rest of the text uses it. This is a single term decision plus one
scripted pass and one topic rename -- not a translation job.

### O3 -- other English terms used as Spanish (29 records, ~14 decisions)

| Term | Records | Note |
| --- | ---: | --- |
| `Warlock` | 6 | `Anillo del Warlock`, `un warlock y vidente`; already flagged in the glossary report as `Brujo` (used in `bk_Artifacts_Tamriel`) |
| `drakes` | 4 | the currency is `draques` everywhere else and already allowlisted as such |
| `Master` / `Mistress` | 4 | `Morag Tong: Mandato para Master Neloth`, `Sanción para Mistress Therana` |
| `frost` / `raiders` / `riders` | 5 | `Mató frost al gigante`, `tres raiders orcos`, `sus riders` -- Thirsk books |
| `Manor` | 2 | `Sarethi Manor`, `Velas Manor` |
| `puzzle` | 1 | `una importante pieza del puzzle` -- acceptable Spanish, likely allowlist |
| `phenomena` | 1 | `del phenomena como del noumena` -- philosophical Latin/English, judgment call |
| `Emperor`, `Friar`, `Chaplain`, `Captain`, `Shaman`, `Fort`, `Coven`, `Recall`, `Scarab`, `Tube`, `River`, `Monarch` | 1 each | titles and place words left English; `Tubo Dwemer Tube` is a visible duplication |

Each is a `glossary.tsv` line plus a `just replace` row. Batch as one review.

### S -- MessageBox/Choice literals in scripts (3 records, 6 literals)

- `Script:mazegate3Script` -- `Only one with the key may pass through this
  gate.` and `Even a beast must finish Hircine's Hunt before passing through
  this gate.` (both player-facing, both untranslated)
- `DialogueInfo:1103713501842919912` -- Choice `Donate this item.`
- `DialogueInfo:5693128532095431954` -- Choices `100 gold`, `500 gold`,
  `1000 gold` (the shrine donation menu; `gold` should be `draques` or
  `de oro` to match the surrounding text)

Per GUIDELINES, `Script.text` is authoritative in OpenMW, so editing the
literal is enough.

Out of scope but adjacent: `Ok` and `Continue` sit in the *later*
"Choice/MessageBox literals" section of `spell-allow.txt` (lines 8574-8575),
not in the 389-word block, so they were not surveyed here. Sweep them with
family S.

## Words to move out of the "untranslated" section now

These occur **only** in deliberately-English records (families C, D, E, I,
J, Q, R) and can move to the permanent allowlist with no translation work
(19 words):

    apps, back, bound, comp, enter, equals, fwd, gravedigger, left, nature,
    nor, np, play, plugins, ref, search, sleep, unlabeled, wake

Suggested reasons:

- `bound` -- `sMagicBound*ID` GameSettings are engine record ids; translating breaks bound-item spells
- `apps back comp enter equals fwd left np play ref search sleep unlabeled wake` -- `sKeyName_*` keyboard captions, left English as in the official localizations
- `plugins` -- standard Spanish modding loanword, in translated `sChangedMastersMsg` / `sMissingMastersMsg`
- `gravedigger` -- `Weapon:Gravedigger`, proper noun kept as in English
- `nature` -- Esperanto text in `bk_NGastaKvataKvakis_c/_o`, not English
- `nor` -- fragment of "nor-noroeste", not an English word

A second, judgment-call tranche (translate-or-keep, decide first, then
move): `an`, `on` (Argonian `An-`/`On-` name prefixes and `Armun-An`),
`straw` (character name in `bk_realbarenziah*`), `bloody` (`Hloggar the
Bloody`), `admiral`, `miner` (if the titles are kept English), `master`
(also the `E` loanword usage).

### Stale entries

- `foyer` -- only occurrence is in `Book:bk_playscript`, which is in
  `spell-nofix.txt`, so `just spell` never reports it. It is also arguably a
  real error ("En el centro del foyer" -> `vestíbulo`). Either fix the book
  by hand and drop the word, or drop the word as unreachable.
- `it's` -- occurs only in script *comments* and `_note` text, neither of
  which `spell.py` reads. Drop the line outright.

## Hand-translation load

**178 records need a human-quality read-and-write** (families A, F, G, H, K,
L, M, N, O3, S). Everything else is either a scripted table (B, 16 records),
a single term decision applied mechanically (O1 39, O2 39), or an allowlist
move (C, D, E, I, J, Q, R -- 45 records, zero edits).

Weighting by effort rather than record count: L (19 records, but 12 of them
are full book passages) and K (9 real dialogue lines) are the slow ones; M
and N are 46 fields but only 46 distinct strings, many one word long.

### Proposed batches

Each batch is sized for one sitting plus review, and each ends with removing
the now-dead words from `spell-allow.txt` and rerunning `just spell`.

| # | Batch | Records | Kind |
| --- | --- | ---: | --- |
| 1 | Allowlist hygiene: move the 19 deliberate-only words, drop `foyer`/`it's`, decide the judgment-call tranche | 0 | edit `spell-allow.txt` only |
| 2 | GameSetting: 16 class names (scripted from `Class`) + 13 UI strings by hand | 29 | mixed |
| 3 | Faction ranks (9) + the 12 dialogue topic ids via `rename_topic.py` | 14 | hand + tooling |
| 4 | Item/NPC/Cell names (H), incl. 4 `rename_cell.py` renames, with glossary lines | 24 | hand + tooling |
| 5 | Fully untranslated dialogue (K, 9 real lines) + script literals (S, 6) | 14 | hand |
| 6 | Interjections (N, 7 distinct strings) | 21 | one table |
| 7 | Duplicated English clauses in books (L, 12) incl. `bk_Artifacts_Tamriel` headings | 12 | hand, slowest batch |
| 8 | Duplicated English clauses in dialogue (L, 7) + stray English in dialogue (M, 28) | 35 | hand |
| 9 | Stray English in books (M, 18) -- includes the `Straw`/`Bloody` keep-or-translate calls | 18 | hand |
| 10 | O3 term decisions (~14 terms) recorded in `glossary.tsv`, then `just replace` | 29 | decision + scripted |
| 11 | "Miner Arobar" decision, topic rename, `just replace` | 39 | decision + scripted |
| 12 | "lords" decision, topic rename, `just replace` | 39 | decision + scripted |

Order matters in two places: batch 3's topic renames for `Miner Arobar`,
`Lords Daedra` and `Anillo del Warlock` should be deferred into batches 11,
12 and 10 respectively, so the topic id and the prose change together.

Doing batches 1, 6, 11 and 12 first clears roughly 100 records and a
noticeable slice of the word list for very little judgment, which shrinks
`just spell` noise while the slower prose batches proceed.
