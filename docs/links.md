# linkmap: the hyperlink manifest

`linkmap/` declares, line by line, which topic hyperlinks the Spanish dialogue
is meant to make, and checks the tree against that declaration.

**Status: live and the link gate** (TOOL-0301). `tools/checks/runner.py`
runs `linkmap` (`check`) and `linkmap-learnable` (`learnable`), and both
must pass. `topic-graph` is no longer in the check set; `just topic-graph`
still runs as a diagnostic and reports raw differences from the English. `check` is strictly stronger: `missing`
is a subset of `not-carried` plus `unreachable`, and `stray` is a subset of
`undeclared`, which also covers prefix links
(`tests/test_linkmap.py#TopicGraphSubsumedTest`). Its two keep files were
deleted with the owner's yes (TOOL-0301), so `links.tsv` is the one list of
link exceptions, of any kind; `topic_collisions.py` skips every match it
declares. `link-keep.tsv` (inverted marks) serves only the optional `links`
diagnostic. `tools/edit/batch.py` shows each spoken line's rows
in an extracted batch and holds `apply` to them (TOOL-0325).

**Every topic links only by marker** (C7 of
`docs/plans/impl/261210-2200-core-markup-links.md`, DEC-0720). With
`tools/links/markup.py#TRANSLATION` on, each layer's build writes a `.mrk`
that keys every live topic of its game as `~id~`, so the engine's keyword
walk never meets a topic's plain name. A Spanish line links a topic only
where it writes a marker, `@form#`: the topic's id in any case, or a form
the layer's `layers/<layer>/tables/phrase-forms.tsv` maps to it (`.top`). A marker is
written on purpose, so no Spanish link is an accident, and the `accident`
kind is gone. `link-oracle` and `linkmap` load the same `.mrk` rows
(`tools/links/markup.py#keywords_for_dirs`), so they model the game the
engine plays.

## Maintaining links.tsv when you change dialogue

Paste this into any prompt for an agent that edits dialogue or renames a
topic:

