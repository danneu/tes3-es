# Short lowercase tokens in spell-allow.txt -- audit by token shape

Date: 2026-09-04. Scope: the 90 short lowercase allowlist tokens listed in the
brief. Occurrences were counted with `scripts/spell.py`'s own extraction
(`record_texts` + `tokens`), i.e. exactly the fields the spellchecker sees:
every field `align.py` knows about, Cell names, Topic/Greeting/Persuasion
dialogue ids, and MessageBox/Choice string literals in scripts and dialogue
result scripts. `DELETED` records are excluded, matching `spell.py`.

Counts below are occurrences (not records). "nofix" means the occurrence sits
in a record listed in `spell-nofix.txt`.

## Summary

| class | count | tokens |
| --- | --- | --- |
| DELIBERATE | 27 | mer dai kaj pri oix ecx gxi kiu pli vus aqí esh est mui oak pa qe via aL eM lE lbo noc ojs pr sse q |
| ONOMATOPOEIA | 20 | hah hic ahh dah kr tsk agg cof ehh err ey g hij jos um uu h k m p |
| NAME-PART | 18 | gra dur llu gan gor im tis ie il gar hi lei na ken i an on at |
| OTHER | 17 | pre fan quo seg sub ago all but go pt sec v x ª º nor not |
| TYPO | 3 | l n s |
| ENGLISH | 3 | sir my guy |
| FRAGMENT | 2 | f nEl |

## Table

