## 275. align.py pairs a speaker-sex copy with its sibling's English; twin_drift.py lets the two halves differ (2026-09-24)

Context: DECISIONS 274 splits a "mi oficio" class line that describes the
speaker into the original info, filtered to Male, and a new Spanish-only
info filtered to Female, placed right after it. The English has no info
with the new id, so align.py would leave the copy with no English (a
`coverage` es_only row, and no row in aligned.tsv for the checks that read
the English), and twin_drift.py would count "Soy sacerdote" / "Soy
sacerdotisa" as drift in the speakerless group of the English line
("sacerdote" / "sacerdotisa" is not an o/a ending). Writer 24 (continuing
writer 24a's uncommitted work), 2026-09-24.

Decision: (1) align.py gives a Spanish-only DialogueInfo the English of the
info right before it, with match "sex-copy", when all of these hold: its
prev_id is that info's id in the same topic; the two carry opposite
speaker_sex filters, Male and Female; and every other field that decides
when and how the entry fires is identical (speaker, race, class, faction,
cell, player faction, the rest of `data`, the filter list, the result
script and the sound file). The sibling's English is found by id or by the
topic+filters fallback, as for any info. Nothing else is recognised: a copy
out of place, with another filter, or with no sex filter keeps no English
and stays a coverage finding. (2) twin_drift.py does not compare two
variants of a group when every copy of one is a "sex-copy" row and the two
are filtered to opposite speaker sexes. Copies the English itself filters
by sex (most Voice topics) are still compared, and so are two copies of one
sex or a copy with no sex filter. (3) Tests: tests/test_alignment.py (the
copy takes its sibling's English with match sex-copy and leaves no coverage
row; six near misses keep no English), tests/test_twin_drift.py (the two
halves may differ beyond an ending; copies of one sex must agree; a copy
with no sex filter is compared with both; English sex-filtered lines are
still compared; the sex filter is read from `data.speaker_sex`).

Rejected: exempting every pair of opposite-sex variants in twin_drift.py
(writer 24a's first cut): it also hid 330 Voice groups whose sex filters
come from the English (voice 440 -> 110). A keep row per split line (about
70 rows for one mechanism). Aligning the copy through the English id in a
side table (a second source of truth beside the chain and the filters).

Consequences: the splits of STATUS A144 onward align with no coverage row;
twins voice stays at 440. STATUS run A143.

## 276. topic_graph.py: a speaker-sex copy shares its sibling's exception rows (2026-09-24)

Context: topic-graph-keep.tsv and topic-collisions-ok.tsv key their rows by
info id. The first split group of DECISIONS 274 gave four Female copies
whose Male originals carry such rows: "Counsel" for the noble and the
champion (the English "counsel" is not the wise woman's topic "mi consejo"),
"present" for the trader ("at present"), and "Grandes Casas" for the Dunmer
pauper (a stray the owner accepted as the same concept). The copy
translates the same English line and keeps the same wording around the
link, so the accident or the accepted stray is the same. Writer 24,
2026-09-24.

Decision: (1) topic_graph.py finds each Spanish line's sibling with
align.sex_copy_of (the live info right before it in the file, same topic)
and, when aligned.tsv pairs the line as a "sex-copy" (TOOLING 275), a
missing or stray row of the copy that no exception names by its own id is
excused by the sibling's row. A used row counts once per line it excuses;
it goes stale only if it excuses neither. (2) Tests in
tests/test_topic_graph.py: the copy is excused by its sibling's keep row;
an info aligned by id (not a sex copy) still needs its own row.

Rejected: one keep row per copy (four now, more with each split, each a
copy of its sibling's note); excusing by English text (a row would then
cover every twin of a line, which the per-id rows deliberately do not).

Consequences: topic-graph 0/0/0 with the splits of DECISIONS 274. STATUS
run A144.

## 277. The "mi oficio" Male/Female split: wording of the Female copies (2026-09-24)

Context: DECISIONS 274 split 70 class lines of "mi oficio" (review R26's 67
and the Temple pair, less the Slave line, plus the two Nightblade lines, which say "cuando me veo
amenazado" of the speaker; plus the Clothier pair writer 24a made). Each
Female copy changes only the words about the speaker; words about the
player (DECISIONS 243: "TÚ eres forastero", "para que seas mejor ladrón")
and generic ones ("ser minero normalmente significa", "un buen bardo",
"cualquier guerrero ... se hace llamar cruzado", "nosotros somos mineros
peligrosos" for a crew) stay. Writer 24, 2026-09-24; STATUS A145-A147.

Decision: (1) Feminine class words: costurera (Clothier; writer 24a's
choice, since "ropera" also reads as a wardrobe), sacerdotisa, noble, una
mercader, herrera, cantinera, tiradora, bruja, Boyante Armiger (epicene),
campeona, plebeya, minera, maestra de armas, cazadora, pastora, granjera,
matona, encantadora, instructora, caravanera, capitana de barco, gondolera,
vendedora de libros, apotecaria, cazadora de brujos, maga (de combate),
sanadora, hechicera, barda, peregrina, monja, ladrona, asesina, pícara,
arquera, exploradora, caballera, cruzada, bárbara, guerrera. "Caballera"
and "barda" are the regular feminines of the class nouns; "barda" is also
a wall in Mexico, but "Soy barda. Como artista, comparto
canciones..." cannot be misread. The Redoran noble is "caballera y campeona
del clan", the Hlaalu one "una princesa de los mercaderes". (2) Where the
feminine would drop a topic id the line must keep, the Female copy is
reworded so the id stays in a masculine or neutral phrase: the Temple
priestess is "cuidadora del templo" ("guardiana" would link "guardia");
healers "para pelear sin armas y con el cuerpo desprotegido" and monks
"Practico la defensa cuerpo a cuerpo y el arte de pelear desprotegido"
(topic "desprotegido", English "unarmored"); crusader and warrior "yo misma
hago de armero" (topic "armero", English "armorer"). (3) Terms: the Warlock
copy says "Soy una bruja", the feminine of Brujo; warlock.legacy gets an
accepted exception for that copy only, since "Bruja" is the Witch class and
cannot be an inflection of Brujo. enforcer.class gains "matona",
"matonas". (4) The Slave line 16121119831397932765 ("Soy un esclavo, sera")
is not split: "esclava" drops the topic "esclavo", which Falura Llervu, a
female Slave, answers (B3_ZainabBride). Owner question.

Rejected: rewording the priestess, healer, monk, crusader and warrior copies
without the topic id (DECISIONS 274(2)); "dama caballero" (archaic, and a
title rather than a trade); "mercadera" (rare; "la mercader" is the common
feminine).

Consequences: 70 Female infos in the Morrowind "mi oficio"; 0 pairs out of
English order (scratch/20260924-writer24/order.sh); topic-graph 0/0/0,
links 0, twins 0.

## 278. The variety "pinta" row: accented "qué", "con" only before "pinta de", and the missing tenses (2026-09-24)

Context: review R26 found the "pinta" row of variety-lexicon.tsv (TOOLING
263, DECISIONS 268) too loose in two places and too tight in three. "qu[eé]"
matched the relative "que", so "El artista que pinta retratos" was a hit;
"con" matched any "con pinta(s)", so "un guar con pintas rojas" (spots) was
a hit. And "tiene una pinta horrible", "tuvo pinta de trampa" and "gente de
pinta rara", all the appearance sense, were missed. Writer 24, 2026-09-24.

Decision: (1) Only the accented "qué" counts ("¡Qué pinta tienes!"). (2)
"con" counts only before "pinta de" ("con pinta de pobres desamparados");
"con esa/esta/buena/mala pinta" was and is matched through the determiner
or the adjective. (3) "tener" in any form, now also "tuv-" (tuvo, tuve,
tuvieron), optionally followed by "una" ("tiene una pinta horrible"). (4)
"de pinta" followed by a word other than "de" ("gente de pinta rara"); the
lookahead takes the singular only, so "una tela de pintas blancas" passes.
"tipos de mala pinta" and "yegua pinta" still pass (DECISIONS 268(2)). (5)
The prefilter stem "pint" is unchanged; LEXICON_CANDIDATE_SOURCE_SHA256 is
updated. (6) tests/test_variety.py gains the five new hits and three
passes ("El artista que pinta retratos", "con pintas rojas", "de pintas
blancas").

Rejected: dropping "con" entirely (loses "con pinta de pobres
desamparados", a hit case of the row since A140); excluding "una pinta
de" (a pint) from the "tener" branch ("tiene una pinta de loco" is the
appearance sense; a pint is rare enough to take a keep row if it appears).

Consequences: variety 0 hits on the tree. STATUS run A149.
