# linkmap: the hyperlink manifest

`linkmap/` declares, line by line, which topic hyperlinks the Spanish dialogue
is meant to make, and checks the tree against that declaration.

**Status: live and the link gate** (TOOLING 301, 323). `scripts/pass6/checks.py`
runs `linkmap` (`check`) and `linkmap-learnable` (`learnable`), and both
must pass. The pre-commit hook runs them whenever a Dialogue file, a Script
file, `topics.tsv` or `linkmap/` is staged. `topic-graph` is no longer in
the check set (TOOLING 323); `just topic-graph` still runs as a diagnostic.
Its two keep files stay until the owner approves their deletion (the
integration plan is at the end). `scripts/batch.py` shows each spoken
line's rows in an extracted batch and holds `apply` to them (TOOLING 325). The keep files are frozen
(TOOLING 321): a new exception, of any kind, goes only into
`linkmap/links.tsv`, never into `topic-graph-keep.tsv` or
`topic-collisions-ok.tsv`.

## Maintaining links.tsv when you change dialogue

Paste this into any prompt for an agent that edits dialogue or renames a
topic:

> A batch written with `just batch-apply` keeps links.tsv itself (TOOLING 325): declare new links in the item's `links_new`, never by hand. After editing dialogue any other way, run `python3 linkmap/linkmap.py check` (after `just align`) and resolve every line it prints by editing `linkmap/links.tsv` by hand; never reseed. `undeclared`/`new-accident`: add a `link` row (kind, id, empty dialogue, Spanish topic, empty word, note) if the link is meant, or an `accident` row naming the word if not; a `link` row the English line does not make needs a note. `unreachable`: reword so the topic still links, or, if the English link is an accident or cannot be carried, replace the `link` row with an `en-accident`/`en-drop` row (English topic, note required). `stale`: delete the row. `not-carried`: carry the English link or add an `en-*` row with a note. `scripts/rename_topic.py` rewrites the renamed topic in links.tsv itself (the `topic` of `link`/`accident` rows, the `dialogue` of every row); then run `check` and delete any `accident` row it reports stale. Then `python3 linkmap/linkmap.py learnable` must report 0 lost, 0 unpaired, 0 dead-addtopic, and `python3 scripts/keep_freeze.py` 0 added and 0 uncarried (an `uncarried` keep row lost its links.tsv row: delete the keep row too; never add one).

Files:

| path | what |
|---|---|
| `linkmap/linkmap.py` | the commands: `seed`, `check`, `learnable` |
| `linkmap/links.tsv` | the manifest (sidecar data, never under `src/`) |
| `linkmap/tests/test_linkmap.py` | behavioral fixture tests, also collected by `tests/test_linkmap_suite.py` |
| `linkmap/tests/test_batch_links.py` | the batch round trip against the manifest (`scripts/batch.py` extract and apply) and the `links` section of `scripts/ctx.py`, collected the same way |
| `linkmap/TOOLING-draft.md`, `linkmap/DECISIONS-draft.md` | the entries 301 and 300 for the orchestrator to append |
| `linkmap/ORCHESTRATOR-todo.md` | the justfile recipe and root README paragraph to add |

## Why

`topic_graph.py` treats the English as the oracle. It reports a `missing` row
when the English links a topic and the Spanish does not, and a `stray` row
for the reverse. The accepted exceptions live in `topic-graph-keep.tsv` and
`topic-collisions-ok.tsv`, keyed by (topic, id). Three things slip through
that design:

- A keep row does not say which word makes the link. When a rewrite swaps
  one accident for another ("vas a" becomes "vasija"), the row still
  excuses it.
- Prefix links on the Spanish side are never reported (`whole_word_only`,
  TOOLING 142), so about 520 accidental links such as `guar` in "guarda",
  `lanza` in "lanzado" and `Mara` in "maravilla" are recorded nowhere.
- Every exception is per line. A topic whose every English link is excused
  line by line can become unlearnable in Spanish without any row saying so.
  The first `learnable` run found three such topics (see Measurements).

The manifest records every link of every linking line, marked as intended
or accidental. The check then proves that the declaration and the tree
agree.

## Data format: `links.tsv`

The format is TSV, the same as every other exception file in the tree
(`scripts/keeps.py`): `#` comment lines, one required header line, tab
separated, keys compared case-folded, a duplicate key is an error. TSV was
chosen over JSON for four reasons:

