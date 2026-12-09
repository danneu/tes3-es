# Tamriel Rebuilt set: female twins of the split lines (addendum)

An addendum to `docs/briefs/20261021-player-sex-brief.md` for the three
layers of the Tamriel Rebuilt set: `tamriel-data` (Tamriel_Data.esm),
`tamriel-rebuilt` (TR_Mainland.esm) and `tamriel-rebuilt-factions`
(TR_Factions.esp). Read that brief in full first, then `GUIDELINES.md`
and the player-sex lines of `docs/DIGEST.md` (DEC-0388, DEC-0390,
DEC-0393, DEC-0398, DEC-0408, DEC-0443, DEC-0444, DEC-0445). This file
says only where this run differs. `docs/briefs/20261024-pfp-split-addendum.md`
did the same for Patch for Purists; this run follows it.

## Where the twins come from

Each line with a current twin verdict in its layer's player-sex table
(`layers/<layer>/tables/player-sex-reviewed.tsv`) is split by a `split`
row of the layer's `overrides.tsv` (DEV-TD-1, DEV-TR-1, DEV-TRF-1;
`tools/mods/generate.py#Generator.own_split`). The build puts `PcSex 0`
on the male line and adds the female twin `<id>F` with `PcSex 1` right
after it. The twin has no Spanish yet: this run writes it. Until it has
it, the build refuses the twin.

The orchestrator held out the lines a split cannot take (every filter
slot full, DEC-0390(4)) and the lines a `SameSex` filter already gives to
one player sex. You see only twins.

## The batch

- Each item is one field of a female twin `<M>F`: its `text`, or one
  literal of its result script (`script_text:literal`), a Choice label or
  a MessageBox. `es` is empty. Start from `pair.other_es`, the male line
  as it stands, and write the whole twin in `es_new`. The male line is
  read-only, as in the main brief.
- A twin with a result script gets one item per shown literal, whether
  or not that literal genders the player: the twin's literals are its
  own strings. Its `pair.other_es` is the male line's same literal; one
  that does not gender her is copied from it letter for letter.
- `flags` carries the verdict as `player-sex:verdict:<words> [<shape>]
  why: <reason>`, from the layer's table. The words are a start, not a
  limit (main brief, "What to change in the twin"). If an item has no
  such flag, find the male id in the table:
  `rg -n '<M>' layers/<layer>/tables/player-sex-reviewed.tsv`.
- `twins` lists core's lines with the same English, female twins
  (ids ending in "f" or "F") among them. Where core has a female twin of
  the same English, take its wording unless the context differs; say why
  in `note` if it does.
- `just ctx DialogueInfo <M> --layer <layer>` shows the record. Use the
  male id, without the F.

## What changes and what stays

