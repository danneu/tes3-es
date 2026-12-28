# linkmap: the hyperlink manifest

`linkmap/` declares which topic links the Spanish dialogue should make, and
checks the tree.

**Status: live and the link gate** (TOOL-0301). `check` and `learnable` must
both pass. `just topic-graph` is only a diagnostic; `check` covers it
(`tests/test_linkmap.py#TopicGraphSubsumedTest`). `links.tsv` is the
one list of link exceptions (owner's decision); `topic_collisions.py` skips
every match it declares. `link-keep.tsv` serves only the `links` diagnostic.

**Every topic links only by marker** (DEC-0720). With
`tools/links/markup.py#TRANSLATION` on, the build keys every topic as
`~id~`, so the engine never links a plain name. A Spanish line links a topic
only where it writes `@form#`: the topic's id in any case, or a form that
`layers/<layer>/tables/phrase-forms.tsv` maps to it. `link-oracle` and
`linkmap` load the same keywords (`tools/links/markup.py#keywords_for_dirs`).

## Maintaining links.tsv when you change dialogue

Paste this into any prompt for an agent that edits dialogue or renames a
topic:

> Every topic links only by marker, `@form#`: write one where the line links a topic, and nowhere else. In a batch, declare links in the item (`links_new`, `en`, notes); `just batch-apply` writes links.tsv; not by hand. After any other dialogue edit, run `just align`, then `python3 -m tools.links.linkmap check`, and fix each finding in `layers/core/links.tsv`; never reseed. `undeclared`: add a `link` row (kind, id, empty dialogue, Spanish topic, empty count, note) or remove the marker; a link the English does not make needs a note. `unreachable`: mark the topic, or swap the row for a noted `en-accident`/`en-drop` row. `miscounted`: match the markers to `count` (empty for one), or fix it. `stale`: delete the row. `not-carried`: add a marker or a noted `en-*` row. A journal entry marks what its English entry links, or takes a noted row. A Topic response never marks its own topic. `tools/edit/rename_topic.py` updates links.tsv. Then `python3 -m tools.links.linkmap learnable` must report 0 lost, 0 unpaired, 0 dead-addtopic.

The manifest never goes under `layers/core/plugins/`.

## Why

`topic_graph.py` took the English as the oracle and excused exceptions by
(topic, id) keep rows. That missed three things:

- A keep row does not name the linking word, so it still excuses a rewrite
  that swaps one accident for another ("vas a" becomes "vasija").
- Spanish prefix links (`guar` in "guarda") were never reported.
- Exceptions are per line, so a topic could become unlearnable in Spanish
  with no row saying so.

The manifest records every Spanish link and every English link the Spanish
drops, and the check proves the tree agrees.

## Data format: `links.tsv`

TSV as in `tools/tree/keeps.py` (keys folded by
`tools/tree/fold.py#engine_fold`, duplicates an error), but with empty
fields allowed, so `linkmap.py` has its own reader. TSV, not JSON, for
line diffs and unescaped notes.

Columns:

    kind  id  dialogue  topic  count  note

| column | meaning |
|---|---|
| `kind` | `link`, `en-accident` or `en-drop` |
| `id` | the DialogueInfo id of a spoken line or journal entry; `*`, every spoken line, only on `en-*` rows |
| `dialogue` | the line's own topic, only for a reused INFO id (DEC-0045) |
| `topic` | a Spanish topic for `link`, an English one for `en-*` |
| `count` | on `link` only: markers of `topic` in the line, empty for one, else 2 or more |
| `note` | free prose |

- **link**: the Spanish line marks `topic`. The key holds no word, so a
  rewording that keeps the count needs no change.
- **en-accident**: the English links a topic by accident. The Spanish need
  not carry it.
- **en-drop**: the English links a topic on purpose and the Spanish cannot
  carry it (gender, number, a topic rename). Needs a note.

A mod layer's `layers/<mod layer>/links.tsv` adds rows to its parent's, plus
a **drop** kind: the parent's `link` row of that id and topic does not hold
in the layer's build, because the mod changes the English, a speaker or a
responder. It needs a note and must name a parent row; a batch writes it
when an item unprotects a parent row. A text the mod moves to
another INFO id keeps its parent's rows (tools/links/linkmap.py#text_moves);
a drop row names the new id. An own row with a parent row's key replaces it;
one that only repeats it is stale.

A journal entry that a layer outside the chain also writes, as PfP writes
core's, shows that copy too (tools/links/linkmap.py#with_findings). An id
`<layer>:<id>` (`pfp:1543270892559916734`) covers that copy alone, replacing
the plain row of its side, dialogue and topic (#Manifest.for_line). It goes
in the file of the layer whose topic it names (DEC-0814), and is stale
when unused.

An id `+<layer>:<id>` (`+pfp:7419199061459523762`) holds for that line only
in a game that loads `<layer>` with the row's chain, whichever copy it
shows. There it replaces the plain row of its side, dialogue and topic, and
a copy row replaces both. It holds what only that game needs (owner's
decision), in the file of the layer whose check walks that game. Other games do not call
its marker dead, and the `phrase-forms` gate accepts it. It is stale when unused. A `+` `drop` row hides its
side's row in that game alone (owner's decision); it is stale where it hides
none.

`check --layer <mod layer>` (tools/links/linkmap.py#mod_check) walks every
spoken line of the game with the plugin, the parent's included, against the
English the mod gives its INFO id. So the layer's file also holds rows for
parent lines the mod changes. A line takes the
English of the id align paired it with, else its own; a sex copy or twin the
mod splits takes its male line's. A line with no English stops the check.
Only the layer's own rows go stale. A mod with no Dialogue record is not
walked. A mod layer has no `seed`.

An English link the Spanish carries needs no row.

Rows sort by kind, topic, id, dialogue (`tools/links/linkmap.py#sort_key`).

### Special lines

- **Speaker-sex copies**. A Female `sex-copy` in `aligned.tsv` sees its own
  rows, then its Male sibling's; `seed` writes no duplicate. A copy that
  loses a sibling's link is `unreachable`, unless its speaker answers no
  response of the topic and the other copy links it
  (`linkmap.py#check_views`). A row either uses is not stale. An info
  aligned by id needs its own rows.
- **Reused INFO ids**. `seed` fills `dialogue` for an id under two Spanish
  topics. An empty `dialogue` applies to every line with the id.
- **Plugin copies**. One record in several plugins is one key.
- **Voice lines and books** are never walked (`protect.links_text`). Topic,
  Greeting and Persuasion lines are (`topic_collisions.LINE_TYPES`).
- **Journal entries** (rule J, `tools/links/linkmap.py#check_journals`).
  An entry marks what its English entry links. Per Spanish topic, more markers than the
  English links of its English topics (prefix links included) is
  `undeclared` until a noted `link` row gives the count. Per English topic
  linked as a whole word, fewer markers of its Spanish ids is `not-carried`
  until a noted `en-*` row of the entry excuses it. `*` rows never apply;
  an unneeded row is stale. On a mod layer, a parent's entry whose English
  links a child's topic owes that marker (DEC-0814); the child's file holds
  the noted `link` row, which lets the parent's `phrase-forms` gate accept
  it. `seed` never writes entry rows and keeps those written.

## Commands

Run from the repo root, with no nix environment, after `just align` has
written `tmp/core/aligned.tsv` and `tmp/en/*.json`:

    python3 -m tools.links.linkmap seed        # write layers/core/links.tsv
    python3 -m tools.links.linkmap check       # 0 problems or exit 1
    python3 -m tools.links.linkmap learnable   # per-topic learnability, exit 1 on a loss

The topic pairing is the committed `topics.tsv`. Tests: `python3 -m unittest discover -s tests`,
which `just check` runs.

### seed

`seed` writes the manifest from the current tree. It keeps the row and
note of every link the manifest already declares. A new Spanish link gets a
`link` row: every Spanish link is a marker, written on purpose. A new
uncarried English whole-word link gets an `en-drop` row. A new `en-drop`
row, and a new `link` row the English line does not make, has an empty
note, which `check` reports as `unnoted`.

It drops rows for vanished links: it is a bless command, not a check. Review a reseed's diff as you would a
keep-file edit.

### check

`check` reuses the machinery of `topic_graph.py` unchanged. The Spanish
keyword walk reads the game's `.mrk` rows, so it finds a topic only in a
marker. For each spoken Spanish line it compares the links (self-echo
removed) with the line's rows (its own, then a sex-copy sibling's). A
journal entry takes the same classes under rule J (see "Journal entries"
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

Rule 6: the layer that owns a line's text judges its markers, in its own
game and in every game below that shows that text
(`tools/links/linkmap.py#marker_verdicts`). A game below records its
linked markers in `below.json`, keyed by text hash and place
(`#marker_key`), so a moved or twinned line keeps its verdict. Never dead:
a marker naming no topic (a child layer's, DEC-0814), one naming the
line's own topic, one a `link` row declares, and one on a line no
modelled actor says. Fix a dead marker by stripping `@` and `#`, keeping
the prose.

Rule M counts the markers in the text that name the topic
(`tools/links/linkmap.py#marker_counts`); in a line that links a topic,
every marker of it links. It judges every live plugin copy by its own
text, with no exemption. A speaker-sex copy or twin reads its own row
first, so a copy with another count needs its own row. It is apart from
`unreachable` because `prune` and `layer_findings` treat that as a fault
of the row, and a miscounted line's row is right. The count is a decision
written on the row, not a history (TOOL-0833).

Rule 5 holds even when the Spanish happens to link the paired topic: a
translator cannot drop a quest link by not declaring it. The `unnoted`
cases close the loophole: an English link goes uncarried, and a Spanish
link the English lacks counts as intentional, only with a written reason.

The report is `tmp/core/linkmap/check.tsv`. The stderr summary leaves out
dead markers and `with-spoken` findings: they answer to the baseline
alone.

### counts

    python3 -m tools.links.linkmap counts [--layer L]

writes each miscounted line's marker count into the layer's own file
(`tools/links/linkmap.py#count_fixes`), taking the tree's markers as
right. Lines of one id that disagree are printed as clashes, for a hand
edit. In a batch, the item's `links_new` `count` declares a count;
`counts` is no answer to a batch's refusal.

### learnable

`learnable` checks the owner's concern directly: that the Spanish game
still teaches every topic the English game teaches.

An English topic is learnable when either holds:

- An English spoken line (Topic, Greeting or Persuasion, aligned or not)
  links it for its own speaker, and some actor may pass that line and one
  of the topic's responses together (`tools/links/topic_graph.py#Side.reaches`).
  A link under an `en-accident`
  row counts for nothing (`tools/links/linkmap.py#en_accident`): the
  English teaches the topic by accident, so the Spanish owes nothing. An
  `en-drop` link still counts.
- An `AddTopic` names it, in a Script record or a live info's result
  script. An `AddTopic` naming an id with no Dialogue record is reported
  and skipped.

For each such topic it asks whether a Spanish partner is learnable the
same two ways in the built Spanish game. An info under a topic the plugin
deletes is dead. So an English script or info whose `AddTopic` still
names a renamed English id counts for nothing, and is reported.

Statuses (report `tmp/core/linkmap/learnable.tsv`):

| status | meaning | fails |
|---|---|---|
| `ok` | a Spanish partner is learnable through a declared `link` or an AddTopic | no |
| `unpaired` | the English topic has no live Spanish partner | yes |
| `lost` | the Spanish partners exist but nothing teaches them | yes |
| `dead-addtopic` | a live AddTopic in the Spanish game names no live Spanish topic (`topic_en` is the argument, `topic_es` the source record) | yes |

### The dead-marker baseline

Each layer's `keep/links-baseline.tsv` holds its existing dead markers by
identity (`tools/links/linkmap.py#dead_identity`). The runner reads
`check`'s `linkmap-dead: N new, M gone` as `dead_new` and `dead_gone`,
which a draft's ratchet and any other layer's gate hold at 0. A new dead
marker fails, and so does a repair until `--baseline` records the run, so
a repair cannot hide a loss in a count (owner).

The baseline also holds, as kind `with-spoken`, each spoken line's
finding in a mod layer's game with the layers it loads after
(`tools/links/linkmap.py#with_identity`). A new one fails like a new dead
marker. That walk skips a `link` row whose line and topic no actor of the
game can reach together (`NO_REACH`): a line no actor can say there owes
no link (owner). The layers' own games still judge the row. A marker no
actor reaches is dead in every game, never `undeclared`, since a row for
it would be unreachable.

A draft's ratchet holds its not-carried rows and lost topics at 0, as a
live layer's gate does, so a draft and a live layer judge links alike.

## The engine model and its limits

The model is `topic_graph.py`'s, imported, not copied:

- The keyword walk. A candidate starts at the text start or after one of
  `\n \r space tab ' " ( [`, so prefixes link. Overlaps go to the
  globally longest match (TOOL-0142). Spanish candidates are markers only,
  read through their `.top` form; English walks the plain names.
- Speaker compatibility. A topic links only for a speaker with a
  response on it (DEC-0300; `topic_collisions.py#compatible`). Each side
  compares cells in its own language.
- Reach of an owed link (TOOL-0821). Spanish owes an English link only if
  one actor may pass both the line's filters and a topic response
  (`topic_graph.py#Side.reaches`). It errs toward "may answer". Rows and
  notes still use the field test, so no row goes stale through it.
- Self-echo. A Topic response naming its own topic teaches nothing new.
- A child layer's topic in a parent's text (DEC-0814). The parent that
  owns the text writes the marker; the child keeps the `link` row.
  Without the child, OpenMW shows plain text; `phrase-forms` allows this
  only for a topic a loaded child declares and defines (TOOL-0813). A
  marker names one topic in every order, so where the parent alone links
  another topic on the same words (core's "guar" inside TR's "guar de
  carga"), the parent loses that link as an `en-drop` row.

This proves "can link", not "will link": most filters cannot be decided
statically. A `link` row reads records, Locals and Not filters, not where
the actor stands (`linkmap.py#Tree.reached`). Placement was rejected
there: it would fail thousands of core rows whose answers are filtered to
another cell, links the engine never shows either, left for the owner. A
line reported `unreachable` for "no response on this topic" really cannot
link.

`learnable` proves some line or script can teach the topic, not that the
player meets it in time. It ignores Lua `addTopic`, starting topics and
untranslated English lines (the `coverage` gate keeps those at 0).

## Measurements (2026-09-24, working tree at c346d0a4 plus in-flight book edits)

These figures predate markers and the removal of the `accident` kind;
they record how the manifest began. Git holds the full figures.

After the first `seed`, `links.tsv` held 32716 rows: 30740 `link`, 570
`accident`, 1322 `en-accident` and 84 `en-drop`, including the 5 `*`
rules (duty, faith, to serve, plan, author). Every `topic-collisions-ok.tsv`
and `topic-graph-keep.tsv` row mapped to a manifest row. `check` and
`topic-graph` reported 0 problems.

`learnable` found four real problems that `topic-graph` could not see,
because `topic-graph-keep.tsv` excused each lost topic line by line:

- `centurion spider`, `faith` and `found dead` had no Spanish line.
  `fe verdadera` is spoken only in an Idle bark (Voice never links) and
  in its own response (self-echo).
- The Trels Varis info's `AddTopic` grant of `locked door`
  (`puerta cerrada`) named no live Spanish topic.

**After the fixes of DEC-0300**: two topics were renamed
(`centuriones araña` -> `centurión araña`, `encontrada muerta` ->
`encontrado muerto`), nine lines were reworded and the `AddTopic` literal
was corrected. `check` and `learnable` then reported 0 problems.

## The batch round trip

**batch-extract** (TOOL-0325). A spoken line gains a `links` object from
its manifest rows, sibling rows included (`Manifest.for_line`):

    "links": {"link": ["contrabando"],
              "en": [["smuggling", "en-drop", "<note>"]],
              "count": {"contrabando": 2}}

`count` appears only for a topic marked more than once. `links.link` lists
the topics that must still link, in any wording; `protect` keeps only
cell names; a journal body, which the manifest does not cover, keeps its
topic ids there. `just ctx` shows the same for one line.
A new link is a marker declared in `links_new`, never silently added
(`docs/briefs/20261016-links-brief-paragraph.md`).

**batch-apply** (TOOL-0325). `linkmap.check_rewrites` judges the whole
batch at once and refuses it when:

- a `link` topic no longer links (rule 1), or
- `es_new` marks an undeclared non-`link` topic (rule 2), or
- `es_new` changes a `link` topic's marker count without a `links_new`
  `count`, `{topic: markers}` (rule M), or
- a `links_new` row is not one the new text makes.

A problem the lines had before the batch does not refuse it; the layer's
`linkmap check` judges it (TOOL-0819).

On success, `apply` rewrites the rows. `unprotect` means "the item
removes its own `link` row for this topic"; a sibling's row is refused. A
batch that removes a link removes its marker and names the topic in
`unprotect`. Rule 5 (dropping an English link, or carrying one through a topic
`topics.tsv` does not pair) needs the English masters, so `check` reports
it at commit.

## Open questions for the owner

1. Settled: the three lost topics and the dead AddTopic (DEC-0300).
2. Settled: `rename_topic.py` renames the `topic` of `link` rows and the
   `dialogue` of every row in `links.tsv`, never an `en-*` `topic` or a
   `word`. It stops before writing if two rows would share a key.
3. **Seed heuristics on prose notes.** "same concept" made a link
   intentional; "accident" made `en-accident`, else `en-drop`. Owner:
   accepted.
4. **Should accident rows need a note?** Owner: no (RUN-A206). Moot since
   C7 removed the kind.
5. **English prefix links are never demanded** (rule 5, TOOL-0142).
   "overdue payments" does not require "pago atrasado". Demanding them
   would bring back "entrega"/"entregado" false demands. Owner: keep it.
6. **Plugin copies with different text** share one key and must both
   satisfy it. Owner: keep one key; a per-plugin key doubles rows for no
   benefit.
