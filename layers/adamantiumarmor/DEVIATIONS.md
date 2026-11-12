# Deviations: adamantiumarmor

<!-- history-note -->
> This file holds only what is in force. A deviation the plugin no longer
> has is deleted; git keeps it. Find an entry with `git log -S <its id>`.
<!-- /history-note -->

Where the plugin this layer ships behaves or reads differently from its
source (the pinned English adamantiumarmor.esp, `mod/source.toml`) beyond
the translation itself: logic (filters, slots, scripts, deleted or added
records, order), text kept that does not follow the source's English, and
header fields. A wording choice is no deviation. An entry states the facts
and cites the DECISIONS or TOOLING entry that holds the reason; it gives
the reason itself only when no entry does. Ids take the layer's tag
(`deviations` in its layer.toml), rise, and are never reused: a new entry
takes the next number after the highest ever used, which `git log -S`
finds. `just check` runs the shape check (tools/checks/deviations.py) and
`just cites` resolves every cite.

Template:

    ## DEV-TAG-N. Title (YYYY-MM-DD)
    Source: what the source does.
    Ours: what the shipped plugin does instead.
    Records: the records, by id.
    Why: the entry that holds the reason, or the reason.
    Cost: optional; what the player loses, marking a concession.

## DEV-ADA-1. The header names core's plugins as masters (2026-11-12)
Source: the header's one master is Morrowind.esm.
Ours: after it the header names each of core's Spanish plugins a record
comes from, in load order (tools/mods/generate.py#Generator.header), then
the English adamantiumarmor.esp at its pinned size
(tools/mods/overlay.py#records), so the engine refuses the plugin without
them or before them.
Records: the header.
Why: DEC-0612.

## DEV-ADA-2. The header author credits the translator (2026-11-12)
Source: the author is "Bethesda Softworks".
Ours: "Bethesda, traducido por danneu". The full name plus the credit is
over the header's author field.
Records: the header.
Why: DEC-0479.

## DEV-ADA-3. The plugin moves its references onto core's renamed interiors (2026-11-12)
Source: adamantiumarmor.esp puts its references in interiors under their
English names.
Ours: the plugin loads on top of it. For each interior core renames, it
deletes each reference the English plugin writes there and writes it in
core's Spanish cell instead; a vanilla reference the English plugin
changes goes onto the reference of core's cell that re-creates it
(tools/mods/cells.py, tools/mods/overlay.py#records).
Records: the Cell records of the plugin's interiors; `mod-coverage` lists
any the plugin misses.
Why: DEC-0612, DEV-CORE-4.
