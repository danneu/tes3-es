"""One pass 6 run in two halves around the workflow (TOOL-0345).

    python3 -m tools.runs.run_loop prepare mw-mq 29 42 --brief docs/briefs/x.md --what "dialogue lines"
    python3 -m tools.runs.run_loop prepare book 1 24 --brief docs/briefs/y.md --what "books"
    # the session launches translate-batches with the printed args
    python3 -m tools.runs.run_loop finish tmp/runs/mw-mq-29-42.args.json
    # the disputes are decided and the verified files patched
    python3 -m tools.runs.run_loop finish tmp/runs/mw-mq-29-42.args.json --apply --decided
    # a batch set made without prepare: name its chunks instead of an args file
    python3 -m tools.runs.run_loop finish tmp/batches/x.000.json tmp/batches/x.001.json \
        [--name <run>] [--layer <id>] --apply

`prepare` refuses a brief git does not track, so the commit of a run
never cites a file that is gone (plan/261020-0900/I6). It runs
make_units.sh (or make_book_units.sh for the prefix `book`) and writes the
workflow's args to tmp/runs/<name>.args.json. For a mod layer it runs
`tools.mods.strings units` instead: the strings `--kinds`, `--types` and
`--reasons` select, or the lines of the journals and topics `--journal` and
`--topic` name, or of the units and parts of the unit plan `--unit` and
`--part` name, kept to the records `--ids FILE` lists (tools/mods/units.py), chunks first..last (1-based, cut by item count and
size, or by English words with `--words`, tools/mods/batch.py#packed), named
after the prefix; the run's units are its chunks (with `--kinds cell`, a
layer's cell names, tools/mods/cells.py). A run by the unit plan refuses
chunks that hold a row of its selection twice, or a row it does not list,
or, taking every chunk, miss one (`plan_problems`); `strings units` has
already refused a unit that waits for a topic id, and a selection by
journal or topic whose records need a topic with no Spanish id yet
(TOOL-0719). With `--topics-unnamed` a run takes the new topic ids,
chosen and ordered by `--topic-order` (tools/mods/topic_ids.py). That file is
the workflow input as it is, plus a `run` block that only `finish` reads.
On a mod layer its `prewritten` lists the chunks whose every item the
extract answered with its male line's Spanish, each with its .out.json
(tools/mods/batch.py#copy_only): the workflow runs only their verifiers.

`finish` reads that file, or the chunk paths it is given in its place, and
recomputes everything from disk each time. With chunk paths the run's name
is `--name`, by default the stem the chunks share (`unit_of`:
tmp/batches/x.000.json and tmp/batches/x.json -> x), and its layer `--layer`, by default the root
layer; an args file names both, so `finish` refuses the two options with one.
The chunks are the batch files the writers read, never their .verified.json.
`batch apply` refuses a real apply of a file whose items carry the
verifiers' `player_sex` verdicts unless `finish` calls it (`--from-finish`),
so no apply drops them: `finish` is the one way to apply such a file. It finds:
- the verify results, from the workflow journals that name the run's chunks
- the disputes, written to tmp/runs/<name>.disputes.json for the review
- a fresh dry-run of every verified file, all in one `batch apply-each`,
  which loads the layer once (tools/edit/batch.py#apply_each)
- the proposed text's spelling; when spell-batch cannot run, `finish`
  says so on stderr, applies nothing and exits 1
- the ids of the items whose note starts "unsplit:", written to
  tmp/runs/<name>.unsplit.txt (the player-sex pass), empty when there are
  none, so a list an earlier finish wrote never outlives its notes
- what the run's agents spent, in tokens by class, phase and chunk
  (tools/runs/tokens.py), written to tmp/runs/<name>.tokens.tsv
- the DialogueInfo lines the verified files edit, with each one's
  player-sex verdict from the verifier (RUN-A390; a mod layer's go to its
  own table, on the lines its build places, rebuilt after apply), written to
  tmp/runs/<name>.player-sex.json; `player_sex_review run --dry-run` then
  says which rows apply would write and which edited lines lack a verdict
- one summary line: the dry-runs that passed and failed, the unknown
  words, the unsplit count and the lines with a verdict, zeros included
- a draft commit subject ending in the run's `RUN-A###` token and a draft
  body line with the run's counts (`commit_draft`). The token is `--run`,
  else the next number after every run id git log holds (`next_run_id`),
  so `git log --grep RUN-A###` finds the run (plan/261022-1259/D9)
With `--apply` it also applies each verified file (one `apply-each`), prints
each descendant layer's `names` row the apply deleted as a repeat of a row it
wrote (tools/mods/names.py#prune_below), for the commit body, writes the verdicts into
player-sex-reviewed.tsv (`player_sex_review run`, hashed on the lines as
applied; a twin verdict makes its line a candidate of the next player-sex
run), accepts the run's draft player-sex pairs and the accepted pairs
whose two halves it edited (`edited_ids`, `player_sex sync --drafts`), so
the `player-sex` gate does not report the twins the writers changed, and
runs the check set, reusing each stored result whose inputs are unchanged
(`check_cmd`). A run by the unit plan then proves its units: nothing
in them still needs our Spanish (`finished`), which fails the run only
when it took every chunk of its units. When the run has pairs to undo
("unsplit:" notes), it stops before the check set and prints the steps
left: the undo follows the editor's ruling on each note.
It writes no state; running it twice gives the same report, so the
dispute list needs no subcommand of its own. When a chunk's journal is
lost, `--journal <path>` names it; failing that, a hand `batch apply
--from-finish` and one-off `player_sex_review` rulings are the escape.
"""
import argparse
from dataclasses import dataclass, field
import json
from pathlib import Path
import re
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Sequence
from typing import Any, TypeAlias

from tools.layout import tree  # noqa: E402
from tools.runs import tokens  # noqa: E402
from tools.repo import ROOT  # noqa: E402

JsonObject: TypeAlias = dict[str, Any]


@dataclass(frozen=True)
class Proc:
    code: int
    out: str
    err: str


Runner: TypeAlias = Callable[[list[str]], Proc]


# A child's stderr line that says how far it is (tools/edit/batch.py#PROGRESS).
PROGRESS = 'progress: '


def run_command(cmd: list[str]) -> Proc:
    """Run `cmd` and capture its output, but pass each progress line of its
    stderr through to ours as it comes, and leave it out of `err`, so a
    long finish shows where it is (TOOL-0732)."""
    with subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True) as child:
        assert child.stdout is not None and child.stderr is not None
        kept: list[str] = []
        errors = child.stderr

        def pump() -> None:
            for line in errors:
                if line.startswith(PROGRESS):
                    sys.stderr.write(line)
                    sys.stderr.flush()
                else:
                    kept.append(line)
        reader = threading.Thread(target=pump)
        reader.start()
        out = child.stdout.read()
        reader.join()
        code = child.wait()
    return Proc(code, out, ''.join(kept))


