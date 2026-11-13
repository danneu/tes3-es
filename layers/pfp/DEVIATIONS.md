# Deviations: pfp

<!-- history-note -->
> This file holds only what is in force. A deviation the plugin no longer
> has is deleted; git keeps it. Find an entry with `git log -S <its id>`.
<!-- /history-note -->

Where the plugin this layer ships behaves or reads differently from its
source (the pinned English Patch for Purists, `mod/source.toml`) beyond the translation itself: logic (filters, slots,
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

## DEV-PFP-1. Nerevarine drops a filter OpenMW reads as a repeat (2026-10-24)
Source: `Nerevarine` 2656232161960827852, a speakerless line, fills all six
filter slots; slot 5 (NotFaction Ashlanders = 0) repeats slot 1
(NotFaction Ashlanders = 1) in OpenMW, which never compares a Not-
function's value (references/openmw f4bec41
apps/openmw/mwdialogue/filter.cpp#Filter::testSelectStruct,
apps/openmw/mwdialogue/selectwrapper.cpp#SelectWrapper::getType).
Ours: the build drops slot 5 (`layers/pfp/overrides.tsv`) and then splits
the line by player sex as core does (DEV-PFP-3), with PcSex in slot 5.
Records: `Nerevarine` 2656232161960827852 and its twin 2656232161960827852F.
Why: the line fires for the same players as PfP's, and the split keeps
core's female text for a female player (owner, 2026-10-24).

## DEV-PFP-2. Lines with all six filter slots give up core's player-sex split (2026-10-24)
Source: PfP's `Greeting 1` lines of Divayth Fyr 11810145313201124359,
Crassius Curio 1698115947203317463 and Athyn Sarethi 8310196942002629898
fill all six filter slots, and so do its `Hello` lines Hlo_IF083 to
Hlo_IF085 (400128951413329415, 22631196693193331427,
25213172192161325476), which play the clips of core lines core splits.
Ours: a concession. Core splits each line by player sex, but no slot is
left for its PcSex filter, so each stays one line with PfP's six filters.
The three greetings keep core's id, core's female twin (`<id>F`) is
emitted DELETED (`layers/pfp/overrides.tsv`), and their Spanish is our
own and speaks to either sex: "eres Nerevarine" for "eres el Nerevarine",
and Crassius's "sentir vergüenza" for "ser tímido". The three `Hello`
lines have no partner by id: an `unsplit` row keeps each whole with the
male half of the core lines it takes its Spanish from (DEV-PFP-3), the
words of core's published clip it plays, "ciudadano". Each carries the
`full-slots` verdict in `layers/pfp/tables/player-sex-reviewed.tsv`,
which the scan checks against its slots and clip (DEC-0390(4)).
Records: those six lines and the greetings' deleted twins.
Why: the owner (2026-10-24) kept PfP's filters over the split; a slot
could only come from dropping a condition PfP added or one of vanilla's
PcReputation and PcLevel gates. A line on a shared clip cannot be
reworded without a retake of core's line (DEC-0390(4)).
Cost: a female player hears neutral wording instead of core's "la
Nerevarine" and "tímida", and "ciudadano" instead of core's "ciudadana".

## DEV-PFP-3. Core's sex splits carry over to PfP's lines (2026-10-24)
Source: PfP has one line where core has split a vanilla line in two by
player or speaker sex.
Ours: each half takes PfP's line under core's id, with core's PcSex filter
in the highest free slot and core's speaker sex; a female twin plays its
male line's clip or its own path plus F, as in core; a moved line takes its
copies along and a DELETED one deletes them. Where PfP's English drops the
word the split turns on ("outlander", "thief", a "Fetcher!" bark), the line
stays whole as PfP has it and core's twin is emitted DELETED (`unsplit` rows
of `layers/pfp/overrides.tsv` that name this entry). A PfP line on the
clip of core lines with its English, its donors, follows their split, not
its partner's by id (tools/mods/generate.py#moved_donors). Where core
splits the donors, the line is split as they are: it keeps its id with
PcSex 0 in the highest free slot, and a twin `<id>F` with PcSex 1 takes
core's female Spanish and plays its path plus F where core's twins have
their own clip, else its path (tools/mods/generate.py#Generator.donor_split).
Where core splits the partner but not the donors, as in the crime greetings
PfP swaps between clips, the line stays whole and core's twin is emitted
DELETED (tools/mods/generate.py#donor_whole).
Records: every PfP line core splits (tools/mods/renames.py#Maps.copies),
and every line split as its donors are (`esm-reverts` counts both as
`sex-split`).
Why: TOOL-0484; a split of a line that genders no one would show both sexes
one text.

## DEV-PFP-4. The header names core's plugins as masters (2026-10-24)
Source: the header's masters are Morrowind.esm, Tribunal.esm and
Bloodmoon.esm.
Ours: after them it names each of core's Spanish plugins a record comes
from, in load order (tools/mods/generate.py#Generator.header), then the
English Patch for Purists.esm at its pinned size
(tools/mods/overlay.py#records), so the engine refuses the plugin without
them or before them.
Records: the header.
Why: DEC-0479, DEC-0612.

## DEV-PFP-6. Core's renames carry over to PfP's records (2026-10-24)
Source: PfP's records name topics and cells in English: its lines sit under
English topic ids, and its scripts, filters, travel and AI packages name
English cells, exteriors and regions.
Ours: each takes core's Spanish name: a line of a topic core renames sits
under core's Spanish topic, an AddTopic names the Spanish id, and a cell
argument names core's Spanish cell, exterior or region. A cell record keeps
core's names too: a renamed interior's is written under its clone's name
(DEV-PFP-7), an exterior's carries core's name for its grid, a door's
destination names the clone, and a path grid names its cell as core does.
Records: PfP's records that name a topic or cell core renames
(tools/mods/renames.py#Maps, tools/mods/cells.py#World; the
`cell-rename`, `cell-value` and `topic-rename` counts of
`just esm-reverts pfp`).
Why: TOOL-0480, TOOL-0483; core's renames are DEV-CORE-4 and DEV-CORE-5.

## DEV-PFP-7. PfP's references in a renamed interior sit on core's clone (2026-10-24)
Source: PfP's records of interiors core renames carry the English name, and
each vanilla reference they change or delete keeps its vanilla RefNum.
Ours: each such record is written under the clone's name, and each vanilla
reference on the RefNum of the clone's reference that re-creates it: core's
plugin and its `refr_index`, paired by object and position
(tools/checks/check_esm_reverts.py#clone_refs). A reference PfP adds keeps
PfP's `refr_index`. The header names each core plugin that owns such a
reference (DEV-PFP-4).
Records: PfP's records of the interiors core renames (the `clone-ref` count
of `just esm-reverts`, tools/mods/cells.py#World.cell).
Why: core renames an interior by a clone beside a DELETED stub whose
vanilla references it deletes (DEV-CORE-4). OpenMW never erases a DELETED
cell, and a later file's reference replaces a deleted one by RefNum, so
PfP's record under the English name would bring them back there
(references/openmw f4bec41 apps/openmw/mwworld/store.cpp#Store<ESM::Cell>::load,
apps/openmw/mwworld/cellstore.cpp#CellStore::loadRef); TOOL-0489.

## DEV-PFP-8. A line on a Spanish clip says the clip, not PfP's new words (2026-10-24)
Source: PfP changes the words of vanilla lines that core has voiced in
Spanish, or adds lines that reuse such a clip; its text follows its own
English.
Ours: a line whose sound path is a Spanish clip of core's keeps the text of
the core line that owns the clip, so text and voice agree (voice-text):
core's own line where it plays that clip, else the one text of core's lines
on it (tools/mods/generate.py#Generator.voice). A punctuation-only change
goes through the format review instead.
Records: the strings of status `voiced`
(`python3 -m tools.mods.strings list --layer pfp --reasons voiced`).
Why: plan D4 of docs/plans/20261023-pfp-replacement-layer.md (owner,
2026-10-23); following PfP's text breaks voice-text until the clip is
recorded again.
Cost: where PfP's fix changes the meaning, the player hears and reads
core's older line until the owner records it again (STATUS, PfP item).

## DEV-PFP-9. One NotCell names Holamayan's monastery alone (2026-10-24)
Source: `Morrowind lore` 250417798244615144, a Dark Elf line praising the
Tribunal over the Daedra, has NotCell "Holamayan", which in English covers
the exterior cell Holamayan and the interior Holamayan Monastery.
Ours: core calls the interior "Monasterio Holamayan", so no one Spanish
value covers both cells; the filter reads "Monasterio Holamayan"
(`layers/pfp/overrides.tsv`, tools/mods/overrides.py `cell`).
Records: `Morrowind lore` 250417798244615144.
Why: the filter keeps the Dissident Priests from saying the line. All nine
NPCs of the two cells stand in the monastery and none in the exterior
(Morrowind.esm), so the line fires for the same NPCs as PfP's. Core did
the same for vanilla's NotCell "Holamayan Monastery" (`Holamayan`
19590300433089114560).
Cost: an NPC another mod puts in the exterior cell would say the line.

## DEV-PFP-10. Core's journal flag fixes carry over to PfP's entries (2026-10-24)
Source: PfP rewrites journal entries whose quest flag it copies from
Tribunal and Bloodmoon; HR_Shurinbaal 10 keeps their second Name flag,
which makes the entry's text the quest's title.
Ours: where PfP's flag is the masters' and core's differs (DEV-CORE-9),
the entry takes core's flag (tools/mods/generate.py#carry_quest_state).
Records: the entries whose flag differs from PfP's in the built plugin;
at PfP 5.0.7, HR_Shurinbaal 3194027223008328872.
Why: PfP's change there is the text ("Daroder Helni"), not the flag; the
quest keeps core's title "Casa Redoran: Shurinbaal" (DEC-0208).

## DEV-PFP-11. The header's author is our own short line (2026-10-24)
Source: the header's author is "TES3 Community & Half11 (ed.)".
Ours: "Half11, traducido por danneu" (`[mod] author` in
`layers/pfp/layer.toml`, tools/mods/generate.py#Generator.header).
Records: the header.
Why: PfP's author plus our credit is 50 bytes, over the header's 32; the
owner chose this line (2026-10-24).
Cost: the header no longer names the TES3 Community; the release's LEEME
credits PfP's authors in full.

## DEV-PFP-12. Wild Fortify Mercantile Skill keeps its skill's name (2026-10-24)
Source: PfP names the Spell `wild fortify mercantile skill` "Wild Fortify
Enchant Skill", the name of `wild fortify enchant skill`, though its effect
is still Fortify Skill (Mercantile).
Ours: "Habilidad desatada: mercantil", core's name for the spell, in the
pattern of its siblings ("Habilidad desatada: encantamiento" for the
enchant spell).
Records: Spell `wild fortify mercantile skill`.
Why: PfP's name is a copy-paste slip that shows the player the wrong skill;
the name follows the effect (orchestrator, owner-authorized, 2026-10-24).

## DEV-PFP-13. PfP's lines that gender the player are split by player sex (2026-10-24)
Source: a PfP line core does not split (a line with no donors core splits,
DEV-PFP-3, or one whose English or Spanish now genders the player)
is one line for either sex.
Ours: the line takes `PcSex 0` in its highest free slot and a female twin
`<id>F` follows it with `PcSex 1`, on the line's sound path, as core splits
its own lines (DEV-CORE-8); each is a `split` row of
`layers/pfp/overrides.tsv` (tools/mods/generate.py#Generator.own_split).
Records: the lines those rows name and their twins.
Why: DEC-0388; a line that genders the player is split so she hears her
own form.

## DEV-PFP-14. A line PfP moves within one voice keeps its own clip (2026-11-03)
Source: PfP moves some vanilla lines onto another recording of the same
voice and keeps their words, where vanilla's English audio is crossed: the
Khajiit female "The Argonian speaks?" and "The Bosmer speaks?" swap
Hlo_KF101 and Hlo_KF102.
Ours: such a line keeps the master's sound path, whose Spanish clip records
its own words (tools/mods/generate.py#own_clip).
Records: the lines `own_clip` keeps; `esm-reverts` counts them as
`own-clip`.
Why: TOOL-0566.

## DEV-PFP-15. Deval's "Thank you." plays the followers' clip (2026-11-09)
Source: devalFollow's Say "Thank you." plays `Vo\D\M\Flw_DM003.mp3`, the
Hit clip "Careful with that, friend!".
Ours: it plays `Vo\D\M\Flw_DM004.mp3`, as every other Dark Elf male
follower's "Thank you." does and core's devalFollow does (DEV-CORE-17), by
a `say-sound` row of `layers/pfp/overrides.tsv` (tools/mods/overrides.py).
Records: Script devalFollow.
Why: DEC-0609.

## DEV-PFP-16. The plugin deletes what the English PfP writes and the build renames (2026-11-11)
Source: Patch for Purists.esm loads alone, under its English topic ids and
cells.
Ours: the plugin loads on top of it and writes every record it writes:
a delete of each English topic whose id core or the layer renames
(`Cursed People`, `layers/pfp/topics.tsv`), a delete of each reference it
puts in an interior core renames, under the English object id, the
parent's header of each English interior core renames or deletes, and
each line twice, first with a `prev_id` no plugin holds
(tools/mods/overlay.py#records).
Records: at PfP 5.0.7, 749 Dialogue deletes, and 169 Cells core
deletes, each with its header again and 695 reference deletes in all;
`mod-coverage` lists any the plugin misses.
Why: DEC-0612.
