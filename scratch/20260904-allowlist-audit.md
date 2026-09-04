# spell-allow.txt judgment-bucket audit (2026-09-04)

Scope: every allowlist line whose reason matches one of the judgment families
(valid-Spanish-word, transparent-derivation, imperative/enclitic, enclitic form,
onomatopoeia/interjection, fragment, abbreviation) plus every reason shorter than
12 characters (which is what pulls in the `person name` / `NPC name` / `place name`
buckets). 998 lines total. `Rid`, `cn`, `co` excluded as already handled.

Method: word-by-word judgment against RAE Spanish (any variety) and in-world
coinage, backed by (a) hunspell suggestion classes -- 11 accent-only and 452
one-edit "near" candidates were reviewed individually -- and (b) context greps in
`src/` plus the English master via `tmp/aligned.tsv` for anything doubtful.
Note that this hunspell es_ES dictionary is weak (it rejects `seguió`, `xenófobo`,
`reducí`), so "hunspell doesn't know it" carries almost no signal on its own.

## Counts per family

| # | Reason family | Checked | Fine | Wrong | Unsure |
|---|---------------|--------:|-----:|------:|-------:|
| A | valid Spanish word or inflection missing from hunspell | 266 | 256 | 2 | 8 |
| B | valid Spanish word missing from the dictionary | 182 | 173 | 3 | 6 |
| C | transparent, valid Spanish derivation | 122 | 121 | 0 | 1 |
| D | valid imperative with enclitic / enclitics / pronoun, valid enclitic form | 154 | 154 | 0 | 0 |
| E | onomatopoeia/interjection | 80 | 77 | 2 | 1 |
| F | abbreviation ("abbreviation of X", "abbreviation \"X.\"") | 33 | 31 | 0 | 2 |
| G | fragment / token fragment / script code | 9 | 9 | 0 | 0 |
| H | person name / NPC name / place name / proper name / ... (short reasons) | 150 | 148 | 1 | 1 |
| I | other short reasons (`game term`, `valid form`) | 2 | 2 | 0 | 0 |
| | **total** | **998** | **971** | **8** | **19** |

Family D (154 imperative/enclitic entries) came out completely clean: every
stress mark follows the enclitic rule (`atácales`, `ajustícialo`, `muéstraselas`,
`distráela`, `extráelo`, `aseémonos`, `Mantenlo`/`mantenme`, the vosotros forms
`Aprehendedla`, `Bendecidla`, `mutilaros`). The one accent error of that shape
sits in family A instead (`Manténme`), and the correct `mantenme` is right there
in family D -- the same word allowlisted twice, once right and once wrong.

## WRONG (8)

| Word | Current reason | What it actually is | Fix |
|------|----------------|---------------------|-----|
| `Manténme` | valid Spanish word or inflection missing from hunspell | `mantén` + `me` is a llana ending in a vowel, so it takes no tilde; `mantenme` is already allowlisted correctly in family D | `Mantenme` |
| `cazarecompensas` | valid Spanish word or inflection missing from hunspell | RAE compound doubles the r: `cazarrecompensas`. Only 1 occurrence; the rest of src uses `caza-recompensas` (21x) and `Cazarrecompensas` (3x) | `cazarrecompensas` (a later house-style pass may prefer `caza-recompensas`) |
| `larges` | valid Spanish word missing from the dictionary | present subjunctive of `largarse` is `largues`. En: "Let's pretend I paid you to go away" -> "para que te larges" | `largues` |
| `infundibles` | valid Spanish word missing from the dictionary | not a word; the English is "tough, insoluble, and infusible unions", so the term is `infusible` | `infusibles` |
| `sire` | valid Spanish word missing from the dictionary | untranslated English/French vocative. En "Sire," / "my sire"; Spanish has no `sire` | remove: untranslated English (retranslate: `Sire,` -> `Majestad,` 4x; "A mi sire, el Rey de Solitude" -> "A mi señor") |
| `Mueree` | onomatopoeia/interjection | not an interjection: the English is "To the death!", rendered `¡A morir!` in the two sibling lines. Doubled e is a typo | `Muere` |
| `Sniff` | onomatopoeia/interjection | untranslated English leftover: the two standalone "Sniff." lines are translated `Olfateo.`, only "Sniff. This scent is new." was left in English | `Olfateo` |
| `Beuchamp` | person name | misspelling of the NPC `Louis Beauchamp` (13 correct occurrences); 1 bad occurrence in `src/Espanol - Bloodmoon/24_Dialogue/0555_BM_Airship.json` | `Beauchamp` |