def step(message: str) -> None:
    """A progress line of finish's own, before a step that can take long."""
    print(f'{PROGRESS}{time.strftime("%H:%M:%S")} finish: {message}', file=sys.stderr,
          flush=True)


# --- prepare --------------------------------------------------------------

def parse_chunks(output: str) -> list[str]:
    """The chunk paths the make_*units.sh scripts print on their last line."""
    lines = [line for line in output.splitlines() if line.strip()]
    if not lines or lines[-1].startswith('no chunks'):
        return []
    return re.findall(r'"([^"]+)"', lines[-1])


def plan_units(plan: Path) -> list[str]:
    """The unit ids of tmp/prose-plan-run.tsv, the slice make_*units.sh read."""
    rows = plan.read_text(encoding='utf-8').splitlines()[1:]
    return [row.split('\t', 1)[0] for row in rows if row.strip()]


def unit_of(chunk: str) -> str:
    """tmp/batches/mw-mq-04.001.json -> mw-mq-04."""
    return re.sub(r'\.\d{3}\.json$', '', Path(chunk).name)


def run_name(prefix: str, first: int, last: int) -> str:
    return f'{prefix}-{first}-{last}'


def tracked(root: Path, path: str) -> bool:
    """Whether git tracks `path` (relative to the repository root)."""
    return subprocess.run(['git', 'ls-files', '--error-unmatch', '--', path], cwd=root,
                          capture_output=True).returncode == 0


# The count `strings units` prints of a whole selection.
SELECTED = re.compile(r'strings: (\d+) selected in (\d+) chunks')


def plan_problems(root: Path, prefix: str, chunks: Sequence[str], whole: bool) -> list[str]:
    """The extract proof of a run by the unit plan: each item of its chunks
    is a row of the selection `strings units` listed
    (`tmp/batches/<prefix>.strings.tsv`), none in two chunks or twice in
    one, and when the run takes every chunk, every row is in one."""
    from tools.mods.strings import read_tsv
    from tools.mods.batch import records_of
    listed = root / 'tmp/batches' / f'{prefix}.strings.tsv'
    try:
        rows = {(r['record'], r['field'], r['english']) for r in read_tsv(listed)}
    except (OSError, ValueError) as error:
        return [f'the selection cannot be read: {error}']
    seen: dict[tuple[str, str, str], str] = {}
    problems: list[str] = []
    for chunk in chunks:
        for item in json.loads((root / chunk).read_text(encoding='utf-8')):
            meta = item.get('meta') or {}
            # An item writes its own record and each of its copies'.
            for record in records_of(item):
                key = (record, str(item.get('field')), str(meta.get('english')))
                if key not in rows:
                    problems.append(f'{chunk}: {key[0]} {key[1]} is no row of the selection')
                elif key in seen:
                    problems.append(f'{chunk}: {key[0]} {key[1]} {key[2][:40]!r} is also in '
                                    f'{seen[key]}')
                seen.setdefault(key, chunk)
    if whole:
        problems += [f'{key[0]} {key[1]} {key[2][:40]!r}: selected but in no chunk'
                     for key in sorted(rows - set(seen))]
    return problems


def prewritten(chunk: Path) -> bool:
    """Whether every item of a mod layer's chunk is `prewritten`
    (tools/mods/batch.py#PREWRITTEN): the workflow runs no writer on it."""
    if not chunk.is_file():
        return False
    items = json.loads(chunk.read_text(encoding='utf-8'))
    return bool(items) and all('prewritten' in item for item in items)


def prepare(args: argparse.Namespace, root: Path, runner: Runner) -> int:
    if not tracked(root, args.brief):
        print(f'run-loop: the brief {args.brief} is not tracked by git; '
              'commit it under the briefs folder first', file=sys.stderr)
        return 1
    layer = tree().layer(args.layer).id
    mod = tree().layer(layer).mod is not None
    if mod:
        cmd = ['python3', '-m', 'tools.mods.strings', 'units', '--layer', layer,
               '--prefix', args.prefix, '--first', str(args.first), '--last', str(args.last)]
        for name in ('kinds', 'types', 'reasons', 'ids'):
            if getattr(args, name, None):
                cmd += [f'--{name}', getattr(args, name)]
        for name in ('journal', 'topic', 'unit', 'part'):
            for value in getattr(args, name):
                cmd += [f'--{name}', value]
        if getattr(args, 'topics_unnamed', False):
            cmd.append('--topics-unnamed')
        if getattr(args, 'topic_order', None):
            cmd += ['--topic-order', args.topic_order]
        if args.chunk:
            cmd += ['--chunk', str(args.chunk)]
        if getattr(args, 'words', None):
            cmd += ['--words', str(args.words)]
    elif args.prefix == 'book':
        cmd = ['sh', 'tools/runs/make_book_units.sh', str(args.first), str(args.last), layer]
    else:
        cmd = ['sh', 'tools/runs/make_units.sh', args.prefix,
               str(args.first), str(args.last), str(args.width), layer]
    proc = runner(cmd)
    if proc.code != 0:
        print(proc.out + proc.err, end='', file=sys.stderr)
        print(f'run-loop: {" ".join(cmd)} failed ({proc.code})', file=sys.stderr)
        return 1
    chunks = parse_chunks(proc.out)
    name = run_name(args.prefix, args.first, args.last)
    units = (sorted({unit_of(c) for c in chunks}) if mod
             else plan_units(root / 'tmp/prose-plan-run.tsv'))
    workflow: JsonObject = dict(
        chunks=chunks, brief=args.brief, what=args.what, writer=args.writer, layer=layer,
        run=dict(name=name, units=units,
                 extracted=sorted({unit_of(c) for c in chunks})))
    copied = [chunk for chunk in chunks if mod and prewritten(root / chunk)]
    if copied:
        # The extract wrote their .out.json (tools/mods/batch.py#write_batches).
        workflow['prewritten'] = copied
    if mod and (args.unit or args.part):
        # A run by the unit plan holds its selection once (TOOL-0715).
        count = SELECTED.search(proc.out)
        whole = args.first == 1 and count is not None and args.last >= int(count.group(2))
        problems = plan_problems(root, args.prefix, chunks, whole)
        if problems:
            print('\n'.join(problems[:40]), file=sys.stderr)
            print(f'run-loop: the chunks do not hold the selection once ({len(problems)} '
                  'problems); nothing is written', file=sys.stderr)
            return 1
        workflow['run']['plan'] = dict(units=args.unit, parts=args.part, whole=whole)
    out = root / 'tmp/runs' / f'{name}.args.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(workflow, ensure_ascii=False, indent=1) + '\n',
                   encoding='utf-8')
    print(f'run-loop: {len(units)} units, {len(workflow["run"]["extracted"])} '
          f'extracted, {len(chunks)} chunks -> {out.relative_to(root)}')
    if not chunks:
        print('run-loop: nothing to translate (every unit keep-listed or empty)')
        return 0
    print('Workflow translate-batches, args (the run block is ignored by it):')
    print(json.dumps(workflow, ensure_ascii=False))
    return 0


