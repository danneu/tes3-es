# Voiced Say lines: addendum to the voice brief

The voiced-line pass (DEC-0544) read only dialogue records, so the
subtitles scripts speak with `Say` were never reviewed (TOOL-0603). This
run reviews them. Read `docs/briefs/20261028-voice-prose-brief.md` first:
its rule, groups, clips, output and verifying sections apply in full. This
addendum says only what differs for a Script item.

## A Script item

- The item's `text` is the whole Script source, and `en` the whole
  English Script. Change only the subtitle of each `Say` that plays a
  voice clip: the second quoted argument of `Say "Vo\...\x.mp3", "..."`.
  Every other byte stays as it is: code, comments, line ends, tabs,
  `MessageBox` and `Choice` literals. `es_new` is the whole script with
  only those subtitles changed.
- Match each Spanish `Say` to its English by the sound path.
- An item has no `context`. Run `just ctx Script <id>` and read the
  script's comments and conditions to learn who speaks and when: Azura
  (a Daedric Prince, ceremonial; DA_Azura, TribEnd, the cave door), the
  Sleepers in the player's dreams, Yagrum Bagarn, a door's voice, and so on.
  Keep each speaker's register; a god may sound formal, but still speaks
  to the player with tú.
- Where `layers/core/tables/said.tsv` has a row for a Say's sound path,
  translate the row's words, as "Recorded words" says.
- The player's sex: a subtitle no `PcSex` branch splits names neither sex
  where Spanish allows it, and otherwise takes the masculine its siblings
  take (the voice brief's "Lines split by player sex").

## One wording per clip

Two Says that play one clip carry one wording, in one script or across
several (DEC-0341), and so does a dialogue line on that clip; the group
(`G###`) holds them all. The dialogue lines in a group were reviewed in an
earlier run: change them only to match the group's chosen wording.

The owner questioned `CavernIncarnateDoor`'s "En las horas de la aurora,
bajo la Estrella de Azura, la puerta se abre." for "In the dawn hour under
Azura's Star, the door is opened.": the English names one hour. Both of
its branches play the one recording and keep one wording (DEC-0341).