| token | class | occ | records | note / fix |
| --- | --- | --- | --- | --- |
| gra | NAME-PART | 138 | 123 (Book/Cell/Dialogue/DialogueInfo/Npc) | Orc female patronymic `gra-` (Sharn gra-Muzgob, Dura gra-Bol). No fix. |
| mer | DELIBERATE | 67 | 55 | In-fiction term for elves ("hombres y mer", "la raíz '-mer'"). No fix. |
| dai | DELIBERATE | 38 | 20 | `dai-katana`, the Akaviri weapon name. No fix. |
| hah | ONOMATOPOEIA | 1 | DialogueInfo:28931117591670927209 | "¡Hah!" -- en: "Hah!". Faithful. No fix. |
| dur | NAME-PART | 10 | 10 (6 Cells + Npc `dur gro-grambak`) | Norenen-dur. No fix. |
| hic | ONOMATOPOEIA | 8 | 4 DialogueInfo | Hiccup `*hic*` in drunk dialogue. No fix. |
| pre | OTHER | 7 | 6 | Hyphenated prefix: pre-cultura, pre-quimérica, pre-vida, pre-combate, pre-Imperial. Mirrors the English hyphenation; hunspell just can't split it. Optional style fix (write solid), not applied. |
| pri | DELIBERATE | 6 | bk_NGastaKvataKvakis_c/_o | Esperanto pastiche book. No fix. |
| oix | DELIBERATE | 4 | bk_NGastaKvataKvakis_c/_o | Esperanto pastiche. No fix. |
| ahh | ONOMATOPOEIA | 23 | 16 DialogueInfo | Sigh/gasp filler `*ahh!*`, "Ahh, M'nashi...". No fix. |
| dah | ONOMATOPOEIA | 4 | DialogueInfo:27640105611612030065 | "Dah-da-dah-de-dah-de-dah." (humming). No fix. |
| llu | NAME-PART | 3 | Npc maeonius/nammu man-llu, Cell "Gnisis, Cabaña de Man-llu" | No fix. |
| ecx | DELIBERATE | 2 | bk_NGastaKvataKvakis_c/_o | Esperanto pastiche. No fix. |
| gan | NAME-PART | 242 | 202 | Maar Gan (village/shrine). No fix. NB: 12 of these sit next to the `s` typo below. |
| gor | NAME-PART | 8 | 7 | Orc `gor-` prefix, Npc "Minero Gor". No fix. |
| gxi | DELIBERATE | 2 | bk_NGastaKvataKvakis_c/_o | Esperanto pastiche. No fix. |
| im | NAME-PART | 29 | 17 | Im-Kilaya (Npc:Im_Kilaya + journal entries). No fix. |
| kiu | DELIBERATE | 2 | bk_NGastaKvataKvakis_c/_o | Esperanto pastiche. No fix. |
| pli | DELIBERATE | 2 | bk_NGastaKvataKvakis_c/_o | Esperanto pastiche. No fix. |
| tis | NAME-PART | 1 | Npc:tis abalkala | "Tis Abalkala". No fix. |
| vus | DELIBERATE | 2 | bk_NGastaKvataKvakis_c/_o | Esperanto pastiche. No fix. |
| ie | NAME-PART | 1 | Book:BookSkill_Athletics2 (nofix) | "¿Se llama algo parecido a Ath-ie?" -- a place name. No fix. |
| il | NAME-PART | 1 | Book:bk_fragmentonartaeum | Author "Taurce il-Anselma". No fix. |
| kr | ONOMATOPOEIA | 1 | Book:BookSkill_Mysticism2 | Stammer "el k-k-kr-krevinasim". No fix. |
| tsk | ONOMATOPOEIA | 2 | Book:bk_realbarenziah2 | "Tsk, tsk." -- tutting, matches English. No fix. |
| agg | ONOMATOPOEIA | 4 | 4 DialogueInfo | "¡Agg!" / "¡Aggh, agg!". No fix. |
| aqí | DELIBERATE | 1 | Book:BookSkill_Mysticism5 (nofix) | Illiterate garbled letter ("aqí", "uns mntos"). No fix. |
| cof | ONOMATOPOEIA | 12 | 2 DialogueInfo | Spanish cough `*cof*`. Correct. No fix. |
| ehh | ONOMATOPOEIA | 2 | 2 DialogueInfo | Hesitation filler. No fix. |
| err | ONOMATOPOEIA | 6 | 6 DialogueInfo | Hesitation filler ("un, err, lugar especial"). English-flavoured -- Spanish would be "esto"/"eh" -- but it is consistent flavour, left alone. |
| esh | DELIBERATE | 1 | DialogueInfo:24831180701191731869 (nofix) | Drunken lisp ("El aguamiel esh una mezcla eshpecial"). No fix. |
| est | DELIBERATE | 1 | Book:BookSkill_Mysticism5 (nofix) | Garbled letter ("de est lugr maldto"). Not a `<BR>` split. No fix. |
| ey | ONOMATOPOEIA | 13 | 11 | Interjection "¡Ey!", "Bueno, ey." No fix. |
| fan | OTHER | 2 | 2 DialogueInfo | "una gran fan de la Arena Robot" -- anglicism accepted by the RAE. No fix. |
| g | ONOMATOPOEIA | 1 | Book:bk_RealBarenziah5 | Stammer "mi e-eterna g-gratitud". No fix. |
| gar | NAME-PART | 2 | Npc:mazorn gro-gar, DialogueInfo:883721219783110618 | "Shadbak gar-Burbug" is `gar-` in the English source too (an upstream inconsistency with `gra-`). Faithful; no fix. |
| hi | NAME-PART | 3 | 3 BookSkill | "Boet-hi-Ah" / "Boet-hi-ah". No fix. |
| hij | ONOMATOPOEIA | 1 | Book:bk_RealBarenziah5 | Stammer "la de mis h-hij -- hijos --". No fix. |
| jos | ONOMATOPOEIA | 1 | DialogueInfo:31782299531350726667 | "muchos je-je-jes y ja-ja-jos". No fix. |
| lei | NAME-PART | 1 | Cell:Pelagiad, Casa de Junal-lei | No fix. |
| mui | DELIBERATE | 1 | Book:BookSkill_Athletics2 (nofix) | Illiterate letter ("Tubieron mui cerca la guerra"). No fix. |
| na | NAME-PART | 10 | 8 | "Menta Na" the daedroth (+ Na-Totambu in bk_varietiesoffaith). No fix. |
| oak | DELIBERATE | 1 | Book:BookSkill_Block3 | "la poderosa ciudad graht-oak" -- Bosmer in-fiction term, kept from English. No fix. |
| pa | DELIBERATE | 1 | Book:bk_playscript (nofix) | Dialect elision "pa' decorar". No fix. |
| qe | DELIBERATE | 1 | Book:BookSkill_Mysticism5 (nofix) | Garbled letter. No fix. |
| quo | OTHER | 1 | Book:bk_varietiesoffaithintheempire | Latin "status quo". No fix. |
| seg | OTHER | 1 | GameSetting:ssecond | Correct Spanish abbreviation (en: "sec"). No fix. |
| sub | OTHER | 3 | 3 DialogueInfo | Hyphenated prefix: sub-jefe, sub-razas. Optional style fix (solid), not applied. |
| um | ONOMATOPOEIA | 36 | 26 | Hesitation filler "... um ...", plus NAME-PART uses ("thu'um", "ar-TAY-um"). English-flavoured filler but consistent. No fix. |
| uu | ONOMATOPOEIA | 3 | DialogueInfo:8338219672668223697 | "¡Iu-ju-uu-uu-uu!". No fix. |
| via | DELIBERATE | 1 | Book:bookskill_axe2 | "¿Qué via' hacer yo sólo?" -- uneducated speech, already documented in the record's `_note`. No fix. |
| ago | OTHER (stale) | 0 | -- | No occurrence in the spellchecked scope. Only hit in src/ is an English comment in a Tribunal script (`;MessageBox "ANARA: More than a fortnight ago..."`), which `spell.py` does not read. Allowlist entry is dead. |
| aL | DELIBERATE | 3 | Book:bk_yellowbookofriddles (nofix) | Reversed riddle answers ("omolp :atseupseR aL"). No fix. |
| all | OTHER (stale) | 0 | -- | Only in script source/ids/`_note` fields, none spellchecked. Dead entry. |
| but | OTHER (stale) | 0 | -- | Only in English script comments and `_note` fields. Dead entry. |
| eM | DELIBERATE | 1 | Book:bk_yellowbookofriddles (nofix) | Reversed riddle answer. No fix. |
| f | FRAGMENT | 20 | 18 Scripts (shrine*, TGDiscountScript, MessageTest) | The `f` of a printf specifier `%.0f` / `%.2f`. `spell.py`'s `PLACEHOLDER_RE` (`%\w+`) does not cover `%.0f`, so the `f` leaks out. No text fix needed; the real fix is a tokenizer tweak in `scripts/spell.py`. |
| go | OTHER (stale) | 0 | -- | Only source: Topic id `go free`, which is `flags: DELETED` and therefore skipped. Dead entry. |
| guy | ENGLISH | 3 | Npc:BM_snowarmortest, Npc:BM_snowarmortest_2, Npc:Chappy_test_guy | Untranslated English dev-test NPC names ("Snow Bear armor test guy"). Identical to the English source and unreachable in game; recommend leaving as-is (or dropping the allowlist entry once these are excluded). Not in the fixes TSV. |
| h | ONOMATOPOEIA | 4 | bk_RealBarenziah5, bk_realbarenziah2 (stammer "h-haber", "h-hij"); bk_BriefHistoryofWood(_01) name "no-h" is NAME-PART (author "No-h"). No fix. |
| i | NAME-PART | 2 | Book:bookskill_unarmored1 | "Yohr-i". No fix. |
| k | ONOMATOPOEIA | 2 | Book:BookSkill_Mysticism2 | Stammer "k-k-kr-krevinasim". No fix. |
| ken | NAME-PART | 1 | Cell:hoyo de prueba de ken | Dev test cell named after a developer. No fix (Cell names are identifiers; `replace.py` never touches them). |
| l | **TYPO** | 1 | Book:sc_fjellnote | "y di a l Gremio su parte" -> "y di al Gremio su parte" (en: "given the Guild its cut"). Fix: `a l Gremio` -> `al Gremio`. |
| lbo | DELIBERATE | 2 | Book:bk_Airship_Captains_Journal (nofix) | Garbled journal ("¡Ojo de lbo viene! ¡Lbo blanco!"). No fix. |
| lE | DELIBERATE | 1 | Book:bk_yellowbookofriddles (nofix) | Reversed riddle answer "ocrO lE". No fix. |
| m | ONOMATOPOEIA | 5 | bk_realbarenziah2 ("¿Y a m-mí?"), DialogueInfo:1068910603627723530 ("Oh, m-m-mi"); GameSetting sSaveMenuHelp04/05 are the "a.m."/"p.m." abbreviations (OTHER). No fix. |
| n | **TYPO** + FRAGMENT | 2 | DialogueInfo:23534222352549619984 (typo); Script:shrineBalUr (fragment) | Typo: "Si Jobasha a´n lo tiene" -> "aún" (en: "still has it in stock"). Fix: `a´n` -> `aún`. The script hit is the `\n` newline escape inside a MessageBox literal -- see `nEl`. |
| nEl | FRAGMENT | 1 | Script:shrineBalUr | The MessageBox literal contains Morrowind's `\n` newline escape; `spell.py` strips `\r\n` but not a bare `\n`, so `\nEl` tokenises as `nEl`. The English script has the same escapes. No text fix; tokenizer issue in `scripts/spell.py`. |
| noc | DELIBERATE | 1 | Book:bk_yellowbookofriddles (nofix) | Reversed riddle answer (".adapse anu noc sáranimile eM"). No fix. |
| ojs | DELIBERATE | 1 | Book:bk_Airship_Captains_Journal (nofix) | Garbled journal ("ojs de lobo"). No fix. |
| p | ONOMATOPOEIA | 56 | 31 | Stammer "la p-p-primera vez" (50 occ.), "P-pero el G-gremio"; plus abbreviations "p.d.:", "p. 8", "p.m." (OTHER). No fix. |
| pr | DELIBERATE | 1 | Book:bk_Airship_Captains_Journal (nofix) | Garbled journal ("Veo ojos pr la noche"). No fix. |
| pt | OTHER | 1 | GameSetting:spoint | English source is also "pt"; a Spanish rendering would be "pto", but the string is a UI abbreviation with a tight budget. Left alone -- flag for the orchestrator if a UI pass wants it. |
| q | DELIBERATE | 9 | 7 DialogueInfo | Mid-word interruption "¿Qué es lo que q... oye" (6 twins) and stammer "¿Q-q-qué?". Same family as the nofix entry DialogueInfo:141931216165089907. No fix. |
| s | **TYPO** | 7 | Book:bookskill_illusion5 + 6 DialogueInfo (file 3186_Maar_Gan.json) | (a) "El santuario de Maar Gan s un importante lugar" -> "Maar Gan es un" (en: "The Maar Gan shrine is an important..."), 6 twin records. (b) "no fuesen torturadas más´s por ese Príncipe" -> "torturadas más" (en: "tortured anymore"). Fixes: `Gan s un` -> `Gan es un`, `más´s` -> `más`. |
| sec | OTHER | 1 | Activator:active_sign_buckmothB_01 | "Fuerte Buckmoth (camino sec.)" -- abbreviation of "secundario" forced by the 31-char name limit. No fix. |
| sir | **ENGLISH** | 4 | DialogueInfo:472211891932115424, DialogueInfo:200463541159597361 | Untranslated English honorific left inside the Choice literals: `Choice "¡Alísteme, sir!" 1 "Hábleme de la Legión Imperial, sir." 2`. Fix: `sir` -> `señor` (whole-word; only these 4 occurrences exist in src/, all lowercase). |
| sse | DELIBERATE | 1 | Book:bk_Airship_Captains_Journal (nofix) | Garbled journal ("la locura sse apodra d mi"). No fix. |
| v | OTHER | 15 | 15 Books | Volume abbreviation in book titles ("Biografía de Barenziah: v. I", "Breve historia del Imperio: v 1"). "vol." would not fit the 31-char name limit. No fix. |
| x | OTHER | 6 | 5 (GameSettings + MagicEffect) | Multiplication sign: "x2", "x INT", "(Inteligencia x 0.5)". No fix. |
| ª | OTHER | 13 | 11 | Feminine ordinal indicator: "6ª luna", "637ª llave de Divayth". Correct Spanish. No fix. |
| º | OTHER | 10 | Book:bk_arrilles_tradehouse | Masculine ordinal indicator: "Artículo 1º:". Correct Spanish. No fix. |
| nor | OTHER | 3 | 3 DialogueInfo | "al nor-noroeste del Monte Assarnibibi" (en: "north-northwest"). Understandable compass compound; the solid form "nornoroeste" would be more standard. Optional, not applied. |
| my | **ENGLISH** | 1 | GameSetting:sKeyName_EB | Value "My Comp" -- the label for the keyboard "My Computer" key; the English source is identical. A Spanish label would be "Mi PC" (fits the 7-char budget). Left OUT of the mechanical TSV (see hand-rewrite list) because `my` alone is not a safe whole-word target. |
| an | NAME-PART | 8 | 4 Armor + Npc:An_Deesei + Npc:an-zaw + 2 DialogueInfo | "Armun-An" bonemold armour, "An-Deesei", "An-Zaw". No fix. |
| on | NAME-PART | 7 | 4 | "On-Wan", "On-Wazei", "Sollicich-on-Ker". No fix. |
| at | NAME-PART | 3 | Book:BookSkill_Alchemy4 | "At-Hatoor", the third spirit. No fix. |
| not | OTHER | 1 | Book:bk_realbarenziah4 | "Creo que ese era el nombre, Know Not (No Conozco)" -- an English name deliberately kept with a parenthetical gloss. No fix. |