# --- finish: journals -----------------------------------------------------

def journals_root(root: Path) -> Path:
    """Where Claude Code keeps this project's workflow journals."""
    return Path.home() / '.claude' / 'projects' / str(root).replace('/', '-')


def chunk_of_verified(path: str, root: Path) -> str:
    """The chunk a verifier's file belongs to, relative to the repo."""
    p = Path(path)
    if p.is_absolute():
        try:
            p = p.relative_to(root)
        except ValueError:
            return str(p)
    return str(p).replace('.verified.json', '.json')


# The path in a verify result's `verified` field. A verifier may wrap it in
# quotes or backticks or write a sentence before or after it (run ps-p6,
# RUN-A367), so the path is the first token ending in ".verified.json".
VERIFIED_PATH = re.compile(r"[^\s`'\"]+\.verified\.json")


def verified_path(value: str) -> str | None:
    """The verified file a result's `verified` string names, or None: the
    first token ending in `.verified.json`, past quotes, backticks and any
    words a verifier wrote around it."""
    found = VERIFIED_PATH.search(value)
    return found.group(0) if found else None


def parse_results(text: str, root: Path) -> tuple[dict[str, JsonObject], list[str]]:
    """chunk -> its last verify result in one journal's text, and each
    `verified` string that names no verified file (its chunk then has no
    result, and `finish` blocks it)."""
    found: dict[str, JsonObject] = {}
    bad: list[str] = []
    for line in text.splitlines():
        if not line.strip():
            continue
        event: Any = json.loads(line)
        result: Any = event.get('result') if isinstance(event, dict) else None
        if event.get('type') == 'result' and isinstance(result, dict) \
                and isinstance(result.get('verified'), str):
            path = verified_path(result['verified'])
            if path is None:
                bad.append(result['verified'])
                continue
            found[chunk_of_verified(path, root)] = result
    return found, bad


def warn_bad(journal: Path, bad: Sequence[str]) -> None:
    """Report on stderr each verify result of a journal that names no
    verified file."""
    for value in bad:
        print(f'run-loop: {journal}: a verify result names no .verified.json file: '
              f'{value[:200]!r}', file=sys.stderr)


def verify_results(journal: Path, root: Path) -> dict[str, JsonObject]:
    """chunk -> its last verify result in one journal. A `verified` string
    that names no verified file is reported on stderr with the journal."""
    found, bad = parse_results(journal.read_text(encoding='utf-8'), root)
    warn_bad(journal, bad)
    return found


def mentions(chunks: Sequence[str]) -> re.Pattern[str]:
    """A chunk's file stem as a whole name (`x.001` and not `x.0010`): a
    journal whose text has none of the chunks' stems holds no result for
    them, as each result's verified path ends in its chunk's stem."""
    stems = sorted({Path(chunk).name.removesuffix('.json') for chunk in chunks})
    return re.compile('(?:' + '|'.join(re.escape(stem) for stem in stems) + r')(?![\w-])')


def find_journals(search: Path, chunks: Sequence[str], root: Path) -> list[Path]:
    """Every journal under search naming one of the chunks, oldest first.
    The scan parses only a journal whose text names a chunk, so another
    run's journal of the same session is skipped unparsed and unreported
    (TOOL-0734); one that names a chunk but holds a result for none of them
    reports its results that name no verified file, as that may be why a
    chunk has none."""
    wanted = set(chunks)
    named = mentions(chunks)
    hits: list[Path] = []
    for journal in search.glob('*/subagents/workflows/*/journal.jsonl'):
        try:
            text = journal.read_text(encoding='utf-8')
            if not named.search(text):
                continue
            found, bad = parse_results(text, root)
        except (OSError, ValueError):
            continue
        if wanted & set(found):
            hits.append(journal)
        else:
            warn_bad(journal, bad)
    return sorted(hits, key=lambda p: p.stat().st_mtime)


def merge_results(journals: Sequence[Path], root: Path) -> dict[str, JsonObject]:
    """A later journal's result for a chunk replaces an earlier one."""
    merged: dict[str, JsonObject] = {}
    for journal in journals:
        merged.update(verify_results(journal, root))
    return merged


# --- finish: files --------------------------------------------------------

# The table a batch's rows go to: links.tsv, a cell batch's cell-names.tsv
# (tools/mods/cells.py#judge) or a topic batch's topics.tsv
# (tools/mods/topic_ids.py#judge).
DRY_LINE = re.compile(r'^batch apply: (\d+) items would change, (\d+) no-ops, '
                      r'(\d+) warnings, (?:links|cell-names|topics)\.tsv -(\d+) \+(\d+) rows '
                      r'\(dry run\)$', re.M)


@dataclass
class Chunk:
    chunk: str
    verified: str
    result: JsonObject | None
    changed: int = 0
    noops: int = 0
    problems: list[str] = field(default_factory=list)


def apply_cmd(verified: Sequence[str], layer: str, dry: bool,
              forced: set[str]) -> list[str]:
    """`batch apply-each` of the verified files over the layer, in one
    process that loads the layer once (tools/edit/batch.py#apply_each). A
    real apply passes `--from-finish`: `finish` writes the files' player-sex
    verdicts itself, and `batch apply` refuses to drop them otherwise."""
    return (['python3', '-m', 'tools.edit.batch', 'apply-each', *verified, '--layer', layer]
            + (['--dry-run'] if dry else ['--from-finish'])
            + [arg for path in verified if path in forced for arg in ('--force-file', path)])


# One file's output in `apply-each` (tools/edit/batch.py#SECTION_BEGIN).
SECTION = re.compile(r'^batch apply-each: begin (?P<path>.+)\n(?P<text>(?:.*\n)*?)'
                     r'batch apply-each: end (?P=path) exit (?P<code>-?\d+)$', re.M)


def sections(out: str) -> dict[str, Proc]:
    """Each file's exit code and output in an `apply-each` run."""
    return {m.group('path'): Proc(int(m.group('code')), m.group('text'), '')
            for m in SECTION.finditer(out)}


# A failing item in the output of core's apply and a mod layer's.
FAILURE = re.compile(r'(?:batch: )?FAIL\b')


