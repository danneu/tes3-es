# linkmap: items for the orchestrator

Text for the files the linkmap agent may not edit.

## 1. justfile recipe

Put this beside `topic-graph`. It needs `align` like its neighbours, and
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

Optionally add `linkmap` to the dependency list of `lint`
(`lint *args: align topic-graph topics coverage dupes linkmap`). It adds
about 15 s.

## 2. Root README.md

Two edits:

- A line in the "core checks" command list, under `just topic-graph`:

```
    just linkmap              # declared links (linkmap/links.tsv) and topic learnability -> tmp/linkmap/
```

- A paragraph after the `topic-graph` paragraph:

```markdown
`linkmap` (`linkmap/linkmap.py`, TOOLING 301) is the declared form of the
same graph, required beside `topic-graph` in the check set. For every
spoken line, `linkmap/links.tsv` lists each Spanish link as `link`
(intended, any wording) or `accident` (keyed by the word that makes it),
and each English link the Spanish does not carry as `en-accident` or
`en-drop` with a note. `check` reports unreachable, undeclared,
new-accident, not-carried, unnoted and stale rows. `learnable` reports
any English-learnable topic the Spanish game no longer teaches, and any
AddTopic naming a dead id. `linkmap/README.md` has the format and the
maintenance rules; `topic-graph-keep.tsv` and `topic-collisions-ok.tsv`
will retire into it later.
```

## 3. Finisher-prompt snippet

Paste this into any prompt for an agent that edits dialogue or renames a
topic. It is the same text as in `linkmap/README.md`:

> After editing dialogue, run `python3 linkmap/linkmap.py check` (after `just align`) and resolve every line it prints by editing `linkmap/links.tsv` by hand; never reseed. `undeclared`/`new-accident`: add a `link` row (kind, id, empty dialogue, Spanish topic, empty word, note) if the link is meant, or an `accident` row naming the word if not; a `link` row the English line does not make needs a note. `unreachable`: reword so the topic still links, or, if the English link is an accident or cannot be carried, replace the `link` row with an `en-accident`/`en-drop` row (English topic, note required). `stale`: delete the row. `not-carried`: carry the English link or add an `en-*` row with a note. After `scripts/rename_topic.py`, rewrite that topic's `link`/`accident` rows to the new id (the script does not touch links.tsv). Then `python3 linkmap/linkmap.py learnable` must report 0 lost, 0 unpaired, 0 dead-addtopic.

## 4. Drafts to append

- `linkmap/DECISIONS-draft.md` becomes DECISIONS 300.
- `linkmap/TOOLING-draft.md` becomes TOOLING 301.