After applying the fixes, these 8 lines should be deleted from `spell-allow.txt`
(`sire` too, once the two sentences are retranslated).

## UNSURE (19)

| Word | Family | Note |
|------|--------|------|
| `abrumante` | A | RAE has only `abrumador`; `abrumante` is attested in literary use. Book prose ("un abrumante contraste"). |
| `abrumamiento` | A | Nonstandard nominalization ("el principio de abrumamiento", Mages Guild quest); readable but not in RAE. |
| `aferrantes` | A | Active participle of `aferrar` is not lexicalized ("garras aferrantes"); stylistic, not a typo. |
| `chamanísticos` | A | RAE has `chamánico`; `chamanístico` is a calque of "shamanistic". |
| `bailiazgo` | A | Attested but rare; RAE lists `bailiaje`/`bailío`. |
| `calología` | A | Very rare Hellenism ("la calología" = the science of beauty); plausible in a Vivec-era text. |
| `Ceñidura` | A | Item name for "Reman's Girdle"; `ceñidor` is the garment, `ceñidura` the action of girding. |
| `Golem` / `golem` | A | RAE spells it `gólem`. 12 occurrences, all unaccented and internally consistent. |
| `espantosidad` | B | Coinage from `espantoso`; not in RAE. |
| `villanería` | B | RAE prefers `villanía`; `villanería` is attested but archaic. |
| `teleportación`, `teleportarse` | B | Anglicism competing with the project's own `teletransporte`/`teletransportar` family (also allowlisted). Consistency call, not a spelling error. |
| `status` | B | "el status quo"; RAE recommends the Latin `statu quo`. |
| `stock` | B | Raw anglicism in dialogue ("dado mi stock"); RAE registers it only as a foreign word. |
| `guarnicionarla` | C | `guarnicionar` is attested but marginal; `guarnecerla` is the mainstream verb. |
| `Hissssss` | E | English hissing onomatopoeia kept verbatim (En "Hiss!"/"Hisses"); Spanish would use `Ssssss`. Consistent across the three lines. |
| `Iz` | F | Reason says "abbreviation of Izquierda", but `Iz` occurs nowhere in src/ as a word -- the only hit is inside a base64 blob. Stale entry, harmless. |
| `Exclu` | F | Truncation without the period: "Poción de escudo de fuego exclu" (length-limited name). Sibling `Exclus.` has the period. |
| `Hewer` | H | "Alfhedil Elf-Hewer" keeps its English epithet while comparable epithets are translated (`Erich el Indigno`, `Geilir el Mascullador`). Name-policy call. |

## Spot-checks that came back clean (worth recording)

* `Apoteca` -- the English master is literally "Ibarnadad Assirnarari: Apotheca", so the banner is a hispanization, not a typo (94 `apotecario/a` elsewhere).
* `malahierbas` -- `Malahierba` is the established name for the plant "chokeweed" (`Container flora_chokeweed_02`).
* The whole H bucket of English-looking one-word NPC names was verified against
  the English masters: `Adding`, `Areas`, `Pelf`, `Weer`, `Ursine`, `Gwen`, `Ian`,
  `Katie`, `Jamie`, `Lesley`, `Nina`, `Garry`, `Dudley`, `Kaye`, `Tasha`, `Helga`
  are all genuine record names (en == es).
* Fragment/script-code entries (`but`, `Distance`, `Player`, `acos`, `aL`, `l`,
  `x`, `nor`, `princ`, `sec`, `pt`) all match their stated context.

## fixes.tsv

Also written to `scratch/20260904-allowlist-fixes.tsv` (one capitalization per row;
each `from` occurs exactly once in src/).

```
Manténme	Mantenme
larges	largues
cazarecompensas	cazarrecompensas
infundibles	infusibles
Mueree	Muere
Sniff	Olfateo
Beuchamp	Beauchamp
```

`sire`/`Sire` is deliberately not in the table: it needs a rewrite
(`Majestad` / `mi señor`), not a whole-word swap.
