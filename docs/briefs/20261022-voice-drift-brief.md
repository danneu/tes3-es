# Voice drift: rewrite brief

Shared instructions for the agents that write and verify a batch of the
Voice drift pass (DEC-0455). A Voice line is a bark an NPC says on sight or
in a fight (`meta.dialogue_type` Voice: Hello, Idle, Attack, Flee, Thief).
Many barks have copies: the same English line, said by NPCs of each race
and sex, each copy its own record. Separate passes gave the copies of one
English line different Spanish ("Continúa, forastero" / "Adelante,
forastero" for one "Go ahead, outlander"). The English never varies, so
the variety is an accident, not flavor. This pass gives every copy one
wording.

Read `GUIDELINES.md` first. This brief says what to change in this pass;
the guidelines say what every line must respect.

## The batch

Each item is the `text` of one Voice line. `flags` holds one entry,
`voice-drift:G###`: the group the line belongs to, one per English line
and topic. Every copy of a group is in your batch, and so is each half of
a line split by player sex. Race sets ("You waste my time, Altmer." ...
"You waste my time, Redguard.") are in one batch too.

- `twins` lists the other lines with the very same English and their
  current Spanish: the rest of the group, and any copy in another topic.
- `pair` appears on each half of a line split by player sex (DEC-0388):
  `{"half": "male" | "female", "other_id", "other_es"}`. The male line M
  fires for a male player and its twin `<M>F` for a female player.
- `context` gives the speaker's race and sex, the filters (weather,
  health, clothing, `Random100`, `PcSex`), the neighbours.

## The rule

1. **One wording per group.** Every copy of a group ends with the same
   Spanish. Choose it against the English: the copy that says what the
   English says most faithfully and naturally, or a better wording than
   any copy has. Never choose by majority, and never by which copy is
   easiest to keep.
2. **Male and female halves together.** A female twin says exactly what
   its male line says, with the player's gender changed and nothing else
   (DEC-0388; the `player-sex` gate holds it). Female twins of one group
   read the same among themselves. Write both halves of every pair in the
   same pass.
3. **What may differ.** Copies may differ only in:
   - the speaker's own gender, where the speaker describes themself and
     the copies have different speaker sexes: "Encantado / Encantada de
     conocerte", "estoy seguro / segura", "¿Necesitas un sirviente /
     una sirvienta?", the Khajiit "este / esta" for the speaker. Gender
     agreement only, or a pair of words in `twins-sex-words.tsv`
     (`layers/core/keep/twins-sex-words.tsv`);
   - the player's gender, between a male line and its female twin.
   Everything else is identical, punctuation and accents included. For
   a word that agrees with the speaker, a neutral wording is fine where it
   is as natural ("Cúrate y déjame en paz" serves both speakers).
