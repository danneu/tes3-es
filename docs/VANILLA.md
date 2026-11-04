# Vanilla engine

What the plugins need to load in the Construction Set and play in the
vanilla engine, beyond what OpenMW needs. Each item names the vanilla
limit, how OpenMW differs, what we do about it and how to undo that.
A checked item is in the build; an open one is planned, deferred or still
under research. The evidence lives in
[research/1](research/1-vanilla-engine/README.md); the rules live in the
cited entries.

OpenMW stays the supported engine (DEV-CORE-2): no item may make the
OpenMW release worse without an owner decision. An item reversed for
OpenMW's sake costs only vanilla.

## In the build

- [x] **Every English master, in load order.**
  - Vanilla: the Construction Set reads a reference's master index
    against the plugin's master list. When `Bloodmoon (es)` skipped
    `Tribunal.esm`, it reported Bloodmoon's references missing
    (research/1/F1, F14).
  - OpenMW: the same list loads either way.
  - We: each plugin lists the English masters up to its own, none
    skipped, then every Spanish plugin before it; the `headers` check
    holds it (TOOL-0559).
  - Reverse: nothing to gain; the list costs OpenMW nothing.
- [x] **Master sizes.**
  - Vanilla: it compares each master's recorded size with the file and
    warns on a mismatch (research/1/F1).
  - OpenMW: ignores the size.
  - We: the source records 0; `just build` writes each Spanish master's
    built size (`tools/build/master_sizes.py`, TOOL-0559).
  - Reverse: drop the `master_sizes` step from
    `tools/build/outputs.py#plugins`. A step that changes a plugin's size after it is
    recorded, such as a script recompile, must run before the next
    plugin records it.
- [x] **Script lines of at most 512 bytes.**
  - Vanilla: the Construction Set cuts a longer line, counting its
    `\r`, and the cut can break the script (research/1/F1, F14).
  - OpenMW: compiles the whole line.
  - We: the `script-lines` check fails a longer line (TOOL-0560).
  - Reverse: delete the check from `tools/checks/runner.py`; vanilla
    then runs cut scripts silently.
- [x] **The Spanish plugins are master files.**
  - Vanilla: it resolves a reference into a master only when the master
    carries the master flag, and it loads master files first. Unflagged,
    all 660 of PfP's references into the Spanish plugins went missing
    (research/1/F18).
  - OpenMW: reads the flag but does not use it; it loads by `content=`.
  - We: each core header says `file_type` Esm, and the plugin keeps its
    `.esp` name. The build writes it as `.esm` and renames it, since
    tes3conv takes the type from the extension; `headers` holds it
    (TOOL-0561, research/1/D6).
  - Reverse: set `file_type` back to Esp in each
    `layers/core/plugins/<plugin>/00_Header.json`, change
    `tools/checks/headers.py#MASTER`, and let the `build` recipe write
    `.esp` directly. PfP's edits to those objects then go missing in
    vanilla. A vanilla save made with the flag may not carry over.
- [x] **Every dialogue link names an info.**
  - Vanilla: the Construction Set reports a previous or next link that
    names no info (research/1/F19).
  - OpenMW: reads only the previous link, and puts an info whose previous
    link it cannot find last; it never reads the next link.
  - We: the 558 links the Correccion Quests fold left dangling take the
    English master's link, and `esm-reverts` fails a new one (TOOL-0562,
    research/1/D7).
  - Reverse: nothing to gain; the links cost OpenMW nothing.
- [x] **A bitmap font that draws ¿ ¡ Ñ.**
  - Vanilla: draws text only from `.fnt` bitmap fonts, mapping each
    byte to a CP437 slot; the game's fonts have no ¿ ¡ Ñ ª º, and
    Á Í Ó Ú map to the plain capitals (research/1/F20, F21).
  - OpenMW: draws our TrueType TES3ES Cards.
  - We: `just font` also draws TES3ES Cards as
    `TES3ES_Cards_Vanilla.fnt` and `.tex` (TOOL-0563, research/1/D8).
    No install step names it yet.
  - Reverse: drop the `vanilla_font.draw` call from
    `tools/build/font.py#build`, delete the pair, and rerun `just font`.

## Planned

- [ ] **Compiled script bytes match the text.**
  - Vanilla: it runs each script's compiled bytes. Ours are upstream's,
    so 187 scripts run old logic and show old strings
    (research/1/F1, F13).
  - OpenMW: compiles the text and ignores the bytes.
  - We will: run `danmw-vanilla recompile` on each plugin right after
    tes3conv writes it, before the next records its size (research/1
    roadmap B2). This replaces the "bytecode is never touched" rule
    (DEC-0200, DEC-0202).
  - Reverse: remove the step and the flake input, and restore that rule.

## Deferred by the owner

Known vanilla limits: vanilla shows these cut until the owner takes them
up.

- [ ] **Names of at most 31 bytes.**
  - Vanilla: the Construction Set cuts a longer object or region name
    (research/1/F14, F17).
  - OpenMW: shows the whole name.
  - Open: 470 core names, 108 in PfP (research/1/D4).
- [ ] **Info texts of at most 512 bytes.**
  - Vanilla: the Construction Set cuts a longer dialogue line or journal
    entry (research/1/F14, F17).
  - OpenMW: shows the whole text.
  - Open: 575 core infos, 196 in PfP, 1 in the errata plugin
    (research/1/D5).

## Under research

- [ ] **Renamed interior cells.** Vanilla knows a cell by its name, so a
  renamed cell is a new cell with its own copies of the objects. A save
  made before may lose their state (research/1 H4).
- [ ] **Dialogue links that differ from the master's.** The Construction
  Set still reports infos whose previous or next link differs from the
  master's (research/1/F14, F19). They name real infos and keep the
  English order in both engines. Deriving every `next_id` at build is
  the next step only if a CS run shows these boxes come from `next_id`
  (research/1/D7 B).
- [ ] **The vanilla install.** The player's own `Morrowind.ini` needs
  our ini text and a `[Fonts]` line naming the vanilla font; `l10n` needs
  no replacement (research/1/F20).
- [ ] **Á Í Ó Ú.** Vanilla shows them as A I O U whatever the font; a
  vanilla-only build or an exe patch could fix it (research/1/D8).
