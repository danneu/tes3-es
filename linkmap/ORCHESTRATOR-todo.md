# linkmap: items for the orchestrator

Text for the files the linkmap agent may not edit. Since TOOLING 323
`linkmap` is the link gate and `topic-graph` is a diagnostic outside the
check set; the text below says so.

## 1. justfile recipe

Done: the justfile has this recipe and `lint` depends on `linkmap`
(TOOLING 323). Kept for the record.

Put this beside the `topic-graph` diagnostic. It needs `align` like its neighbours, and
it follows the same `_leaf` pattern so the check runner could call the leaf
later:

```just
# The declared hyperlink manifest (linkmap/links.tsv, TOOLING 301): every link
# of every spoken line declared, every English-learnable topic still learnable.
# Must report 0 problems and 0 lost/unpaired/dead-addtopic
linkmap: align
    just _linkmap

_linkmap:
    python3 linkmap/linkmap.py check
    python3 linkmap/linkmap.py learnable
```

In the dependency list of `lint`, replace `topic-graph` with `linkmap`
(`lint *args: align linkmap topics coverage dupes`), so `just lint` gates
on the same link check as the check set. Mark the `topic-graph` recipe
comment as a diagnostic, not a gate (TOOLING 323).

## 2. Root README.md

Not done: the root README holds the owner's uncommitted edit. The other
README changes TOOLING 321 to 325 need are parked in
`scratch/20261016-readme-pending.md`; apply both together. Two edits:

- A line in the "core checks" command list, beside `just topic-graph`
  (which becomes a diagnostic):

```
    just linkmap              # declared links (linkmap/links.tsv) and topic learnability -> tmp/linkmap/
```

- A paragraph after the `topic-graph` paragraph:

```markdown
`linkmap` (`linkmap/linkmap.py`, TOOLING 301) is the declared form of the
same graph and the link gate of the check set (TOOLING 323;
`topic-graph` is a diagnostic now). For every
spoken line, `linkmap/links.tsv` lists each Spanish link as `link`
(intended, any wording) or `accident` (keyed by the word that makes it),
and each English link the Spanish does not carry as `en-accident` or
`en-drop` with a note. `check` reports unreachable, undeclared,
new-accident, not-carried, unnoted and stale rows. `learnable` reports
any English-learnable topic the Spanish game no longer teaches, and any
AddTopic naming a dead id. `linkmap/README.md` has the format and the
maintenance rules. `topic-graph-keep.tsv` and `topic-collisions-ok.tsv`
are frozen (TOOLING 321, 324): every row is carried in links.tsv, and they
wait on the owner's approval to be deleted.
```

## 3. Finisher-prompt snippet

Paste this into any prompt for an agent that edits dialogue or renames a
topic. It is the same text as in `linkmap/README.md`:

> A batch written with `just batch-apply` keeps links.tsv itself (TOOLING 325): declare new links in the item's `links_new`, never by hand. After editing dialogue any other way, run `python3 linkmap/linkmap.py check` (after `just align`) and resolve every line it prints by editing `linkmap/links.tsv` by hand; never reseed. `undeclared`/`new-accident`: add a `link` row (kind, id, empty dialogue, Spanish topic, empty word, note) if the link is meant, or an `accident` row naming the word if not; a `link` row the English line does not make needs a note. `unreachable`: reword so the topic still links, or, if the English link is an accident or cannot be carried, replace the `link` row with an `en-accident`/`en-drop` row (English topic, note required). `stale`: delete the row. `not-carried`: carry the English link or add an `en-*` row with a note. `scripts/rename_topic.py` rewrites the renamed topic in links.tsv itself (the `topic` of `link`/`accident` rows, the `dialogue` of every row); then run `check` and delete any `accident` row it reports stale. Then `python3 linkmap/linkmap.py learnable` must report 0 lost, 0 unpaired, 0 dead-addtopic, and `python3 scripts/keep_freeze.py` 0 added and 0 uncarried (an `uncarried` keep row lost its links.tsv row: delete the keep row too; never add one).

## 4. Drafts to append

Done: DECISIONS 300 (`linkmap/DECISIONS-draft.md`), TOOLING 301
(`linkmap/TOOLING-draft.md`) and TOOLING 320 to 325 are in the root files.
