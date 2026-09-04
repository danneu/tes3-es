# Audit: DialogueInfo ids reused under more than one topic

Read-only audit of the 98 vanilla `DialogueInfo` ids that live under more than
one Dialogue topic in `src/Espanol - Morrowind/31_Dialogue/`. Until commit
`1c2310a` the alignment table collapsed each such id to one row, so a copy could
be reviewed against the *other* copy's English. One mistranslation had already
been found and fixed that way (`1991564472663317568` under Ascenso, `ac54a19`).
This checks the other 97.

## Method and a caveat about the tooling

`just align` was re-run (the table on disk predated `1c2310a`). The audit does
**not** trust `tmp/aligned.tsv` alone: for the two big clusters the aligner still
picks the wrong English. `align.py` pairs a Spanish topic to an English topic by
shared entry ids, and in the Sanguine and slave-name clusters every sibling topic
holds the *same* set of entry ids, so many topics collapse onto one English topic
(e.g. all six slave topics claim `Manilian Scerius`, all six armor topics claim
`Sanguine Balanced Armor`). `just ctx` therefore still shows the wrong English for
~50 of these copies.

Ground truth here was rebuilt directly from `tmp/en/*.json` and `src/`, pairing
Spanish topics to English topics by the language-independent parts of each entry
(entry id, filter ids/functions/values, `script_text`, `speaker_id`), one-to-one.
Six pairs were still tied on that score and were resolved by the untranslated
topic name (`Idroso Vendu`/`Ethal Seloth`, `jewels`/`Maurrie's jewels`,
`1000-drake pledge`/`generous pledge`). Every one of the 308 copies then had an
English of its own.

**Recommendation for the owner:** teach `align.py` to break a topic-pairing tie
with that per-entry signature. Until then `just ctx` lies about the Sanguine and
slave clusters, which is exactly where a future pass would go wrong again.

## Counts