- One row per declared link gives line-oriented diffs, so a reviewer sees
  exactly which link a commit declared, dropped or reclassified.
- `rg <info id> linkmap/links.tsv` answers "what does this line link" with
  no tooling.
- Several agents write batches at once. Sorted rows keep merge conflicts to
  the rows two branches both touched.
- The notes are prose. TSV needs no quoting for them. JSON would escape
  every quote in the thousands of notes carried over from the keep files.

The format differs from `keeps.py` in one way: empty fields are allowed
(`dialogue`, `word` and `note` are often empty). For that reason
`linkmap.py` has its own small reader with the same conventions.

Columns:

    kind  id  dialogue  topic  word  note

| column | meaning |
|---|---|
| `kind` | `link`, `accident`, `en-accident` or `en-drop` |
| `id` | the DialogueInfo id. `*` is allowed only on `en-*` rows and covers every line |
| `dialogue` | the line's own topic (Greeting 1, a Topic id...). Filled only for an INFO id Bethesda reused in two topics, the README `topic` column case; empty otherwise |
| `topic` | a Spanish topic id for `link` and `accident`, an English topic id for `en-*` |
| `word` | `accident` only: the lowercased word the engine's match sits in, run on to the end of the word (`vas`, `guarda`, `lanzado`) |
| `note` | free prose; optional except where a problem class below requires it |

The four kinds:

- **link**: the Spanish line links `topic` on purpose. The key is
  (id, dialogue, topic), with no word, so any rewording that still links
  the topic satisfies it and a rewrite causes no churn.
- **accident**: the Spanish line links `topic` by accident, through `word`.
  The key is (id, dialogue, topic, word). If the same topic starts linking
  through a different word, that is a new finding.
- **en-accident**: the English line links an English topic by accident
  (Talk, need, "the political arena"). The Spanish need not carry it.
- **en-drop**: the English line links an English topic on purpose, and the
  Spanish cannot carry it (gender, number, a topic-level rename). A note is
  required, and the row is also the evidence the `learnable` report weighs.

An English link the Spanish carries needs no row, because the English side
is computed from the English text. So is the English side of a `link` row.

