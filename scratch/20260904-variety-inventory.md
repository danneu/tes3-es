# Peninsular usage inventory (2026-09-04)

What `just variety` finds in `src/` today, before any decision is made about
the neutral Latin American migration. Nothing in `src/` was edited to produce
this; the report is `tmp/variety.tsv` (columns: type, id, field, category,
match, snippet).

Run: `just variety` -> 2547 hits in 975 distinct records, 27 records skipped
(the `spell-nofix.txt` list; `variety-keep.txt` is still empty).

## Counts

| category | hits | distinct records |
| --- | ---: | ---: |
| vosotros | 1557 | 306 |
| lexicon | 990 | 741 |
| **total** | **2547** | **975** |

By record type:

| type | vosotros | lexicon | total |
| --- | ---: | ---: | ---: |
| Book | 1299 | 183 | 1482 |
| DialogueInfo | 241 | 645 | 886 |
| Script | 1 | 148 | 149 |
| MagicEffect | 16 | 1 | 17 |
| GameSetting | -- | 4 | 4 |
| MiscItem | -- | 4 | 4 |
| Container | -- | 2 | 2 |
| Npc | -- | 1 | 1 |
| Skill | -- | 1 | 1 |
| Dialogue | -- | 1 | 1 |

So the vosotros problem is overwhelmingly a *book* problem (146 books against
143 dialogue entries, but 5x the hits per record), while the peninsular
vocabulary is mostly *spoken* (645 of 990 hits in DialogueInfo, plus 148 in
MessageBox/Choice literals inside scripts).

The densest records are the ones to read first:

    74  Book:bk_RealBarenziah5      27  Book:bookskill_mercantile2
    55  Book:bookskill_destruction1 26  Book:bookskill_hand to hand4
    45  Book:BookSkill_Alchemy1     25  Book:bookskill_short blade1
    34  Book:bookskill_speechcraft4 24  Book:bookskill_unarmored3
    29  Book:bk_realbarenziah3      24  Book:bk_realbarenziah4

The 16 MagicEffect hits are all one sentence repeated across the Summon
effects: "atacaran a ti y a la invocacion cuando **os** vean" -- an "os"
covering "you and the summon", which neutral Spanish writes "los".

## 30 most frequent forms, vosotros

     224  os                 21  tenéis            7  encontraréis
     124  vuestro            18  merecéis          7  escuchad
     122  vuestra            14  queréis           7  pensáis
      94  vosotros           10  podríais          7  tengáis
      54  sois                9  estabais          6  necesitáis
      47  vuestros            8  dijisteis         6  podáis
      43  estáis              8  mirad             6  vais
      42  habéis              7  dañéis            6  veréis
      40  vuestras            7  dejéis
      39  debéis
      37  podéis
      25  veis
      24  sabéis

## 30 most frequent forms, lexicon

     262  vale               17  chaval            9  apetece
      98  coge               17  cogen             9  pillar
      91  coger              16  cogerlo           7  cogí
      59  cogió              15  cogeré            7  enfadada
      27  coges              13  cojas             7  enfade
      26  pasta              13  enfadado          7  tía
      23  pillado            12  cogieron          6  apetezca
      22  cogido             11  echará de menos   6  enfadados
      20  cogiendo           11  venga             5  cogerlos
      20  tío                                      5  cogiste

"coger" and its forms are ~400 hits on their own; "vale" 262; everything else
is a long tail. The whole lexicon the corpus actually uses is: coger (all
forms), vale, venga, pasta, pillar, tío/tía, chaval, enfadar, apetecer, echar
de menos, capullo, chorradas, judías, melocotón, joder. Every other row of
`variety-lexicon.tsv` has zero hits today -- coche, ordenador, patata, zumo,
cerilla, guay, cutre, gilipollas, hostia, aparcar, follón, mola/molar, chulo,
curro, flipar, majo (after the "maja y mortero" exclusion), alubias, tocar
las narices, "a tomar por culo" -- and is kept so a future edit cannot
reintroduce them unnoticed.

## Doubtful hits, and what the script does

Everything below was read in the report output before the rule was settled.

1. **`-ados` / `-idos` past participles** (antepasados, soldados, bandidos,
   asesinados, sonidos, rigidos -- over 3000 hits in the first run). They were
   matched as "imperative + clitic *os*". But a plural imperative loses its
   `d` before `os` (*sentaos*, never *sentados*), so `os` can never follow
   `-ad`. It is out of the clitic list, and the whole class is gone. The
   reflexive form is caught by the `-aos` rule instead.
2. **Nouns and adjectives in `-eos` / `-ios`** (craneos, subterraneos,
   foraneos, aplastacraneos, titubeos, erroneos, cotilleos, torneos, oseos,
   mausoleos, coliseos, idoneos, contemporaneos, amorios, desvarios -- ~100
   hits). The stem cannot tell *protegeos* from *torneos*, so `-eos` and
   `-ios` are matched from a closed word list (`IMP_REFLEX`) of the `-er` and
   `-ir` reflexive imperatives, not by regex. The `-ar` forms in `-aos` stay
   open (regex), because there the only word in the way is *caos*, which is in
   the stoplist. Cost: a rare `-eos`/`-ios` imperative that is not on the list
   is missed; the forms actually present (poneos, moveos, protegeos,
   deshaceos, reunios, dividios, idos) are all on it.
