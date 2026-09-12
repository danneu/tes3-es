# Prefix-link triage: the top 20 Spanish topic ids by prefix-only hits

Read-only research under DECISIONS 64 and TOOLING 201. Nothing in `src/` was
touched. Scripts (all read-only, typed):

- `scratch/_prefix_scan.py` -- the project's own collision pipeline
  (`scripts/topic_collisions.py`: speaker compatibility, the English
  whole-word carve-out, `topic-collisions-ok.tsv`) with each surviving hit
  classified whole-word vs prefix-only and the colliding surface form
  recorded. Output: `tmp/_prefix_hits.tsv` (2743 rows).
- `scratch/_prefix_intro.py` -- responses per topic and the lines that spell
  it whole-word (how the player learns it; none of the 20 has an AddTopic).
- `scratch/_prefix_actors.py` -- resolves each topic's response filters to
  concrete NPCs and recounts the prefix hits those NPCs can actually reach.
- `scratch/_prefix_reword.py` -- the reachable lines and, more usefully, the
  number of *distinct* Spanish strings a REWORD would have to write.
- `scratch/_prefix_candidate.py` -- runs the engine walk for a proposed new
  id over the whole corpus with no speaker filter (an upper bound: 0 here
  means safe for every actor).

## Two engine facts that shape every recommendation

1. **Reachability.** openmw f4bec41,
   `apps/openmw/mwdialogue/dialoguemanagerimp.cpp:344-412`:
   `updateActorKnownTopics` builds `mActorKnownTopics` by running the
   dialogue filter against *this actor*, and `getAvailableTopics` keeps only
   `mActorKnownTopics ∩ mKnownTopics`. The keyword trie that paints links is
   built from that list. So a topic only ever paints in the window of an NPC
   who answers it. `topic_collisions.compatible()` is a filter-set
   comparison, not an actor test: a response filtered to `sul-matuul` is
   "compatible" with a line filtered `speaker_class = savant`, so the raw hit
   counts overstate. The "reach" column below is the actor-resolved count.
2. **Auto-teaching.** Same file, lines 117-125: `addTopicsFromText` runs the
   *same* prefix-permitting keyword search over a response's text and adds
   every matched topic the actor answers to `mKnownTopics`. So a false-
   positive prefix match does not only paint -- it silently hands the player
   the topic. That is the extra cost of a harmful collision, and it is why a
   confined-but-wrong id (`fe`, `deber`) still deserves a fix.

## Table

`hits` = prefix-only hits under the project's filters. `reach` = lines an NPC
who actually answers the topic can speak. `strings` = distinct Spanish texts
among those (the writing cost of a REWORD).

