# Decisions

Append-only log of choices that shape the translation, one entry per
decision, newest last. Record a decision here when it affects more than one
record or will come up again; a choice local to one record goes in that
record's `"_note"`. Terms themselves live in `glossary.tsv` (this log says
why and when they were settled); standing rules live in `GUIDELINES.md`
(this log is their history). Never edit an old entry: add a new one and set
the old entry's Status to "superseded by N".

Template:

    ## N. Title (YYYY-MM-DD)
    Context: what came up, with numbers if they mattered.
    Decision: what we chose.
    Consequences: tooling, files, follow-ups the choice created.
    Status: proposed | applied (commit) | superseded by N.

## 1. Keep Spain Spanish and tú (2026-09-03)
Context: upstream uses vosotros (421), coger (343), "vale" (70); tú 766 vs usted 6.
Decision: keep castellano and tú; do not introduce usted or Latin American forms.
Consequences: GUIDELINES "Variety" section.
Status: applied.

## 2. Keep upstream Title Case in names until a dedicated pass (2026-09-03)
Context: 94% of multiword names are Title Case ("Cofre de Madera"); standard Spanish and Bethesda's official localizations use sentence case. Switching touches 4812 name rows and needs a proper-noun table.
Decision: match the upstream for now; sentence case is ROADMAP pass 6, one mechanical commit.
Consequences: case-only fixes in earlier passes normalize toward Title Case, not away from it.
Status: applied.

## 3. Deliberate misspellings are protected by a list, not by judgment per run (2026-09-03)
Context: illiterate letters, drunk slurring, hissing daedra and seseo dialect would be "corrected" by any scripted pass.
Decision: `spell-nofix.txt` names the records; every scripted pass skips them; they are edited by hand only, and each carries a `_note`.
Consequences: 27 records; hand review done against the English (ee14d04).
Status: applied (d9fcd0e).

## 4. Topic ids are renamed only through a tool (2026-09-03)
Context: the engine links a topic when its id appears verbatim, accent-sensitive, in dialogue text. Fixing a misspelled word in text silently breaks the link unless the topic id changes with it.
Decision: `scripts/rename_topic.py` is the only way to rename a topic; it updates AddTopic refs and the topic file. Filters that name a class/race/faction are left alone (f6df938).
Consequences: 11 topic renames in the spelling pass; more in pass 2.
Status: applied.

## 5. Script text is authoritative; OpenMW compiles it (2026-09-03)
Context: tes3conv preserves compiled script bytecode and never recompiles, so a text edit does not change what the vanilla engine runs. OpenMW compiles every script from source at load time.
Decision: this project targets OpenMW; editing MessageBox/Choice literals and cell/topic names in `Script.text` is enough. Tools print a notice; `rename_cell.py --no-scripts` exists for vanilla targets.
Consequences: GUIDELINES "What never changes".
Status: applied (3f6155a).

## 6. Translator notes live in the JSON as "_note" (2026-09-03)
Context: rationale was scattered in scratch files and commit messages; front matter was considered.
Decision: any key starting with "_" on a record is editor-only; `just build` strips it. Free text for people, not read by scripts.
Consequences: `split.py` strips in dump and join; `just unpack` drops notes, so never re-unpack over an edited src/.
Status: applied (bae2d43).

## 7. yurt -> yurta (2026-09-03)
Context: hunspell flagged 128 uses; RAE spelling is yurta; 54 Spanish cell names carry the word.
Decision: yurta everywhere, cell names included. The 54 deleted English-named cell records keep their names, since the engine needs them to match the originals it removes.
Consequences: `scripts/rename_cell.py` written for this; yurta in spell-allow (hunspell lacks it); glossary line.
Status: applied (30e0d58).

## 8. Miner Arobar is a given name (2026-09-03)
Context: the inventory read "Miner" as a Redoran rank and proposed "Minero Arobar".
Decision: Miner is the councilor's first name (NPC id "miner arobar"); kept as in English, like other proper names.
Consequences: Miner in the permanent allowlist; glossary line; one journal title corrected back (266edc6).
Status: applied (448d9fd).

