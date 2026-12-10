# Deviations: tamriel-rebuilt

<!-- history-note -->
> This file holds only what is in force. A deviation the plugin no longer
> has is deleted; git keeps it. Find an entry with `git log -S <its id>`.
<!-- /history-note -->

Where the plugin this layer ships behaves or reads differently from its
source (the pinned English TR_Mainland, `mod/source.toml`) beyond the
translation itself: logic (filters, slots, scripts, deleted or added
records, order), text kept that does not follow the source's English, and
header fields. A wording choice is no deviation. What every mod layer's
plugin does is stated once, in `layers/core/DEVIATIONS.md` (TOOL-0619);
this file holds only what is particular to this layer. Ids take the
layer's tag (`deviations` in its layer.toml), rise, and are never reused.
`just check` runs the shape check (tools/checks/deviations.py) and `just
cites` resolves every cite.

Template:

    ## DEV-TAG-N. Title (YYYY-MM-DD)
    Source: what the source does.
    Ours: what the shipped plugin does instead.
    Records: the records, by id.
    Why: the entry that holds the reason, or the reason.
    Cost: optional; what the player loses, marking a concession.

## DEV-TR-1. The plugin's lines that gender the player are split by player sex (2026-12-09)
Source: each line of the plugin is one line for either sex.
Ours: a line whose Spanish genders the player takes `PcSex 0` in its
highest free slot and a female twin `<id>F` follows it with `PcSex 1`, on
the line's sound path, as core splits its own lines (DEV-CORE-8); each is
a `split` row of `layers/tamriel-rebuilt/overrides.tsv`
(tools/mods/generate.py#Generator.own_split).
Records: the lines those rows name and their twins.
Why: DEC-0388; a line that genders the player is split so she hears her
own form.

## DEV-TR-2. Core lines the plugin gives a woman are split by speaker sex (2026-12-10)
Source: core's line, one line for either sex, which no woman says in the
base game; the plugin's NPCs give it female speakers.
Ours: the plugin writes core's line under its id filtered Male, and a
Female copy `<id>W` right after it, filtered the same otherwise, with her
words, as core splits its own (DEV-CORE-7); each is a `speaker-split` row
of `layers/tamriel-rebuilt/overrides.tsv`
(tools/mods/generate.py#Generator.speaker_splits). Core stays as it is.
Records: the lines those rows name and their copies.
Why: DEC-0274; a line a woman says describes her in the feminine.