3. **Nouns in `-is`** (pais, paises, anis, jabalis, rubis, esquis, bisturis,
   maravedis, seis, dieciseis, gris, iris, tenis). Stoplist, as the task
   prescribes. Checked afterwards: every one of the ~230 distinct `-is`/`-is`
   forms the report now shows is a real verb form (abuseis ... vivis); no noun
   survives. Two of them are upstream typos that are still vosotros
   (*erais* for "erais", *encontrareis* for "encontrareis").
4. **"Dad" in "Foyada Bani-Dad"** (13 hits) -- a place name, matched by the
   bare imperative *dad*. Any hit with a hyphen immediately before or after it
   is now dropped (`hyphenated()`), which also covers "Ashar-Dad". The two
   real "Dad la espalda / apuntad" hits survive.
5. **"id" and "sed"**, which are also `id` and "thirst". Only flagged
   sentence-initially or after `!` `?` or a comma, as prescribed. That leaves
   4 real hits ("Id y haced una copia...") and 4 false ones, all in
   `bk_NGastaKvataKvakis_c/_o`, the fake-Esperanto book, where "sed" is a word
   of the invented language. If the register list is ever used, those two
   books belong in `variety-keep.txt`.
6. **Standalone "os"** (224 hits). Sampled 12 at random: all are the clitic
   pronoun ("os mostrare el camino", "no os preocupeis"). No noun "os"
   ("hueso" sense) appears in the corpus. Rule kept as prescribed: any
   standalone "os" is a hit.
7. **"maja y mortero"** (20 hits) -- *maja* is the pestle of the alchemy
   apparatus, not the peninsular adjective. Excluded by a lookahead in the
   lexicon row.
8. **"Tio Crassius", "Tio Triffith"** (~39 of the original 67 hits) -- a
   nickname, not the vocative. `tio/tia` followed by a capitalized word is
   excluded, on top of the prescribed `mi/tu/su` exclusion. What is left
   (20 *tio*, 7 *tia*, 1 *tios*) is
   still mixed: real kinship ("sus tios Magnus y Cephorus", "el tio de
   Uriel") next to the real vocative ("Pero tio, dijo Torik"). Kept flagged
   and noted in the lexicon file: it needs an eye, not a rule.
9. **"pasta"** (26 hits) -- every single one is the alchemical/culinary paste
   ("una pasta que restaura fuerza", "armaduras de pasta de hueso"), none is
   money. The row is kept because "pasta" as money is exactly what a future
   edit might introduce, but as of today this whole class is noise.
10. **"capullo"** (2 hits) -- both "Capullo de belladona", the flower bud.
    Noise, flagged with a note.
11. **"cojo"** (4 hits) -- ambiguous between "I take" and "lame". Left in,
    noted.
12. **"judias"** (1 hit) -- the dish, not the demonym. Both senses share the
    spelling; the demonym reading is the false positive to watch for here.
13. **recoger / escoger / acoger** are not flagged: the word-start assertion
    means a letter before "cog" blocks the match. Confirmed, zero hits.
14. **"venga"** was narrowed beyond the task's wording: bare sentence-initial
    *venga* is very often the subjunctive of *venir* ("Venga quien venga"),
    so the row also requires a following comma/period or one of *ya, hombre,
    va, vamos*. 11 hits remain.

## Register candidates

From `tmp/aligned.tsv`: records whose **English** text uses the archaic second
person (thee, thou, thy, thine, ye, hath, doth, art thou). These are the
records where vosotros may be a register choice rather than a Spain choice,
and so the first candidates for `variety-keep.txt`.

33 records in all; **17 of them already carry vosotros forms** today.

**Book -- 20 records, 13 with vosotros.** English forms: thou 21, thee 15,
thy 13, ye 7, hath 3, thine 1, doth 1.

    bk_arcanarestored (vos)        bk_saryonisermonsmanuscript (vos)
    bk_arrilles_tradehouse         bk_saryonissermons (vos)
    bk_bookdawnanddusk (vos)       bookskill_alchemy4
    bk_hospitality_papers          bookskill_armorer4
    bk_legendaryscourge (vos)      bookskill_athletics1 (vos)
    bk_realbarenziah1 (vos)        (+ bookskill_blunt weapon4, medium armor4,
    bk_realbarenziah4 (vos)          short blade4, unarmored5 -- all vos;
    bk_redbookofriddles (vos)        sc_alvusiaswarping, sc_cureblight_ranged,
                                     sc_daerirsmiracle -- none)

**DialogueInfo -- 13 records, 4 with vosotros.** English forms: ye 8, thy 3,
thee 2, thou 1.

    114270181938618692    2355818781804220265    2823228763200130073 (vos)
    145821979339758062    261433066267412580     28491118892498420120
    170442696144488749    26442662180976552 (vos) 31338133502524219876 (vos)
    223146195503927628    280595387110124720 (vos)

Full list with the vosotros mark: `tmp/register-ids.txt`.

Caveats, so nobody reads more into this than it says:

* `tmp/aligned.tsv` does not cover Cell names or Dialogue topics (their ids
  differ between languages), so this list cannot see them.
* The English of the 36 Lessons of Vivec does *not* use thee/thou, so the
  sermons do not appear here at all, even though the Spanish text of
  `bk_SaryonisSermons`, `bk_vivec_murders`, `bk_vivecs_plan` and friends is
  exactly the archaic register the exception list was meant for. English
  archaism is a starting point, not the criterion.
* Conversely, 289 of the 306 records with vosotros have a perfectly plain
  English original, and are ordinary Spain-Spanish usage.

No decision is recorded here and no `src/` file was touched.
