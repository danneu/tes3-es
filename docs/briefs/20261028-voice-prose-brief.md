# Voiced lines: naturalness brief

Shared instructions for the agents that write and verify a batch of the
voiced-line prose pass (DEC-0544). A voiced line is a bark an NPC says on
sight, at rest or in a fight (`meta.dialogue_type` Voice: Hello, Idle,
Attack, Flee, Hit, Thief, Intruder). Pass 6 reviewed every other line of
dialogue; these were left out because only a subtitle showed them. The
project now records them in Spanish, so every player hears what they say.
The owner met "Vaya, hola." for "Well, hello there." in review: each word
is right, and no Mexican speaker greets that way. This pass finds and fixes
every such line.

Read `GUIDELINES.md` first, "No calques" before anything else. Then read
these sections of `docs/briefs/20260904-prose-brief.md`, which apply here
in full: "Target", "What to change", "Register" and "Fidelity". This brief
says what is different about voiced lines; those sections say how to judge
the Spanish.

## The batch

Each item is the `text` of one voiced line. `flags` holds one entry,
`prose:<run>:G###`, sometimes ending `:clip`:

- `G###` is the line's group: every line that must read the same as it.
  That is every copy of the same English in the same topic, said by NPCs
  of each race and sex (the `twins` gate, DEC-0455); every line of a race
  set ("This is fortunate. How do you do, Nord?" ... "..., Orc?"); every
  line that plays the same recording (the `voice-text` gate); and both
  halves of a line split by player sex. The whole group is in your batch.
- `:clip` marks a line whose Spanish clip is published. See "Spanish
  clips".
- `twins` lists other lines with the very same English, in any topic, with
  their current Spanish.
- `pair` appears on each half of a line split by player sex (DEC-0388):
  `{"half": "male" | "female", "other_id", "other_es"}`.
- `context` gives the speaker's race and sex, the filters (disposition,
  weather, health, clothing, `PcSex`) and the neighbours. A Hello line at
  disposition 90 is warm; at 30 it is cold. Let the filters set the tone.

## The rule

1. **Say it as a speaker would.** The line is heard, not read. Write what
   a Mexican-neutral speaker in that mood would say aloud, in as few words
   as the English uses. A literal greeting, exclamation or idiom is a
   calque even when every word is right. "Well, hello there." at
   disposition 90 is a pleased, slightly flirty greeting: "¡Ah, hola!",
   not "Vaya, hola.", and not "¡Hola, hola!", whose meaning lives in an
   intonation a synthetic voice misses. "How distressing" is cerebral
   concern, "¡Qué preocupante!", not a cry ("¡Ay, no!"): keep the
   English's register. "Ugh" or "Agh" opening a longer line is no Spanish
   word: drop it ("Vete a morir a otra parte."), or write "Uy" where the
   line needs the sound (owner, 2026-10-28); a whole-line cry stays as
   DEC-0538(3) spells it. Interjections carry the most risk ("Well,", "Oh,",
   "Ah,", "Hey,", "Now,", "Look,"): keep one only where Spanish would say
   one, and pick the one a Mexican speaker uses.
2. **Speakable.** No marker (`@word#`), no bracket a voice would read
   aloud other than the stage directions already there, nothing a voice
   cannot say. A stage direction or cry inside a longer line stays as
   DEC-0538(3) wrote it.
3. **One wording per group.** Every line of a group ends with the same
   Spanish. Choose it against the English, never by majority. Copies may
   differ only in the speaker's own gender ("Encantado / Encantada"), the
   player's gender between a male line and its female twin, and, in a race
   set, the race word and the words agreeing with it. Everything else is
   identical, punctuation and accents included.
4. **Male and female halves together.** A female twin says exactly what its
   male line says, with the player's gender changed and nothing else.
   Follow "Lines split by player sex" below.
5. **Tú, not usted.** NPCs speak to the player with tú.
6. **Leave a good line alone.** Many lines are already natural. A change
   must make the line more natural or more faithful, not just different.
   Write `es_new` equal to `es` when it is right.

## Spanish clips

A line flagged `:clip` has a Spanish clip the owner published. Its text
changes only with the owner (DEC-0538(4), DEC-0544(3)).

