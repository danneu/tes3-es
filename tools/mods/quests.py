"""Which of a mod's lines a journal or a topic takes, and in what groups.

`strings list`, `strings units` and `batch extract --layer <mod layer>` take
`--journal` and `--topic`, each an id the English mod spells, repeatable
(tools/mods/strings.py#Selection). `picks` turns them into the mod's records:

  a journal  its entries, then every line whose filters or result script
             name it, then every Script whose text does
  a topic    every line of that dialogue (a topic, or `Greeting 5`)

A record two selectors take goes to the first. Each pick is in the `group`
of its selector and in a `block`: the journal or topic it is a line of, or
`Script`. A chunk keeps a group whole, and cuts one it cannot hold between
blocks (tools/mods/batch.py#runs). The unit plan of a whole layer gives its
own groups and blocks as the same two columns of a `strings list` TSV.
"""
from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
import re
from typing import Any

from tools.mods.merge import deleted, fold
from tools.mods.source import record_key

Record = dict[str, Any]

# A script's command or test on a journal, and the id it names. A quoted
# text is matched whole first, so a word "journal" inside a Choice or a
# MessageBox names nothing.
JOURNAL_CALL = re.compile(r'"[^"\n]*"|\b(?:journal|setjournalindex|getjournalindex)\b[\s,]*'
                          r'(?:"([^"]+)"|([^\s,"()]+))', re.I)


@dataclass(frozen=True)
class Pick:
    """Where a picked record goes: its selector, and its journal or topic."""
    group: str
    block: str


def script_journals(text: str) -> list[str]:
    """The journals a script names, as it spells them, its comments aside."""
    code = '\n'.join(line.partition(';')[0] for line in text.splitlines())
    return list(dict.fromkeys(quoted or bare for quoted, bare in JOURNAL_CALL.findall(code)
                              if quoted or bare))


def line_journals(rec: Record) -> list[str]:
    """The journals a line names: those its filters test, then those its
    result script sets or tests."""
    tested = [str(flt.get('id') or '') for flt in rec.get('filters') or []
              if flt.get('filter_type') == 'Journal']
    found = tested + script_journals(str(rec.get('script_text') or ''))
    out: dict[str, str] = {}
    for name in found:
        if name:
            out.setdefault(fold(name), name)
    return list(out.values())


def dialogue(records: Sequence[Record]) -> Iterator[tuple[Record, Record]]:
    """Each live INFO with its dialogue."""
    dial: Record | None = None
    for rec in records:
        if rec.get('type') == 'Dialogue':
            dial = rec
        elif rec.get('type') == 'DialogueInfo' and dial is not None and not deleted(rec):
            yield rec, dial


def picks(records: Sequence[Record], journals: Sequence[str], topics: Sequence[str]
          ) -> dict[str, Pick]:
    """Pin key -> pick of every record of the mod the selectors take, in
    the order a batch holds them: by selector, a journal's entries before
    its lines, then in the mod's order, each block's lines together. An id
    no dialogue of the mod has is an error, as is one of the other kind."""
    kinds = {fold(rec['id']): str(rec.get('dialogue_type')) for rec in records
             if rec.get('type') == 'Dialogue'}
    for name in journals:
        if kinds.get(fold(name)) != 'Journal':
            raise ValueError(f'the mod has no journal {name!r}')
    for name in topics:
        if kinds.get(fold(name), 'Journal') == 'Journal':
            raise ValueError(f'the mod has no topic {name!r}')
    of_journal: dict[str, list[tuple[str, str]]] = {fold(name): [] for name in journals}
    of_topic: dict[str, list[tuple[str, str]]] = {fold(name): [] for name in topics}
    for rec, dial in dialogue(records):
        topic, key = str(dial['id']), record_key(rec, str(dial['id']))
        if fold(topic) in of_topic:
            of_topic[fold(topic)].append((key, topic))
        if str(dial.get('dialogue_type')) == 'Journal':
            if fold(topic) in of_journal:
                of_journal[fold(topic)].append((key, topic))
            continue
        for name in dict.fromkeys(map(fold, line_journals(rec))):
            if name in of_journal:
                of_journal[name].append((key, topic))
    if of_journal:
        for rec in records:
            if rec.get('type') == 'Script' and not deleted(rec):
                for name in dict.fromkeys(map(fold, script_journals(str(rec.get('text') or '')))):
                    if name in of_journal:
                        of_journal[name].append((record_key(rec, ''), 'Script'))
    out: dict[str, Pick] = {}
    for group, found in ([(name, of_journal[fold(name)]) for name in journals]
                         + [(name, of_topic[fold(name)]) for name in topics]):
        # A journal's own entries first, whichever place its dialogue has.
        blocks = list(dict.fromkeys(block for _key, block in found))
        for key, block in sorted(found, key=lambda item: (
                fold(item[1]) != fold(group), blocks.index(item[1]))):
            out.setdefault(key, Pick(group, block))
    return out