| topic_es | topic_en | hits | harmful | reach | strings | introduced by | recommendation | new id / lines | rejected |
|---|---|---:|---:|---:|---:|---|---|---|---|
| deber | duty | 309 | 307 | 73 | 59 | no AddTopic; 11 whole-word lines; only Sul-Matuul answers | RENAME | `deberes` (0 prefix, 8 lines already say it) | REWORD 59 strings of "deberías" |
| servir | to serve | 232 | 232 | ~5 real | -- | no AddTopic; Dagoth Odros (a Creature) alone answers | RENAME | `servir a Lord Dagoth` (0 prefix, 2 whole-word) | KEEP -- auto-teach fires on his own lines |
| fe | faith | 227 | 227 | 108 | 96 | no AddTopic; 14 whole-word lines; one NPC, `ordinator_high fane` | RENAME (owner call on wording) | `fe verdadera` (0 prefix, 1 whole-word) | KEEP -- a 2-letter id is the worst possible prefix |
| guardia | guard | 193 | ~28 | 54 | -- | Hello x91, Greeting 1 x28; 377 NPCs answer | KEEP + `*` ok row | -- | RENAME -- English "guard" prefixes as much (339 vs 220) |
| salud | health | 164 | 158 | 40 | 28 | attribute lore lines; 7 tutor NPCs answer | KEEP + `*` ok row (owner call) | -- | RENAME `puntos de salud` -- splices a phrase into a bare attribute list |
| lanza | spear | 128 | 128 | 15 | 15 | 8 whole-word lines; spear trainers + class Savant | REWORD | 15 lines | RENAME `manejo de la lanza` -- it is a skill name in 8 skill lists |
| forastero | outlander | 112 | 0 | 175 | -- | Hello x156, Greeting 5/9; 3041 NPCs | KEEP | -- | anything -- `forasteros` is the same word, and reserved (DECISIONS 65) |
| plan | plan | 71 | 68 | 41 | 34 | no AddTopic; only Tashpi Ashibael answers | RENAME (owner call) | `mi plan` (0 prefix, 6 whole-word) | KEEP -- "planta/plantación" is 64 of 71 |
| autor | author | 65 | 65 | 21 | 18 | one whole-word line (Barenziah); Mero + Barenziah | RENAME (owner call on wording) | `un autor` (0 prefix, 1 whole-word) | REWORD -- "autoridad" is the right word in all 18 |
| mercader | trader | 63 | 0 | 32 | -- | Servicios x14; 75 NPCs | KEEP | -- | -- |
| Imperial | Imperial | 48 | 0 | 174 | -- | Greeting 5 x49, culto imperial x33 | KEEP | -- | -- |
| sanador | healer | 40 | 0 | 24 | -- | Hello x90, Greeting 5/4 | KEEP | -- | -- |
| fuerza | strength | 40 | ~0 | 42 | 12 | attribute lore lines; 7 tutor NPCs | KEEP + `*` ok row | -- | RENAME -- breaks the attribute family |
| ley | law | 33 | 16 | 14 | 12 | Imperio x16, últimos rumores x15; one NPC | KEEP + `*` ok row | -- | RENAME `la ley` -- prefixes "la leyenda" |
| vocal | Mouth | 29 | 3 | 32 | 29 | Greeting 5 x8, Casa Telvanni; 20 responses | KEEP + `*` ok row | -- | RENAME -- the rank is settled (DECISIONS 71(5)) |
| mandato | Writ | 26 | 0 | 38 | -- | the Morag Tong target topics; morag tong faction | KEEP | -- | -- |
| encantar | enchant | 26 | 26 | 3 | 3 | encantar objetos x6; class Savant/enchanters | REWORD | 3 lines | RENAME `encantamiento` -- 85 prefix hits of its own |
| pergamino | scroll | 22 | 0 | 4 | -- | pequeño secreto, encantadores; 2 NPCs | KEEP | -- | -- |
| Orco | Orc | 22 | 0 | 13 | -- | Hello x87 | KEEP | -- | -- |
| enfermedad | disease | 22 | 0 | 47 | -- | Greeting 4 x55 | KEEP | -- | -- |

## Per topic

