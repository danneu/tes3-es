# Mining Patch for Purists for base-game corrections: brief (2026-10-23)

Patch for Purists 5.0.7 (PfP, `references/pfp/`) changes the logic of
about 2,200 vanilla dialogue lines that the corrections log
(`layers/core/tables/corrections.tsv`) does not cover yet. Each change is
a lead. Decide for each one whether the game's own data proves a slip
that our log should correct (DEC-0431, DEC-0433), and if so, write the
row. PfP's change and its patch notes are never evidence; they tell you
where to look. Copy nothing from PfP but the facts the game's data
confirms; PfP's licence forbids reusing its work.

## The item

Each chunk holds up to 25 items, one per vanilla INFO, in game order:

- `topic`, `id`: the English topic and INFO id.
- `english`: the line's English text.
- `core`: where core holds an INFO with this id (its Spanish topic and
  plugin). Empty means core regenerated the id; see "No core line".
- `split_by_player_sex`: core split the line; its female twin is
  `id` + "F".
- `changed_fields`: the paths PfP changed (order and sound fields
  dropped).
- `vanilla`, `pfp`: the logic fields of both records (filters, speaker
  fields, `data`, quest flags, result script).
- `pfp_text_changed`: PfP also changed the text. Ignore the text: a wrong
  English line is a translation matter (DEC-0431(6)).

## Research

- `just ctx DialogueInfo <id>` prints the speaker, decoded filters, the
  neighbouring lines, the twins and the journals of quests the line
  names.
- The record itself: `rg -l '"<id>"' layers/core/plugins/*/31_Dialogue`,
  then read the topic file. Row paths index core's `filters` list, which
  on a split line also holds the PcSex filter.
- The English masters: `tmp/en/{Morrowind,Tribunal,Bloodmoon}.json`
  (large; use `rg` or a short Python read). Scripts are `Script`
  records there.
- PfP's intent: search `references/pfp/Docs/` for the speaker id, topic
  or quest id. The notes say what PfP thought was wrong. Read them, then
  check the claim against the game's data.

## The bar (DEC-0433)

A slip's evidence is in the game's own data:

- the record's script comment;
- its run of siblings (same topic, speaker fields and disposition);
- the same clip number's lines for other races;
- a quest's journal stages, scripts and other lines that set or read the
  value;

read against the setting scripts' values (RaceCheck: PCRace 1-10;
Main: Random100 0-100) and the engine's first-match rule
(`apps/openmw/mwdialogue/dialoguemanagerimp.cpp#DialogueManager::say`
in `references/openmw/`).

Out of scope:

- balance, taste or design (prices, rewards, who sells what, "it would
  make more sense if");
- Random100 threshold variety (tuning);
- a comment that contradicts its filter when the text agrees with the
  filter;
- a fix that relies on anything only PfP adds or changes outside this
  line: PfP's new globals, INFOs, journal stages, scripts or topics;
- text (DEC-0431(6)).

## Owner rulings

DEC-0473 settles the repeated patterns the first reviews found. Apply it:
a lead it fixes is `log` (not `owner`) when the data holds, and one it
leaves is `out` with reason `other` and a note naming the ruling. Only a
pattern DEC-0473 does not cover goes to `owner`. A fix that makes another
line unreachable is `out` (DEC-0433(3)).

## Verdicts

One per item:

- `log`: the data proves a slip and a row shape below can fix it. Give
  the rows.
- `owner`: the data proves a slip, but the fix makes another line
  unreachable (DEC-0433(3)) or the slip is a pattern repeated across
  many lines (DEC-0433(4)). Say which, and give the rows you'd log.
- `out`: give the reason, one of `design`, `tuning`, `text`,
  `pfp-only`, `no-evidence`, `not-a-bug`, or `other` with a note.

Several items that are one fix share a `group` label (for example
"Hello ladder, Khajiit male d30-d70").

## Rows

A row has the log's columns: `field`, `was`, `now`, `wrong`, `evidence`
(see the header of `layers/core/tables/corrections.tsv` and its existing
rows for the style). Also give `shape`:

- `leaf`: one value, such as `filters[0].value.data`,
  `filters[1].comparison` or `data.disposition`.
- `whole-filter`: `filters[N]` replaced by another whole filter.
- `speaker-field`: a speaker field such as `speaker_id` or
  `speaker_faction`.
- `empty-slot-cap`: `was` is null and the row adds `filters[N]`, where N
  is core's filter count. The new filter must use a free slot index and
  test what another filter of the same line already tests (a ladder cap;
  `tools/build/corrections.py#empty_slot_problem`).
- `new-filter` (DEC-0472): `was` is null and the row adds `filters[N]`
  as above, testing something the line does not test yet. The game's
  data must tie it to the line: a line of the same topic tests it, the
  line's result script names it, the speaker's other lines set or test
  that journal, or the line's English names the NPC it tests. Name the
  tie in `evidence`.
- `remove-filter` or `other`: no supported shape. Log it anyway, with
  the shape named; the orchestrator weighs extending the tool.

Rules:

- `was` is the English master's value, which core keeps (DEC-0348(3)).
- A row on a split line names the male line (`id`); the generator copies
  it to the twin.
- `wrong` and `evidence` are plain ASCII English. Quote the English line,
  and cite record ids, script names and comments. Never name PfP in
  them.
- A row changes no text field: `text`, the result script beyond a
  delimiter fix, or the record's identity.

## No core line

When `core` is empty, core regenerated the id. Judge the item anyway and
set `core_id` to the core INFO in the Spanish topic that pairs with it
(`just ctx` and the topic file show its filters and English), or leave
it empty if no line pairs with it.