The twin is the male line with every word that genders the player made
feminine, and nothing else changed (DEC-0388; main brief, "What to
change in the twin" and "What not to touch"):

- Change: the vocative and every word that agrees with it ("Bienvenido,
  forastero" -> "Bienvenida, forastera"), predicates about her
  ("estás herido" -> "estás herida"), articles and determiners on a noun
  that means her ("uno de los nuestros" -> "una de las nuestras"),
  "mismo" and "solo" (alone) about her, her prophecy titles ("la
  Encarnada", "la Nerevarine"), "sir" and "brother" to her ("señora",
  "hermana"), the Choice labels she says of herself.
- Stays: every other word, the punctuation, the sentence order, the
  register; placeholders; the speaker's own words; third persons and
  groups she is not in; the rank `%PCRank` prints, with no article or
  adjective agreeing across it or across `%PCRace` (DEC-0390(6),
  DEC-0393(4), DEC-0398(1)); quoted prophecy verses.
- A defect of another kind in the male line stays in the twin too:
  describe it in `note` and do not fix it.
- Rulings this set already made: a scamp's "mortalillo" (and
  "MORTALillo") is an epicene sneer and stays as it is (owner,
  2026-12-08, commit 025ccee4); "our hetman" said of her is "nuestra
  cacica" (term `hetman.title`); "Knight" to her is "caballera"
  (DEC-0445(1)); a written-out rank said of her takes its feminine
  (DEC-0444).

If the line turns out not to gender the player after all, return
`es_new` equal to `pair.other_es` with a note that starts "unsplit:" and
says why; the orchestrator then deletes that line's `split` row instead
of applying the item.

## Links and markers

The twin shares its male line's link rows, so `links` is the male
line's. Read "A mod layer's topics: markup (DEC-0720)" in
`docs/briefs/20261016-links-brief-paragraph.md`.

- Keep every marker `@form#` of the male line, in the same place. A
  marker whose form now names her ("@retirado#" said of her) takes the
  feminine form if `markup` lists it or a phrase-forms row of the chain
  has it ("@retirada#", "@nuestra cacica#").
- A core topic (no `markup` entry) links by plain text. Where her form
  no longer starts with the id ("forastera" for "forastero", "amiga del
  clan" for "amigo del clan"), mark it `@forastera#`, as the main brief's
  "Explicit links" says. Core's `layers/core/tables/phrase-forms.tsv`
  already holds forms such as "forastera" and "Forastera"; check it and
  the layer's own phrase-forms table
  (`layers/tamriel-rebuilt/tables/phrase-forms.tsv` for Mainland) first.
- A form no table holds: write it, and say "tooling: phrase-forms <form>
  -> <topic id>" in `note`. Do not append the row yourself: several
  writers run at once. The dry run fails that marker until the
  orchestrator adds the row.
- No marker in a Voice line or a literal: write the plain feminine.
- Copy `links_new` and `unprotect` only as the main brief says.

## Voiced lines on core's clips

Twenty twins belong to voiced Hello lines that play one of core's Spanish
clips and say its words (strings reason `voiced`): 9 in Tamriel Rebuilt,
the "ciudadano" greetings of guards and the two Old Ebonheart section
markers, and 11 in Tamriel_Data. Core already splits the line on each of
those recordings, and its twin has its own feminine clip on the `F`
path. Each of these twins takes core's twin text for the same recording,
letter for letter:

| recording | core twin text |
| --- | --- |
| `Vo\i\m\tHlo_IM003.mp3` | Emperador, rey y justicia, ciudadana. |
| `Vo\i\m\tHlo_IM007.mp3` | Los Nueve y el Imperio, ciudadana... |
| `Vo\i\m\tHlo_IM095.mp3` | Los Nueve y el Imperio, ciudadana... |
| `Vo\i\f\tHlo_IF091.mp3` | Salve bajo el Draque, ciudadana. |
| `Vo\i\f\tHlo_IF093.mp3` | Bueno para el Imperio, bueno para todos, ¿eh, ciudadana? |
| `Vo\i\f\tHlo_IF099.mp3` | Draque y Dragón, ciudadana. |
| `vo\k\f\Hlo_KF101.mp3` | Un cálido saludo. ¿La bosmer quiere hablar? |
| `vo\k\f\Hlo_KF102.mp3` | Un cálido saludo. ¿La argoniana quiere hablar? |
| `Vo\i\f\tHlo_IF010.mp3` | Buenos días, adepta del Culto Imperial. |
| `vo\o\f\Hlo_OF104.mp3` | ¡Qué preocupante! Estás malherida, amiga. Deberías buscar un sanador cuanto antes. |
| `Vo\h\m\Srv_HM007.mp3` | Bienvenida, bienvenida. Estás entre amigos. ¿Qué se te ofrece? |
| `vo\d\m\tHlo_DM165.mp3` | Recluta y legionaria. ¿En qué puedo servirte? |

The item's `context.clip` names the line's sound path. The `voice-text` gate
holds twins of one recording to one text, core's twin among them, so a
different wording fails the check set. Until a tool change (STATUS), the
twin plays its male line's clip, so she hears the masculine; that is the
fallback of DEC-0415, not a defect, and it is no reason to change the
text.

Every other voiced twin plays the English recording, as its male line
does, and follows the main brief's "Voice lines".

## Output and dry run

Write `<chunk>.out.json` as the main brief's "Output" says, and run the
layer's dry run:

    just batch-apply-dry <layer> <chunk>.out.json

`<layer>` is the item's `meta.layer`. Every chunk of a run is one layer.