**deber / duty (309, all but 2 harmful).** Sul-Matuul is the only responder
(`src/Espanol - Morrowind/31_Dialogue/3622_deber.json`, speaker_id
`sul-matuul`; the response is the Nerevarine prophecy, "Debes derrotar a la
Sexta Casa y a Dagoth Ur"). The colliding forms are the modal verb:
`deberías` 218, `debería` 63, `deberían` 19, `deberíamos` 6, `deberá` 1 --
category (b), unrelated. Only `deberes` 2 is the concept. 73 lines are
actually reachable by Sul-Matuul (59 distinct strings), all of them generic
unfiltered lines he inherits, e.g. 1140_Nerevarine_Urshilaku "Primero
deberías escuchar el consejo de Sul-Matuul." The player meets him mid-main-
quest, so the topic is learned late -- but auto-teach means his first
"deberías" hands it over before Nibani ever sends you. **RENAME to
`deberes`**: `_prefix_candidate.py` gives 0 prefix-only hits and 8 whole-word
lines that already spell it, and the plural fits the response, which lists
four duties. `scripts/rename_topic.py` rewrites the topics.tsv row, the
Dialogue record and leaves a DELETED stub; the 11 lines that spell "deber"
whole-word today must be re-read and the handful Sul-Matuul can speak
changed to "deberes" so the topic stays learnable. No journal or cell name
carries "deber". Rejected: REWORD -- 59 strings, and "deberías" is the plain
Spanish modal with no register-preserving substitute.

**servir / "to serve" (232).** `3514_servir.json`, answered only by Dagoth
Odros -- a Creature, not an NPC, which is why the actor resolver returns 0
NPCs. Colliding forms: `servirte` 223, `serviré` 5, `servirá` 3, `serviría`
1 -- category (b) in the sense that matters, because "¿En qué puedo
servirte?" is a shopkeeper's service greeting and Dagoth Odros never speaks
it. Realistic exposure is his own handful of lines (Greeting 1 "¿Has venido
a servir? ¿O a disputar mi puesto?", `disputar mi puesto` "¿qué deshonra hay
para un mortal en servir a un dios?"), in which the link and the auto-teach
both fire. English is the phrase "to serve", so a phrasal Spanish id is
faithful: **RENAME to `servir a Lord Dagoth`** (0 prefix, 2 whole-word lines
already carry it, including the Imperial Legion "de servir a Lord Dagoth"
line). Rejected: KEEP -- cheap to fix and the auto-teach is real.

**fe / faith (227, essentially all harmful).** `3680_fe.json`, one responder,
`ordinator_high fane` ("La fe todo lo vence. Ten fe en la ley."). The
two-letter id draws in 36 distinct unrelated words: `feudo` 45, `fel` 41,
`feroces` 14, `fedris` 10 (an NPC name), `feliz` 9, `fea/feo/feas` 16,
`fecunda` 6, `feria` 5, `fermentado` 5 -- category (b) throughout; only
`fervor`/`fervorosos` 3 are arguably adjacent. Reach is 108 lines / 96
strings, but inflated: `topic_collisions` ignores cell filters, so the
"Estás en el Feudo Venim" greetings (Ald'ruhn) can never be spoken by an
Ordinator standing in the Fane of Vivec. What remains is still the worst id
in the corpus per character. **RENAME to `fe verdadera`** -- 0 prefix hits,
and the phrase already exists verbatim in the Ordinator Idle line
1422415991191963830 "Tres dioses, Una Fe Verdadera", so the topic stays
learnable without inventing content; the Ordinator's own response can read
"Ten fe verdadera en la ley." Owner call on the wording (alternatives: `la
verdadera fe`, `fe en el Templo`). Rejected: KEEP, and rejected `la fe`,
which `_prefix_candidate.py` shows still prefixes "la Feria del..." x9 and
"la feroz..." x5.

**guardia / guard (193, ~28 harmful).** `3598_guardia.json`, 7 responses
including class `barbarian`/`hunter` and the Imperial Legion faction -- 377
NPCs, learned from the very first "Hello" (91 lines). Forms: `guardias` 165
(category (a), the plural of the topic's own concept), `guardianes` 17 and
`guardiana` 11 (category (c): a guardian is a different noun, but the link
lands on the guard topic, which is close enough to be unsurprising).
English "guard" prefixes *more* than the Spanish (339 vs 220 prefix-only
hits in the parity scan), so this is vanilla behavior, not a translation
defect. **KEEP** with a `guardia<TAB>*` row in `topic-collisions-ok.tsv`.
Rejected: a rename, which would cost the most-used topic id in the game its
natural name for no gain over the English original.

**salud / health (164, 158 harmful).** `3613_salud.json` is the Health
attribute ("La salud de una criatura mide su capacidad de aguantar el
castigo físico"), answered by the seven attribute tutors -- Strillian Macro,
Melvure Rindu, Eraamion, Artisa Arelas, Ygfa, Smokey Morth, Estirdalin.
Forms: `saludos` 146, `saludo` 4, `saludamos` 3, `saludarte` 2, `salude` 2,
`saludar` 1 -- category (b), the greeting verb, plus `saludable` 6 which is
genuinely the health concept. 40 reachable lines / 28 strings, and they are
the most visible lines in the game: "Saludos, ciudadano. Soy %name...",
"Saludos, bretón.", "Oh, saludos. ¿Cómo estás?" -- the tutor's opening word.
**KEEP** with a `salud<TAB>*` row, and treat it as an owner call, because
the two fixes are both bad: REWORD would have to replace "Saludos" as a
greeting across the whole game (those 28 strings are generic, shared with
every NPC, and "Saludos" is the register-correct greeting), and a RENAME
breaks the attribute family. The decisive evidence for the family is
`atributos fundamentales` (6 twins, ids 1419312496317607602 and siblings):
"agilidad, resistencia, fatiga, salud, inteligencia, suerte, personalidad,
velocidad, fuerza, voluntad" -- every member is a bare word, so `puntos de
salud` (which `_prefix_candidate.py` confirms is collision-free) would have
to be spliced into a list of bare attribute names in six places and would
read wrong next to `fatiga` and `fuerza`. Rejected: that rename.

**lanza / spear (128, all harmful).** `3604_lanza.json`, the weapon skill,
answered by Garothmuk gro-Muzgub and class `savant` -- 20 NPCs. Every form
is the verb *lanzar*: `lanzador` 39, `lanzadores` 36, `lanzar` 23, `lanzan`
20, plus 10 more -- category (b). Reach is small and concentrated: 15 lines,
15 distinct strings, dominated by the guild-guide line "Un guía del gremio
es un lanzador de hechizos del Gremio de Magos que ofrece transporte
mágico..." (4 copies) and conjuration lore "...seres de los reinos
exteriores para servir al lanzador". Savants say both those lore lines and
the spear topic, so this fires in real play. **REWORD the 15 lines.** Two
samples that keep meaning and register: "Un guía del gremio es un lanzador
de hechizos del Gremio de Magos que ofrece transporte mágico por una módica
tarifa" -> "Un guía del gremio es un mago del Gremio de Magos que ofrece
transporte mágico por una módica tarifa"; "...invocan objetos mágicos y
seres de los reinos exteriores para servir al lanzador" -> "...para servir a
quien los invoca". Rejected: RENAME to `manejo de la lanza` (0 collisions)
-- the id is a skill name and appears inside bare skill lists ("espada de
hoja larga, hacha, lanza y atletismo", 8 teaching lines), where a phrase
reads wrong. Note the reword is not permanent: new prose can reintroduce
"lanzador", so this id stays on the `topic-collisions` review list.

**forastero / outlander (112, 0 harmful).** `forasteros` 112 is the plural of
the same word; the link goes to the Outlander topic, exactly what DECISIONS
64(3) accepts, and the word is reserved for Outlander by DECISIONS 65.
Learned from Hello (156 lines) and Greeting 5/9 -- immediately. **KEEP.**

**plan / plan (71, 68 harmful).** `3629_plan.json` is Tashpi Ashibael's plan
to leave for the mainland in the Mages Guild "kill the necromancer" quest
("Dile a Ranis Athrys que estoy muerta"); she is the sole responder. Forms:
`planta` 24, `plantaciones` 19, `plantación` 10, `plantas` 10 -- category
(b) -- against `planes` 3 and `planos` 2. Reach 41 lines / 34 strings, e.g.
"Queda aquí, en el Cuartel Extranjero, ... de la planta central inferior."
and the plantation directions around Pelagiad. The only whole-word teaching
line reachable today is the Imperial Cult "el Imperio es el trabajo terrenal
del Plan Divino" -- the topic is effectively learned from a false positive.
The quest is mid-Mages-Guild, so the player has it late and briefly. **RENAME
to `mi plan`** (0 prefix hits, 6 whole-word lines already spell it), or
`el plan de Tashpi` (0 prefix, 0 whole-word -- would need a line written).
Owner call between the two. Rejected: KEEP -- 68 of 71 hits are the
unrelated "planta".

**autor / author (65, all harmful).** Answered by Plitinius Mero and
Barenziah, both in Mournhold; the one teaching line is Barenziah's
517669172142116495 "Ahhh... Plitinius. Un querido amigo mío. Un autor, un
hombre del pueblo." Forms: `autoridades` 22, `autoridad` 21, `autorizó` 7,
`autorizado` 6, `autorización` 4 -- category (b) throughout. This one is
genuinely reachable rather than theoretical: Plitinius Mero's class is
`Savant` (`src/Espanol - Tribunal/19_Npc.json`), so he speaks the whole
savant lore corpus -- "El Castillo Ebonheart es la sede de la autoridad
imperial en Vvardenfell", "La Morag Tong es un gremio de asesinos autorizado
por el Imperio", "el emperador autorizó" -- 21 reachable lines, 18 distinct
strings. **RENAME to `un autor`** (0 prefix hits, 1 whole-word line, which is
exactly Barenziah's line, so nothing needs rewriting). Owner call on the
wording; `el autor de las memorias` is also collision-free but would need a
teaching line written. Rejected: REWORD -- "autoridad" is the correct word in
all 18 strings and there is no substitute that keeps the register.

**mercader / trader (63, 0 harmful).** `mercaderes` 63, the plural of the
topic's own concept; introduced from Servicios and the trader topics.
**KEEP.**

**Imperial (48, 0 harmful).** `imperiales` 48, the plural/adjective of the
same concept. Learned from Greeting 5 (49 lines) onwards. The English
`Imperial` prefixes 63 times itself. **KEEP.**

**sanador / healer (40, 0 harmful).** `sanadores` 27, `sanadora` 9,
`sanadoras` 4 -- inflections of the same word; `scripts/protect.py:42` already
cites "sanador inside sanadora" as the expected engine behavior. **KEEP.**

**fuerza / strength (40).** `fuerzas` 40 only. Category (c) leaning
harmless: the topic is the Strength attribute, and the hits are "las sutiles
fuerzas mágicas del mundo invisible" / "las fuerzas elementales" -- the same
word in a different sense, and the link still lands on a word the reader
recognises. Only 12 distinct strings, all magic lore from the same 7 tutors.
**KEEP** with a `fuerza<TAB>*` row. Rejected: RENAME -- same attribute-family
argument as `salud`, with less justification since no unrelated word is
involved.

**ley / law (33, 16 harmful).** `3679_ley.json`, the same lone
`ordinator_high fane`. `leyes` 17 is the plural of the concept (category
(a)); `leyenda` 10, `leyendas` 5, `leyendo` 1 are unrelated (category (b)).
Reach is 14 lines / 12 strings and nearly all of them are Bloodmoon Skaal
lines ("Cuenta la leyenda que el Adversario corrompió a Corazón-Colmillo",
"Has violado las leyes de los skaal") that a Vivec Ordinator cannot speak --
the reach count ignores cell and quest filters. **KEEP** with a `ley<TAB>*`
row. Rejected: RENAME to `la ley`, which `_prefix_candidate.py` shows still
prefixes "la leyenda".

**vocal / Mouth (29, 3 harmful).** `vocales` 26 is the plural of the Telvanni
rank Vocal, settled in DECISIONS 71(5) -- category (a), the link goes to its
own concept: "Los vocales de los demás consejeros están en la Sala del
Consejo", "Tienes que hablar con uno de los vocales." Only `vocalizaciones`
3 is unrelated. **KEEP** with a `vocal<TAB>*` row. Rejected: a rename --
the rank word is a settled decision and the plural is the concept.

**mandato / Writ (26, 0 harmful).** `mandatos` 26, the plural; answered only
by the Morag Tong faction, taught by the target topics (Ienith, Sarayn
Sadus, ...). **KEEP.**

**encantar / enchant (26, all harmful).** `3405_encantar.json` is the
Enchant discipline, answered by class `Savant` and the enchanters. Forms:
`encantaría` 21, `encantará` 4, `encantaron` 1 -- the verb *encantar* in its
"I'd love to" sense, category (b). But reach is only **3 lines**: "Sí,
luego. Me encantaría.", "Conociendo a ese patán, andará bebiendo y de putas
en A Medio Camino. Me encantaría ponerle las manos encima...", and one
enchanter line where the collision is the concept itself. **REWORD the 3
lines**: "Sí, luego. Me encantaría." -> "Sí, luego. Con mucho gusto."; "Me
encantaría ponerle las manos encima" -> "Ya me gustaría ponerle las manos
encima". Rejected: RENAME to the noun `encantamiento`, which
`_prefix_candidate.py` shows has 85 prefix hits of its own
(`encantamientos`) and would also collide with the existing `encantar
objetos` topic.

**pergamino / scroll (22, 0 harmful).** `pergaminos` 22, the plural; two
responders. **KEEP.**

**Orco / Orc (22, 0 harmful).** `orcos` 22, the plural demonym. **KEEP.**

**enfermedad / disease (22, 0 harmful).** `enfermedades` 22, the plural;
learned from Greeting 4 (55 lines). **KEEP.**

## Proposed order of work

Mechanical, no judgment needed (do these first, one commit):

1. `topic-collisions-ok.tsv` `*` rows for **guardia, salud, fuerza, ley,
   vocal**, each with the note this file gives. No `src/` change; drops ~460
   rows off the review list and records why.
2. **encantar**: reword 3 lines. One sweep script.
3. **lanza**: reword 15 lines (15 distinct strings), mostly the four copies
   of the guild-guide line. One sweep script.
4. **deber** -> `deberes`: `scripts/rename_topic.py`, then re-read the 11
   whole-word "deber" lines and write "deberes" into the ones Sul-Matuul can
   speak. Candidate verified collision-free.
5. **servir** -> `servir a Lord Dagoth`: `rename_topic.py`; the 2 whole-word
   lines already carry the phrase.

One-line owner calls (each needs a yes/no or a wording choice before the
rename can run):

6. **fe** -> `fe verdadera`? (alternatives: `la verdadera fe`, `fe en el
   Templo`). The worst id per character; the phrase already exists in an
   Ordinator Idle line.
7. **plan** -> `mi plan` or `el plan de Tashpi`?
8. **autor** -> `un autor` or `el autor de las memorias`?
9. **salud**: accept (recommended) or rename to `puntos de salud` and splice
   the phrase into the six `atributos fundamentales` twins? This is the
   highest-visibility false positive in the game ("Saludos" x146) and the
   only one where the recommendation is to live with it, so it should be
   asked explicitly rather than assumed.

After 1-9, rerun `just topic-collisions`; the remaining rows should be the
category-(a) inflections covered by the new `*` rows.
