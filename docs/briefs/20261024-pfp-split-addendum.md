# Patch for Purists: female twins of PfP's split lines (addendum)

An addendum to `docs/briefs/20261021-player-sex-brief.md` for the PfP
layer. Read that brief in full first, then `GUIDELINES.md`; this file says
only where the PfP run differs. Run the batches with `layer: "pfp"`.

## Where the twins come from

PfP lines whose Spanish genders the player and that core does not split
(new PfP lines, or lines whose English now genders the player) are split
by a `split` row of `layers/pfp/overrides.tsv` (DEV-PFP-13,
`tools/mods/generate.py#Generator.own_split`). The build then needs the
female twin's text; until it has it, it refuses the line, and the draft
plugin leaves it out.

## The batch

- Each item is one female twin `<M>F`, field `text`. `es` is empty: start
  from `pair.other_es` (the male line as it stands) and write the whole
  twin in `es_new`. The male line is read-only, as in the main brief.
- `flags` carries the verdict as `player-sex:verdict:<words> [<shape>]
  why: <reason>`, taken from the scan that listed the line. The words are
  a start, not a limit (main brief, "What to change in the twin").
- `links_new` is filled from the male line's `link` rows where it has
  any. Keep a link only if the twin's text still says the topic; add an
  accident or a link the batch dry-run asks for, as in any run.
- `just ctx DialogueInfo <id> --layer pfp` shows the record (use the male
  id, without the F).

## PfP points

- A twin keeps the male line's wording apart from gender. If the male
  line has a defect, leave it in the twin too and note it.
- "Knight" to a woman is "Caballera" (DEC-0445(1)); a written-out rank
  said of her takes its feminine (DEC-0444).
- Lines that say "outlander", "thief" or "friend" to the player take
  "forastera", "ladrona", "amiga" with every word that agrees.
- If a line turns out not to gender the player after all, return
  `es_new` equal to `pair.other_es` with a note that starts "unsplit:"
  and says why; the orchestrator then deletes that line's `split` row
  instead of applying the item.

## After the run

Apply with `python3 -m tools.edit.batch apply --layer pfp <batch>`
(`--dry-run` first), run `just build pfp`, then run the
`sweep-player-sex` workflow with `{name, layer: "pfp"}` for the lines the
scan lists as unreviewed.
