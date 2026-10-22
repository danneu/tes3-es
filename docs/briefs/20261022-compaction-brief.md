# Log compaction: rewrite brief

Shared instructions for the agents that compact one DIGEST.md topic of
`docs/DECISIONS.md` or `docs/TOOLING.md` (plan/261022-1259, DECISIONS 447).
The input is the topic's DIGEST lines and every entry they cite, in full.
Nothing here changes a record's Spanish; the built plugins stay
byte-identical.

## The rule

Git is the archive. After the rewrite the tree holds only what is in force,
and each reason sits once, at the widest scope it is true for:

- a rule over more than one record: a DECISIONS entry;
- one term everywhere: that term's row in `layers/core/terms/`
  (`rationale` and `rejected`);
- one record: that record's `"_note"` (a female twin or speaker-sex copy
  shows its male line's note, so the note goes on the male line);
- how a tool behaves: its docstring or README.md (TOOLING only);
- unfinished work: a STATUS.md queue item.

## What to do with each entry

Decide one of these per entry and say which:

- **Delete.** It is superseded, it records one-time work that is done, or
  its rule is wholly restated by a live entry. Name the replacing entry, if
  any.
- **Move.** Its rule is about one term or one record: write the reason in
  the term row or `_note` and delete the entry.
- **Merge.** Two or more entries state parts of one rule: keep the lowest
  number, fold the others in, delete them.
- **Rewrite.** Keep it, in this shape and at most 150 words:

      ## DEC-NNNN. Title (YYYY-MM-DD)

      Rule: what holds, in one to three sentences.

      Why: the reason, in one to three sentences.

      Rejected: each option turned down, one line each.

  Keep the number and the original date. Drop the context story, the run
  and record ids, the consequences list and the status line. Keep a
  record id only when the rule is about that record. Keep every rejected
  option that a future agent might propose again.

## What must not be lost

- Every live rule, with its scope and exceptions. A rule that lives only
  in a Consequences paragraph still counts.
- Every rejected option with its reason, unless the rule itself makes the
  option impossible.
- Every open follow-up: move it to STATUS.md's queue.
- Every inbound cite: a code comment, doc, term row or note that cites a
  deleted or merged entry is rewritten in the same change to cite the
  surviving entry or to state the rule itself (plan/261022-1259/D14).

## Notes and term rows

- A `_note` is at most 300 characters, says what is not evident from the
  English and the rules (a departure from the literal, a choice between
  senses, an owner call, an accepted weakness), and never restates a rule
  or a keep row's reason.
- A term reason that also explains a weakness accepted on purpose says so
  plainly, so a reviewer does not "fix" it. Example: "snowman" is "muñeco
  de nieve", and "muñeca de nieve" for her; "muñeca" carries a sexist edge
  the male form lacks, accepted because an enemy in a fight insults the
  player anyway.

## Output

For each entry: its number, the action, and the new text or destination.
Then the rewritten DIGEST lines for the topic, each citing only surviving
entries. The verifier lists every live rule, rejected option and open
item of the input and shows where each now lives, or why it is dead
(plan/261022-1259/PO1), and reports anything it is unsure of as a
dispute for the owner.
