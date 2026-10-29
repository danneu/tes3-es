# Voice pronunciations

Status: approved by the owner on 2026-10-29 ("let's do it", "implement the
plan"). The owner chose the approach and every row of the table below in
conversation the same day.

## Problem

ElevenLabs reads Spanish text by Spanish rules. Morrowind's invented
names then come out with the wrong stress or the wrong sound:

- "Redoran" reads re-DO-ran; the English clips say re-do-RAN.
- "Almsivi" reads alm-SI-vi; the English clips say alm-si-VI.
- "Hlaalu" may sound its H or split its double a; the English clips say
  LAH-loo.
- "Khajiit" and "khajiita" get an English j, not the Spanish jota.

Fixing a name by hand in voice-ui's spoken box works for one take. It
slips across thousands of takes and many banks, and players then hear
two pronunciations of one name.

## Decisions

- D1. Unadopted invented names keep the English game's stress, the way
  Spanish keeps the stress of a foreign place name it has not adapted
  (Michigan, Harvard). A name whose plain Spanish reading already
  matches the English needs nothing (Telvanni). A name no English clip
  says takes the plain Spanish reading.
- D2. One table, `layers/core/voice/pronunciations.tsv`, maps a written
  form to the form sent to ElevenLabs, with the source of each row: the
  English clips heard, or the owner's ear for what the voice says
  reliably. The layout names it `voice-pronunciations`
  (`tools/layout.py`).
- D3. The voice tools apply the table to the text they send, at the
  one place a take is synthesized (`tools/voice/ui/server.py#State.generate`),
  and the character count in `tools/voice/baseline.py#sent_text` uses
  the same function, so the credit estimate counts what is sent.
- D4. A row matches a whole word, ignoring case, and the respelling keeps
  the capital of the word it replaces ("Khajiita" becomes "Cajita").
  Every inflected form is its own row; the table has no grammar.
- D5. The table applies to the owner's typed spoken text too. A typed
  respelling no longer holds the written form, so the two never clash.
- D6. The first rows:

  | written   | spoken   | source                                              |
  | --------- | -------- | --------------------------------------------------- |
  | Redoran   | Redorán  | English re-do-RAN: d/f/tHlo_DF104, d/m/tHlo_DM132    |
  | Hlaalu    | Láalu    | English LAH-loo, silent H: d/f/tHlo_DF102; owner: the form the voice says reliably |
  | Almsivi   | Almsiví  | English alm-si-VI: d/f/tHlo_DF093, d/m/tHlo_DM121    |
  | khajiita  | cajita   | Spanish jota                                         |
  | khajiitas | cajitas  | Spanish jota                                         |

  A row for "Khajiit" (Cajít) was dropped in C1: no voiced line of core
  says the word, so I2 fails it as a dead row.

- D7. Published clips the table would change are listed for the owner to
  hear, never deleted or judged. A clip is listed when its line holds a
  table word and its take was not sent with that row's respelling. The
  owner either keeps it, which records in its provenance that this row,
  as it stands, was heard and accepted, or retakes it by the usual flow,
  which leaves the published clip in place until a new take is used. A
  row added or changed later lists only the clips holding its word.
  Voice-ui shows the list as a queue; `just voice-pronounce` prints it
  with counts per row.

## Invariants

- I1. The table never changes a record, a subtitle or a take's `text`.
  A take's metadata keeps the line's words in `text`, as now, so
  `just voice-stale` and the voice-text check compare words alone. The
  text actually sent is recorded beside it, so a take shows what the
  voice was asked to say.
- I2. A check fails a table that is malformed: a row with an empty
  spoken or source field, a spoken form equal to its written form, two
  rows for one written form (ignoring case), or a written form no
  voiced line in the layer contains (a dead row).

## Proof obligations

- PO1. Unit tests: a whole-word match only (a row never fires inside a
  longer word), the capital kept, "khajiita" and "khajiitas" each hit
  their own row, the typed spoken text respelled, and the take's `text`
  left as the words.
- PO2. One real take of a line with "Redoran" in voice-ui, heard by the
  owner, before the commit.

## Out of scope

- OOS1. Retaking clips already published without the owner. The table
  changes new takes only; D7 lists the clips it would change.
- OOS2. ElevenLabs pronunciation dictionaries. The plain text respelling
  works with every model the tools use and needs no account state.

## Commit progress

- [x] C1. feat(voice): respell invented names for synthesis. The table,
  the respelling at send time, the check, the tests, a TOOLING entry,
  and a DECISIONS entry for D1 with their DIGEST lines.
- [ ] C2. feat(voice): list published clips to hear against the table
  (D7). The listing, `just voice-pronounce`, the voice-ui queue with
  Keep and Retake, and tests that a kept clip stays off the list until
  its row changes and that a take sent with the respelling is never
  listed.

## Follow Up

- FU2. Check the stray spellings in core: 7 lines say "khajiit" in lower
  case and one says "khajit". Each is either a typo or a form the table
  needs.