- Keep its `es` as `es_new` unless it holds a clear calque or a meaning
  error. A preference is not enough: the clip costs the owner a new take.
- When it does, keep `es_new` equal to `es`, write a note that starts
  "clip:" with the wording you recommend and why, and write every other
  line of the group to that recommended wording. The dispute is then the
  only open point, and the owner decides.
- Otherwise every other line of the group takes the clip's text, with
  only the gender changes rule 3 allows.

## Lines split by player sex

- A split pair whose chosen wording no longer genders the player (both
  halves would read the same): write `es_new` equal to `pair.other_es` in
  the twin and a note starting "unsplit:" that says why.
- An unsplit line whose chosen wording genders the player: write the
  masculine form its male siblings say. Never write a feminine form into a
  line no `PcSex` filter splits. The verifier's player-sex verdict for the
  line is then "twin".

## Recorded words

Where a line's recording says other words than its record, the item's
`en` is the recording's words (DEC-0538, `layers/core/tables/said.tsv`).
Translate `en`, never the master's text. If a fix would make a line stop
saying what its recording says, dispute it with a note that starts
"said:".

## Copies that must differ

If a group's copies must each say something the other must not, do not
unify and do not add a keep row: dispute the group with a note that starts
"keep:" and says what each copy must say and why.

## Topic links

Voice lines are never hyperlinked (`tools/tree/protect.py#links_text`), so
a Voice item carries no `links` and a topic id may come and go freely. If
an item of the batch is a spoken line (Topic, Greeting, Persuasion), follow
"Topic links" in `docs/briefs/20261016-links-brief-paragraph.md` for it.

## Output

Write `<chunk>.out.json`, a JSON list of `{"type", "id", "field",
"es_new", "note"}`, one entry per input item and in the same order, with
python3 (`json.dump(..., ensure_ascii=False)`), never a heredoc. `es_new`
is the full text. `note` is empty unless the choice was not obvious, a
clip should change ("clip:"), a pair should be undone ("unsplit:"), the
recording would no longer match ("said:"), the group must differ
("keep:"), or a tool missed something ("tooling:"). Name the group
(`G###`) in a note about a group.

The spell check may not know a correct feminine whose masculine is in
`layers/core/keep/spell-allow.txt`; add it beside the masculine in the
file's shape and say so in `note`. Never add a word for any other reason.

Run `just batch-apply-dry core <chunk>.out.json` and make it pass.

## Verifying

The verifier checks each group across the batch:

1. Every line sounds like natural spoken Mexican-neutral Spanish and says
   what the English says, in its mood. A calque left standing is a defect,
   and so is a change that made a natural line worse.
2. Every line of a group reads the same, except for the differences rule 3
   allows. Each female twin equals its male line apart from the player's
   gender.
3. A `:clip` line keeps its text. A group whose clip needs a new wording is
   disputed as "clip:", and only for a clear calque or meaning error.
4. Nothing feminine was written into a line no `PcSex` filter splits, and
   every pair whose halves would now read the same carries "unsplit:".
5. The player-sex verdict of each male or unsplit line judges its text as
   the file leaves it (`docs/briefs/player-sex-verdict.md`).

A dispute is a real judgment call: a clip whose text should change, a
group whose copies must differ, a recording that would no longer match,
or two wordings the English supports equally.

## Running the pass (orchestrator)

1. `just voice-unit <bank|all> <name> [--skip <bank>]` writes the chunks
   (`tmp/batches/voice-<bank>.NNN.json`, TOOL-0545) and prints how many
   groups hold a published clip.
2. Launch translate-batches with the chunks, this brief, writer "opus" (a
   judgment pass, DEC-0051) and layer "core".
3. `just run finish <chunks>`, decide the disputes with the owner and
   patch the verified files, then `just run finish <chunks> --apply
   --decided`. Undo the "unsplit:" pairs as step 9 of
   `docs/briefs/20261021-player-sex-brief.md` says. `pfp:twins` names
   the PfP layer's own copies of a changed line
   (`layers/pfp/plugins/Dialogue.json`); give them core's wording.
4. `just voice-prune`, then retake the lines whose unpublished takes it
   deleted.
