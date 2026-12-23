"""A fixture tree with a core layer and a mod layer, written as the real one is.

Core translates one master `M` in the plugin directory `M (es)`: it renames
the topic `rumors` to `rumores` (a DELETED stub, then the Spanish topic,
with the first line's id regenerated as `A2`) and keeps the topic `kept`;
it writes no cell, as core writes none (DEC-0634). The mod
layer `ed` (plugin `Mod.ESP`) changes the logic of the script `scr`, adds a
script `new` to the NPC `bob`, and changes lines of both topics. Its source
file is never converted: its dump is written where tools/mods/source.py
looks for it, under its sha256.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Any

from fixture_layers import Declared, build, build_plugins, write
from tools import layout
from tools.mods import source as mod_source, store as mod_store

Record = dict[str, Any]

MASTER = 'M'
PLUGIN_DIR = 'M (es)'
MOD = 'Mod.ESP'
# The plugin the layer ships on the English mod (tools/layout.py#overlay_name).
OVERLAY = 'Mod (es).esp'
CORE_SIZE = 1234


def topic(tid: str, deleted: bool = False) -> Record:
    return {'type': 'Dialogue', 'flags': 'DELETED' if deleted else '', 'id': tid,
            'dialogue_type': 'Topic'}


def info(iid: str, prev: str, text: str, nxt: str = '', **extra: Any) -> Record:
    rec: Record = {'type': 'DialogueInfo', 'flags': '', 'id': iid, 'prev_id': prev,
                   'next_id': nxt,
                   'data': {'dialogue_type': 'Topic', 'disposition': 0, 'speaker_rank': -1,
                            'speaker_sex': 'Any', 'player_rank': -1},
                   'speaker_id': '', 'speaker_race': '', 'speaker_class': '',
                   'speaker_faction': '', 'speaker_cell': '', 'player_faction': '',
                   'sound_path': '', 'text': text, 'filters': [], 'script_text': ''}
    rec.update(extra)
    return rec


def not_cell(value: str, index: int = 0) -> Record:
    return {'index': index, 'filter_type': 'NotCell', 'function': 'NotCell',
            'comparison': 'Equal', 'id': value, 'value': {'type': 'Integer', 'data': 1}}


def pc_sex(value: int, index: int = 5) -> Record:
    return {'index': index, 'filter_type': 'Function', 'function': 'PcSex',
            'comparison': 'Equal', 'id': '', 'value': {'type': 'Integer', 'data': value}}


def interior(name: str, objects: list[str], deleted: bool = False) -> Record:
    return {'type': 'Cell', 'flags': 'DELETED' if deleted else '', 'name': name,
            'data': {'flags': 'IS_INTERIOR', 'grid': [0, 0]},
            'references': [{'id': o, 'refr_index': n, 'translation': [float(n), 0.0, 0.0]}
                           for n, o in enumerate(objects)]}


def exterior(name: str, grid: tuple[int, int]) -> Record:
    return {'type': 'Cell', 'flags': '', 'name': name,
            'data': {'flags': 'HAS_WATER', 'grid': list(grid)}, 'references': []}


def land(grid: tuple[int, int]) -> Record:
    return {'type': 'Landscape', 'flags': '', 'grid': list(grid), 'landscape_flags': ''}


def unsupported() -> Record:
    """A record of a kind the generator has no key for."""
    return {'type': 'Unknown', 'flags': ''}


def path_grid(cell: str, grid: tuple[int, int]) -> Record:
    return {'type': 'PathGrid', 'flags': '', 'cell': cell,
            'data': {'grid': list(grid), 'granularity': 1024, 'point_count': 0},
            'points': [], 'connections': []}


def script(sid: str, *lines: str) -> Record:
    return {'type': 'Script', 'flags': '', 'id': sid,
            'header': {'num_shorts': 0}, 'bytecode': '', 'text': '\r\n'.join(
                [f'Begin {sid}', *lines, 'End'])}


def npc(nid: str, name: str, **extra: Any) -> Record:
    rec: Record = {'type': 'Npc', 'flags': '', 'id': nid, 'name': name, 'script': '',
                   'race': 'Breton'}
    rec.update(extra)
    return rec


def header(masters: list[list[Any]], **extra: Any) -> Record:
    rec: Record = {'type': 'Header', 'flags': '', 'version': 1.3, 'file_type': 'Esp',
                   'author': '', 'description': '', 'num_objects': 0, 'masters': masters}
    rec.update(extra)
    return rec


# A Scout, so the mod's Scout line k2 has a speaker in the game
# (tools/links/topic_collisions.py#Actors.witness): in core, and appended
# to `english()` by the tests that check k2's English links.
SCOUT: Record = {'type': 'Npc', 'flags': '', 'id': 'scout', 'name': 'Scout', 'script': '',
                 'race': 'Nord', 'class': 'Scout'}


def english() -> list[Record]:
    return [header([], file_type='Esm'),
            script('scr', 'MessageBox "Hello there."', 'PlaceAtPC "thing" 1 1 1'),
            npc('bob', 'Bob'),
            interior('Hall', ['a', 'b']), interior('Hallway', ['c']),
            topic('rumors'),
            info('a', '', 'Rumor A.', 'b'), info('b', 'a', 'Rumor B.', 'c'),
            info('c', 'b', 'Rumor C.'),
            topic('kept'), info('k1', '', 'Kept one.', 'k2'), info('k2', 'k1', 'Kept two.')]


def core() -> dict[str, list[Record]]:
    """The core plugin directory's files, by path inside it."""
    return {
        '00_Header.json': [header([[f'{MASTER}.esm', 100]])],
        '01_Script.json': [script('scr', 'MessageBox "Hola."', 'PlaceAtPC "thing" 1 1 1')],
        '02_Npc.json': [npc('bob', 'Bob'), SCOUT],
        '04_Dialogue/0000_rumors.json': [topic('rumors', deleted=True)],
        '04_Dialogue/0001_rumores.json': [
            topic('rumores'), info('A2', '', 'Rumor A es.', 'b'),
            info('b', 'A2', 'Rumor B es.', 'c'), info('c', 'b', 'Rumor C es.')],
        '04_Dialogue/0002_kept.json': [
            topic('kept'), info('k1', '', 'Uno.', 'k2'), info('k2', 'k1', 'Dos.')],
    }


