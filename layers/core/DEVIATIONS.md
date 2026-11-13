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

## DEV-CORE-1. The headers are the translation's own (2026-10-24)
Source: each master's header names Bethesda Softworks as author, gives
an English description and the file type Esm, and names Morrowind.esm as
master in the two expansions.
Ours: each plugin is an Esp named after its master plus " (es)"
(TOOL-0370); its author is "danneu", its description says in Spanish
what it translates, and its masters are Morrowind.esm plus the master it
translates.
Records: each plugin's Header record.
Why: an Esp loads after every Esm, so the translation overrides the
masters (DEC-0200); the author and description name the translation, not
the game.

## DEV-CORE-2. Scripts carry edited source over the master's bytecode (2026-10-24)
Source: each Script record holds its source text and the bytecode
compiled from it.
Ours: the source changes its shown strings and renamed cell and topic ids
(DEV-CORE-4, DEV-CORE-5); the bytecode stays the master's. OpenMW compiles
the source at load; an engine that runs the bytecode gets the English
strings and the English cell and topic names, which these plugins delete.
Records: every Script record the plugins override.
Why: DEC-0200, DEC-0316.
Cost: the plugins run only on OpenMW (README.md#tes3-es).

## DEV-CORE-3. A plugin carries the later expansions' last values (2026-10-24)
Source: Morrowind.esm alone; Tribunal.esm and Bloodmoon.esm re-save some
of its records with fixes (silver flags, sounds, scripts, journal flags)
and add GameSettings it lacks; Bloodmoon.esm re-saves some of Tribunal's.
Ours: each plugin takes each record it overrides from the last master
that defines it, so Morrowind (es) and Tribunal (es) carry a later
expansion's values even where they do not name it as master; Morrowind
(es) also holds the GameSettings only the expansions define.
Records: every record whose last master is one its plugin does not name
(the `expansion` count of `just esm-reverts`,
tools/checks/check_esm_reverts.py#DEVS).
Why: DEC-0200, DEC-0202.

## DEV-CORE-4. Renamed cells are new cells, and cell arguments take the Spanish names (2026-10-24)
Source: an interior cell is named in English and holds the master's
references; a named exterior and a region show English names; scripts,
filters, travel and AI packages name all three in English.
Ours: a renamed interior is a Spanish clone, beside a DELETED record of
its English name; every vanilla reference of the English cell is deleted
by RefNum and re-created in the clone, and a plugin that masters an
expansion re-declares the clone with that expansion's references. A named
exterior or a region keeps its record under a Spanish name. Every script,
filter, travel and AI cell argument names the clone, the exterior or the
region by its Spanish name ("Roca del Cuervo", "Solstheim, Glaciar
Mortrag"). Each plugin also ships a `<plugin>.cel` that shows a renamed
cell's Spanish name for its English one
(tools/tree/cel_files.py#build).
Records: each DELETED Cell record of the plugins and its clone and the
clone's path grid, with the deleted references `just cell-stubs` checks
(tools/checks/check_cell_stubs.py#check); each named exterior, exterior
path grid and Region record under a Spanish name, and the
`sDefaultCellname` and `sStartCell` settings (the `cell-rename` count of
`just esm-reverts`); every cell value that names a renamed cell, exterior
or region: speaker cells, cell filters, script cell arguments, doors,
travel and AI cells (its `cell-value` count;
tools/checks/check_esm_reverts.py#CellPairs).
Why: DEC-0162, DEC-0236, DEC-0351.
Cost: a game saved with the English names drops its state in the renamed
interiors (references/openmw f4bec41
apps/openmw/mwworld/worldmodel.cpp#WorldModel::readRecord), and console
commands take the Spanish names.

## DEV-CORE-5. Renamed topics replace the English ones (2026-10-24)
Source: each topic has its English id, and its infos sit under it.
Ours: a renamed topic is a new Dialogue record with the Spanish id; the
English one is a DELETED record, and each English info sits under the
Spanish topic with its own id, save the infos upstream re-created there
under new ids. AddTopic arguments name the Spanish id.
Records: the rows of `layers/core/topics.tsv` whose two ids differ, and
the DELETED Dialogue records of the plugins.
Why: DEC-0004, DEC-0176, DEC-0348.
Cost: a game saved with the English ids forgets the renamed topics it
knew (references/openmw f4bec41
apps/openmw/mwdialogue/dialoguemanagerimp.cpp#DialogueManager::readRecord).

## DEV-CORE-6. "pilgrimage" and its typo are one topic (2026-10-24)
Source: Morrowind.esm ships one line, 389879302635925829, under both
"pilgrimage" and its typo "pligrimage".
Ours: "peregrinaje" holds that line once, with the filters of its
"pilgrimage" copy, which adds NotFaction Ashlanders; both English topics
are DELETED.
Records: those topics (`layers/core/topics.tsv`).
Why: DEC-0176.

## DEV-CORE-7. Lines that describe their speaker are split by speaker sex (2026-10-24)
Source: a line with no speaker-sex filter, which women say too.
Ours: the line is filtered Male, and a Female copy with a new id follows
it, filtered the same otherwise, its text changed only in the words about
the speaker.
Records: each Female copy and its original
(tools/checks/check_esm_reverts.py#copy_of).
Why: DEC-0274, DEC-0277.

## DEV-CORE-8. Lines that gender the player are split by player sex (2026-10-24)
Source: one Topic, Greeting, Persuasion or Voice line for either sex.
Ours: the line gains `PcSex` 0 in its highest free filter slot, and its
female twin `<id>F` follows it with `PcSex` 1 there and her text.
Records: the pairs of `layers/core/tables/player-sex-pairs.tsv`
(tools/tree/align.py#player_sex_copy_of).
Why: DEC-0388, TOOL-0389.

## DEV-CORE-9. A few journal entries change their flags (2026-10-24)
Source: the last master's quest flags on those entries.
Ours: MV_BountyHunter, EB_Unrequited, EB_Invisible, HH_EggMine and EB_Bone
gain Finished or Restart on their decline branches, HR_Shurinbaal drops a
second Name, and VA_VampChild gains its Name, in the Tribunal and the
Bloodmoon plugin.
Records: those entries (docs/evidence/208/20260911-journal-flags-review.md).
Why: DEC-0208.

## DEV-CORE-10. Two result scripts write the journal index they mean (2026-10-24)
Source: 'compassion' 613064632292223605 writes TT_Compassion 110, and
'False Incarnate' 98417052332465 writes TT_Compassion 55; neither index
exists, so OpenMW stops the script.
Ours: they write TT_Compassion 100 and TT_FalseIncarnate 55.
Records: those two lines (`layers/core/keep/esm-drift-keep.tsv`).
Why: DEC-0350.

## DEV-CORE-11. A female twin plays its male line's clip (2026-10-24)
Source: one Voice line and its recording serve either sex of player.
Ours: a voiced twin (DEV-CORE-8) plays its male line's path, so its male
line's Spanish clip or else the English recording, until the owner makes
its own clip on the male path plus `F`.
Records: the voiced twins; `just voice-ui` lists them beside their male
lines.
Why: DEC-0399, DEC-0415.
Cost: a woman hears the male line's words: the English recording, or a
Spanish clip in the masculine.

## DEV-CORE-12. Voice lines whose words and sex filter disagree name neither sex (2026-10-28)
Source: Hello lines address the sex their PcSex or SameSex filter
does not pick: "sir" to a woman, "madame" or "woman" to a man, a flirt
written for the other sex.
Ours: PfP or the errata flips each such filter, and one clip serves
every build, so the Spanish drops every word that names the player's sex.
Records: Hello 11541843770315869, 20085321582321413018,
10570200281965220368, 480311581823216025, 3375291193212815445,
28495188601722110995, 28582320332862625538, 470941732607226126 and
2462235541357816465.
Why: DEC-0359.

## DEV-CORE-13. English slips are repaired by their intent (2026-10-24)
Source: a copy-paste slip, a malformed sentence, a misspelled name or a
step that sends the player to the wrong person.
Ours: the Spanish says what the writers meant: TR_Bamz 2364417248242112556
names Fedris Hler, the waste rat line 3843120242447521497 names its own
rat, the Sanguine belt lines say "Con esto", and names misspelled once take
their series or record form.
Records: each record whose `_note` names the slip it repairs.
Why: DEC-0067, DEC-0058.

## DEV-CORE-14. Her lines carry explicit links and a .top file each (2026-10-24)
Source: a line links only the topic ids its text spells; the masters
ship no `.top` file.
Ours: where her feminine form loses a topic id, a line only she hears
writes it `@form#`, and each plugin ships a `<plugin>.top` that maps the
form to its topic.
Records: the lines with markers (tools/tree/markers.py#explicit) and the
rows of `layers/core/tables/phrase-forms.tsv`
(tools/links/phrase_forms.py#build).
Why: DEC-0388, TOOL-0389.

## DEV-CORE-15. The release replaces the default font (2026-10-24)
Source: the game's own bitmap font is the default (`Fonts_Font_0`).
Ours: the paste block sets `Fonts_Font_0` to TES3ES Cards, a TrueType font
shipped in `layers/core/assets/Fonts/`.
Records: the font files and the `fallback=` line
(tools/build/fallback.py#font_line).
Why: TOOL-0374.

## DEV-CORE-16. Duplicate topics fold into one (2026-10-24)
Source: Morrowind's and Tribunal's "Advancement" and Bloodmoon's
"promotion" are separate topics, and so are Morrowind's "making a deal"
and Bloodmoon's "make a deal".
Ours: each pair shares one Spanish id, "Ascenso" and "hacer un trato", so
OpenMW merges each pair into one topic; every line keeps its id and
filters. No NPC answers both topics of a pair, so no line shadows another.
Records: the `topics.tsv` rows whose note cites this entry (`just topics`
fails a Spanish id two English ids share without it).
Why: DEC-0176.

## DEV-CORE-17. Deval's "Thank you." plays the followers' clip (2026-11-09)
Source: devalFollow's Say "Thank you." plays `Vo\D\M\Flw_DM003.mp3`, the
Hit clip "Careful with that, friend!".
Ours: it plays `Vo\D\M\Flw_DM004.mp3`, as every other Dark Elf male
follower's "Thank you." does.
Records: Script devalFollow (`layers/core/keep/esm-drift-keep.tsv`).
Why: DEC-0609.

## DEV-CORE-18. A mod layer's header names core's plugins and credits the translator (2026-11-12)
Source: a mod layer's English file names only English masters and its
own author.
Ours: every mod layer's plugin names, after the English masters, each of
core's Spanish plugins a record comes from, in load order
(tools/mods/generate.py#Generator.header), then the English file at its
pinned size (tools/mods/overlay.py#records), so the engine refuses the
plugin without them or before them. Its author is the English one plus
", traducido por danneu", or the layer's own short line where that is
over the header's field (`[mod] author` in its layer.toml).
Records: the Header record of each mod layer's plugin.
Why: DEC-0479, DEC-0612, TOOL-0619.

## DEV-CORE-19. A mod layer's records take core's renames (2026-11-12)
Source: a mod layer's English file names topics and cells in English,
puts its references in interiors under their English names, and loads
alone.
Ours: every mod layer's plugin loads on top of its English file and
names each topic and cell as core does (DEV-CORE-4, DEV-CORE-5). A record
of an interior core renames is written under the clone's name, each
vanilla reference on the RefNum of the clone's reference that re-creates
it (tools/mods/cells.py). The plugin deletes what the English file
writes under an English name: each topic core renames, and each
reference in an interior core renames (tools/mods/overlay.py#records).
Records: the records of each mod layer's plugin that name a topic or
cell core renames (the `cell-rename`, `cell-value`, `clone-ref` and
`topic-rename` counts of `just esm-reverts <layer>`); `mod-coverage` lists any the
plugin misses.
Why: TOOL-0480, TOOL-0483, DEC-0612, TOOL-0619.

## DEV-CORE-20. A mod layer's copy of a line core splits is split as core's (2026-11-12)
Source: a mod layer's English file restates a vanilla line as one line
for either sex.
Ours: where core splits that line by player or speaker sex (DEV-CORE-7,
DEV-CORE-8), every mod layer's plugin writes both halves under core's
ids, each with the mod's line and core's sex filter in the highest free
slot, core's speaker sex and core's clip
(tools/mods/renames.py#Maps.copies).
Records: each line of a mod layer's plugin that core splits (the
`sex-split` count of `just esm-reverts <layer>`). Patch for Purists
states its own cases in DEV-PFP-3.
Why: TOOL-0484, TOOL-0619; the mod's one line under core's male id would
leave core's female half playing beside it or after it.