## Mechanical fixes

See `scratch/20260904-short-tokens-fixes.tsv`. Five rows, all phrase-scoped
except `sir`, because the bare typo tokens (`s`, `n`, `l`) are far too common
for a whole-word rule. Each `from` string was verified to occur exactly the
listed number of times across `src/`:

| from | to | occurrences | records |
| --- | --- | --- | --- |
| `Gan s un` | `Gan es un` | 6 | DialogueInfo 1524914885736721452, 279671404270616993, 1873326709214753273, 10181186361158731946, 2879430882321259064, 14648712045282628 (all in `31_Dialogue/3186_Maar_Gan.json`) |
| `más´s` | `más` | 1 | Book:bookskill_illusion5 |
| `a´n` | `aún` | 1 | DialogueInfo:23534222352549619984 |
| `a l Gremio` | `al Gremio` | 1 | Book:sc_fjellnote |
| `sir` | `señor` | 4 | DialogueInfo:472211891932115424, DialogueInfo:200463541159597361 (`script_text` Choice literals) |

None of the affected records are in `spell-nofix.txt`, so `just replace
scratch/20260904-short-tokens-fixes.tsv --dry-run` should report 13 changes.

## Records needing a hand decision (untranslated English)

These are not safe as whole-word rewrites and need a human call.