def source() -> list[Record]:
    """The English mod: the records it changes, in file order."""
    return [header([[f'{MASTER}.esm', 100]], author='Ann', description='A mod.'),
            script('scr', 'short x', 'MessageBox "Hello there."', 'PlaceAtPC "thing" 1 1 1'),
            script('new', 'short y'),
            npc('bob', 'Bob', script='new'),
            topic('rumors'),
            info('a', '', 'Rumor A.', 'b', filters=[not_cell('Hallway')]),
            info('b', 'a', 'Rumor B.', 'c', speaker_race='Imperial'),
            topic('kept'), info('k2', 'k1', 'Kept two.', speaker_class='Scout')]


def own(rtype: str, rid: str, english: dict[str, str] | None = None, *,
        literals: dict[str, dict[str, str]] | None = None, note: str = '',
        **fields: Any) -> Record:
    """One store record (tools/mods/store.py): `fields` are the owned
    Spanish fields and `english` the mod's English each translates."""
    rec: Record = {'type': rtype} if rtype == 'Header' else {'type': rtype, 'id': rid}
    rec.update(fields)
    if english:
        rec[mod_store.ENGLISH] = {k: mod_store.fingerprint(v) for k, v in english.items()}
    if literals:
        rec[mod_store.LITERALS] = literals
    if note:
        rec[mod_store.NOTE] = note
    return rec


def header_own(records: list[Record]) -> Record:
    """The header description ours, as a mod layer needs it."""
    return own('Header', '', {'description': str(records[0]['description'])},
               description='Un mod.')


def write_store(tree: layout.Tree, layer: str, records: list[Record],
                topics: dict[str, str] | None = None) -> None:
    """Write a store: `records` by file; an INFO record names its topic in a
    `_topic` key, which is dropped (`topics` gives each topic's type)."""
    home = mod_store.home(tree, layer)
    for path in home.glob('*.json'):
        path.unlink()
    files: dict[str, list[tuple[str, Record]]] = {}
    for rec in records:
        rec = dict(rec)
        topic = str(rec.pop('_topic', ''))
        files.setdefault(mod_store.file_for(rec['type']), []).append((topic, rec))
        if topic:
            files[mod_store.file_for('Dialogue')].append(
                (topic, mod_store.topic_record(topic, (topics or {}).get(topic, 'Topic'))))
    for name, part in files.items():
        unique = {(t, json.dumps(r, sort_keys=True)): (t, r) for t, r in part}
        mod_store.write_file(home / name, list(unique.values()))


def write_source(tree: layout.Tree, layer: str, records: list[Record],
                 pin: bool = True) -> Path:
    """Put a source in place: its bytes, its dump under their sha256 and,
    with `pin`, a pin that matches it, under the layer's English mod name."""
    data = json.dumps(records, sort_keys=True).encode('utf-8')
    sha = hashlib.sha256(data).hexdigest()
    name = str(tree.layer(layer).mod)
    path = tree.source(layer) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    dump = mod_source.dump_path(tree, layer, sha)
    write(dump, json.dumps(records))
    if pin:
        mod_source.write_pin(tree.place(layer, 'mod-source'), mod_source.Pin(
            name, 'https://example.org/mod', '1.0', sha, len(data), '',
            mod_source.fingerprints(records)))
    return path