def failures(text: str) -> str:
    """Every failure a dry run printed and its last word, without the diffs;
    all it printed when it names no failure (it crashed)."""
    lines = text.strip().splitlines()
    named = [line for line in lines if FAILURE.match(line)]
    counts = [line for line in lines if line.startswith('batch apply: ')]
    shown = named + counts if named else lines
    return shown[0] if len(shown) == 1 else ''.join('\n  ' + line for line in shown)


def dry_runs(chunks: Sequence[Chunk], layer: str, forced: set[str], runner: Runner) -> None:
    """Dry-run every chunk's verified file in one `apply-each`; a chunk whose
    run failed, or printed no summary line, gets the problem with its `failures`."""
    if not chunks:
        return

    def said(text: str) -> str:
        shown = failures(text)
        return 'dry-run failed:' + (shown if shown.startswith('\n') else f' {shown}')

    proc = runner(apply_cmd([c.verified for c in chunks], layer, True, forced))
    found = sections(proc.out)
    for c in chunks:
        one = found.get(c.verified)
        if one is None:
            c.problems.append(said(proc.err or proc.out))
            continue
        match = DRY_LINE.search(one.out)
        if one.code != 0 or match is None:
            c.problems.append(said(one.out))
            continue
        c.changed, c.noops = int(match.group(1)), int(match.group(2))


def with_meta(chunk: Path, verified: Path) -> list[JsonObject]:
    """The verified items with the chunk's meta, which spell-batch needs.

    The workflow's output shape (type, id, field, es_new, note) drops meta,
    and spell_batch.target wants a DialogueInfo's topic from it.
    """
    source: list[JsonObject] = json.loads(chunk.read_text(encoding='utf-8'))
    meta = {(i.get('type'), str(i.get('id')), i.get('field')): i.get('meta', {})
            for i in source}
    items: list[JsonObject] = json.loads(verified.read_text(encoding='utf-8'))
    return [{**i, 'meta': i.get('meta') or meta.get(
        (i.get('type'), str(i.get('id')), i.get('field')), {})} for i in items]


# One literal of a script in a mod layer's batch (tools/mods/batch.py).
LITERAL = ':literal'
# type, id, field, topic, and the English of a literal.
ItemKey: TypeAlias = tuple[str, str, str, str, str]
# (chunk, item) -> the writer's texts its disputes quote.
Disputed: TypeAlias = dict[tuple[str, ItemKey], set[str]]


def item_key(item: JsonObject) -> ItemKey:
    """What tells an item from every other of its chunk, as apply finds it:
    an id may sit in two topics, and a mod layer's literals share their
    line's id and one field, so their English tells them apart. The id keeps
    its case: the id of a name or a cell is an English name, and two that
    differ only in case are two rows."""
    meta: JsonObject = item.get('meta') or {}
    field_name = str(item.get('field') or '')
    return (str(item.get('type') or ''), str(item.get('id') or ''), field_name,
            str(meta.get('topic') or '').lower(),
            str(meta.get('english') or '') if field_name.endswith(LITERAL) else '')


def disputed_items(root: Path, chunks: Sequence[Chunk],
                   disputes: Sequence[JsonObject]) -> Disputed:
    """The item each dispute is about. A dispute names it with `field`, and
    with `topic` and `english` where they apply. One that names no item
    (the journals before TOOL-0705 gave an id alone), or still fits
    several, is about those whose writer's text, in the .out.json or the
    verified file, is the `es_writer` it quotes; when it quotes none of them,
    about every one, so no verdict on a disputed text passes."""
    found: Disputed = {}
    for c in chunks:
        here = [d for d in disputes if d.get('chunk') == c.chunk]
        source = root / c.chunk
        if not here or not source.is_file():
            continue
        texts: dict[ItemKey, set[str]] = {}
        for name in (c.verified, c.chunk.replace('.json', '.out.json')):
            if (root / name).is_file():
                for i in with_meta(source, root / name):
                    texts.setdefault(item_key(i), set()).add(str(i.get('es_new') or ''))
        for d in here:
            quoted = str(d.get('es_writer') or '')
            iid = str(d.get('id') or '')
            same = ([k for k in texts if k[1] == iid]
                    or [k for k in texts if k[1].lower() == iid.lower()])
            named = [k for k in same
                     if str(d.get('field') or k[2]) == k[2]
                     and str(d.get('topic') or k[3]).lower() == k[3]
                     and (not k[4] or str(d.get('english') or k[4]) == k[4])] or same
            if len(named) > 1:
                named = [k for k in named if quoted in texts[k]] or named
            for key in named:
                found.setdefault((c.chunk, key), set()).add(quoted)
    return found


class SpellBatchError(Exception):
    """spell-batch did not run, or gave no report: the run's spelling is unchecked."""


def spell_report(chunks: Sequence[Chunk], root: Path, name: str, layer: str,
                 runner: Runner) -> list[str]:
    """Unknown words in the proposed text, as spell-allow candidates.

    Raises SpellBatchError when spell-batch exits with neither 0 nor 1 or
    prints no JSON report (Regression, RUN-A358: a batch with Choice
    script items made it refuse the batch, and `finish` printed one line and
    went on)."""
    folder = root / 'tmp/runs' / f'{name}.spell'
    folder.mkdir(parents=True, exist_ok=True)
    paths: list[str] = []
    for c in chunks:
        out = folder / Path(c.verified).name
        out.write_text(json.dumps(with_meta(root / c.chunk, root / c.verified),
                                  ensure_ascii=False), encoding='utf-8')
        paths.append(str(out.relative_to(root)))
    if not paths:
        return []
    proc = runner(['nix', 'develop', '-c', 'python3', '-m', 'tools.runs.spell_batch',
                   '--layer', layer, *paths])
    if proc.code not in (0, 1):
        raise SpellBatchError(f'spell-batch could not run ({proc.code}): '
                              + ' | '.join(proc.err.strip().splitlines()[-2:]))
    try:
        report: JsonObject = json.loads(proc.out)
        unknown: list[JsonObject] = report['unknown']
    except (ValueError, KeyError, TypeError) as exc:
        raise SpellBatchError(f'spell-batch gave no report: {exc}') from exc
    return [f'{row["word"]} x{row["occurrences"]} '
            + ' '.join(f'{t["target"]["type"]}:{t["target"]["id"]}' for t in row['targets'])
            + (f' (suggest {", ".join(row["suggestions"][:3])})' if row['suggestions'] else '')
            for row in unknown]


UNSPLIT = 'unsplit:'