> Every topic links only by marker, `@form#`: write one where the line links a topic, and nowhere else. A batch written with `just batch-apply` keeps links.tsv itself (TOOL-0325): declare new links in the item's `links_new`, never by hand; its `en` entries and a note on a kept link write en-* rows and notes the same way (TOOL-0653). After editing dialogue any other way, run `python3 -m tools.links.linkmap check` (after `just align`) and resolve every line it prints by editing `layers/core/links.tsv` by hand; never reseed. `undeclared`: a marker with no `link` row; add the row (kind, id, empty dialogue, Spanish topic, empty count, note) if the link is meant, or remove the marker if not; a `link` row the English line does not make needs a note. `unreachable`: mark the topic so the line still links it, or, if the English link is an accident or cannot be carried, replace the `link` row with an `en-accident`/`en-drop` row (English topic, note required). `miscounted`: the line marks a declared topic more or fewer times than the row's `count` (empty for one); mark it that often, or set the count. `stale`: delete the row. `not-carried`: carry the English link with a marker or add an `en-*` row with a note. A journal entry marks what its English entry links: a finding that names a journal takes a marker fixed, or a noted row of the entry (`link` with the entry's count, or `en-*`). A Topic response never marks its own topic. `tools/edit/rename_topic.py` rewrites the renamed topic in links.tsv itself (the `topic` of `link` rows, the `dialogue` of every row). Then `python3 -m tools.links.linkmap learnable` must report 0 lost, 0 unpaired, 0 dead-addtopic.

Files:

| path | what |
|---|---|
| `tools/links/linkmap.py` | the commands: `seed`, `check`, `learnable`, `prune`, `counts` |
| `layers/core/links.tsv` | the manifest (sidecar data, never under `layers/core/plugins/`) |
| `tests/test_linkmap.py` | behavioral fixture tests |
| `tests/test_batch_links.py` | the batch round trip against the manifest (`tools/edit/batch.py` extract and apply) and the `links` section of `tools/edit/ctx.py` |
| `docs/evidence/324/ORCHESTRATOR-todo.md` | the orchestrator's to-do for wiring linkmap in; all done, kept because TOOLING cites it |

## Why

`topic_graph.py` treats the English as the oracle. It reports a `missing` row
when the English links a topic and the Spanish does not, and a `stray` row
for the reverse. The accepted exceptions lived in two keep files,
`topic-graph-keep.tsv` and `topic-collisions-ok.tsv`, keyed by (topic, id)
(deleted, TOOL-0301). Three things slipped through that design:

- A keep row does not say which word makes the link. When a rewrite swaps
  one accident for another ("vas a" becomes "vasija"), the row still
  excuses it.
- Prefix links on the Spanish side are never reported (`whole_word_only`,
  TOOL-0142), so about 520 accidental links such as `guar` in "guarda",
  `lanza` in "lanzado" and `Mara` in "maravilla" are recorded nowhere.
- Every exception is per line. A topic whose every English link is excused
  line by line can become unlearnable in Spanish without any row saying so.
  The first `learnable` run found three such topics (see Measurements).

The manifest recorded every link of every linking line, marked as
intended or accidental. Since the switch to markers every Spanish link is
intended, so it records the links and the English links the Spanish does
not carry. The check proves that the declaration and the tree agree.

## Data format: `links.tsv`

The format is TSV, the same as every other exception file in the tree
(`tools/tree/keeps.py`): `#` comment lines, one required header line, tab
separated, keys compared as the engine folds an id
(`tools/tree/fold.py#engine_fold`, TOOL-0640), a duplicate key is an
error. TSV was
chosen over JSON for four reasons:

- One row per declared link gives line-oriented diffs, so a reviewer sees
  exactly which link a commit declared, dropped or reclassified.
- `rg <info id> layers/core/links.tsv` answers "what does this line link" with
  no tooling.
- Several agents write batches at once. Sorted rows keep merge conflicts to
  the rows two branches both touched.
- The notes are prose. TSV needs no quoting for them. JSON would escape
  every quote in the thousands of notes carried over from the keep files.

The format differs from `keeps.py` in one way: empty fields are allowed
(`dialogue`, `count` and `note` are often empty). For that reason
`linkmap.py` has its own small reader with the same conventions.

Columns:

    kind  id  dialogue  topic  count  note

| column | meaning |
|---|---|
| `kind` | `link`, `en-accident` or `en-drop` |
| `id` | the DialogueInfo id, a spoken line's or a journal entry's. `*` is allowed only on `en-*` rows and covers every spoken line |
| `dialogue` | the line's own topic (Greeting 1, a Topic id...). Filled only for an INFO id Bethesda reused in two topics, the reused-id case (DEC-0045); empty otherwise |
| `topic` | a Spanish topic id for `link`, an English topic id for `en-*` |
| `count` | on a `link` row, how many markers of `topic` the line holds (rule M): empty for one, else an integer of at least 2. Empty on every other kind. The column held the word of the removed `accident` kind until rule M |
| `note` | free prose; optional except where a problem class below requires it |

The three kinds:

- **link**: the Spanish line links `topic` on purpose, by a marker. The
  key is (id, dialogue, topic), with no word, so any rewording that still
  marks the topic as often as `count` says satisfies it and a rewrite
  causes no churn.
- **en-accident**: the English line links an English topic by accident
  (Talk, need, "the political arena"). The Spanish need not carry it.
- **en-drop**: the English line links an English topic on purpose, and the
  Spanish cannot carry it (gender, number, a topic-level rename). A note is
  required, and the row is also the evidence the `learnable` report weighs.

A mod layer's file (`layers/<mod layer>/links.tsv`) adds rows to its
parent's and holds one more kind, **drop**: the parent's `link` row of that
id and topic does not hold in the layer's build, because the mod's English
no longer makes the link, or a speaker or responder it changes stops it. A
note is required. A batch writes it when an
item unprotects a parent row with a note, and a drop row that names no
parent row is an error. Where the mod moves a text to another INFO id, the
parent's rows follow the text (tools/links/linkmap.py#text_moves,
#layer_rows); a drop row names the id the text has now. An own row of the
same key as a parent's row replaces it, which is how the layer gives a
parent's link its own note or restates an en-* row; an own row that only
repeats the parent's is stale (TOOL-0653).

A journal entry that a layer outside the chain also writes, as PfP writes
core's entries, shows that layer's copy in the game with it
(tools/links/linkmap.py#with_findings). Where the copies need different
rows, a row whose id reads `<layer>:<id>` (`pfp:1543270892559916734`)
covers that layer's copy alone: it replaces the plain row of its side,
dialogue and topic there (#Manifest.for_line), and no other game reads it.
It sits in the file of the layer whose topic it names, as DEC-0814 puts a
child's rows, and is stale when that game does not use it (TOOL-0881).

A row whose id reads `+<layer>:<id>` (`+pfp:7419199061459523762`) holds
for that line, spoken or journal, only in a game that loads `<layer>`
with the row's chain, whichever copy the game shows: there it replaces
the plain row of its side, dialogue and topic, and a copy row replaces
both. It holds what only that game needs, such as a link PfP's speakers
or text make live only with Tamriel Rebuilt loaded (owner, 2026-12-15),
in the file of the layer whose check walks that game, and is stale when
that game does not use it (TOOL-0885). A marker such a row declares
shows plain in the other games; none of them calls it dead
(#declared_elsewhere), and the `phrase-forms` gate takes the row. A
`drop` row so written hides the row of its side and topic in that game
alone, as when PfP's speakers turn off a TR link there (owner,
2026-12-15); it is stale where it hides none (TOOL-0886).

`check --layer <mod layer>` (TOOL-0652, tools/links/linkmap.py#mod_check)
walks every spoken line of the game with the plugin, the parent's lines
included, each with the English the English game with the mod gives its
INFO id. So the layer's file also holds the rows of a parent's line that
the mod changes: a link a new Spanish id makes in it, an English link a
new English topic makes, a link a responder the mod adds turns on, a
parent's link one it removes turns off (a `drop` row), an English fix the
Spanish does not follow. A line finds its English by the id align paired
it with, else its own id; a sex copy or a twin the mod splits takes its
male line's English and rows. A line that finds none stops the check. Only
the layer's own rows go stale; a parent's row the game leaves unused is the
parent's run's. A mod whose pin holds no Dialogue record is not walked. A
mod layer has no `seed`.

An English link the Spanish carries needs no row, because the English side
is computed from the English text. So is the English side of a `link` row.

Example rows from the seeded file (notes shortened):

    link	1097812618316427799		castigo		
    link	13364293292570532351		alcohol		same as its twin 1670730994261325637: alcohol keeps (same concept, the fort's drink ban) ...
    link	107193086989225800	Requisitos	armas contundentes		
    en-accident	1652913482890628649		Advancement		keeps: English accident, "advancement" as the progress of the art of magic ...
    en-drop	1148827446682525834		found dead		keeps: inflection, feminine. The Spanish topic id is "encontrada muerta" ...
    en-drop	*		author		keeps: the Spanish id is "un autor", not "autor", because "autor" prefixed 65 lines ...

The file is sorted by kind, then topic, id and dialogue, so all the rows
of one topic sit together (`tools/links/linkmap.py#sort_key`).

### Special lines

- **Speaker-sex copies** (DEC-0274, TOOL-0276). A Female copy that
  `aligned.tsv` pairs as `sex-copy` shares its Male sibling's rows: a line
  sees its own rows plus its sibling's, its own first. `seed` writes no row
  for a copy that duplicates its sibling's row, count included; a copy that
  marks the topic another number of times gets its own. If the copy is
  rewritten so that it loses a
  link the sibling declares, the copy is reported `unreachable`. A copy
  whose speaker answers no response of the topic is no fault while the
  other copy makes the link (`linkmap.py#check_views`). A row used by
  either line is not stale. An info aligned by id rather than as a copy
  needs its own rows, as in `topic_graph.py`.
- **Reused INFO ids**. An id that sits under two topics in the Spanish tree
  gets `dialogue` filled on every row `seed` writes for it. A row with an
  empty `dialogue` applies to every line with that id.
- **Plugin copies**. The same record in several plugin files (Morrowind,
  Tribunal, Bloodmoon) is one key. Each copy is checked, and identical
  findings are printed once.
- **Voice lines and books** are never walked (`protect.links_text`).
  Topic, Greeting and Persuasion lines are
  (`topic_collisions.LINE_TYPES`), and journal entries by their own rule.
- **Journal entries** (rule J, `tools/links/linkmap.py#check_journals`).
  The journal links any topic the player knows
  (`journalviewmodel.cpp`), so neither side has a speaker, and an entry
  marks what its English entry links (plan D6 of
  `docs/plans/impl/261210-2200-core-markup-links.md`). The English side
  is computed, so an entry needs a row only where it differs. Per Spanish
  topic, it holds at most as many markers as the English links that
  topic's English topics, prefix links included, since D2 marks such a
  word whole; more is `undeclared` until a `link` row, which owes a note,
  gives the entry's count. Per English topic linked as a whole word, it
  holds at least as many markers of its Spanish ids; fewer is
  `not-carried` until a noted `en-accident` or `en-drop` row of the entry
  excuses it. A `*` row never applies to an entry, and a row the entry
  does not need is stale. On a mod layer every entry of the game is
  judged against the English game with the mod, so a parent's entry
  whose English links a child's topic owes that marker (DEC-0814). The
  child's file then holds a noted `link` row for it, since that row is
  what lets the parent's `phrase-forms` gate accept a marker of a topic
  the parent lacks; a `link` row of a topic the entry marks is used, its
  count held. `seed` never writes an entry's rows and keeps those
  written. Most rows that came in with the rule carry PO1's verdicts on
  those entries (`3b113aae^:layers/<layer>/links-verdicts.tsv`); the rest
  were judged with it.

## Commands

The script needs no nix environment. Run it from the repo root after
`just align` has written `tmp/core/aligned.tsv` and `tmp/en/*.json`:

    python3 -m tools.links.linkmap seed        # write layers/core/links.tsv
    python3 -m tools.links.linkmap check       # 0 problems or exit 1
    python3 -m tools.links.linkmap learnable   # per-topic learnability, exit 1 on a loss

Options, all defaulting to the repository's own inputs: `--map`,
`--aligned`, `--src` (default `layers/core/plugins/*/`), `--en` (the three master dumps),
and `--out`. The topic pairing is the
committed `topics.tsv`, read as `topic_graph.py` reads it. Warm runtimes:
`seed` about 4.7 s, `check` about 4.4 s, `learnable` about 10 s. `learnable`
parses the English masters a second time to reach every English line and
script.

Tests: `python3 -m unittest discover -s tests`, which `just check` runs.

### seed

`seed` writes the manifest from the current tree, the way `topics.py seed`
writes the registry. For every spoken line, and for every Spanish link it
makes:

1. If the existing manifest already declares the link, its row and note
   are kept.
2. Otherwise it writes a `link` row: every Spanish link is a marker,
   written on purpose. A row the aligned English line does not make
   (whole word or prefix: "overdue payments" links "overdue payment") has
   no note yet, which `check` reports as `unnoted`.

For every English whole-word link that no `link` row carries, `seed` keeps
the existing `en-*` row, a `*` row included. Failing that it writes an
`en-drop` with an empty note, which `check` then reports as `unnoted`.

The first seed also read the two keep files: a "same concept" note in
`topic-collisions-ok.tsv` made a stray `link`, and a `topic-graph-keep.tsv`
note became an `en-accident` or `en-drop` row. Every such row is now in
`links.tsv`, so the files and those inputs were deleted (TOOL-0301);
reseeding the committed manifest without them is a byte-identical no-op.

Notes already written are always kept, whatever else changes. Reseeding a
current file is a byte-identical no-op. Reseeding after edits to `layers/core/plugins/`
accepts the new state: rows for vanished links are dropped and new links
are classified. So review the diff of a reseed the way you would review a
keep-file edit. It is a bless command, not a check.

Summary on stderr:

    linkmap seed: L lines with links (C plugin copies, U copies without English); N link (n noted), N en-accident (n noted), N en-drop (n noted); M notes kept -> <map>

### check

`check` imports `topic_graph.py` and uses its machinery unchanged:
`scan_english`, `scan_spanish`, `Side.link_sets` (the keyword walk with
speaker compatibility), `read_english_text`, `unescape`, and
`topic_collisions.english_ids` with the registry. For the words and the
diagnosis it uses `protect.trie_matches` and `protect.resolve_overlaps`
directly. The Spanish keyword walk reads the game's `.mrk` rows, so it
finds a topic only in a marker. For each spoken Spanish line it computes
the links (self-echo removed), looks up the line's rows (its own plus a
sex-copy sibling's), and reports these classes, one line each on stdout.
A journal entry takes the same classes under rule J (see "Journal entries"
under "Special lines"):

| class | rule | when |
|---|---|---|
| `unreachable` | 1 | a `link` row's topic does not link in the line, or no actor's records let it say the line and answer the topic together (`linkmap.py#Tree.reached`) |
| `undeclared` | 2 | a marker links a topic no `link` row declares, or a Topic response marks its own topic (plan D4), which no row can declare |
| `miscounted` | M | the line links a topic its `link` row declares for some speaker, but holds not as many markers of it as the row's `count` says |
| `stale` | 4 | a row nothing used: its line is gone, or its English link is gone or is now carried |
| `not-carried` | 5 | the English links a topic as a whole word, no `link` row declares a paired Spanish topic, and there is no `en-accident`/`en-drop` row |
| `unnoted` | 5 | an `en-*` row with an empty note, or a `link` row whose topic the English line does not link, with an empty note |
| `dead-marker` | 6 | a marker names a topic no speaker of its line may see link, in this game and in every game below that shows the same text (TOOL-0830) |

Rule 6 follows TOOL-0765: the layer that owns a line's text judges its
markers, in its own game and in every game below it that shows that text
(`tools/links/linkmap.py#marker_verdicts`, `#layer_findings`). A game
below records the markers it links in its `below.json`, by a hash of the
line's text and the marker's place (`#marker_key`), so a line a mod moves
or carries as a twin keeps its verdict. A marker naming no topic (a child
layer's, DEC-0814), one naming the line's own topic, one a `link` row
declares (rule 1 judges it) and one on a line no modelled actor says are
never dead. A dead marker shows as plain text: strip `@` and `#`, keeping
the prose.

Rule M holds how often a line links a topic. It counts the markers of
the text that name the topic in the game (`tools/links/linkmap.py#marker_counts`),
whoever says the line: markers never overlap, and a window links a topic
for its speaker or not at all, so in a line that links the topic every
marker of it links. It judges every live plugin copy by its own text,
with no `needless` or `unjudged` exemption, where some speaker of the
line may see the topic link (`Tree.links`), as `post-flip-links` counted
only displayed links. A line that holds no marker of the topic, or whose
speakers never see it link, is rule 1's. A speaker-sex copy or twin reads its own row
before its sibling's, so a copy that marks a topic another number of
times has its own row. The class is apart from `unreachable` because
`prune` and `layer_findings` read that one as a fault of its row, and a
miscounted line's row is right. It replaced `post-flip-links`, which
held the counts to the commit after C7: the count is now a decision
written on the row, not a history (TOOL-0833).

Rule 3, a new accidental word, went with the `accident` kind. Rule 5 holds
even when the Spanish happens to link the paired topic: a translator
cannot drop a quest link by not declaring it. The two `unnoted` cases close
the matching loophole: an English link can only go uncarried with a
written reason, and a Spanish link the English lacks can only be called
intentional with a written reason.

Exact message formats (`<where>` is the id, or `id@dialogue` for a reused
id):

    linkmap: unreachable <where> <topic_es> -- not a live Spanish topic id
    linkmap: unreachable <where> <topic_es> -- the line is a response of this topic (self-echo)
    linkmap: unreachable <where> <topic_es> -- a topic its game's .mrk names links only by its marker (DEC-0720): write @<topic_es># or a form phrase-forms.tsv maps to it
    linkmap: unreachable <where> <topic_es> -- the keyword walk does not find it in the text
    linkmap: unreachable <where> <topic_es> -- overshadowed by the longer topic "<topic_es>", which every NPC answers
    linkmap: unreachable <where> <topic_es> -- the speaker has no response on this topic
    linkmap: unreachable <where> <topic_es> -- no actor who says the line can give a response on this topic: a Local its script lacks, or a Not filter
    linkmap: undeclared <where> <topic_es> "<word>" -- a marker is an intentional link: declare it as a link row
    linkmap: undeclared <where> <topic_es> "<form>" -- a Topic response never marks its own topic (plan D4: the player just clicked it): strip the marker, keeping the word
    linkmap: undeclared <id> <topic_es> -- journal <journal>: N markers of it, C English links: mark what the English entry links (plan D6), or declare a noted link row with the entry's count
    linkmap: not-carried <id> <topic_en> -- journal <journal>: N whole-word English links of it, C markers of Spanish <topic_es; ...>: mark them, or excuse it with a noted en-drop or en-accident row
    linkmap: miscounted <where> <topic_es> -- N markers of it; the row link <where> <topic_es>[ xC] declares C: mark it that often, or give the row the line's count
    linkmap: not-carried <where> <topic_en> -- English link; Spanish <topic_es; ...>: the Spanish does not link it
    linkmap: not-carried <where> <topic_en> -- English link; Spanish <topic_es; ...>: the Spanish links it with no link row
    linkmap: unnoted <where> <topic_es> -- an intentional link the English line does not make needs a note
    linkmap: unnoted <where> <topic_en> -- an en-accident row needs a note
    linkmap: unnoted <where> <topic_en> -- an en-drop row needs a note
    linkmap: stale links.tsv:<line> <kind> <where> <topic>[ -- <note>]
    linkmap: dead-marker <where> <topic_es> "<form>" -- the marker at <offset> links in no game: no speaker of the line answers its topic

Summary on stderr, so a JSON stdout stays possible later:

    linkmap: N unreachable, N undeclared, N miscounted, N not-carried, N unnoted, N stale (R rows) -> tmp/core/linkmap/check.tsv
    linkmap-dead: N new, M gone (R dead-marker, W with-spoken rows) -> <path>

The summary leaves dead markers and `with-spoken` findings out: they
answer to the baseline alone (see below), and the report lists every one.

The report `tmp/core/linkmap/check.tsv` has the columns `problem, id, dialogue,
topic, word, detail, speaker, en, es`, with `en` and `es` escaped like
`aligned.tsv`. For a stale row, `detail` holds the file line, kind and
note. Exit 1 on any problem, 0 otherwise. A malformed manifest raises
before the walk (a wrong field count, an unknown kind, a count on a row
that is no `link` or that is no integer of at least 2, a misplaced `*`, a
duplicate key).

### counts

    python3 -m tools.links.linkmap counts [--layer L]

writes each miscounted line's marker count into the layer's own file
(`tools/links/linkmap.py#count_fixes`), the tree's markers taken as
right: the row's own line sets its count (a parent's row gets an own row
of its key), and a copy that then differs gets its own row. Lines of one
id that disagree are printed as clashes and left to a hand edit. It
served the migration from `post-flip-links`, while that check still held
the counts. After a batch, the item's `links_new` `count` declares a
count; `counts` is no answer to a batch's refusal.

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
  `:479` (choice) and `:608` (service refusal). The line counts only where
  some actor may pass it and one of the topic's responses together,
  placement and Locals included (`tools/links/topic_graph.py#Side.reaches`,
  TOOL-0831), as an owed link needs. A link under an `en-accident` row
  counts for nothing (`tools/links/linkmap.py#en_accident`, TOOL-0835):
  the English teaches the topic by accident, so the Spanish owes
  nothing. An `en-drop` link still counts.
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

Statuses (report `tmp/core/linkmap/learnable.tsv`, columns `status, topic_en,
topic_es, en_lines, en_addtopic, es_lines, es_declared, es_addtopic`):

| status | meaning | fails |
|---|---|---|
| `ok` | a Spanish partner is learnable through a declared `link` or an AddTopic | no |
| `unpaired` | the English topic has no live Spanish partner | yes |
| `lost` | the Spanish partners exist but nothing teaches them | yes |
| `dead-addtopic` | a live AddTopic in the Spanish game names no live Spanish topic (`topic_en` is the argument, `topic_es` the source record) | yes |

Message formats (stdout, one per non-ok row):

    linkmap-learnable: <status> <topic_en> -> <topic_es; ...> (English: N lines, M AddTopic; Spanish: N lines, D declared, M AddTopic)
    linkmap-learnable: dead-addtopic "<argument>" in <DialogueInfo <id> (<topic>) | English DialogueInfo ... | Script <id> | English Script <id>> -- no live Spanish topic has this id

Summary on stderr:

    linkmap-learnable: N ok, N unpaired, N lost, N dead-addtopic (T English-learnable topics) -> tmp/core/linkmap/learnable.tsv

The `accident-only` status, a partner learnable only through undeclared
lines, went with the `accident` kind: every Spanish link is now declared
or a finding.

### The dead-marker baseline

Dead markers (rule 6) came in with some still in the tree, so every
layer's `keep/links-baseline.tsv` holds them by identity: line, the
line's topic and the marker as written, and which of the line's markers
of that form it is (`tools/links/linkmap.py#dead_identity`). `check`
prints `linkmap-dead: N new, M gone` on every layer; the runner reads it
as `dead_new` and `dead_gone`, which a draft's ratchet and any other
layer's gate hold at 0. A new marker fails, and so does a repair until
`--baseline` records the run, so a repair cannot hide a loss in a count
(owner, 2026-12-11). A baseline left with no row is deleted.

The baseline also holds, as kind `with-spoken`, each spoken line's
finding in a mod layer's game with the layers it loads after
(`tools/links/linkmap.py#with_identity`): those came in with the walk
(TOOL-0884), and a new one fails as a new dead marker does. That walk
skips a `link` row whose line and topic no actor of the game can reach
together (`NO_REACH`): a line no actor can say there owes no link (owner,
2026-12-15, TOOL-0886). The layers' own games still judge the row. A
marker no actor reaches is dead in every game, never `undeclared`, since
a row for it would be unreachable.

A draft once held its not-carried rows and lost topics here too. Its
ratchet now holds those counts at 0, as a live layer's gate does, so a
draft and a live layer judge links alike (TOOL-0835).

## The engine model and its limits

The model is `topic_graph.py`'s, imported, not copied:

- The keyword walk. A candidate starts at the text start or after one of
  `\n \r space tab ' " ( [`. Nothing is required after it, so prefixes link.
  Overlapping candidates go to the globally longest match (TOOL-0142;
  `keywordsearch.cpp:39-99`). The game's `.mrk` keys every topic as
  `~id~`, a string no text holds, so on the Spanish side only a marker,
  read through its `.top` form, makes a candidate. The English side
  still walks the plain names, prefixes included.
- Speaker compatibility. A topic links only for a speaker who has a
  response on it (`mActorKnownTopics`, `dialoguemanagerimp.cpp:123` and
  `:344-374`; DEC-0300). This is checked field by field over speaker
  id, race, class, faction, sex and cell, then by the engine's actor test
  on the game's NPC and creature records
  (`topic_collisions.py#compatible`). Each side compares cells in its own
  language: the English side by the English line's own cell
  (`topic_graph.py#english_who`).
- Reach of an owed link (TOOL-0821). The Spanish owes an English link
  only if one actor may pass both the line's filters and one of the
  topic's responses (`topic_graph.py#Side.reaches`,
  `topic_collisions.py#Actors.may_answer`). That actor's script must
  declare the Locals of both, since `Filter::testFunctionLocal` fails a
  Local the script lacks. It must also be able to stand where the player
  passes both cell filters. The test errs toward "may answer": an actor
  with no record or no placement, and one a script, a result or a
  levelled list can move or spawn (`Actors.roaming`), may stand anywhere
  it can reach, and an exterior actor talks to a player in the next
  cell. Only the owed set narrows: the rows' in-use test and the notes
  still read the field test, so no existing row goes stale through it.
- Self-echo. A Topic response naming its own topic teaches nothing new.
- A child layer's topic in a parent's text (DEC-0814; plan D8 of
  `docs/plans/impl/261210-2200-core-markup-links.md`). The layer that owns
  a line's text writes the marker; the child layer that makes the link
  keeps the `link` row. In an order without the child the marker names no
  topic, and OpenMW 0.51 shows it as plain text: the parser looks the
  form up without checking the topic store, and the dialogue window links
  only ids in its topic map (`keywordsearch.cpp`, `dialogue.cpp`). The
  `phrase-forms` gate lets the marker name nothing there only for a topic
  a loaded child declares and defines (TOOL-0813). A marker names one
  topic in every order, so where the parent alone links another topic on
  the same words (core's "guar" inside TR's "guar de carga"), the parent
  alone loses that link and records it as an `en-drop` row.

What this proves is "can link", not "will link". `Filter::search` also
tests disposition, journal indexes, globals, local variables, PC rank and
faction standing, items, dead counts, the cell and more. None of these
can be decided statically, save whether a Local exists at all and where
an actor may stand. An owed link reads both (`Side.reaches`); a `link`
row reads the records alone, Locals and Not filters, not where the actor
stands (`linkmap.py#Tree.reached`). Placement would fail thousands of core
rows whose answers are filtered to another cell: links the engine never
shows either, left for the owner. A `link` row that passes may still never show
if the only speakers who can say the line never answer the topic under the
same journal state. The reverse also holds: speaker compatibility is an
over-approximation, so a line reported `unreachable` for "no response on
this topic" really cannot link. The cell is ignored because both languages
are tested with the Spanish line's filters and cell names are translated.
`tools/links/topic_collisions.py#compatible` keeps the cell-aware version. The
`Barracones` rows are cases where only a cell filter blocks a link that
the model calls possible.

`learnable` has the same bound, and more. It proves that some line or
script can teach the topic. It does not prove that the player will meet
that line before needing the topic. It does not model topics learned
through Lua `addTopic`, through topics the player starts with, or through
English lines the plugin leaves untranslated (the `coverage` gate keeps
those at 0).

## Measurements (2026-09-24, working tree at c346d0a4 plus in-flight book edits)

These figures predate the switch to markers and its removal of the
`accident` kind; they record how the manifest began.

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
  (Voice, which never links) and in its own response
  (self-echo), so the claim, when `fe` became `fe verdadera`, that the topic stays
  learnable no longer holds. The `locked door` topic is `puerta cerrada`
  in Spanish. It is still learnable through 8 lines, but the Trels Varis
  info's `AddTopic` grant is broken. English has 188 topics granted by
  AddTopic and the Spanish has 187; this is the one missing.

**After the fixes of DEC-0300** (same day, after books runs B10 and
B11): the drift check on the B10/B11 tree reported 0 problems, so no row
changed for drift. The four learnable findings were fixed. Two topics were
renamed (`centuriones araña` -> `centurión araña`, `encontrada muerta` ->
`encontrado muerto`), nine lines were reworded, and the `AddTopic` literal
was corrected. `links.tsv` gained 14 `link` rows and lost 11 `en-drop`
rows, for 32719 rows. `check` reports 0 problems. `learnable` reports
2032 ok and 0 of every problem class.

## The batch round trip

**batch-extract** (TOOL-0325). The text of a spoken line (Topic,
Greeting, Persuasion; `linkmap.is_spoken`) gains a `links` object built
from the manifest rows for (id, meta.topic), sibling rows included
(`Spoken.rows`, which is `Manifest.for_line`):

    "links": {"link": ["contrabando"],
              "en": [["smuggling", "en-drop", "<note>"]],
              "count": {"contrabando": 2}}

`count` is there only when the line marks a topic more than once.

Its `protect` list keeps only the cell names, so `links.link` is the one
list of topics that must still link, with any wording. A journal entry
body, which the manifest does not cover, keeps its topic ids in `protect`
and the old whole-word check. `just ctx` prints the same `links` and the
same `protect` for one line (`protect.Vocabulary.guarded` holds the
`protect` rule for both). The writer's rules are in
`docs/briefs/20261016-links-brief-paragraph.md`: a new link is a marker
declared in the item (`links_new`), never silently added.

**batch-apply** (TOOL-0325). `linkmap.check_rewrites` judges the
whole batch at once. It walks every line that shares a row with a
rewritten one (plugin copies, the speaker-sex sibling or copy, the other
topic of a reused id) with the batch's text in place, against the rows
after the batch, through `check_views` itself (rules 1, 2 and 4; rule 5
needs the English masters and stays with `check`). The whole batch is
refused when:

- a `link` topic no longer links (rule 1, with the same reasons), or
- `es_new` marks a topic that is no `link` topic, unless the item's
  `links_new` declares it (rule 2), or
- `es_new` marks a `link` topic more or fewer times than its count, unless
  the item's `links_new` `count`, `{topic: markers}`, declares the new
  number (rule M), or
- a `links_new` row is not one the new text makes.

A problem the same lines already have with their old text and rows is
not the batch's, and does not refuse it (TOOL-0819): the layer's
`linkmap check` judges it, with the rule the walk of the touched lines
cannot apply (a row a game below the layer needs).

On success, `apply` rewrites the rows in the same run (`write_map`): it
adds the declared rows and drops an en-* row of the line whose English
topic a new `link` row now carries (paired through `topics.tsv`).
`unprotect` (TOOL-0325) now means "the item removes its own `link` row for
this topic"; a row that belongs to the speaker-sex sibling is refused. A
batch that removes a link removes its marker and names the topic in
`unprotect`. What apply cannot see is rule 5: removing a link the English
makes, or carrying an English link through a topic `topics.tsv` does not
pair, is reported by `check` at commit.

## Open questions for the owner

1. Settled: the three lost topics and the dead AddTopic (DEC-0300).
2. Settled: `rename_topic.py` rewrites
   `links.tsv`. It renames the `topic` of `link` rows and
   the `dialogue` of every row, and leaves the English `topic` of `en-*`
   rows and every `word` alone. A rename that would give two rows one key
   stops before any file is written.
3. **Seed heuristics on prose notes.** "same concept" in an ok note makes
   the link intentional (640 rows). "accident" in a keep note makes
   `en-accident`, otherwise `en-drop` (the 5 `*` rules land in `en-drop`).
   Recommendation: accept both as the initial reading. The rows are now
   individually editable, and a reclassification is a one-field change.
   Answered 2026-10-19: accepted as recommended.
4. **Should accident rows need a note?** 518 prefix accidents carry none.
   Recommendation: no. The word key already makes each one visible and
   reviewable, and the owner accepted the big ones (`guardia`, `salud`,
   `fuerza`...) at the topic level. Require a note only for whole-word
   accidents if the owner wants parity with `topic-collisions-ok.tsv`.
   Answered 2026-10-16: no note (RUN-A206). Moot since C7 removed the
   kind.
5. **English prefix links are never demanded** (rule 5 uses whole-word
   English links, TOOL-0142 policy). "overdue payments" therefore does not
   require "pago atrasado". The seed still classifies such a Spanish link as
   intentional when it exists. Recommendation: keep the policy. Demanding
   prefix links would bring back the "entrega"/"entregado" false demands.
   Answered 2026-10-19: accepted as recommended.
6. **Plugin copies with different text** share one key and must both
   satisfy it. On today's tree only 2 ids have more than one linking copy.
   Recommendation: keep one key. A per-plugin key would double rows for no
   benefit.
   Answered 2026-10-19: accepted as recommended.