def sized_masters(tree: layout.Tree, data: Path) -> None:
    """Rewrite each mod layer's source, in tree order, so its header records
    each master at the size `mod-source` compares it with
    (tools/checks/mod_source.py#master_sizes): another mod layer's pin
    size, else the size of the file under `data`, the fixture's MW_DATA."""
    owners = {str(item.mod).lower(): item.id for item in tree.mods()}
    for item in tree.mods():
        dump = mod_source.dump_path(tree, item.id, mod_source.pin_of(tree, item.id).sha256)
        if not dump.is_file():
            continue
        records = json.loads(dump.read_text(encoding='utf-8'))
        for master in records[0].get('masters') or []:
            owner = owners.get(str(master[0]).lower())
            path = data / str(master[0])
            if owner is not None:
                master[1] = mod_source.pin_of(tree, owner).size
            elif path.is_file():
                master[1] = path.stat().st_size
        dump.unlink()
        write_source(tree, item.id, records)


def make(root: Path, records: list[Record] | None = None,
         core_files: dict[str, list[Record]] | None = None,
         store: list[Record] | None = None,
         extra: list[Declared] | None = None, draft: bool = False,
         author: str | None = None, plain_links: bool = False,
         after: list[str] | None = None, donors: list[str] | None = None,
         leaves_to: str | None = None) -> layout.Tree:
    """The fixture tree under `root`; `draft` makes `ed` a draft layer,
    `author` gives it its own header author, `plain_links` lets its
    topics link by plain matching (DEC-0720), `after` names the layers
    of `extra` it loads after, `donors` those it takes Spanish from and
    `leaves_to` the one it leaves the records they share to."""
    tree = build(root, Declared('core', masters=[MASTER], plugins=[(PLUGIN_DIR, MASTER)]),
                 Declared('ed', parent='core', mod=MOD, draft=draft, author=author,
                          plain_links=plain_links, after=after or [], donors=donors or [],
                          leaves_to=leaves_to),
                 *(extra or []))
    write(tree.english(MASTER), json.dumps(english()))
    for inside, recs in (core_files or core()).items():
        write(tree.plugin_dirs('core')[0] / inside, json.dumps(recs, ensure_ascii=False))
    write(tree.place('core', 'topics'),
          '# master\tkind\ttopic_en\ttopic_es\tnote\n'
          f'{MASTER}\tTopic\tkept\tkept\t\n{MASTER}\tTopic\trumors\trumores\t\n')
    write(tree.aligned('core').with_name('aligned.ids.tsv'),
          'topic\tid\ten_topic\ten_id\tlayer\nrumores\tA2\trumors\ta\tcore\n')
    build_plugins(tree, 'core')
    out = tree.out('core') / f'{PLUGIN_DIR}.esp'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(b'x' * CORE_SIZE)
    records = copy.deepcopy(records if records is not None else source())
    write_source(tree, 'ed', records)
    write_store(tree, 'ed', store if store is not None else [header_own(records)])
    write(tree.place('ed', 'leeme'), 'Mod en español @VERSION@\n')
    return tree


def write_shipped(tree: layout.Tree, layer: str, records: list[Record]) -> list[Record]:
    """Write beside the built records what a build of `records` ships
    (tools/mods/generate.py#shipped_json), and return it."""
    from tools.mods import generate, overlay
    from tools.mods.renames import Maps
    english, size = overlay.english_file(tree, layer)
    try:
        shipped = overlay.records(records, english, size,
                                  overlay.core_keys(Maps(tree, layer).parent_files))
    except overlay.OverlayError:
        shipped = records  # a fixture's broken records ship as they are
    write(generate.shipped_json(tree, layer), json.dumps(shipped, ensure_ascii=False))
    return shipped


def plugin_source(tree: layout.Tree, layer: str, plugged: list[Any]) -> Path:
    """Put a plugin file of `plugged` (tests/fixture_esp.py) in place of the
    layer's English source, so danmw-inspect can read it, and pin it with
    the source's records as they are."""
    import fixture_esp as esp
    records = mod_source.load(tree, layer).records
    path = esp.plugin(tree.source(layer) / str(tree.layer(layer).mod), [f'{MASTER}.esm'], plugged)
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    write(mod_source.dump_path(tree, layer, sha), json.dumps(records))
    mod_source.write_pin(tree.place(layer, 'mod-source'), mod_source.Pin(
        path.name, 'https://example.org/mod', '1.0', sha, path.stat().st_size, '',
        mod_source.fingerprints(copy.deepcopy(records))))
    return path
