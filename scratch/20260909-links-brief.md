# Brief: the inverted-mark link audit (2026-09-09)

Supplements `scratch/20260904-prose-brief.md` for register and style; read
both. This audit fixes a functional defect, not a taste.

## The defect

OpenMW turns a topic id inside a dialogue line into a hyperlink, and adds
the topic to the player's list, only when the id starts at the text start
or right after one of eight bytes: newline, carriage return, space, tab,
apostrophe, straight double quote, "(" and "[" (references/openmw commit
f4bec414, `apps/openmw/mwdialogue/keywordsearch.cpp:45`, TOOLING 142). The
comparison is on single bytes, so the multi-byte "¿" and "¡" never count.
In "¿Drulene Falen sigue teniendo un problema?" the name never links; the
English "Does Drulene Falen still have a problem?" links fine. Since the
player learns topics from what NPCs say, a quest can stall on it.

`just links` (scripts/link_marks.py) lists the lines: one row per (line,
topic) where the topic would link if the mark were a space and does not
link as written. Prefix matches and a Topic response that echoes its own
topic are already filtered out. Your slice is a TSV with columns
type, id, topic, dialogue_type, speaker, es, en; `es` and `en` are escaped
(`\r\n`, `\t` as two characters).

## What to decide, per row

Run `just ctx DialogueInfo <id>` for every row whose context is not
obvious. It prints the filters, the neighbouring lines and the twins.

1. **reword** (the default): rewrite the line so the topic id follows a
   separator, keeping the meaning, the register and everything else the
   line links. Spanish makes this natural:
   - verb first: "¿Sigue Drulene Falen teniendo problemas con los bandidos?"
     rather than the subject-first calque of the English word order;
   - a lead-in inside the question: "¿Es cierto que Addhiranirr está
     muerta?", "¿Y Marena Gilnith?", "¿Acaso Trebonius lo sabe?";
   - a vocative moved out of the mark: "Dilborn, ¡cuánto tiempo!",
     "¡Ah, Dilborn!";
   - for a topic that is itself a question or a phrase ("quién eres tú",
     "siete víctimas", "te conozco", "necesitas ayuda", "estoy enfermo"):
     a lead-in word that keeps the id verbatim, "¿Y quién eres tú?",
     "¿Ya te enteraste? Dicen que son siete víctimas.", or straight quotes,
     which are separators: "¿Preguntas 'quién eres tú'?". The id must stay
     spelled exactly as the topic column (case does not matter, accents and
     spaces do), as a whole word, and must not be split by punctuation.
   Never fix it with a space after the mark ("¿ Drulene"), a zero-width
   character, or by dropping the mark: the punctuation stays correct.
2. **keep**: the line is fine as it is. Only with evidence in the note:
   the topic is granted by another line the player must hear first (name
   it: the id of that line and why it always precedes this one), or the
   speaker has no response on that topic and no other speaker who says
   this line has one, so no link is possible anyway. "The link probably
   does not matter" is not evidence. A Greeting is heard before anything
   else that NPC says, so a Greeting rarely qualifies.
3. **rename**: the topic id itself should carry the mark ("¿quién eres
   tú"), because every line that grants it is that exact question and no
   line uses the phrase mid-sentence. Recommend it in the note with the
   evidence; do not rename anything, and still supply a reword as `es_new`
   so the owner can pick either.

## Constraints on a reword

- Every topic id and cell name the current Spanish links stays verbatim
  and still linked (after a separator). `just ctx` lists them under the
  phrases to keep. Do not introduce a new accidental link.
- `%PCName`, `%PCRace`, `%PCClass`, `%Name` and the like stay; `\r\n`
  stays where it is.
- Twins: rows with identical `es` get the identical rewrite. The slices
  keep a topic's rows together, so all twins of a line are in your slice.
- Neutral Latin American Spanish, tú to the player, no calques, no
  peninsular usages (GUIDELINES.md). Keep the line's own punctuation
  style, including exclamation marks and capitals ("¡FUERA DE AQUÍ!").
- Do not edit `src/`; do not run scripts that write it. You report.

## Output

Write `tmp/link-audit/slice-<n>.json`, a JSON list with one object per
input row, in input order:

    {"id": "...", "topic": "...", "action": "reword" | "keep" | "rename",
     "es_new": "<the full new text, real characters, \r\n as JSON \\r\\n, or the unchanged text for keep>",
     "note": "<one line: what you did, or the evidence for keep/rename>"}

Return, as your final text, three counts (reword/keep/rename) and any row
you could not settle, with the question. Nothing else goes in `scratch/`.