def unsplit_ids(root: Path, chunks: Sequence[Chunk]) -> list[str]:
    """The ids of the verified items whose note starts "unsplit:": female
    twins of the player-sex pass whose pair is to be undone
    (`player_sex unsplit`), in run order. An item whose meta names its topic
    (an INFO id reused in two topics) is listed as `<id>@<topic>`, so
    `unsplit` undoes only that topic's pair."""
    ids: list[str] = []
    for c in chunks:
        path = root / c.verified
        if not path.is_file():
            continue
        items: list[JsonObject] = json.loads(path.read_text(encoding='utf-8'))
        for i in items:
            if not str(i.get('note') or '').lstrip().lower().startswith(UNSPLIT):
                continue
            meta = i.get('meta')
            topic = str(meta.get('topic') or '') if isinstance(meta, dict) else ''
            spec = str(i.get('id')) + (f'@{topic}' if topic else '')
            # A line's items (its text and its result script, say) name it once.
            if spec.lower() not in (seen.lower() for seen in ids):
                ids.append(spec)
    return ids


DISPUTE_NOTES = ('said:', 'keep:')


def noted_disputes(root: Path, chunks: Sequence[Chunk], listed: Disputed) -> list[JsonObject]:
    """The verified items whose note opens a dispute (a prefix the voice brief
    defines, `docs/briefs/20261028-voice-prose-brief.md#output`) that no
    verifier listed as disputed. A verifier can write the note and still
    return the item as accepted; the owner must see it either way. The
    writer's text, which tells whether the dispute was decided another way
    (`verdict_lines`), is the .out.json's; without one the item has none."""
    out: list[JsonObject] = []
    for c in chunks:
        path = root / c.verified
        if not path.is_file():
            continue
        written = root / c.chunk.replace('.json', '.out.json')
        writer = ({item_key(i): str(i.get('es_new') or '')
                   for i in with_meta(root / c.chunk, written)} if written.is_file() else {})
        for i in with_meta(root / c.chunk, path):
            note = str(i.get('note') or '').lstrip()
            key = item_key(i)
            if note.lower().startswith(DISPUTE_NOTES) and (c.chunk, key) not in listed:
                out.append(dict(chunk=c.chunk, id=i.get('id'), field=key[2],
                                topic=(i.get('meta') or {}).get('topic') or '', english=key[4],
                                **({'es_writer': writer[key]} if key in writer else {}),
                                es_verifier=i.get('es_new'), reason=note, source='note'))
    return out


def edited_ids(root: Path, chunks: Sequence[Chunk], unsplit: Sequence[str]) -> list[str]:
    """The DialogueInfo lines the run's verified files edit, as `sync` ids
    (`<id>@<topic>` when the item's meta names its topic), less the pairs
    `unsplit` names: a pair to undo is not accepted first. `player_sex
    sync --drafts` accepts the draft pairs among them, and the accepted
    pairs both of whose halves moved and are listed, and skips the rest."""
    # An unsplit entry is a twin id, `<id>@<topic>` only for a reused id;
    # one with no topic undoes its id's pair in any topic.
    undone = [(iid.lower(), topic.lower()) for iid, _at, topic in
              (spec.partition('@') for spec in unsplit)]
    ids: list[str] = []
    for c in chunks:
        path = root / c.verified
        if not path.is_file():
            continue
        for i in with_meta(root / c.chunk, path):
            if i.get('type') != 'DialogueInfo':
                continue
            iid = str(i.get('id') or '')
            topic = str((i.get('meta') or {}).get('topic') or '')
            spec = iid + (f'@{topic}' if topic else '')
            if spec in ids or any(
                    iid.lower() in (twin, twin.removesuffix('f'))
                    and (not where or where == topic.lower()) for twin, where in undone):
                continue
            ids.append(spec)
    return ids


def sync_cmd(listed: str, layer: str) -> list[str]:
    """`player_sex sync --drafts` over the list `edited_ids` made."""
    return ['python3', '-m', 'tools.checks.player_sex', 'sync', '--drafts', '--ids-file', listed,
            '--layer', layer]


PLAYER_SEX_FIELDS: tuple[str, ...] = ('text', 'script_text')


def verdict_lines(root: Path, chunks: Sequence[Chunk],
                  disputes: Sequence[JsonObject]) -> list[JsonObject]:
    """The DialogueInfo lines the run's verified files edit, one entry per
    line (its text and its Choice labels' script may be two items), with
    the verifier's player-sex verdict: the `player_sex` key of an entry
    (.claude/workflows/translate-batches.js). The verdict judged the text
    the verifier's file kept, the writer's on a disputed item, unless it
    names the text it judged in `judged`: a dispute reviewer who decides
    another es_new judges that text and writes it there. A verdict whose
    judged text is not the decided es_new is set aside and `dropped` says
    why; `judged` itself stays out of the list, since `player_sex_review
    run` hashes the line as applied. `player_sex_review run` reads the list.

    A dispute is about one item (`disputed_items`). The verdict judged the
    whole line, so a disputed label of its script (a `script_text` item, a
    mod layer's literal) decided another way sets it aside as well, unless
    that item's own verdict names the decided text in `judged`.

    Two items of one line with different verdicts set it aside too, but a
    literal holds one label: a twin verdict on it, or on the text beside a
    literal's none, is the line's. The
    match is exact, so a verdict is also set aside when the dispute quotes
    the writer's text inexactly; that line then needs a one-off ruling
    (`player_sex_review none` or `twin`)."""
    disputed = disputed_items(root, chunks, disputes)
    lines: dict[tuple[str, str], JsonObject] = {}
    undone: dict[tuple[str, str], str] = {}
    labels: dict[tuple[str, str], list[JsonObject]] = {}
    for c in chunks:
        path = root / c.verified
        if not path.is_file():
            continue
        for i in with_meta(root / c.chunk, path):
            field = str(i.get('field') or '')
            if i.get('type') != 'DialogueInfo':
                continue
            iid = str(i.get('id') or '')
            topic = str((i.get('meta') or {}).get('topic') or '')
            es_new, verdict = str(i.get('es_new') or ''), i.get('player_sex')
            judged = verdict.get('judged') if isinstance(verdict, dict) else None
            quoted = disputed.get((c.chunk, item_key(i)))
            where = (iid.lower(), topic.lower())
            if judged is not None:
                if str(judged) != es_new:
                    undone[where] = 'its verdict judged another text than the decided es_new'
            elif quoted is not None and es_new not in quoted:
                undone[where] = ('disputed, and the decided es_new is not the text '
                                 'the verifier judged')
            literal = field.endswith(LITERAL)
            if not literal and field not in PLAYER_SEX_FIELDS:
                continue
            entry = lines.setdefault(where, dict(id=iid, topic=topic, edits={}, player_sex=None))
            if not literal:
                entry['edits'][field] = es_new
            if not isinstance(verdict, dict):
                continue
            verdict = {k: v for k, v in verdict.items() if k != 'judged'}
            if literal:
                labels.setdefault(where, []).append(verdict)
            elif entry['player_sex'] not in (None, verdict):
                entry['dropped'] = 'its items carry two different verdicts'
            else:
                entry['player_sex'] = verdict
    for where, entry in lines.items():
        own: list[JsonObject] = [entry['player_sex']] if entry['player_sex'] else []
        given = own + labels.get(where, [])
        twins = [v for v in given if v.get('verdict') == 'twin']
        if any(v != twins[0] for v in twins):
            entry['dropped'] = 'its items carry two different verdicts'
        elif given and not entry.get('dropped'):
            entry['player_sex'] = (twins or given)[0]
        if where in undone and entry['player_sex'] is not None:
            entry['dropped'] = undone[where]
        if entry.get('dropped'):
            entry['player_sex'] = None
    return list(lines.values())


