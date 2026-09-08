# STATUS.md

The working board of the project: what is in flight, what is done, what is
queued and what was deferred. ROADMAP.md keeps the pass-level view and the
done tests; DECISIONS.md keeps the why. This file is the one place any agent
reads first to know where things stand, and the one file subagents are
expected to edit when they finish or defer something. Update it in the same
commit as the work. Plain ASCII except Spanish text.

## Current position (2026-09-05)

Pass 6, "Naturalness in prose" (ROADMAP). Morrowind dialogue is being
rewritten unit by unit against `scratch/20260904-prose-brief.md`. The
Morrowind dialogue is done (runs 1-25; ROADMAP item ticked). Next is
Tribunal: `tr-quest` 1..48 and `tr-topic` 1..48 are done (runs 26-29); left are
`tr-greeting` 1..7 and `tr-journal` 1..13 in one run (`tr-voice` is optional).

The loop for one run (about 50 units, 55 minutes, one 5-hour window holds
at most two):

    sh scripts/pass6/make_units.sh tr-greeting 1 7 2  # re-extract fresh units, dedupe twins, print the chunk list
    sh scripts/pass6/make_units.sh tr-journal 1 13 2  # second family of the same run
    # Workflow translate-batches with args {chunks:[...], brief:"scratch/20260904-prose-brief.md", what:"...", writer:"opus"}
    # disputes: the "type":"result" lines of the workflow journal; dump them to tmp/runNN-disputes.json
    # an Opus review agent decides each dispute, patches the verified files, appends "## Run NN" to scratch/20260904-prose-disputes.md
    # dry-run every chunk; apply; --force only for the records the reviewer listed (accidental links)
    # sweeps the reviewer recommends, glossary rows, prose-ok rows, spell-allow rows
    sh scripts/pass6/checks.sh                            # lint 0, typecheck 0, build, spell 0, variety 0
    # DECISIONS entry for anything reaching more than one record; update this file; commit "fix(prose): ... (pass 6 run NN)"

If a workflow dies with "You've hit your session limit", resume it with the
same script path, run id and args after the reset: finished chunks replay
from cache. Verified files written before the failure are complete and
usable; only their dispute report is lost, so scan their "note" fields.

## Run log

| run | scope | units | accepted | corrected | disputed | commit |
|---|---|---|---|---|---|---|
| infra-2 | structured term store: scoped JSON authority, lookup, exact exceptions, audited migration and safe name fixes; no translation edits | | | | | (this commit) |
| infra-1 | structured term store: field provenance and scoped identity | | | | | e1093d1b |
| 1 | main quest mw-mq-01..14 | 14 | | | | beb71769 |
| 2 | main quest mw-mq-15..28 | 14 | | | | 973ec294 |
| 3 | main quest mw-mq-29..42 (first Opus writer) | 14 | | | | a8ecb80a |
| 4 | main quest mw-mq-43..56 | 14 | | | | 0b49768d |
| 5 | main quest mw-mq-57..70 | 14 | | | | cb612efa |
| 6 | main quest mw-mq-71..74, journal 01..07 | 11 | | | | 89675549 |
| 7 | side quests mw-quest-001..014 | 14 | | | | b10f264c |
| 8 | side quests mw-quest-015..028 | 14 | | | | 9bb5bbbf |
| 9 | side quests mw-quest-029..042 | 14 | 448 | 18 | 9 | 46315575 |
| 10 | side quests mw-quest-043..056 | 14 | 384 | 13 | 8 | bb284e38 |
| 11 | side quests mw-quest-057..070 | 14 | 407 | 24 | 14 | f680c8a6 |
| 12 | side quests mw-quest-071..084 | 14 | 442 | 30 | 6 | 9cf91748 |
| 13 | side quests mw-quest-085..098 | 14 | 439 | 22 | 18 | 008848ab |
| 23a | generic topics mw-topic-176..200 | 25 | 750 | 60 | 22 | 8758dc07 |
| 23b | generic topics mw-topic-201..225 | 25 | 806 | 62 | 16 | efdc4687 |
| 24 | generic topics mw-topic-226..255 | 30 | 821 | 61 | 15 | 86bc334a |
| 25 | persuasion mw-persuasion-01..16 | 16 | 445 | 11 | 3 | 2667fadc |
| 26 | Tribunal quests tr-quest-01..24 | 24 | 624 | 47 | 19 | ff27c3e7 |
| 27 | Tribunal quests tr-quest-25..48 | 24 | 539 | 29 | 15 | 1eab773b |
| 28 | Tribunal topics tr-topic-01..24 | 24 | 677 | 48 | 24 | 19883e51 |
| 29 | Tribunal topics tr-topic-25..48 | 24 | 687 | 47 | 23 | (next commit fills) |
| 14 | side quests mw-quest-099..112 | 14 | 383 | 41 | 6 | 687c710e |
| 15 | side quests mw-quest-113..126 | 14 | 405 | 34 | 15 | 0c1fdc24 |
| 16 | side quests mw-quest-127..142 | 16 | 455 | 29 | 11 | de061fa9 |
| 17 | side-quest journals mw-quest-journal-01..41 | 41 | 1242 | 119 | 34 | 04134b81 |
| 18 | greetings mw-greeting-01..54 | 54 | 1357 | 98 | 49 | c4ba7e6e |
| 19 | generic topics mw-topic-001..050 | 49 | 1394 | 119 | 40 | abdb4894 |
| 20 | generic topics mw-topic-051..100 | 50 | 1519 | 137 | 50 | d653ec68 |
| 21 | generic topics mw-topic-101..150 | 50 | 1489 | 126 | 42 | c0127376 |
| 22 | generic topics mw-topic-151..175 (writer: Codex CLI, retired; verifier Opus) | 25 | 555 | 177 | 28 | ddebc3c6 |