| unit | count |
| --- | --- |
| duplicated ids | 98 |
| copies (id x topic) | 308 |
| copies whose siblings all share the same English (IDENTICAL-EN) | 130 |
| copies with a distinct English of their own | 178 |
| OK (Spanish translates its own English) | 305 |
| SWAPPED (Spanish translates a sibling copy's English) | 3 |
| OTHER | 0 |

Per id: 43 ids are IDENTICAL-EN throughout, 55 have at least two different
Englishes. Two ids carry the three bad copies; all other 96 ids are clean.

## The three bad copies

All three are the same failure: a copy in a *shared-answer* topic (`Requisitos`,
`Ascenso` -- topics that hold one entry per faction) was overwritten with the
Spanish of the unrelated quest/place entry that happens to share its INFO id.

### 1. `107193086989225800` under `Requisitos` (Imperial Legion) -- SWAPPED

EN: *The Legion selects for endurance, the soldierly virtue, and personality, the
citizen's virtue, for service in the Legion is the model for the duties of
Imperial citizenship. As a trooper or knight, you must master the long blade,
spear, and blunt weapons. You must block whatever blows you can, and take
unblocked blows upon your heavy armor. The Legion recruit must also be athletic
to evade, maneuver, and charge on the field of battle.*

Current ES is the `Drulene Falen` copy ("Para encontrar el rebaño de Drulene...").

New ES: *La Legión escoge por la resistencia, la virtud del soldado, y por la
personalidad, la virtud del ciudadano, pues servir en la Legión es el modelo de
los deberes de todo ciudadano imperial. Como soldado o caballero, debes dominar
la espada de hoja larga, la lanza y las armas contundentes. Debes bloquear
cuantos golpes puedas y encajar en tu armadura pesada los que no alcances a
bloquear. El recluta de la Legión también necesita atletismo para esquivar,
maniobrar y cargar en el campo de batalla.*

### 2. `107193086989225800` under `Ascenso` (Mages Guild) -- SWAPPED

EN: *Advancement in the Mages Guild does not occur by magic. Pay more attention
to your duties and make sure you understand our requirements.*

Current ES is the same `Drulene Falen` copy.

New ES: *El ascenso en el Gremio de Magos no llega por arte de magia. Presta más
atención a tus tareas y asegúrate de entender nuestros requisitos.*

("tareas" and "requisitos" are the Spanish topic ids for *duties* and
*Requirements*, so both links resolve, as in the neighbouring Ascenso entries.)

### 3. `83172224776130996` under `Requisitos` (Mages Guild) -- SWAPPED

EN: *The Guild of Mages only accepts candidates of keen intelligence and dominant
will. Candidates must exhibit mastery in the great schools of magic: Destruction,
Alteration, Illusion, and Mysticism. Candidates must also display practical
knowledge of enchantments and alchemical processes.*

Current ES is the `Ald Velothi` copy ("Es un largo camino. Sugeriría que tomaras
el Zancador de Ciénagas a Gnisis...").

New ES: *El Gremio de Magos sólo acepta candidatos de aguda inteligencia y
voluntad firme. Los candidatos deben demostrar dominio de las grandes escuelas de
la magia: Destrucción, Alteración, Ilusión y Misticismo. También deben mostrar un
conocimiento práctico de los encantamientos y de los procesos alquímicos.*

All three need `--force`: the wrong text mentioned `Ald'ruhn`, `Gnisis`,
`Ald Velothi` and `Zancador de Ciénagas`, which are topic ids; those links exist
only because the text was wrong, and the correct English mentions none of them.

## The 95 clean ids, by cluster

| topics sharing the id | ids | verdict |
| --- | --- | --- |
| the 27 Sanguine artifact topics (`Saber Transcendente sanguíneo`, `Tajo sanguíneo`, `Armadura Ligera sanguínea`, ...) | 35 | 17 IDENTICAL-EN, 18 differ only in the item name and each copy names its own item -- OK |
| the six slave topics (`Manilian Scerius`, `Jadier Mannick`, `Ciralinde`, `Menelras`, `S'Bakha`, `Davina`) | 6 | 1 IDENTICAL-EN, 5 differ and each copy names its own slave with the right gender -- OK |
| `Drinar Varyon` / `Vorar Helas` | 9 | 2 IDENTICAL-EN, 7 OK (each names its own smuggler and city) |
| `Idroso Vendu` / `Ethal Seloth` | 10 | all IDENTICAL-EN |
| `1000 draques prometidos` / `generoso donativo` | 7 | 4 IDENTICAL-EN, 3 OK (each keeps "generoso" only where the English has it) |
| `unirte al Gremio de Ladrones` / `al Gremio de Luchadores` | 4 | all OK |
| `unirte a la Casa Hlaalu` / `al Gremio de Magos` (+ `Requisitos`, `Ascenso`, `tareas`, `unirte a la Casa Telvanni` in four of them) | 7 | all OK |
| `asalto a mercader de piel de guar` / `Ataque a mercader de piel de guar` | 4 | all IDENTICAL-EN |
| `joyas de Maurrie` / `joyas` | 4 | 3 IDENTICAL-EN, 1 OK ("a la ciudad" vs "al norte", each right) |
| `Requisitos` / `Ascenso` | 4 | all OK (`1991564472663317568` is the one already fixed in `ac54a19`) |
| `pieles de Marsus Tullius` / `Marsus Tullius` | 2 | 1 IDENTICAL-EN, 1 OK |
| `a la Casa Redoran` / `Requisitos` | 1 | OK |
| `a la Casa Redoran` / `Casa Redoran` | 1 | OK |
| `viajar juntos` / `Feudo Nerano` | 1 | IDENTICAL-EN |
| `multas y compensación` / `multas` | 1 | OK (the short copy really has the short English) |

## Incidental findings, not in the batch

These are real but unrelated to the duplicate-id bug; left for the owner rather
than folded into this batch, since another agent is writing `src/`.

- `536523139115938165` under `Ciralinde`: "¡Una esclavo altmer!" -- gender slip,
  should be "¡Una esclava altmer!". The same line's "¡Y bien los vale tal
  rareza!" is also awkward for "And well worth it for such a rarity!".
- `30630224821256923463` under `Ligereza sanguínea`: "Veamos. En realidad no te
  importa nuestra causa." for "So. You do not truly care for our cause." --
  "Veamos" mistranslates the discourse "So."; the three sibling copies use
  "Entonces...".
- `327162818482521907` under `Acecho sanguíneo` says "Con estos Zapatos" where
  the English says "With this Belt", and `17464242211199125163` under `Saber
  Rojo sanguíneo` says "el anillo" where the English says "the belt". Both are
  the Spanish silently repairing a vanilla English bug (the items really are
  shoes and a ring). Deliberate-looking; recommend keeping.

## Batch file

`tmp/batches/duplicate-ids.json` -- 3 items.
`python3 scripts/batch.py apply tmp/batches/duplicate-ids.json src/*/ --dry-run`
reports exactly the three expected "topic links dropped" failures and nothing
else; with `--force` it reports "3 items would change, 0 no-ops, 0 warnings".