4. **Sounds are excused.** A short line that only writes a sound ("Hmph!",
   "AAAIIEE.") is not drift (`tools/checks/twin_drift.py#is_bark`), so no
   such line is in the batch. A sound inside a longer line ("Ugh. I really
   think...") is part of the line: every copy writes it the same way.
5. **Race sets.** Where the batch holds a set that differs only in the race
   named ("At your service, Altmer." ... "At your service, Redguard."),
   give the whole set one wording. The batch holds only the races whose
   copies drift; a race whose copies already agree is not in it and stays
   as it is, even when it says the other wording.
6. **Tú, not usted.** NPCs speak to the player with tú: "A tu servicio",
   not "A su servicio".
7. **Defects.** The wording you choose is the line as it should read:
   no calques, fixed typos, the right meaning. Fix in all copies a defect
   every copy shares too. The unit you own is the whole line.

## Spanish clips

Some Voice lines have a Spanish clip the owner recorded. Agents change the
text of such a line only with the owner (DEC-0399(1)). The clip's text
wins: every other copy of its group follows it, and the clip line's
`es_new` equals its `es`. A female twin always plays its male line's
recording until the owner makes its own (DEC-0415). No twin in this batch
has its own clip, so a twin's text changes freely with its male line.

Do not trust this list over the data. Look a line up by its sound path
in `layers/core/voice/provenance.json`: the key is the path with the
`vo\` prefix stripped and `/` for `\`, compared lowercased
(`tools/voice/voice_stale.py#clip_key`). Run `just ctx DialogueInfo <id>`
for the sound path. The `voice-text` gate holds a line to its clip's text
(`tools/checks/voice_text.py`).

These male and unsplit lines own a clip when this brief was written:

| English | line with the clip | the clip says |
|---|---|---|
| Now you die. | 214711275636391386 | Ahora muere. |
| Soon you'll be reduced to dust! | 7730429199679312 | ¡Pronto solo serás polvo! |
| You should have run while you had a chance! | 31868269171284428339 | ¡Debiste correr mientras tuviste la oportunidad! |
| You should've picked an easier opponent! | 121201118160104163 | ¡Debiste elegir un adversario más sencillo! |
| You'll be dead soon! | 10356274632849514516 | ¡Pronto estarás muerto! |
| Get out of here! | 14635230455701395 | ¡Fuera de aquí! |
| Go suffer somewhere else. | 154986694271181995 and 2584166921645612836 | two clips: "a otra parte" / "a otro sitio" |
| I think you should go elsewhere. | 32159113392423319097 | Creo que deberías irte a otro sitio. |
| I will gladly add to your wounds if you do not leave. | 15405182992621222701 and 4252211421110516035 | two clips: "Gustosamente agravaré tus heridas si no te vas." / "Aumentaré gustoso tus heridas si no te marchas." |
| I won't waste my time on the likes of you! | 307493196818314855 | ¡No malgastaré mi tiempo con gente como tú! |
| I've seen better clothes on a corpse. | 12280222401923226056 | He visto mejores ropas en un cadáver. |
| Must you make a pest of yourself? | 186923813218311008 | ¿Tienes que ser una alimaña? |
| You dress like a primitive. | 14229176771973728820 and 57496073625931310 | two clips: "Vistes como un primitivo." / "Te vistes como un primitivo." |
| You waste my time, Altmer / Bosmer / Breton / Cyrodil / Dunmer / Khajiit / Nord / Orc. | 25327295284156765, 2892926612288037129, 31193759813658615, 862245382747415044, 947877721853621969, 1408912403251838753, 16738204312985517084, 1698155311882916951 | Malgastas mi tiempo, <race>. |

- One clip in a group: every copy takes the clip's text, with its gender
  changes only. The race set "You waste my time" follows its clips:
  "Malgastas mi tiempo, <race>." for every race, Imperial and Redguard
  included.
- Two clips that disagree, or a clip text with a defect (a calque, a wrong
  tense, a wrong meaning): keep the clip line's `es` and dispute the group
  with a note that starts "clip:" and gives the wording you recommend. The
  owner decides; the fix for a clip that no longer says its line is
  deleting the clip, never a keep row (DEC-0399(2)). Write the other
  copies to the wording you recommend, so the dispute is the only open
  point.

## Lines split by player sex

A wording you choose may gender the player where a copy's old text did
not, or the other way round:

- A split pair whose chosen wording no longer genders the player (both
  halves would read the same): write `es_new` equal to `pair.other_es` in
  the twin and a note starting "unsplit:" that says why. `just run finish`
  collects these notes and the orchestrator undoes the pair.
- An unsplit copy whose chosen wording genders the player ("¡Estás casi
  muerto!", "Adelante, viajero"): write the masculine wording, as its male
  siblings say it. Never write a feminine form into a line no `PcSex`
  filter splits. The verifier's player-sex verdict for the line is then
  "twin", which makes it a candidate of the next player-sex run.

These groups mix split and unsplit copies when this brief was written:
"You'll be dead soon!" (24099320896926559 unsplit), "Go ahead, stranger."
(586026274118013268), "I wonder, did those clothes come with the stink of
poverty..." (3129128351264210634), "Take care, stranger."
(16986229602547212120), "You're nearly dead! You should be healed!"
(85351786619990195).

## Notes on the groups

Each note is a recommendation from the orchestrator's read of the English.
Follow it unless the line's context argues otherwise, and say why in
`note` when you depart.

- The owner ruled on 2026-10-23 on the four clip groups below. Write these
  wordings into every copy, the clip lines included, with a note starting
  "clip:" on each clip line. Do not dispute them: the orchestrator
  deletes the clips that no longer match (DEC-0399(2)).
  - "Go suffer somewhere else.": "Vete a sufrir a otra parte."
  - "I will gladly add to your wounds if you do not leave.": "Con gusto
    agravaré tus heridas si no te vas."
  - "You dress like a primitive.": "Te vistes como un primitivo."
  - "You should have run while you had a chance!": "¡Debiste huir
    mientras tenías la oportunidad!"
- "Now you die." Every copy says "Ahora muere.", the clip's text: the
  owner ruled for the more natural Spanish threat over the literal
  "Ahora mueres.".
- "You'll be dead soon!" The clip line says "¡Pronto estarás muerto!", so
  the female speaker's 24099320896926559 takes it too and gets a twin
  verdict.
- "stranger" as a vocative is "viajero/viajera" by default (DEC-0065), and
  none of these groups' copies differ in place: "Go ahead, stranger.",
  "Take care, stranger." (both in Mournhold, not on a road, so not
  "caminante"), "I really can't help you, stranger.", "Do honor to our
  city, stranger.". "desconocido" is DEC-0065's form for a wary speaker;
  the copies of "I really can't help you" share filters, so pick one.
- "I hate this weather." 92628716317838733 (blight weather) reads "Solo
  los tontos se encuentran cómodos con estas tormentas.", which is not the
  English. Every copy says the English.
- "I wonder, did those clothes come with the stink of poverty, or did you
  add that yourself?" "¿o se lo añadiste tú?" carries the emphasis of
  "yourself" without gendering the player; "tú mismo" genders it. Choose,
  and follow "Lines split by player sex" for the halves.
- "You're nearly dead! You should be healed!" "nearly dead" is "casi
  muerto", as the "You're almost dead and you want to talk?" group says.
- "You're almost dead and you want to talk? Get healed and leave me be."
  "déjame solo / tranquila" agree with the speaker; "déjame en paz" serves
  both sexes.
- "Haven't I heard of you?" "¿No he oído sobre ti?" is a calque; "¿No he
  oído hablar de ti?".
- "It suffers wounds." A Khajiit "this one" about the player, as "Esta
  está enfermiza" in ps-p6: "Este tiene heridas." against "Está herido.";
  pick one, with the twin agreeing.

## Copies that must differ

DEC-0258 allows a group whose copies must each say something the other
must not (an item word, a topic id only one plugin has), excused by a row
in `layers/core/keep/twins-keep.tsv`. The orchestrator found no such group
here: filters on weather, health, clothing, faction and cell do not change
what the English says. If you find one, do not add a row and do not unify:
dispute the group with a note that starts "keep:" and says what each copy
must say and why.

## Topic links

Voice lines are never hyperlinked: OpenMW shows a Voice line only as a
subtitle (`tools/tree/protect.py#links_text`). So a Voice item carries no
`links` and no topic id in `protect`, and a topic id may come and go
freely. The rules below, from `docs/briefs/20261016-links-brief-paragraph.md`,
apply only if an item of the batch is a spoken line (Topic, Greeting,
Persuasion), which none should be.

Each dialogue item carries `links`, the line's declared hyperlinks from
`layers/core/links.tsv`:

    "links": {"link": ["contrabando"], "accident": [["guar", "guarda"]],
              "en": [["smuggling", "en-drop", "<note>"]]}

- `link`: topics the line links on purpose. Every one must still link in
  `es_new`. Any wording does: the engine links a topic id wherever a word
  starts with it after a space, quote or bracket, case-insensitive, so
  "sanadora" still links "sanador". Keep the id's letters and accents.
- `accident`: topics the line links by accident, through the word given.
  An accident may disappear freely; do not keep a word to keep it.
- `en`: English links the Spanish deliberately does not carry, with the
  reason. Read them; they need no action.
- `protect` now lists only cell names (and names that are both). Keep them
  verbatim.

`just ctx DialogueInfo <id>` prints the same `links` and `protect` for one
line, beside the speaker, filters and neighbours.

A new link is never added silently. If `es_new` makes the engine link a
topic that is not in `link`, through a word that is not in `accident`
(for example a new "guarda" or "guardar" for the topic "guar", "lanzado"
for "lanza", "maravilla" for "Mara"), either reword or declare it in the
item:

    "links_new": {"link": [["Contrabando", "the line is about smuggling"]],
                  "accident": [["guar", "guardar"]]}

`link` entries are a topic or [topic, note]; a new link the English line
does not make needs the note. `accident` entries are [topic, word] or
[topic, word, note], the word lowercased and run on to the end of the word
it sits in. To remove a `link` on purpose (the line should not teach that
topic), name it in `"unprotect": ["topic"]`, and say why in the note.

Copy `links_new` and `unprotect` into the output item next to `es_new`;
`batch.py apply` reads them there, refuses the whole batch when a `link`
no longer links, when a new link is undeclared or when a declared row is
not one the new text makes, and on success writes the rows into
`links.tsv` itself. The dry-run prints each planned row change as
"links.tsv: - <row>" or "+ <row>".

## Voice

The text of a Voice line is what the owner's clip will say later
(DEC-0399(3)). Write plain speech: no marker (`@word#`), nothing a voice
cannot read aloud. Lines that share one recording read the same: the
`voice-text` gate fails twins of one recording that differ, and the
orchestrator keeps such lines in one batch.

## Output

Write `<chunk>.out.json`, a JSON list of `{"type", "id", "field",
"es_new", "note"}`, one entry per input item and in the same order, with
python3 (`json.dump(..., ensure_ascii=False)`), never a heredoc. `es_new`
is the full text. `note` is empty unless the choice was not obvious, the
line keeps a clip's text you would change ("clip:"), a pair should be
undone ("unsplit:"), the group must differ ("keep:"), or a tool missed
something ("tooling:"). Name the group (`G###`) in a note about a group.

The spell check may not know a correct feminine whose masculine is in
`layers/core/keep/spell-allow.txt`; add it beside the masculine in the
file's shape and say so in `note`. Never add a word for any other reason.

Run `just batch-apply-dry core <chunk>.out.json` and make it pass.

## Verifying

The verifier checks each group across the batch:

1. Every copy of a group reads the same, except for the differences rule 3
   allows. Each female twin equals its male line apart from the player's
   gender.
2. The wording is chosen against the English: faithful, natural to a
   Mexican reader, no calque. A majority choice that is worse than the
   minority one is a defect.
3. A line with a Spanish clip keeps its text; a group that needs the
   clip's text changed is disputed as "clip:", never rewritten.
4. Nothing feminine was written into a line no `PcSex` filter splits, and
   every pair whose halves would now read the same carries "unsplit:".
5. The player-sex verdict of each male or unsplit line judges its text as
   your file leaves it.

A dispute is a real judgment call: a clip whose text should change, two
clips that disagree, a group whose copies must differ, or two wordings the
English supports equally.

## Running the pass (orchestrator)

`just run prepare` builds its chunks from the prose plan only, so this pass
is batched by hand.

1. Groups: `python3 -m tools.checks.twin_drift --layer core
   --out-speakerless <tsv>`; its `voice` rows are the groups.
   `tmp/voice-drift/vd_groups.py <tsv> tmp/voice-drift/components.json`
   joins each group with the other half of every pair and every line of a
   shared recording, and marks the lines with a clip.
   `tmp/voice-drift/make_chunks.py tmp/voice-drift/components.json
   tmp/voice-drift` cuts components and race sets whole into chunks of
   about 40 lines (`chunk-NNN.report.tsv`, `groups.tsv`).
2. `just batch-extract tmp/voice-drift/chunk-NNN.report.tsv
   tmp/batches/voice-drift.NNN.json --layer core` per chunk.
3. `tmp/runs/voice-drift.args.json` names the chunks, this brief, writer
   "opus" (a judgment pass, DEC-0051) and layer "core". Launch
   translate-batches with it.
4. `just run finish tmp/runs/voice-drift.args.json`, then decide the
   disputes and patch the verified files, then `just run finish
   tmp/runs/voice-drift.args.json --apply --decided`. Undo the "unsplit:"
   pairs as the player-sex brief's step 9 says
   (`docs/briefs/20261021-player-sex-brief.md`). Lines with a new twin
   verdict become candidates of the next player-sex run; the scan's
   ratchet rises by their count until that run splits them.
5. After the pass, `twin_drift` reports 0 Voice groups apart from the
   disputes left open. Ratcheting Voice groups at 0 is a tool change of its
   own (STATUS "Voice drift").