Runs 1-8 predate the counts in the run headers; their details are in
`scratch/20260904-prose-disputes.md`. The unit partition is frozen in
`scratch/20260904-prose-plan.tsv` (written once by `just prose-report
--write-plan`); do not regenerate it mid-pass, unit membership would shift.

## Queue (in order)

0. Reconcile nine prose term findings in eight Bloodmoon journal copies
   (listed in the structured term-store plan's Follow Up). The infrastructure
   migration is complete and left translations unchanged; name divergences
   remain 0. Use `just term` for the settled choice and `just ctx` for each
   record before editing. Broader sense matching stays in TODO item 2.
1. Tribunal greetings and journals: `tr-greeting-01..07` and `tr-journal-01..13` (one run); then tick the ROADMAP Tribunal item.
4. Bloodmoon dialogue and journals (`bm-`).
5. Correccion Quests journals.
6. Books, one book per unit, Opus writer (see the book items below).
7. Voice lines, optional.

## Deferred items

Each has an owning DECISIONS entry; close it by doing the work, updating the
entry's status with a new entry (never edit an old one) and removing the row.

- Topic-collision triage (DECISIONS 64): `nix develop -c just
  topic-collisions` lists lines that hyperlink a common-word topic id. Policy:
  a proper name or item that is a Spanish word gets a qualified id ("ruinas
  de Vas" done; "tanto" the Akaviri dagger and "ceder" (English "yield", entry 68) are the next candidates), a verb or
  function-word topic takes a noun form when the English allows ("servir",
  "encanta"), content words that link their own concept are accepted in
  `topic-collisions-ok.tsv`. "Fondo" for Background is also a poor rendering
  and should become "Antecedentes" or similar in the same triage. About 175
  topics to look at; an Opus agent pass.
- "mujer sabia" casing (DECISIONS 63): follow the English's own case; the
  corpus has 91 lowercase to 41 capitalized to reconcile.
- "killing" versus "asesinato" in the law and honor lines (run 21): the
  seven Redoran/Hlaalu/Temple lines now say "asesinato vil" for "foul
  murder" but still render "killing" as "asesinato"; "homicidio" or "matar"
  is the distinction the English draws. Revisit when `mw-topic-151..255`
  reaches the murder topics, or as a small sweep.
- Cell casing "Vivec, Oficinas del Canónigo" versus "Oficinas del canónigo"
  in prose (run 21 note): pending the casing pass.
- Books: the two heartwight books (DECISIONS 66, prose-ok rows), the
  Helseth dinner address, "glorifica" versus "honra", epithets, month
  names, truncated books (earlier book-pass notes in
  `scratch/20260904-book-disputes.md` and `scratch/20260904-book-oneoffs.md`).
- Voice units: optional, not planned.

## Open owner calls

- Should `scripts/protect.py` skip topics whose Dialogue record is DELETED
  ("saber", "Nords")? Recommendation: yes; nine of run 29's eleven forced
  records were forced only by dead topics, and every future "hazme saber"
  pays the same toll (DECISIONS 78(1)). Rejected: forcing each unit by
  hand, which hides the real speaker-test drops among the noise.


- Topic id "vampiro de ceniza" is singular; the English prose is always
  plural, and the English id "ash vampire" links inside "ash vampires",
  which Spanish cannot do. Recommendation: rename the id to "vampiros de
  ceniza" with scripts/rename_topic.py and let the ~12 invariable plurals
  ("los vampiro de ceniza") read naturally; the singular mentions (Dagoth
  Uthol "el Vampiro de Ceniza", the creature descriptions) would then stop
  linking unless reworded. Rejected: keeping the singular id and the
  determiner-only plural, the holding position of DECISIONS 73(4).

## Conventions worth remembering

- Sweeps keyed on an English word must check the speaker and the English of
  every hit (DECISIONS 55, the honey lesson). Replacing "el X" inside "del X"
  needs a word-boundary aware pattern (the "dla señora" slip of run 21).
- `--force` on a batch apply is only for links the reviewer listed as
  accidental (DECISIONS 54, 67); a topical link is never forced away.
- Twins: identical English and filters get identical Spanish; a single
  out-of-batch twin is swept to the faithful reading rather than matched.
- Two processes never write `src/` at once: a review agent patches only
  `tmp/batches/*.verified.json`; sweeps and renames wait for the workflow.
- Subagents never edit ROADMAP.md, DECISIONS.md, GUIDELINES.md, README.md
  or justfile, never `git add` or commit, never run `just lint` or `just
  align` while the orchestrator might. They may and should edit this file.
