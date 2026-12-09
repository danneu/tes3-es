# Dialogue audit fixes: brief for the verifiers (2026-12-09)

These runs apply the confirmed findings of a read-through of the Tamriel
Rebuilt set's dialogue (`tamriel-data`, `tamriel-rebuilt`,
`tamriel-rebuilt-factions`), a few names rows, and the owner's rulings
below, in core and in the three layers. Each finding was raised by one
reader and checked by a second against the record, the terms and the
digest. A script wrote every chunk's `.out.json` from those checked
drafts (`prewritten`): no writer runs, only you.

Read `docs/GUIDELINES.md` ("No calques" and "Variety" first) and the
"Topics and links", "Dialogue" and "Voice" sections of `docs/DIGEST.md`.
For the mod layers, `docs/briefs/20261208-c18-dialogue-brief.md` holds
the register and link rules these lines were written to.

## What you judge

- A draft is a verified fix. **Accept it** unless it breaks the English
  meaning, a marker (`@form#`), a link the line owes, or a placeholder
  (`%Name`, `%PCRank` and the rest). Do not reword a draft for taste.
- The note says where each draft comes from: "audit <category>: ..." (a
  finding), "twin of <id>" (a copy of a finding's English, worded as the
  finding's line: DEC-0455), "female twin of <id>" (the same change made
  on the female half the split run wrote; check that its gendered words
  still address a woman), or "ruling: ..." (below).
- An item whose note is empty has no draft: its `es_new` is its `es`.
  Leave it as it is.
- A note that starts "DRAFT NOT APPLIED" means the text moved after the
  draft was made, so the item kept its `es`. Make the change the note
  asks for on the current text, or leave it and report it as a dispute.

## Rulings

- **Guar carriage** (owner, 2026-12-09): Mainland's term is "carreta de
  guar", for "guar carriage" and "guar cart" alike. The drafts change
  each "carruaje de guar" and its article ("una carreta", "la carreta").
  Check that nothing later in the line still agrees with a masculine
  "carruaje".
- **Khajiit breeds** (DEC-0030; Tamriel_Data terms `cathay.people` and
  `suthay.people`): a breed name is lower case in running text ("los
  suthay-raht", "los ohmes"); one that starts a sentence keeps its
  capital. These drafts change only the breed words, in core's Khajiit
  topic and its Tamriel_Data copies.
- **"Leave"** (owner, 2026-12-09): a "Leave" choice button takes the
  infinitive, not core's "Te vas". Core's button becomes "Marcharse", and
  its sibling "Keep listening" becomes "Seguir escuchando", so the menu
  shares one verb form (GUIDELINES "Text").
- **"Ugh, find somewhere else to die."** (DEC-0331, DEC-0538): a voiced
  line translates its recording, and an English interjection takes a
  Spanish form, so "Vete a morir a otra parte." becomes "Uf, vete a
  morir a otra parte." in core's Hello lines on that clip and in their
  Tamriel_Data copies together, keeping them on one wording.
- **Core twins.** Two core lines with the same English and the same
  defect as their Tamriel copy change with it: the Dunmer line ("Somos
  el pueblo élfico de Morrowind...") and the Camonna Tong line ("gente de
  fuera que no entiende"). "Outsider" stays "de fuera" (DEC-0065):
  "forastero" is only for "outlander".

## Topic links

A draft never drops a topic link the line owes (DEC-0727). A draft that
adds a marker carries a `links_new.link` row the script derived from the
item's `links.markup`; check that it is a real link of `es_new`. A few
drafts remove a marker on purpose, and their note says so: the English
link was an accident (a name that starts with another topic's id, a
plain "waterfront" that is not the Narsis district). On a spoken line,
such a removal also needs the `unprotect` and `en-accident` rows that
`docs/briefs/20261016-links-brief-paragraph.md` describes; add them. A
journal entry declares nothing.

## Player sex

As in every run: judge each spoken item for player sex, step 4 of the
workflow prompt, by `docs/briefs/player-sex-verdict.md`. A draft that
adds a gendered word for the player is a defect to correct.
