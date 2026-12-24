# Deviations: rebirth-patch

<!-- history-note -->
> This file holds only what is in force. A deviation the plugin no longer
> has is deleted; git keeps it. Find an entry with `git log -S <its id>`.
<!-- /history-note -->

Where the plugin this layer ships behaves or reads differently from its
source (the pinned English Morrowind Patch Project [For Rebirth],
`mod/source.toml`) beyond the translation itself: logic (filters, slots, scripts, deleted or added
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

## DEV-MRP-1. Three greetings give up core's player-sex split to a fix of core's errata (2026-12-23)
Source: the patch's `Greeting 1` lines of Divayth Fyr 11810145313201124359,
Crassius Curio 1698115947203317463 and Athyn Sarethi 8310196942002629898
fill five of the six filter slots. They test no B8_MeetVivec stage, so a
player who has met Vivec is still sent to Saryoni.
Ours: core splits each line by player sex, but core's errata needs the
last slot for its B8_MeetVivec filter (`layers/core/tables/errata.tsv`).
So each stays one line with the patch's five filters, core's female twin
(`<id>F`) is emitted DELETED (`unsplit` rows of
`layers/rebirth-patch/overrides.tsv`), and the Spanish is `pfp`'s, which
speaks to either sex.
Records: those three lines and their deleted twins.
Why: Patch for Purists holds the same filter itself and settles the same
lines this way (DEV-PFP-2); a player who loads Rebirth's patch keeps the
fix and reads the same words.
Cost: a female player reads neutral wording instead of core's "la
Nerevarine" and "tímida".

## DEV-MRP-2. The patch's lines that gender the player are split by player sex (2026-12-23)
Source: a line of the patch core does not split is one line for either
sex.
Ours: a line whose Spanish genders the player takes `PcSex 0` in its
highest free slot and a female twin `<id>F` follows it with `PcSex 1`, as
core splits its own lines (DEV-CORE-8); each is a `split` row of
`layers/rebirth-patch/overrides.tsv` (tools/mods/generate.py#Generator.own_split).
Records: the lines those rows name and their twins.
Why: DEC-0388; a line that genders the player is split so she hears her
own form.

## DEV-MRP-3. The header's author is our own short line (2026-12-23)
Source: the header's author is "TES3 Community".
Ours: "TES3 Comm., traducido por danneu" (`[mod] author` in
`layers/rebirth-patch/layer.toml`, tools/mods/generate.py#Generator.header).
Records: the header.
Why: the author plus our credit is over the header's 32 bytes, so the
name is shortened, as the `tamriel-data` layer shortens its team's.

## DEV-MRP-4. Three topics the patch renames stay one topic each (2026-12-23)
Source: the patch mends the English id of Morrowind's topics "Darl Elf
savant", "Daedra's heart" and "wild nix hounds" by a new topic each, "Dark
Elf savant", "Daedra Heart" and "wild nix-hounds", with lines of its own.
It turns the old lines of the first two off (their speaker is `dialog
placeholder`). It leaves those of the third on, but the greetings that led
there now name the new topic.
Ours: the lines of both English topics are in core's one Spanish topic,
"sabio elfo oscuro", "corazón de daedra" and "sabuesos nix salvajes", the
patch's before the old ones. Every link and AddTopic of either goes there.
Records: the lines of the topics Dark Elf savant, Daedra Heart and wild
nix-hounds.
Why: core's ids never held the slip, so the mended ids have the same
Spanish. The patch's lines come first so that they answer as they do in
English: its "wild nix-hounds" lines end the talk after a refusal and widen
two journal windows, which core's old lines would hide.

## DEV-MRP-5. The typo copy of the "pilgrimage" line is left alone (2026-12-23)
Source: the patch turns off the line 389879302635925829 under the typo
"pligrimage" (its speaker is `dialog placeholder`) and leaves the same line
under "pilgrimage" on.
Ours: the plugin writes no line there. Core holds the "pilgrimage" copy
alone, in "peregrinaje" (DEV-CORE-6), and it goes on answering.
Records: 389879302635925829.
Why: TOOL-0911.

## DEV-MRP-6. A line the patch moves within one voice keeps its own clip (2026-12-23)
Source: the patch swaps the recordings of two Khajiit greetings and keeps
their words, where vanilla's English audio is crossed: "The Argonian
speaks?" and "The Bosmer speaks?" (Hlo_KF101 and Hlo_KF102).
Ours: each keeps the master's sound path, whose Spanish clip records its own
words (tools/mods/generate.py#own_clip).
Records: 11651279332970911884 and 23053232212787924572; `esm-reverts` counts
them as `own-clip`.
Why: TOOL-0566, as DEV-PFP-14.

## DEV-MRP-7. A line whose new English no longer genders the player is one line again (2026-12-23)
Source: the patch rewords Ajira's "duties" line 12952263732722719692 and
drops the words core's player-sex split turns on.
Ours: the line stays whole as the patch has it, and core's female twin is
emitted DELETED (the `unsplit` row of `layers/rebirth-patch/overrides.tsv`
that names this entry).
Records: 12952263732722719692.
Why: DEC-0388, as DEV-PFP-3.

## DEV-MRP-8. Three greetings to a woman are said to women again (2026-12-23)
Source: the patch turns the `PcSex 1` filter of three voiced Hello lines
into `PcSex 0`, so men hear "madame" (1471425417489527714,
7923176221386930086) and "lass" (150051390181335852).
Ours: each keeps core's `PcSex 1` (`restore-filter` rows of
`layers/rebirth-patch/overrides.tsv`); their words and clips do not change.
Records: those three lines.
Why: TOOL-0918; the owner chose it (2026-12-23). The change is the patch's
slip, in English too: the lines and their recordings speak to a woman.
