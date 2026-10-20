# Text pending for the keep-file deletion (TOOLING 344, STATUS A204)

Agents do not edit the justfile, README.md, TOOLING.md, DECISIONS.md,
ROADMAP.md or GUIDELINES.md. These are the edits the orchestrator applies.

## TOOLING.md

Append `scratch/20261016-t344.md` as entry 344.

## DECISIONS.md, ROADMAP.md, GUIDELINES.md

No edit. DECISIONS and TOOLING are append-only. Their old entries that name
the keep files are history. ROADMAP and GUIDELINES do not name the files.

## justfile

Neither `lint` nor any other recipe names `keep-freeze`, and
`scripts/pass6/checks.sh` does not either: the command lived only in
`scripts/pass6/checks.py#COMMANDS`, which is now edited. No recipe passes
`--ok` or `--keep`, so nothing breaks. The only stale text is the comment of
the `topic-graph` recipe. Replace

```
# Diagnostic (TOOLING 323): report dialogue lines whose links differ from the
# English. Not in the check set; linkmap is the link gate. Reads the frozen
# keep files topic-collisions-ok.tsv (stray) and topic-graph-keep.tsv (missing)
```

with

```
# Diagnostic (TOOLING 323, 344): report dialogue lines whose links differ from
# the English, raw (nothing excused; the accepted differences are rows of
# linkmap/links.tsv). Not in the check set; linkmap is the link gate.
```

## README.md

README.md has no uncommitted change now (`git diff README.md` is empty;
9add51ad was the last README commit), so this can be applied directly. It
supersedes the keep-file parts of `scratch/20261016-readme-pending.md`
(that file's items 2 and 6 are removed and items 1 and 5 point here).

1. Exception-file paragraph. Replace these lines exactly:

```
and they all keep one policy (`scripts/keeps.py`): `link-keep.tsv` (id, topic,
note), `topic-graph-keep.tsv` (topic_en, id, note) and `topic-collisions-ok.tsv`
(topic_es, id, note), `coverage-keep.tsv` (side, type, id, field, note) and
`dupes-keep.tsv` (kind, topic, id, note), plus the `exceptions` arrays inside
`terms/<layer>/collection.json` that `lint` reads. A file is a TSV whose comment
```

with:

```
and they all keep one policy (`scripts/keeps.py`): `link-keep.tsv` (id, topic,
note), `coverage-keep.tsv` (side, type, id, field, note) and `dupes-keep.tsv`
(kind, topic, id, note), plus the `exceptions` arrays inside
`terms/<layer>/collection.json` that `lint` reads. Hyperlink exceptions are
rows of `linkmap/links.tsv`, which `linkmap check` reads and reports stale on
its own terms (linkmap/README.md). A file is a TSV whose comment
```

2. The exception-file table: delete the two rows whose first cell is
   `` `topic-collisions-ok.tsv` `` and `` `topic-graph-keep.tsv` ``. In the
   `link-keep.tsv` row, replace "now that `topic-graph` gates the resulting
   link behavior" with "now that `linkmap` gates the resulting link
   behavior".

3. The `topic-graph` paragraph. Replace these lines exactly:

```
links a topic the Spanish does not) and `stray` (the reverse). `*` as the
id in `topic-graph-keep.tsv` covers a topic whose English links a common
word in every sense, like "need". Both counts must be 0 (TOOLING 167). The
```

with:

```
links a topic the Spanish does not) and `stray` (the reverse). It is a
diagnostic and excuses nothing (TOOLING 323, 344): the accepted differences
are `en-accident`/`en-drop` and `link`/`accident` rows of
`linkmap/links.tsv`, which `linkmap check` gates. An `en-drop` row with `*`
as the id covers a topic whose English links a common word in every sense,
like "faith" or "duty". The
```

## ROADMAP.md, TODO.md

Neither has an item for this step (`rg -i "keep files?|keep-file|step 4"`
finds nothing), so there is nothing to check off.