def check_cmd(layer: str, receipt: str) -> list[str]:
    """The check set after an apply, reusing each stored result whose
    inputs the run left unchanged, as `just precommit` does (TOOL-0440):
    the gate a commit needs, so the commit's precommit reuses it in turn.
    A release or a ratchet change still needs the full `just check`."""
    return ['python3', '-m', 'tools.checks.runner', '--layer', layer, '--out', receipt,
            '--reuse']


def review_cmd(listed: str, name: str, layer: str, dry: bool) -> list[str]:
    """`player_sex_review run` over the list `verdict_lines` made."""
    return (['python3', '-m', 'tools.checks.player_sex_review', 'run', '--file', listed,
             '--source', name, '--layer', layer] + (['--dry-run'] if dry else []))


# A run id in a commit message: the token, or the bare id in parentheses
# that ended the subjects of the commits before plan/261022-1259 named runs
# by token.
RUN_ID = re.compile(r'\bRUN-A(\d+)\b|\(A(\d+)\)')


def next_run_id(root: Path) -> str:
    """The `RUN-A###` token whose number is one past the largest run id any
    commit message holds (1 when git log has none or cannot run)."""
    done = subprocess.run(['git', 'log', '--format=%B'], cwd=root,
                          capture_output=True, text=True)
    numbers = [int(a or b) for a, b in RUN_ID.findall(done.stdout)] if done.returncode == 0 else []
    return 'RUN-A###'.replace('###', str(max(numbers, default=0) + 1))


def run_token(label: str) -> str:
    """`--run` as a `RUN-` token: a bare `A<n>` gains the prefix
    (plan/261022-1259/D3), and any other label is kept as given."""
    return f'RUN-{label}' if re.fullmatch(r'A\d+', label) else label


def commit_draft(token: str, workflow: JsonObject, chunks: Sequence[Chunk],
                 unsplit: int = 0) -> tuple[str, str]:
    """A draft commit subject ending in `(token)` and a body line with the
    run's scope and counts. Both are a start: the session words the subject
    and adds the why."""
    run: JsonObject = workflow.get('run', {})
    units: list[str] = run.get('units', [])
    results = [c.result for c in chunks if c.result]
    accepted = sum(int(r.get('accepted', 0)) for r in results)
    corrected = sum(len(r.get('corrected', [])) for r in results)
    disputed = sum(len(r.get('disputed', [])) for r in results)
    span = f'{units[0]} .. {units[-1]}' if units else run.get('name', '')
    brief = f' on {workflow["brief"]}' if workflow.get('brief') else ''
    subject = f'feat(run): apply run {run.get("name", "")} ({token})'
    body = (f'{span}{brief}; {len(units)} units, '
            + (f'{len(run["extracted"])} extracted, ' if 'extracted' in run else '')
            + f'{len(chunks)} chunks, '
            f'{sum(c.changed for c in chunks)} changed, '
            f'{sum(c.noops for c in chunks)} already matching'
            + (f', {unsplit} unsplit' if unsplit else '')
            + f'; {accepted} accepted, {corrected} corrected, {disputed} disputed.')
    return subject, body


def summary(chunks: Sequence[Chunk], unknown: int | None, unsplit: int,
            verdicts: Sequence[JsonObject] = ()) -> str:
    """What `finish` found, in one line with every count, zeros included:
    the dry-runs (passed, and blocked for any reason), the unknown words
    (None when spell-batch could not run), the unsplit items and the
    edited spoken lines with a player-sex verdict (`verdict_lines`)."""
    ready = [c for c in chunks if not c.problems]
    spell = 'spelling unchecked' if unknown is None else f'{unknown} unknown words'
    judged = [v['player_sex'] for v in verdicts if v.get('player_sex')]
    twins = sum(1 for v in judged if v.get('verdict') == 'twin')
    return (f'finish: {len(ready)} of {len(chunks)} dry-runs passed '
            f'({sum(c.changed for c in ready)} would change, '
            f'{sum(c.noops for c in ready)} already matching), '
            f'{len(chunks) - len(ready)} blocked; {spell}; {unsplit} unsplit; '
            f'{len(judged)} of {len(verdicts)} edited lines with a player-sex verdict '
            f'({twins} twin)')


# --- finish ---------------------------------------------------------------

class SourceError(Exception):
    """`finish` was given neither one args file nor chunk paths."""


def read_sources(sources: Sequence[str], name: str | None, layer: str | None,
                 root: Path) -> JsonObject:
    """The run `finish` works on, as an args file holds it (`prepare`).

    One args file (a JSON object with "chunks") is read as it is. Otherwise
    every source must be a chunk, a JSON list the writers read, and the run
    is made from them: its name `name`, else the stem the chunks share
    (`unit_of`), and its layer `layer`. A .verified.json is refused, since
    `finish` finds it from its chunk."""
    loaded: list[Any] = []
    for source in sources:
        try:
            loaded.append(json.loads((root / source).read_text(encoding='utf-8')))
        except (OSError, ValueError) as exc:
            raise SourceError(f'{source}: {exc}') from exc
    if len(loaded) == 1 and isinstance(loaded[0], dict):
        if name or layer:
            raise SourceError('an args file names its run and layer; '
                              '--name and --layer go with chunk paths')
        workflow: JsonObject = loaded[0]
        if not isinstance(workflow.get('chunks'), list):
            raise SourceError(f'{sources[0]}: an args file needs a "chunks" list')
        run: JsonObject = workflow.setdefault('run', {})
        run['name'] = run.get('name') or Path(sources[0]).name.split('.')[0]
        return workflow
    for source, data in zip(sources, loaded):
        if not isinstance(data, list):
            raise SourceError(f'{source}: neither the one args file nor a chunk '
                              '(a JSON list of batch items)')
        if source.endswith('.verified.json'):
            raise SourceError(f'{source}: name the chunk, not its verified file')
    stems = {re.sub(r'\.json$', '', unit_of(s)) for s in sources}
    if not name and len(stems) != 1:
        raise SourceError('the chunks share no stem (' + ', '.join(sorted(stems))
                          + '); name the run with --name')
    return dict(chunks=list(sources), layer=layer,
                run=dict(name=name or stems.pop()))