### 1. GameSetting:sKeyName_EB -- keyboard key label

- en: `My Comp`
- es: `My Comp`
- Suggested: `Mi PC`
- Note: this is the label for the multimedia "My Computer" key. The English
  source is unchanged, so leaving it is defensible; if the UI pass wants it
  Spanish, `Mi PC` fits the same width.

### 2. Npc:BM_snowarmortest / BM_snowarmortest_2 / Chappy_test_guy -- dev test NPCs

- en / es: `Snow Bear armor test guy`, `Snow Wolf armor test guy`,
  `Chappy's Test guy`
- Suggested: leave untranslated. These are leftover developer test actors, not
  reachable in game, and the Spanish already matches the English byte for byte.
  If the project prefers, add them to a skip list rather than translating.

### 3. DialogueInfo:472211891932115424 and DialogueInfo:200463541159597361 -- covered mechanically

Included here for completeness; the `sir` -> `señor` row handles both.

- 472211891932115424 (general darius, PcSex == 1)
  - script (es): `Choice "¡Alísteme, sir!" 1 "Hábleme de la Legión Imperial, sir." 2`
  - after fix: `Choice "¡Alísteme, señor!" 1 "Hábleme de la Legión Imperial, señor." 2`
- 200463541159597361 (general darius, the male twin) -- identical.

## Allowlist entries that are now dead

`ago`, `all`, `but`, `go` have zero occurrences in the fields `spell.py`
actually checks. Their only hits in `src/` are English script comments, record
ids, `_note` annotations, or `flags: DELETED` Topic records (`go free`,
`my story`, `my trade`, `my glove`). Safe to drop from `spell-allow.txt`.

`guy`, `ken`, `my` are only kept alive by dev-test records and one UI key
label; if those get excluded from the spellcheck they can go too.