## 9. "lords" as a common noun is "señores" (2026-09-03)
Context: 39 records used "lords" inside Spanish sentences ("los Lords Daédricos"); the rest of the corpus says señores.
Decision: señores/Señores wherever lords is a Spanish plural noun. "Lord" as a title before a name (Lord Vivec) stays, as upstream does. Señores vs Príncipes Daedra for the plural-of-title is open for pass 3.
Consequences: topic "Lords Daedra" -> "Señores Daedra"; 46 replacements; 6 lint rows for "los Lord Daedra".
Status: applied (e81a271).

## 10. Chest, Crate, Jug and Common are pass 3 term decisions, not pass 2 errors (2026-09-03)
Context: the glossary report listed "Arcón" for Crate and "Botella" for Jug among errors, but each is a term with several live renderings (Cofre/Baúl/Arcón is a three-way tie).
Decision: pass 2 fixes only what the English alone settles; contested terms wait for pass 3 so one decision drives one rename pass.
Consequences: ROADMAP pass 3 items.
Status: applied (e73e745).

## 11. Plugin copies of one record carry the same Spanish (2026-09-03)
Context: several journal entries and GameSettings existed with English or divergent Spanish in the Bloodmoon plugin, which loads last and therefore overrode the translated text.
Decision: when the same record id exists in more than one plugin, all copies get the best text; a fix is not done until every copy agrees.
Consequences: `just en <id>` without a type shows every copy; sWerewolf* settings, six journal titles and two entries unified.
Status: applied (3fb0648, 4aaf332, dfa4f18).

## 12. Deliberately English strings are allowlisted with a reason, never translated (2026-09-03)
Context: sMagicBound*ID and atronach-id GameSettings are engine record ids (translating them breaks summons); key-name captions, in-world languages, developer test records and Argonian names like On-Wan are English on purpose.
Decision: those words live in permanent sections of `spell-allow.txt` with a reason per line; the "untranslated" section is only for work still to do and must trend to empty.
Consequences: 19 words moved; the untranslated section is pruned after every batch.
Status: applied (448d9fd).

## 13. English loanwords in Spanish prose are translated, with two exceptions (2026-09-03)
Context: warlock, drakes, Master/Mistress, Manor, Emperor, Friar, Chaplain, Shaman, Coven, Scarab, River, Monarch and similar appeared inside Spanish sentences.
Decision: Brujo, draques, Maestro/Maestra, Mansión, Emperador, Fraile, Capellán, Chamán, Aquelarre, Escarabajo, Río, Monarca, following the majority form already in src. Kept: "phenomena/noumena" (philosophical Latin) and Cell names upstream left English.
Consequences: glossary lines per term; Buoyant Armiger -> Boyante Armiger across the corpus.
Status: applied (03b2502, d735200).

## 14. Manor follows the cell name, not one word (2026-09-03)
Context: entry 13 said Manor -> Mansión. The live cells say "Ald-ruhn, Feudo Sarethi" (every Ald-ruhn manor is Feudo) and "Mournhold, Mansión Velas".
Decision: prose naming a manor uses the word its cell uses; the glossary line lists both. Corrects entry 13 for this term only.
Consequences: "Feudo Sarethi", "Mansión Velas" in dialogue; glossary variants.
Status: applied (03b2502).

## 15. Quality adjectives on potion names agree with the implied "Poción" (2026-09-04)
Context: "Fortalecer Agilidad Barato" and 16 siblings had a masculine adjective; "Restaurar Salud Barata", "Resistencia al Fuego Barata" and every "Poción de X <adj>" name were feminine. The quality-graded Fortify names drop "Poción" because the full name exceeds the 31-character limit.
Decision: the quality adjective (Barata, Normal, Exclusiva, ...) is feminine in every potion name, agreeing with the implied Poción rather than the nearest noun.
Consequences: 17 Alchemy renames; `_note` on p_fortify_agility_c; `scripts/typecheck.py` accepts the "Poción"-less names.
Status: applied.
