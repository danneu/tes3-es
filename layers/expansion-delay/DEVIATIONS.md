# Deviations: expansion-delay

<!-- history-note -->
> This file holds only what is in force. A deviation the plugin no longer
> has is deleted; git keeps it. Find an entry with `git log -S <its id>`.
<!-- /history-note -->

Where the plugin this layer ships behaves or reads differently from its
source (the pinned English Expansion Delay, `mod/source.toml`) beyond the translation itself: logic (filters, slots,
scripts, deleted or added records, order), text kept that does not follow
the source's English, and header fields. A wording choice is no deviation.
An entry states the facts and cites the DECISIONS or TOOLING entry that
holds the reason; it gives the reason itself only when no entry does.
Ids take the layer's tag (`deviations` in its layer.toml), rise, and are
never reused: a new entry takes the next number after the highest ever
used, which `git log -S` finds. `just check` runs the shape check
(tools/checks/deviations.py) and `just cites` resolves every cite.

Template:

    ## DEV-TAG-N. Title (YYYY-MM-DD)
    Source: what the source does.
    Ours: what the shipped plugin does instead.
    Records: the records, by id.
    Why: the entry that holds the reason, or the reason.
    Cost: optional; what the player loses, marking a concession.

## DEV-ED-1. The header names core's plugins as masters (2026-10-24)
Source: the header's masters are Morrowind.esm, Tribunal.esm and
Bloodmoon.esm.
Ours: after them it names each of core's Spanish plugins a record comes
from, in load order (tools/mods/generate.py#Generator.header), then the
English Expansion Delay.ESP at its pinned size
(tools/mods/overlay.py#records), so the engine refuses the plugin without
them or before them.
Records: the header.
Why: DEC-0479, DEC-0612.

## DEV-ED-2. The header author credits the translator (2026-10-24)
Source: the author is "Half11".
Ours: "Half11, traducido por danneu".
Records: the header.
Why: DEC-0479.

## DEV-ED-3. The plugin deletes what the English mod writes and the build renames (2026-11-11)
Source: Expansion Delay.ESP loads alone, under its own topic ids and cells.
Ours: the plugin loads on top of it and writes every record it writes:
a delete of each English topic whose id core or the layer renames, a
delete of each reference it puts in an interior core renames, under the
English object id, with the parent's header of that interior, and each
line twice, first with a `prev_id` no plugin holds
(tools/mods/overlay.py#records).
Records: at Expansion Delay 1.3, a delete of Dialogue `latest rumors`;
`mod-coverage` lists any the plugin misses.
Why: DEC-0612.