def finished_cmd(layer: str, plan: JsonObject) -> list[str]:
    """`strings plan --finished` on the units a run by the unit plan took."""
    cmd = ['python3', '-m', 'tools.mods.strings', 'plan', '--layer', layer, '--finished']
    for unit in plan.get('units') or []:
        cmd += ['--unit', unit]
    for part in plan.get('parts') or []:
        cmd += ['--part', part]
    return cmd


def finished(layer: str, plan: JsonObject, runner: Runner) -> bool:
    """Whether the run's units are finished: nothing in them still needs
    Spanish. A run that took only some chunks of its units says which
    remain and is no failure."""
    proc = runner(finished_cmd(layer, plan))
    print('\n'.join(line for line in (proc.out + proc.err).splitlines()
                    if line.startswith(('unit ', 'finished:', 'strings: ', 'plan: '))))
    if proc.code != 0 and plan.get('whole'):
        print('run-loop: the run took every chunk of its units, yet they still need Spanish; '
              'the extract missed strings', file=sys.stderr)
        return False
    return True


def finish(args: argparse.Namespace, root: Path, runner: Runner) -> int:
    try:
        workflow = read_sources(args.sources, args.name, args.layer, root)
    except SourceError as exc:
        print(f'run-loop: {exc}', file=sys.stderr)
        return 2
    name: str = workflow['run']['name']
    layout = tree()
    layer = layout.layer(workflow.get('layer')).id
    chunk_paths: list[str] = workflow['chunks']
    journals = ([Path(j) for j in args.journal] if args.journal else
                find_journals(Path(args.journals_root or journals_root(root)),
                              chunk_paths, root))
    for journal in journals:
        print(f'journal: {journal}')
    record = root / 'tmp/runs' / f'{name}.tokens.tsv'
    spent = tokens.write(journals, record)
    print(f'tokens: {len(spent)} phases -> {record.relative_to(root)}')
    for line in spent:
        print(f'  {line}')
    results = merge_results(journals, root)

    chunks: list[Chunk] = []
    for chunk in chunk_paths:
        verified = chunk.replace('.json', '.verified.json')
        c = Chunk(chunk, verified, results.get(chunk))
        if c.result is None:
            c.problems.append('no verify result in any journal')
        if not (root / verified).is_file():
            c.problems.append('no verified file')
        chunks.append(c)
    verified_set = {c.verified for c in chunks}
    forced = set(args.force)
    for path in forced - verified_set:
        print(f'run-loop: --force {path} is not a verified file of this run', file=sys.stderr)
        return 2

    disputes = [dict(chunk=c.chunk, **d) for c in chunks if c.result
                for d in c.result.get('disputed', [])]
    disputes += noted_disputes(root, chunks, disputed_items(root, chunks, disputes))
    out = root / 'tmp/runs' / f'{name}.disputes.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(disputes, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'disputes: {len(disputes)} -> {out.relative_to(root)}')
    for d in disputes:
        print(f'  {d.get("id")}: {d.get("reason", "")[:160]}')

    step(f'dry-running {sum(1 for c in chunks if not c.problems)} chunks in one process')
    dry_runs([c for c in chunks if not c.problems], layer, forced, runner)
    blocked = [c for c in chunks if c.problems]
    for c in blocked:
        print(f'BLOCKED {c.chunk}: ' + '; '.join(c.problems))
    ready = [c for c in chunks if not c.problems]

    spell_failed = False
    unknown: list[str] = []
    try:
        step('checking the spelling')
        unknown = spell_report(ready, root, name, layer, runner)
        for line in unknown:
            print(f'spell: {line}')
    except SpellBatchError as exc:
        spell_failed = True
        print(f'run-loop: {exc}; the run\'s spelling is unchecked', file=sys.stderr)
    unsplit = unsplit_ids(root, chunks)
    listed = root / 'tmp/runs' / f'{name}.unsplit.txt'
    listed.write_text(''.join(i + '\n' for i in unsplit), encoding='utf-8')
    print(f'unsplit: {len(unsplit)} pairs to undo -> {listed.relative_to(root)}')
    # A mod layer's verdicts go to its own table, on the lines its plugin
    # places (tools/checks/player_sex.py#layer_index); it has no pair table.
    mod = layout.layer(layer).mod is not None
    verdicts = verdict_lines(root, ready, disputes)
    judged = root / 'tmp/runs' / f'{name}.player-sex.json'
    judged.write_text(json.dumps(verdicts, ensure_ascii=False, indent=1) + '\n',
                      encoding='utf-8')
    print(f'player-sex: {len(verdicts)} edited lines -> {judged.relative_to(root)}')
    verdicts_failed = False
    if verdicts:
        step('dry-running the player-sex verdicts')
        proc = runner(review_cmd(str(judged.relative_to(root)), name, layer, True))
        print((proc.out + proc.err).rstrip())
        if proc.code != 0:
            verdicts_failed = True
            print('run-loop: player_sex_review run --dry-run failed; the verdicts cannot '
                  'be written', file=sys.stderr)
    print(summary(chunks, None if spell_failed else len(unknown), len(unsplit), verdicts))
    subject, body = commit_draft(run_token(args.run) if args.run else next_run_id(root),
                                 workflow, chunks, len(unsplit))
    print(f'draft commit subject: {subject}')
    print(f'draft commit body: {body}')

    if not args.apply:
        return 1 if blocked or spell_failed or verdicts_failed else 0
    if verdicts_failed:
        print('run-loop: nothing applied; the player-sex verdicts must be writable',
              file=sys.stderr)
        return 1
    if spell_failed:
        print('run-loop: nothing applied; spell-batch must run on the verified files',
              file=sys.stderr)
        return 1
    if blocked:
        print('run-loop: nothing applied; every chunk must have a verified file, '
              'a verify result and a passing dry-run', file=sys.stderr)
        return 1
    if disputes and not args.decided:
        print('run-loop: nothing applied; decide the disputes, patch the verified '
              'files, then pass --decided', file=sys.stderr)
        return 1
    step(f'applying {len(ready)} chunks in one process')
    proc = runner(apply_cmd([c.verified for c in ready], layer, False, forced))
    found = sections(proc.out)
    # A mod layer writes the files that touch no other at once, so the
    # written ones need not lead the list (tools/edit/batch.py#apply_all).
    applied = [c.verified for c in ready
               if c.verified in found and found[c.verified].code == 0]
    stopped = [c.verified for c in ready if c.verified not in applied]
    if stopped:
        failed = [path for path in stopped if path in found]
        for path in failed:
            print(found[path].out, end='', file=sys.stderr)
        if not failed:
            print(proc.out + proc.err, end='', file=sys.stderr)
        print(f'run-loop: apply failed on {(failed or stopped)[0]}; already written: '
              + (', '.join(applied) or 'none'), file=sys.stderr)
        return 1
    from tools.mods.names import PRUNED
    for c in ready:
        said = found[c.verified].out.strip().splitlines() or ['']
        # The descendants' name rows the apply deleted, for the commit body.
        for line in said:
            if line.startswith(PRUNED):
                print(line)
        print(f'{c.verified}: ' + said[-1])
    if verdicts:
        step('writing the player-sex verdicts')
        proc = runner(review_cmd(str(judged.relative_to(root)), name, layer, False))
        print((proc.out + proc.err).rstrip())
        if proc.code != 0:
            print('run-loop: the batches are applied but the player-sex verdicts are not '
                  f'written; rerun: {" ".join(review_cmd(str(judged.relative_to(root)), name, layer, False))}',
                  file=sys.stderr)
            return 1
    edited = [] if mod else edited_ids(root, ready, unsplit)
    if edited:
        synced = root / 'tmp/runs' / f'{name}.sync.txt'
        synced.write_text(''.join(i + '\n' for i in edited), encoding='utf-8')
        command = sync_cmd(str(synced.relative_to(root)), layer)
        proc = runner(command)
        print((proc.out + proc.err).rstrip())
        if proc.code != 0:
            print('run-loop: the batches are applied but a player-sex pair was refused; fix it, '
                  f'then rerun: {" ".join(command)}', file=sys.stderr)
            return 1
    plan: JsonObject | None = workflow['run'].get('plan')
    if unsplit:
        print(f'run-loop: {len(unsplit)} pairs to undo before the check set: '
              f'python3 -m tools.checks.player_sex unsplit --ids-file '
              f'{listed.relative_to(root)} --layer {layer}, a none verdict for each '
              f'(player_sex_review none), then just check {layer}'
              + (f', then {" ".join(finished_cmd(layer, plan))}' if plan else ''))
        return 0
    if args.no_checks:
        return 0 if plan is None or finished(layer, plan, runner) else 1
    receipt = (layout.tmp(layer) / 'checks' / name).relative_to(layout.root)
    step('running the check set')
    proc = runner(check_cmd(layer, str(receipt)))
    print('\n'.join((proc.out + proc.err).strip().splitlines()[-8:]))
    # After the check set, whose build the proof then reads.
    if plan is not None and not finished(layer, plan, runner):
        return 1
    return proc.code


