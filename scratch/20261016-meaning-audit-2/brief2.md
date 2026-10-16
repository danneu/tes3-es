# Meaning audit, second pass: addendum to the readers' brief

Read /Users/dan/Code/tes3-es/scratch/20261016-meaning-audit/brief.md first.
It still governs, with these changes. READ-ONLY: edit nothing in the repo,
commit nothing. Write only your results file.

## What these items are

Each item is a sentence pair where the Spanish has a negation ("no", "nunca",
"nada", "sin", "ni", "ningún"...) and the English sentence has no "not"-word,
but has an implicit negative cue. The first audit set them aside on that
ground. `cues` lists the English words that caused the suppression. Your job:
check that the cue really carries the Spanish negation.

- Cues that normally license a Spanish negation: un- adjectives (unable,
  unknown, unreasonable), -less, fail, lack, refuse, deny, impossible,
  unless, hardly, barely, scarcely, few (bare "few" = "pocos"/"no muchos"),
  little (bare "little" = "poco"), nor/neither, anymore, without-ish cues.
  "were unable to find" -> "no encontramos" is OK. "failed to" -> "no logró"
  is OK.
- Cues that do NOT license a negation and are often spurious matches: but,
  only, except, stop, forget, avoid, ignore, missing, instead of, rather
  than, "a few" / "a little" (which mean "some", not "few"), un-words that
  are not negative (until, under, unit...), -free compounds. When the cue is
  one of these, look hard at where the Spanish "no" came from.
- Known traps:
  - "unless" read as a second condition, or as "if not" in the wrong
    clause. "unless X" = "salvo que / a menos que X".
  - "barely" / "hardly" read as plain "not" ("barely alive" is "apenas vivo",
    not "no vivo"); "hard" read as "impossible".
  - "a few" read as "few" (or the reverse); "a little" read as "little".
  - "only" turned into "no ... más que" is fine; turned into a real
    negation of the clause is not.
  - A negation that belongs to the neighbouring sentence: pairing is
    positional and may be shifted. Read `full_en` / `full_es` (present when
    the item is one sentence of a longer unit) before deciding.
  - Double negatives that cancel ("not without", "no sin") and litotes are
    OK when they keep the sense.

Most items will be OK. Be strict: ERROR only for a real meaning change
(inverted or wrong sense, omission or addition of content, wrong referent).

## Item fields

`n`, `refs` (Type:id#part@sentence; `#text` = dialogue text, `#pN` = book
paragraph, `#sN` = Nth MessageBox/Choice/Say string of a script or dialogue
result script), `topic`, `dtype`, `match` (`topic+filters` = English matched
by topic, may be misaligned; see the old brief), `twins_same_english`
(other DialogueInfo ids with the same English text and a different Spanish;
name them in an ERROR), `cues`, `en`, `es`, and `full_en`/`full_es` when the
pair is one sentence of a longer unit.

## Skip, do not classify

- Any string from a script `Say` command (voiced, frozen with its clip).
  Check the script line in src if a `Script:` ref is not obviously a
  MessageBox or Choice. Mark it "SKIP (Say)" in Notes.
- Anything already ruled in DECISIONS 336, 337 or 338 (read their
  Rejected lists: `rg -n "^## 33[6-8]\." /Users/dan/Code/tes3-es/DECISIONS.md`).

## Spans must come from src, verbatim

The `en`/`es` fields were normalised by the screen: whitespace collapsed,
"..." turned into "…", "|" replaced, book tags and <BR> stripped. So the item
text is often NOT a verbatim substring of the file. For every ERROR:

1. Find the record in src (`rg -n -F "<a few words>" "/Users/dan/Code/tes3-es/src/"`).
2. Copy the current span from the file as it stands (JSON escapes such as
   `\"` and literal `\r\n` included; accents are stored literally).
3. Verify it: `rg -c -F "<span>" "<that file>"`. Report the count. If the
   count is above 1 because twins share the Spanish, say so and list the
   ids; do not pad the span just to force a count of 1. If the span also
   occurs in unrelated records, lengthen it until it is unique to the
   intended records.

One command per Bash call (no `;`, `&&`, `|` chains). Use rg, not grep.

## Output

Write `/private/tmp/claude-503/-Users-dan-Code-tes3-es/e0928a1c-a783-4551-87cc-5f5ee689d29a/scratchpad/a2/resultsNN.md`
(NN = your chunk number) in the format of the old brief, except:

    ## Chunk NN: read X of Y items; E errors, U unclear

    ### ERROR
    - item n=<n>; refs: <all refs>; cues: <cues>
      - English: "..."
      - Current Spanish span: "<verbatim from src>"  (file: <src file>; rg -c: <count>)
      - Proposed span: "..."
      - Why: ...
      - Twins: <ids or none>

    ### UNCLEAR
    - item n=<n>; refs; English; current span (verbatim, with file and count);
      recommendation; why.

    ### Notes
    - one-liners only (SKIPs, calques, typos seen in passing, misalignments).

Do not list OK items. Then hand back: items read, errors, unclear, path.
