# Topic-collision triage brief (2026-09-10)

Input: `tmp/triage/report.tsv` (2819 rows: topic_es, topic_en, type, id,
field, speaker, snippet), produced by `nix develop -c just topic-collisions`.
Background: README.md "topic-collisions" paragraph, DECISIONS 64 ("Vas" ->
"ruinas de Vas") and 68 (the "yield" topic), STATUS.md deferred item
"Topic-collision triage".

The engine hyperlinks a topic id wherever it appears whole-word in a line a
speaker who answers that topic can say. Spanish ids that are ordinary words
link by accident. Sort every one of the 175 topics into one bucket:

- RENAME: a proper name, item or quest-specific thing whose Spanish id is a
  common word. Propose a qualified id that a player would still find natural
  ("ruinas de Vas", "Tanto, la daga akaviri" style is wrong; prefer a short
  noun phrase like "daga Tanto"). Check what the English id is: an English
  proper noun or item name is almost always RENAME.
- REFORM: a verb, adjective or function-word id where the English allows a
  noun or a narrower form ("servir" -> "servicio"? "encanta" -> ?). Propose
  the new id. Check the English line of the topic's own responses with
  `just ctx Dialogue <id>` where the sense is unclear.
- ACCEPT: a content noun that links its own concept (magia, esclavitud,
  peregrinaje). The accidental links are harmless or helpful. Say so.
- REWORD: the id must stay but the stray links mislead (a line about a
  different sense of the word). List the record ids that need rewording;
  only for topics with a truly misleading sense, not every hit.

A topic can be ACCEPT with a handful of REWORD ids. "Fondo" (Background) is
also a poor rendering and should become "Antecedentes" or similar; treat it
as RENAME with a rendering proposal. The bare "Writ of execution" lines
(DialogueInfo 29393297547330578, 29968223914325815, 830813900183335002,
topic id "escrito") belong under "escrito": say what the id and those lines
should be.

Rules: GUIDELINES.md (no calques, variety). `just term "<form>"` before
proposing a rendering that touches a glossary term. Do not edit anything
under `src/`, `terms/`, or any project markdown; this is a report.

Output:
1. `tmp/triage/topics.tsv`, one row per topic, no header comments:
   topic_es, topic_en, hits, bucket, proposal, reason (one sentence),
   reword_ids (";"-joined DialogueInfo ids, may be empty).
   Sorted by bucket then hits descending.
2. `tmp/triage/summary.md`: counts per bucket, the RENAME and REFORM rows
   with the option you rejected for each, and anything the owner must decide
   that does not fit a row. Keep it under 150 lines.
