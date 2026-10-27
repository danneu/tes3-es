# Brief: voiced lines that follow their recording (DEC-0538)

Each item is a voiced line (Attack, Hello, Hit, Idle, Flee...) whose
English record says other words than its recording. Patch for Purists
(PfP) rewrote the subtitle to match the clip, and core now records those
words in `layers/core/tables/said.tsv`. The item's "en" is already the
recording's words (the said row); the master's old text is not shown and
does not matter.

A script wrote each draft, so there is no writer. The note on each entry
says where the draft came from:

- "pfp's Spanish": the pfp layer's own Spanish for PfP's English
  (`layers/pfp/plugins/`), written for the mod and never judged by core's
  checks. The item's "es" is core's current Spanish, written for the old
  English.
- "core's Spanish; pfp has none": core's current text, left as it was.

## What to do

Judge the draft against "en". Keep it when it is right. Otherwise pick
the better of the draft and core's "es", or write a correction:

1. It says what "en" says, in core's register for that speaker (the
   neighbours and twins in the item show it). Where core's "es" already
   says "en" well, prefer it: core's text has passed the release audit
   and pfp's has not.
2. A cry is spelled as the Spanish sound of the recording, never
   described: "Grunt." or "Groan." over a grunt becomes "¡Ungh!" or
   "¡Aaagh!", not "Gruñido." (DEC-0538(3)). A description stays only
   where the master wrote one (bracketed or not, follow "en"'s form:
   "[Whistle]" is "[Silbido]").
3. Spelled cries follow core's spellings: Spanish sound words ("¡Ja!",
   "¡Jajaja!", "¡Ay!") and the "¡...!" pair for an exclamation.
4. Twins: lines with identical English and filters get identical Spanish.
   The item's "twins" lists the lines that share its English; match them
   unless they are wrong, and then say so in the note.
5. Names and terms follow core: "Cyrodiil" is "cyrodílico" as a
   demonym, and the terms tables decide the rest (`just term`).

Out of scope: the master's logic, other lines, and any line whose
recording you think PfP misheard. Dispute that instead, with the
evidence (the script comment in the item's context, if any).