Example rows from the seeded file (notes shortened):

    link	1097812618316427799		castigo		
    link	13364293292570532351		alcohol		same as its twin 1670730994261325637: alcohol keeps (same concept, the fort's drink ban) ...
    link	107193086989225800	Requisitos	armas contundentes		
    accident	2620213349353829635		lanza	lanzado	
    accident	203696161201923794		guar	guarda	
    accident	107193086989225800	Requisitos	atletismo	atletismo	keeps: the rows are the union for the reused id 107193086989225800 ...
    en-accident	1652913482890628649		Advancement		keeps: English accident, "advancement" as the progress of the art of magic ...
    en-drop	1148827446682525834		found dead		keeps: inflection, feminine. The Spanish topic id is "encontrada muerta" ...
    en-drop	*		author		keeps: the Spanish id is "un autor", not "autor", because "autor" prefixed 65 lines ...

The file is sorted by kind, then topic, word, id and dialogue, so all the
accidents of one topic sit together (all `guar` rows, all `lanza` rows).

### Special lines

- **Speaker-sex copies** (DECISIONS 274, TOOLING 276). A Female copy that
  `aligned.tsv` pairs as `sex-copy` shares its Male sibling's rows: a line
  sees its own rows plus its sibling's. `seed` writes no row for a copy that
  duplicates its sibling's row. If the copy is rewritten so that it loses a
  link the sibling declares, the copy is reported `unreachable`. A row used
  by either line is not stale. An info aligned by id rather than as a copy
  needs its own rows, as in `topic_graph.py`.
- **Reused INFO ids**. An id that sits under two topics in the Spanish tree
  gets `dialogue` filled on every row `seed` writes for it. A row with an
  empty `dialogue` applies to every line with that id.
- **Plugin copies**. The same record in several plugin files (Morrowind,
  Tribunal, Bloodmoon) is one key. Each copy is checked, and identical
  findings are printed once.
- **Voice lines and books** are never walked (TOOLING 238, `protect.links_text`).
  Only Topic, Greeting and Persuasion lines are
  (`topic_collisions.LINE_TYPES`).

## Commands

The script needs no nix environment. Run it from the repo root after
`just align` has written `tmp/aligned.tsv` and `tmp/en/*.json`:

    python3 linkmap/linkmap.py seed        # write linkmap/links.tsv
    python3 linkmap/linkmap.py check       # 0 problems or exit 1
    python3 linkmap/linkmap.py learnable   # per-topic learnability, exit 1 on a loss

Options, all defaulting to the repository's own inputs: `--map`,
`--aligned`, `--src` (default `src/*/`), `--en` (the three master dumps),
`--out`, and for `seed` only, `--ok` and `--keep`. The topic pairing is the
committed `topics.tsv`, read as `topic_graph.py` reads it. Warm runtimes:
`seed` about 4.7 s, `check` about 4.4 s, `learnable` about 10 s. `learnable`
parses the English masters a second time to reach every English line and
script.

Tests: `python3 -m unittest discover -s linkmap/tests`. The
repo's own `python3 -m unittest discover -s tests` collects them too,
through the `load_tests` hook in `tests/test_linkmap_suite.py`, so the
pre-commit hook runs them whenever `scripts/`, `tests/` or
`linkmap/*.py` is staged.

### seed

`seed` writes the manifest from the current tree, the way `topics.py seed`
writes the registry. For every spoken line, and for every Spanish link it
makes:

1. If the existing manifest already classifies the link, that
   classification is kept: a `link` row for the topic, or `accident` rows
   for the topic.
2. Otherwise the link is `link` when the aligned English line links a
   paired English topic, as a whole word or as a prefix. "overdue payments"
   links "overdue payment", so "pago atrasado" is intended. The link is
   also `link` when its `topic-collisions-ok.tsv` row says "same concept"
   (640 of the 692 rows: the owner accepted the stray because it names the
   line's own subject). The row carries that note.
3. Anything else becomes `accident` rows, one per word, carrying the
   `topic-collisions-ok.tsv` note when one exists.

For every English whole-word link that no `link` row carries, `seed` keeps
the existing `en-*` row. Failing that it writes one from the
`topic-graph-keep.tsv` row: `en-accident` when the note says "accident",
`en-drop` otherwise. A `*` keep rule becomes one `*` row. With neither, it
writes an `en-drop` with an empty note, which `check` then reports as
`unnoted`.

Notes already written are always kept, whatever else changes. Reseeding a
current file is a byte-identical no-op. Reseeding after edits to `src/`
accepts the new state: rows for vanished links are dropped and new links
are classified. So review the diff of a reseed the way you would review a
keep-file edit. It is a bless command, not a check.

Summary on stderr:

    linkmap seed: L lines with links (C plugin copies, U copies without English); N link (n noted), N accident (n noted), N en-accident (n noted), N en-drop (n noted); O/O topic-collisions-ok rows and K/K topic-graph-keep rows mapped; M notes kept -> <map>

### check

`check` imports `topic_graph.py` and uses its machinery unchanged:
`scan_english`, `scan_spanish`, `Side.link_sets` (the keyword walk with
speaker compatibility), `read_english_text`, `unescape`, and
`topic_collisions.english_ids` with the registry. For the words and the
diagnosis it uses `protect.trie_matches` and `protect.resolve_overlaps`
directly. For each spoken Spanish line it computes the links (self-echo
removed), looks up the line's rows (its own plus a sex-copy sibling's), and
reports these classes, one line each on stdout:

| class | rule | when |
|---|---|---|
| `unreachable` | 1 | a `link` row's topic does not link in the line |
| `undeclared` | 2 | a link with no `link` row and no `accident` row for its topic |
| `new-accident` | 3 | an accidental link through a word no row names, while the topic has accident rows for other words |
| `stale` | 4 | a row nothing used: its line is gone, its accident word no longer occurs, its English link is gone or is now carried, or it is an `accident` row for a topic also declared `link` |
| `not-carried` | 5 | the English links a topic as a whole word, no `link` row declares a paired Spanish topic, and there is no `en-accident`/`en-drop` row |
| `unnoted` | 5 | an `en-*` row with an empty note, or a `link` row whose topic the English line does not link, with an empty note |

Rule 5 holds even when the Spanish happens to link the paired topic. A
translator cannot keep a quest link as an "accident", and cannot drop it by
not declaring it. The two `unnoted` cases close the matching loophole: an
English link can only go uncarried with a written reason, and a Spanish
link the English lacks can only be called intentional with a written
reason.

Exact message formats (`<where>` is the id, or `id@dialogue` for a reused
id):

    linkmap: unreachable <where> <topic_es> -- not a live Spanish topic id
    linkmap: unreachable <where> <topic_es> -- the line is a response of this topic (self-echo)
    linkmap: unreachable <where> <topic_es> -- the keyword walk does not find it in the text
    linkmap: unreachable <where> <topic_es> -- overshadowed by the longer topic "<topic_es>"
    linkmap: unreachable <where> <topic_es> -- the speaker has no response on this topic
    linkmap: undeclared <where> <topic_es> "<word>" -- declare it as a link or an accident
    linkmap: new-accident <where> <topic_es> "<word>" -- accepted words: "<word>", ...
    linkmap: not-carried <where> <topic_en> -- English link; Spanish <topic_es; ...>: the Spanish does not link it
    linkmap: not-carried <where> <topic_en> -- English link; Spanish <topic_es; ...>: the Spanish links it but declares it an accident
    linkmap: unnoted <where> <topic_es> -- an intentional link the English line does not make needs a note
    linkmap: unnoted <where> <topic_en> -- an en-accident row needs a note
    linkmap: unnoted <where> <topic_en> -- an en-drop row needs a note
    linkmap: stale links.tsv:<line> <kind> <where> <topic>[ "<word>"][ -- <note>]

Summary on stderr, so a JSON stdout stays possible later:

    linkmap: N unreachable, N undeclared, N new-accident, N not-carried, N unnoted, N stale (R rows) -> tmp/linkmap/check.tsv

The report `tmp/linkmap/check.tsv` has the columns `problem, id, dialogue,
topic, word, detail, speaker, en, es`, with `en` and `es` escaped like
`aligned.tsv`. For a stale row, `detail` holds the file line, kind and
note. Exit 1 on any problem, 0 otherwise. A malformed manifest raises
before the walk (a wrong field count, an unknown kind, a word on a
non-accident row or none on an accident, a misplaced `*`, a duplicate key).

### learnable

`learnable` checks the owner's concern directly: that the Spanish game
still teaches every topic the English game teaches.

It looks at every English topic the English makes learnable. A topic is
learnable when either of these holds:

- An English spoken line (Topic, Greeting or Persuasion, any English line,
  aligned or not) links it for its own speaker. This is
  `addTopicsFromText` after `updateActorKnownTopics`
  (`references/openmw` f4bec41444214a7903bebd178389ca22ca13f646,
  `apps/openmw/mwdialogue/dialoguemanagerimp.cpp:117-126` and `:344-374`).
  The response texts go through it at `:190` (greeting), `:330` (topic),
  `:479` (choice) and `:608` (service refusal).
- An `AddTopic` names it, in a Script record or a live info's result script
  (`apps/openmw/mwscript/dialogueextensions.cpp:118-134`; `addTopic` just
  inserts into the known topics, `dialoguemanagerimp.cpp:84-87`). An
  `AddTopic` naming an id with no Dialogue record is reported and skipped
  (`dialogueextensions.cpp:126-131`).

For each such topic it asks whether one of its Spanish partners is
learnable by the same two paths in the Spanish game. The scripts are those
of the built game: the Spanish record where the plugin carries one,
otherwise the English master's record the plugin leaves live. An info under
a topic the plugin deletes is dead. So an English script or info whose
`AddTopic` still names a renamed English id counts for nothing, and is
reported.

Statuses (report `tmp/linkmap/learnable.tsv`, columns `status, topic_en,
topic_es, en_lines, en_addtopic, es_lines, es_declared, es_addtopic`):

| status | meaning | fails |
|---|---|---|
| `ok` | a Spanish partner is learnable through a declared `link` or an AddTopic | no |
| `accident-only` | the Spanish partner is learnable only through lines no `link` row declares | no (warning) |
| `unpaired` | the English topic has no live Spanish partner | yes |
| `lost` | the Spanish partners exist but nothing teaches them | yes |
| `dead-addtopic` | a live AddTopic in the Spanish game names no live Spanish topic (`topic_en` is the argument, `topic_es` the source record) | yes |

Message formats (stdout, one per non-ok row):

    linkmap-learnable: <status> <topic_en> -> <topic_es; ...> (English: N lines, M AddTopic; Spanish: N lines, D declared, M AddTopic)
    linkmap-learnable: dead-addtopic "<argument>" in <DialogueInfo <id> (<topic>) | English DialogueInfo ... | Script <id> | English Script <id>> -- no live Spanish topic has this id

Summary on stderr:

    linkmap-learnable: N ok, N accident-only, N unpaired, N lost, N dead-addtopic (T English-learnable topics) -> tmp/linkmap/learnable.tsv

## The engine model and its limits

The model is `topic_graph.py`'s, imported, not copied:

- The keyword walk. A candidate starts at the text start or after one of
  `\n \r space tab ' " ( [`. Nothing is required after it, so prefixes link.
  Overlapping candidates go to the globally longest match (TOOLING 142;
  `keywordsearch.cpp:39-99`).
- Speaker compatibility. A topic links only for a speaker who has a
  response on it (`mActorKnownTopics`, `dialoguemanagerimp.cpp:123` and
  `:344-374`; DECISIONS 206). This is checked field by field over speaker
  id, race, class, faction and sex, cell-blind (`cells=False`), as in
  `topic_graph.py`.
- Self-echo. A Topic response naming its own topic teaches nothing new.

What this proves is "can link", not "will link". `Filter::search` also
tests disposition, journal indexes, globals, local variables, PC rank and
faction standing, items, dead counts, the cell and more. None of these
can be decided statically. A `link` row that passes may still never show
if the only speakers who can say the line never answer the topic under the
same journal state. The reverse also holds: speaker compatibility is an
over-approximation, so a line reported `unreachable` for "no response on
this topic" really cannot link. The cell is ignored because both languages
are tested with the Spanish line's filters and cell names are translated.
TOOLING 231 keeps the cell-aware version in `topic_collisions.py`. The
`Barracones` rows are cases where only a cell filter blocks a link that
the model calls possible.

`learnable` has the same bound, and more. It proves that some line or
script can teach the topic. It does not prove that the player will meet
that line before needing the topic. It does not model topics learned
through Lua `addTopic`, through topics the player starts with, or through
English lines the plugin leaves untranslated (the `coverage` gate keeps
those at 0).

## Measurements (2026-09-24, working tree at c346d0a4 plus in-flight book edits)

After the first `seed` on the current tree:

- **Lines carrying links:** 13431 line keys (13433 plugin copies). One has
  no aligned English: 1287921638283156835, in the Spanish-only
  `Tumbas de Skaalara`.
- **Rows:** 32716 in total.
  - 30740 `link` rows (641 with a note)
  - 570 `accident` rows (52 with a note): 517 prefix accidents and 53
    whole-word ones
  - 1322 `en-accident` rows
  - 84 `en-drop` rows, including the 5 `*` rules (duty, faith, to serve,
    plan, author)
  - 321 rows carry `dialogue`, across 63 reused INFO ids
  - The file is 1.9 MB.
- **Keep-file mapping:** all 692 `topic-collisions-ok.tsv` rows map to
  manifest rows. 52 become `accident` rows. 640 are "same concept" rows and
  become `link` rows with the note. All 1404 `topic-graph-keep.tsv` rows
  map to `en-*` rows (1320 notes say "accident"). The 518 `accident` rows
  with no note are links no keep file ever recorded. The top ones are
  `lanza` 106, `guar` 97, `Mara` 75, `fuerza` 47, `encantar` 23,
  `mercader` 19 and `enfermedad` 18.
- **`check`** on the seeded tree: 0 unreachable, 0 undeclared, 0
  new-accident, 0 not-carried, 0 unnoted, 0 stale. `topic-graph` on the
  same tree: 0 missing, 0 stray, 0 stale (2215 kept).
- **`learnable`**: 2032 English-learnable topics. 2029 are `ok`, 0
  `accident-only` and 0 `unpaired`. Four problems, all real:

      linkmap-learnable: lost centurion spider -> centuriones araña (English: 2 lines, 0 AddTopic; Spanish: 0 lines, 0 declared, 0 AddTopic)
      linkmap-learnable: lost faith -> fe verdadera (English: 87 lines, 0 AddTopic; Spanish: 0 lines, 0 declared, 0 AddTopic)
      linkmap-learnable: lost found dead -> encontrada muerta (English: 11 lines, 0 AddTopic; Spanish: 0 lines, 0 declared, 0 AddTopic)
      linkmap-learnable: dead-addtopic "locked door" in DialogueInfo 259416102111428375 (escritor anónimo) -- no live Spanish topic has this id

  Each lost topic is excused line by line in `topic-graph-keep.tsv`
  (inflection rows and the `faith` `*` rule), which is why `topic-graph`
  cannot see the loss. `fe verdadera` is spoken only in an Idle bark
  (Voice, which never links, TOOLING 238) and in its own response
  (self-echo), so the claim in DECISIONS 206 that the topic stays
  learnable no longer holds. The `locked door` topic is `puerta cerrada`
  in Spanish. It is still learnable through 8 lines, but the Trels Varis
  info's `AddTopic` grant is broken. English has 188 topics granted by
  AddTopic and the Spanish has 187; this is the one missing.

**After the fixes of DECISIONS 300** (same day, after books runs B10 and
B11): the drift check on the B10/B11 tree reported 0 problems, so no row
changed for drift. The four learnable findings were fixed. Two topics were
renamed (`centuriones araña` -> `centurión araña`, `encontrada muerta` ->
`encontrado muerto`), nine lines were reworded, and the `AddTopic` literal
was corrected. `links.tsv` gained 14 `link` rows and lost 11 `en-drop`
rows, for 32719 rows. `check` reports 0 problems. `learnable` reports
2032 ok and 0 of every problem class.

## Integration plan

Steps 1 (TOOLING 301), 2 (TOOLING 321), 3 (TOOLING 323) and 5 (TOOLING
320) of "the keep files retire" below are done, and the `topic_collisions.py`
part of step 4 (TOOLING 322). The batch-extract and batch-apply work is done
too (TOOLING 325). What is left is the deletion of the keep files, which
waits on the owner.

**batch-extract** (done, TOOLING 325). The text of a spoken line (Topic,
Greeting, Persuasion; `linkmap.is_spoken`) gains a `links` object built
from the manifest rows for (id, meta.topic), sibling rows included
(`Spoken.rows`, which is `Manifest.for_line`):

    "links": {"link": ["contrabando"], "accident": [["guar", "guarda"]],
              "en": [["smuggling", "en-drop", "<note>"]]}

Its `protect` list keeps only the cell names, so `links.link` is the one
list of topics that must still link, with any wording. A journal entry
body, which the manifest does not cover, keeps its topic ids in `protect`
and the old whole-word check. `just ctx` prints the same `links` and the
same `protect` for one line (`protect.Vocabulary.guarded` holds the
`protect` rule for both). The writer's rules are in
`scratch/20261016-links-brief-paragraph.md`: an accident may disappear
freely, and a new link is declared in the item (`links_new`), never
silently added.

**batch-apply** (done, TOOLING 325). `linkmap.check_rewrites` judges the
whole batch at once. It walks every line that shares a row with a
rewritten one (plugin copies, the speaker-sex sibling or copy, the other
topic of a reused id) with the batch's text in place, against the rows
after the batch, through `check_views` itself (rules 1 to 4; rule 5 needs
the English masters and stays with `check`). The whole batch is refused
when:

- a `link` topic no longer links (rule 1, with the same reasons), or
- `es_new` links a topic through a word that is neither a `link` topic nor
  a declared accident word, unless the item's `links_new` declares it
  (rules 2 and 3), or
- a `links_new` row is not one the new text makes.

On success, `apply` rewrites the rows in the same run (`write_map`): it
adds the declared rows, drops accident rows no line uses any more, and
drops an en-* row of the line whose English topic a new `link` row now
carries (paired through `topics.tsv`). A frozen keep row that a dropped row
leaves uncarried is named in a warning, for deletion in the same commit.
`unprotect` (TOOLING 168) now means
"the item removes its own `link` row for this topic"; a row that belongs
to the speaker-sex sibling is refused. A stray-removal batch is an
ordinary item: an accident needs nothing, an intentional link needs
`unprotect`. What apply cannot see is rule 5: removing a link the English
makes, or carrying an English link through a topic `topics.tsv` does not
pair, is reported by `check` at commit.

**The keep files retire into the sidecar.** Steps:

1. Done: `linkmap` and `linkmap-learnable` in `scripts/pass6/checks.py`
   beside `topic-graph`, both required until step 3 retired `topic-graph`
   from the check set. They are skippable in `--staged`
   mode only when no Dialogue file, Script file, `topics.tsv`, `linkmap/`
   path, `scripts/`, `tests/` or `justfile` is staged.
2. Done (TOOLING 321): `topic-graph-keep.tsv` and
   `topic-collisions-ok.tsv` are frozen. New exceptions go only into
   `links.tsv`. A row of either file may be removed, never added: the
   `keep-freeze` check (`scripts/keep_freeze.py`) compares each file's keys
   with the file as it stood at the freeze commit and fails on any key the
   frozen file lacks. It is not a structural check, so it runs on every
   staged set, a commit that stages only a keep file included. Since
   TOOLING 324 it also fails on a keep row no manifest row carries
   (`N added, M uncarried`).
3. Done (TOOLING 323): `topic-graph` is retired as the gate. `check` is
   strictly stronger: `missing` is a subset of `not-carried` plus
   `unreachable`, and `stray` is a subset of `undeclared`, which also
   covers prefix links. Two tests hold the claim.
   `linkmap/tests/test_linkmap.py#TopicGraphSubsumedTest` runs both checks
   on one fixture: a dropped carried link and a whole-word stray fail both,
   and a prefix stray fails `check` alone.
   The `keep-freeze` check (`scripts/keep_freeze.py`, TOOLING 324) holds
   every keep row to a manifest row on every check run: each
   `topic-graph-keep.tsv` row needs an `en-*` row and each
   `topic-collisions-ok.tsv` row a `link` or `accident` row, with the same
   topic and id, or it fails as `uncarried`. On 2026-10-15 there were no
   gaps (1390 and 693 rows). `topic-graph` stays as a diagnostic
   (`just topic-graph`).
4. Delete the two keep files. The `scripts/keeps.py` table and README table
   rows go with them. Already done for this step (TOOLING 322):
   `topic_collisions.py` skips every match `links.tsv` declares (a `link`
   row for the topic, or an `accident` row through the same word, on the
   line or its speaker-sex sibling), beside the ok file. With the manifest
   the ok file skips nothing more: on the 2026-10-15 tree the report has
   241 hits with or without it (1728 with the ok file alone), all of them
   self-echo lines, which the manifest never declares. So deleting the ok
   file changes nothing in that report. `link-keep.tsv` (inverted marks) stays: it
   serves the optional `links` diagnostic, not the graph.
5. Done (TOOLING 320): `rename_topic.py` rewrites the `topic` column of
   `links.tsv` for the renamed id (Spanish rows) and leaves the `topic`
   of `en-*` rows alone. The `dialogue` column names a Spanish topic on
   every kind, so it follows the rename on every row.

## Open questions for the owner

1. Settled: the three lost topics and the dead AddTopic (DECISIONS 300).
2. Settled by step 5 (TOOLING 320): `rename_topic.py` rewrites
   `links.tsv`. It renames the `topic` of `link` and `accident` rows and
   the `dialogue` of every row, and leaves the English `topic` of `en-*`
   rows and every `word` alone. A rename that would give two rows one key
   stops before any file is written.
3. **Seed heuristics on prose notes.** "same concept" in an ok note makes
   the link intentional (640 rows). "accident" in a keep note makes
   `en-accident`, otherwise `en-drop` (the 5 `*` rules land in `en-drop`).
   Recommendation: accept both as the initial reading. The rows are now
   individually editable, and a reclassification is a one-field change.
4. **Should accident rows need a note?** 518 prefix accidents carry none.
   Recommendation: no. The word key already makes each one visible and
   reviewable, and DECISIONS 206 accepted the big ones (`guardia`, `salud`,
   `fuerza`...) at the topic level. Require a note only for whole-word
   accidents if the owner wants parity with `topic-collisions-ok.tsv`.
5. **English prefix links are never demanded** (rule 5 uses whole-word
   English links, TOOLING 142 policy). "overdue payments" therefore does not
   require "pago atrasado". The seed still classifies such a Spanish link as
   intentional when it exists. Recommendation: keep the policy. Demanding
   prefix links would bring back the "entrega"/"entregado" false demands.
6. **Plugin copies with different text** share one key and must both
   satisfy it. On today's tree only 2 ids have more than one linking copy.
   Recommendation: keep one key. A per-plugin key would double rows for no
   benefit.