def main(argv: Sequence[str] | None = None, runner: Runner = run_command,
         root: Path = ROOT) -> int:
    # No abbreviations: `--journal` is a prefix of `--journals-root` (RUN-A389).
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('prepare', help='extract a run and write the workflow args',
                       allow_abbrev=False)
    p.add_argument('prefix', help='unit prefix (mw-mq, mw-quest, ...) or "book"')
    p.add_argument('first', type=int)
    p.add_argument('last', type=int)
    p.add_argument('--width', type=int, default=2, help='unit number width (mw-quest uses 3)')
    p.add_argument('--brief', required=True)
    p.add_argument('--what', required=True)
    p.add_argument('--writer', default='opus', choices=('opus', 'sonnet'),
                   help='opus for every prose-pass batch (DEC-0051)')
    p.add_argument('--layer', help='the layer the run edits (default: the root layer)')
    for name, what in (('kinds', 'string kinds, e.g. name,literal'),
                       ('types', 'record types'), ('reasons', 'reasons, e.g. new,changed')):
        p.add_argument(f'--{name}', help=f'a mod layer: the comma-separated {what} to '
                       'select (tools/mods/strings.py)')
    for name in ('journal', 'topic'):
        p.add_argument(f'--{name}', action='append', default=[], metavar='ID',
                       help=f'a mod layer: select the strings of this {name}, by its English '
                       'id; repeatable (tools/mods/quests.py)')
    p.add_argument('--unit', action='append', default=[], metavar='ID',
                   help='a mod layer: select the strings of this unit of the unit plan; '
                   'repeatable (tools/mods/units.py)')
    p.add_argument('--part', action='append', default=[], choices=('quests', 'topics'),
                   help='a mod layer: select every unit of this part of the unit plan')
    p.add_argument('--ids', metavar='FILE', help='a mod layer: only the records this file '
                   'lists, one id or Type:id a line (tools/mods/strings.py#read_ids)')
    p.add_argument('--topics-unnamed', action='store_true',
                   help="a mod layer: its English mod's topics with no Spanish id yet "
                   '(tools/mods/topic_ids.py)')
    p.add_argument('--topic-order', metavar='TSV',
                   help='with --topics-unnamed: only the topics of this file, in its order')
    p.add_argument('--chunk', type=int, help='a mod layer: items per chunk at most')
    p.add_argument('--words', type=int, help='a mod layer: English words per chunk at most, '
                   'in place of the byte budget; a longer item is a chunk alone')
    f = sub.add_parser('finish', help='disputes, dry-run, spelling, commit draft; apply and check',
                       allow_abbrev=False)
    f.add_argument('sources', nargs='+', metavar='ARGS_OR_CHUNK',
                   help='tmp/runs/<name>.args.json from prepare, or the chunk paths '
                        'of a batch set made without it')
    f.add_argument('--name', help="with chunk paths: the run's name (default: the "
                   "chunks' shared stem)")
    f.add_argument('--layer', help='with chunk paths: the layer they edit '
                   '(default: the root layer)')
    f.add_argument('--journal', action='append', default=[],
                   help='a workflow journal.jsonl, in launch order (default: found)')
    f.add_argument('--journals-root', help=argparse.SUPPRESS)
    f.add_argument('--apply', action='store_true', help="write the layer's plugins and run the checks")
    f.add_argument('--decided', action='store_true',
                   help='the disputes are decided and the verified files patched')
    f.add_argument('--force', action='append', default=[], metavar='VERIFIED',
                   help='apply this verified file with batch.py --force')
    f.add_argument('--no-checks', action='store_true', help='skip the check set after apply')
    f.add_argument('--run', help='the run id of the draft commit subject, an A and a number '
                   '(default: the next one after every run id in git log)')
    args = parser.parse_args(argv)
    if args.cmd == 'prepare':
        return prepare(args, root, runner)
    return finish(args, root, runner)


if __name__ == '__main__':
    # A log file gets each line as it is printed, not when the run ends (TOOL-0732).
    sys.stdout.reconfigure(line_buffering=True)  # type: ignore[union-attr]
    raise SystemExit(main())
