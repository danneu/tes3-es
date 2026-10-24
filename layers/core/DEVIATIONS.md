# Deviations: core

<!-- history-note -->
> This file holds only what is in force. A deviation the plugin no longer
> has is deleted; git keeps it. Find an entry with `git log -S <its id>`.
<!-- /history-note -->

Where the plugin this layer ships behaves or reads differently from its
source (the vanilla masters Morrowind, Tribunal and Bloodmoon) beyond the translation itself: logic (filters, slots,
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
