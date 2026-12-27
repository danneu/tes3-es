"""The one owner of repository paths: layers, their parts, outputs and docs.

A layer exists if and only if `layers/<id>/layer.toml` exists
(plan/261020-0900/I2). This module parses every declaration once, checks
the ancestry, and says where each part of a layer lives, where the shared
English dumps and the per-layer outputs go, and where the docs a tool reads
are. No other tool spells those paths (plan/261020-0900/I1, D3); a tool
asks here, or is handed a layer id and asks here. An unknown layer, a
missing declaration or a part a layer lacks is an error, never a guess.

Run as `python3 -m tools.layout <query> [layer]` for the justfile and the
shell tools; `python3 -m tools.layout --help` lists the queries.
"""
from __future__ import annotations

import argparse
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from functools import cache
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tomllib

from tools.repo import ROOT

LAYERS_DIR = 'layers'
DECLARATION = 'layer.toml'
LAYER_ID = re.compile(r'[a-z0-9][a-z0-9._-]*')
# A layer's DEV tag: capitals and digits, a capital first (tools/checks/deviations.py).
DEVIATION_TAG = re.compile(r'[A-Z][A-Z0-9]*')

# How a part is shared down the ancestry (plan/261020-0900/D4): an own part
# is read for its layer alone; an inherited part is read as the union of
# every layer of the ancestry that has it, parents first.
# Words shared by several layers, such as one language's, are the
# root layer's inherited parts, not a shared top-level folder.
OWN = 'own'
INHERITED = 'inherited'


# How tools/edit/changed.py reads a part whose text the player sees
# (`Shown`), each form a reader there (tools/edit/changed.py#FORMS): JSON
# records, a cell-names or names table, l10n YAML keys, a table's rows
# (comments left out), or a plain file's lines.
RECORDS = 'records'
CELLS = 'cells'
NAMES = 'names'
YAML = 'yaml'
ROWS = 'rows'
LINES = 'lines'


@dataclass(frozen=True)
class Shown:
    """A part whose text reaches the player, which `just changed` lists in
    its `form`."""
    form: str


@dataclass(frozen=True)
class Unlisted:
    """A part `just changed` does not list, and why: the player never sees
    its text, or another part lists it."""
    why: str


# The reasons several parts share.
KEEP = Unlisted('findings a check accepts, or data it reads; nothing ships it')
VOICE = Unlisted('an input of voice synthesis; the shipped clips are `audio`, not text')
TOOL_INPUT = Unlisted('the input of a tool that writes the records, which list the result')


@dataclass(frozen=True)
class Part:
    """Where one part of a layer lives, relative to the layer's home, and
    whether the player sees its text. Every part must say (`shown`), so a new
    part cannot slip past `just changed` (tools/edit/changed.py)."""
    path: str
    scope: str = OWN
    shown: Shown | Unlisted = field(kw_only=True)


# The per-layer convention: every part a layer can have.
PARTS: dict[str, Part] = {
    'plugins': Part('plugins', shown=Shown(RECORDS)),
    'ini': Part('ini', shown=Shown(RECORDS)),
    'ini-source': Part('ini/Morrowind.json',
                       shown=Unlisted('the file of `ini` the build reads, which `ini` lists')),
    'assets': Part('assets', shown=Unlisted('the folder of the asset parts; its own files are '
                                            'built art and fonts, whose text `bookart` and '
                                            '`buttons` list')),
    'ini-built': Part('assets/Morrowind.ini',
                      shown=Unlisted('built from `ini-source`, which `ini` lists')),
    'audio': Part('assets/Sound/Vo', shown=Unlisted('recorded clips, not text')),
    'l10n': Part('assets/l10n', shown=Shown(YAML)),
    # The book pictures the layer ships, and the SVG a mod layer's are drawn
    # from (tools/build/bookart.py; core's come from its `bookart` table).
    'pictures': Part('assets/Bookart', shown=Unlisted('drawn from `bookart` or `picture-svg`')),
    'picture-svg': Part('bookart', shown=Unlisted('drawings whose words are outlines')),
    # A set head's OpenMW Lua scripts, its in-game warning (tools/mods/guard.py).
    'scripts': Part('assets/scripts', shown=Shown(LINES)),
    # The default font's MyGUI resource; its stem is the Fonts_Font_0 value,
    # and the .ttf and the licence sit beside it (tools/build/font.py).
    'font': Part('assets/Fonts/TES3ES_Cards.omwfont', shown=Unlisted('glyph shapes, not text')),
    'terms': Part('terms/collection.json',
                  shown=Unlisted('the glossary the tools read; its words ship in the records')),
    'term-ledger': Part('terms/legacy', shown=Unlisted('the frozen old glossary')),
    'migration-report': Part('terms/legacy/migration-report.json',
                             shown=Unlisted('a report on the old glossary')),
    'topics': Part('topics.tsv', shown=Shown(ROWS)),
    'links': Part('links.tsv',
                  shown=Unlisted('the links a check holds the lines to; the markers are in '
                                  'the records')),
    # The characters that own the voices (tools/voice/characters.py) and
    # the respellings, read along the ancestry, the nearer layer winning: a
    # mod layer speaks with core's characters (plan/261103-1304/D5).
    'characters': Part('voice/characters.json', INHERITED, shown=VOICE),
    'voice-provenance': Part('voice/provenance.json', shown=VOICE),
    'voice-progress': Part('voice/progress.svg', shown=Unlisted('a chart of the voice work')),
    # Per-line tone and direction overrides (tools/voice/tones.py).
    'voice-tones': Part('voice/tones.tsv', shown=VOICE),
    # Invented names respelled for synthesis (tools/voice/pronounce.py).
    'voice-pronunciations': Part('voice/pronunciations.tsv', INHERITED, shown=VOICE),
    # The English and Spanish of clips no record or Say line plays
    # (tools/voice/unscripted.py, TOOL-0598).
    'voice-unscripted': Part('voice/unscripted.tsv', shown=VOICE),
    # The Says whose clip speaks the MessageBox before them, read along the
    # ancestry: a mod's copy of the script plays the same clip
    # (tools/voice/box_says.py).
    'voice-box-says': Part('voice/box-says.tsv', INHERITED, shown=VOICE),
    # The spoken videos' lines, mix settings and promoted clips, from
    # which the build makes the Spanish videos
    # (tools/video/table.py, plan/261107-1250/D1).
    'video': Part('video',
                  shown=Unlisted('the spoken videos\' lines and mix, from which the build makes '
                                  'video, not text')),
    'leeme': Part('dist/LEEME.txt', shown=Shown(LINES)),
    # The bundle's player notes (tools/build/release.py#assemble_bundle).
    'leeme-bundle': Part('dist/LEEME-completo.txt', shown=Shown(LINES)),
    # The Nexus Mods page: its text, header and screenshots, and the
    # scripts that make them.
    'nexus': Part('nexus', shown=Unlisted('the mod\'s page on Nexus Mods, not the game')),
    'coverage-keep': Part('keep/coverage-keep.tsv', shown=KEEP),
    'dupes-keep': Part('keep/dupes-keep.tsv', shown=KEEP),
    'link-keep': Part('keep/link-keep.tsv', shown=KEEP),
    'esm-drift-keep': Part('keep/esm-drift-keep.tsv', shown=KEEP),
    'twins-keep': Part('keep/twins-keep.tsv', shown=KEEP),
    'typography-keep': Part('keep/typography-keep.tsv', shown=KEEP),
    # Spoken lines whose masculine words are not about their speaker
    # (tools/checks/speaker_sex.py).
    'speaker-sex-keep': Part('keep/speaker-sex-keep.tsv', shown=KEEP),
    # Titles before a name whose sex is no fault (tools/checks/named_sex.py).
    'named-sex-keep': Part('keep/named-sex-keep.tsv', shown=KEEP),
    # Names in prose that rightly differ from their record's, or another
    # sense of the name (tools/terms/name_mentions.py).
    'name-mentions-keep': Part('keep/name-mentions-keep.tsv', shown=KEEP),
    # Voiced lines knowingly left saying other words than their Spanish clip
    # (tools/checks/voice_text.py).
    'voice-text-keep': Part('keep/voice-text-keep.tsv', shown=KEEP),
    # Lines whose audience differs between shipped builds on one text, each
    # judged to read right to every player who hears it
    # (tools/checks/audience.py).
    'audience-keep': Part('keep/audience-keep.tsv', shown=KEEP),
    # Cell name parts that show another Spanish part than the rest of the
    # chain's, each a difference in kind (tools/tree/cell_parts.py, DEC-0631).
    'cell-parts-keep': Part('keep/cell-parts-keep.tsv', shown=KEEP),
    # A mod layer's own cells that keep their English name, each with why
    # (tools/mods/cells.py#kept_problems).
    'cell-names-kept': Part('keep/cell-names-kept.tsv', shown=KEEP),
    # A mod layer's scripts that name a holding cell yet move no player
    # there, each pinned with why (tools/mods/cells.py#hold_problems).
    'hold-keep': Part('keep/hold-keep.tsv', shown=KEEP),
    # Topic ids the layer's last release shipped that its registry may drop,
    # each with why (tools/links/topics.py#shipped_problems).
    'shipped-topics-keep': Part('keep/shipped-topics-keep.tsv', shown=KEEP),
    'ratchet': Part('keep/ratchet.tsv', shown=KEEP),
    'links-baseline': Part('keep/links-baseline.tsv', shown=KEEP),
    'variety-keep': Part('keep/variety-keep.txt', shown=KEEP),
    'spell-nofix': Part('keep/spell-nofix.txt', shown=KEEP),
    'spell-skip': Part('keep/spell-skip.txt', shown=KEEP),
    'spell-allow': Part('keep/spell-allow.txt', INHERITED, shown=KEEP),
    'variety-lexicon': Part('keep/variety-lexicon.tsv', INHERITED, shown=KEEP),
    # Fixed English phrases copied word for word: the rows of `typography`'s
    # `calque` rule (tools/checks/typography.py#calque_rows).
    'calque-lexicon': Part('keep/calque-lexicon.tsv', INHERITED, shown=KEEP),
    'twins-sex-words': Part('keep/twins-sex-words.tsv', INHERITED, shown=KEEP),
    'proper-nouns': Part('tables/proper-nouns.tsv', INHERITED, shown=TOOL_INPUT),
    'case-exceptions': Part('tables/case-exceptions.tsv', shown=TOOL_INPUT),
    'prose-plan': Part('tables/prose-plan.tsv', shown=TOOL_INPUT),
    'book-sections': Part('tables/book-sections.tsv', shown=TOOL_INPUT),
    'font-coverage': Part('tables/font-coverage.txt',
                          shown=Unlisted('glyph data the font tools write and the checks read')),
    'font-widths': Part('tables/font-widths.txt',
                        shown=Unlisted('glyph data the font tools write and the checks read')),
    # The book and journal buttons tools/build/buttons.py draws.
    'buttons': Part('tables/buttons.tsv', shown=Shown(ROWS)),
    # The scroll maps tools/build/bookart.py redraws.
    'bookart': Part('tables/bookart.tsv', shown=Shown(ROWS)),
    # The shown form of each explicit `@form#` link and its topic, built into
    # each plugin's .top (tools/links/phrase_forms.py, DEC-0388(2)).
    'phrase-forms': Part('tables/phrase-forms.tsv', INHERITED, shown=Shown(ROWS)),
    # The name the player sees for each cell whose name it changes, by the
    # cell's English name, from which the build writes each of core's
    # plugins' .cel (tools/tree/cell_names.py, tools/tree/cel_files.py,
    # plan/261112-1733/D1).
    'cell-names': Part('tables/cell-names.tsv', INHERITED, shown=Shown(CELLS)),
    # The lines split by player sex and the hashes their halves were
    # accepted with (tools/checks/player_sex.py, DEC-0388(1), (5)).
    'player-sex-pairs': Part('tables/player-sex-pairs.tsv',
                             shown=Unlisted('the hashes each split line was accepted with; its '
                                             'halves are in the records')),
    # One verdict per spoken line a player-sex sweep judged
    # (tools/checks/player_sex_review.py).
    'player-sex-reviewed': Part('tables/player-sex-reviewed.tsv',
                                shown=Unlisted('a sweep\'s verdicts, which a check reads')),
    # The errata log: each row one field of a vanilla record
    # the game's own data shows is wrong (DEC-0431). A layer that has
    # it gets the generated errata (tools/build/errata.py).
    'errata': Part('tables/errata.tsv',
                   shown=Unlisted('fixes to fields that are not text (DEC-0431)')),
    # The records of the errata log the owner lets yield when their base
    # lacks the filter slots their fix adds (tools/build/errata.py#judge).
    'errata-keep': Part('keep/errata-keep.tsv', shown=KEEP),
    # Every clean release: layer, version and the content hash of its
    # assembled folder, kept by the root layer for the whole tree
    # (tools/build/release.py).
    'releases': Part('tables/releases.tsv', shown=Unlisted('the record of each release')),
    # What a voiced line's recording says where its record says otherwise:
    # the English the line translates (tools/tree/said.py, DEC-0538).
    'said': Part('tables/said.tsv', INHERITED,
                 shown=Unlisted('the English a voiced line translates, which the checks read')),
    # A mod layer's rewrites of voiced lines its parent does not follow,
    # each with why (tools/tree/said.py#keep_rows).
    'said-keep': Part('keep/said-keep.tsv', shown=KEEP),
    # Our verdict on each Patch for Purists lead, so a new PfP version shows
    # what changed (tools/pfp/leads.py, tools/checks/pfp_leads.py).
    'pfp-leads': Part('tables/pfp-leads.tsv',
                      shown=Unlisted('our verdicts on Patch for Purists leads')),
    # A mod layer's pin of its English source: file, page, version, sha256,
    # size and one fingerprint per record (tools/mods/source.py).
    'mod-source': Part('mod/source.toml', shown=Unlisted('the pin of a mod\'s English source')),
    # A mod layer's format-only strings an Opus review cleared to take core's
    # Spanish (tools/mods/store.py#reviewed). A mod layer's own Spanish is
    # its `plugins` part, sparse records (tools/mods/store.py).
    'format-reviewed': Part('keep/format-reviewed.tsv', shown=KEEP),
    # Records two mod layers both emit, which the later one accepts
    # (tools/checks/layer_clash.py).
    'clash-keep': Part('keep/clash-keep.tsv', shown=KEEP),
    # Where the layer's shipped plugin behaves or reads differently from
    # its source beyond the translation, one `DEV-<TAG>-N` entry each
    # (tools/checks/deviations.py); `Layer.deviations` is the tag.
    'deviations': Part('DEVIATIONS.md',
                       shown=Unlisted('the doc of each deviation; `overrides` and the records '
                                       'carry them')),
    # A mod layer's declared changes to the mod's logic, each naming its
    # DEV entry (tools/mods/overrides.py).
    'overrides': Part('overrides.tsv', shown=Unlisted('changes to a mod\'s logic, not its text')),
    # A mod layer's destination for each use of a topic its parent renames
    # per master, with the English evidence (tools/mods/split_topics.py).
    'split-topics': Part('tables/split-topics.tsv', shown=Shown(ROWS)),
    # A mod layer's Spanish for an object name, once per English name and
    # kind (tools/mods/names.py).
    'names': Part('tables/names.tsv', shown=Shown(NAMES)),
    # A mod layer's script lines that name a record its `names` table keeps
    # English as unseen, each pinned with why no value reaches it
    # (tools/mods/names.py#script_problems).
    'unseen-keep': Part('keep/unseen-keep.tsv', shown=KEEP),
    # A mod layer's different English names that share one Spanish name on
    # purpose, each row pinned to the names it judged
    # (tools/terms/glossary.py#shared_spanish).
    'shared-names-keep': Part('keep/shared-names-keep.tsv', shown=KEEP),
}
# The folder of a layer's keep files: findings a check accepts, each row
# with its reason (tools/tree/reasons.py#KEEPS).
KEEP_DIR = 'keep'


def keep_parts() -> list[str]:
    """The parts that are keep files, in PARTS order."""
    return [name for name, part in PARTS.items() if part.path.split('/')[0] == KEEP_DIR]


# The label of each layer's errata, the plugin the root layer's errata log
# builds for that layer and that loads right after its plugins
# (plan/261111-1730/D8, `Tree.errata_plugin`). An errata is no
# `[[plugins]]` entry of layer.toml: every check would then read it as the
# translation of a master. Its name is the one exception to TOOL-0370(1).
ERRATA_LABEL = 'correcciones extra'
# The bundle's name is the root layer's release name plus this.
BUNDLE_SUFFIX = '-completo'

# The docs a tool reads or writes, relative to the repository root, and the
# folder of the briefs a batch pass runs against (plan/261020-0900/D3).
DOCS: dict[str, str] = {
    'status': 'STATUS.md',
    'decisions': 'docs/DECISIONS.md',
    'tooling': 'docs/TOOLING.md',
    'digest': 'docs/DIGEST.md',
    'guidelines': 'docs/GUIDELINES.md',
    'briefs': 'docs/briefs',
    'evidence': 'docs/evidence',
    'plans': 'docs/plans',
    'docs': 'docs',
}

# Parts no check reads: the assets, the voice records and the player notes
# ship or document the layer; the frozen ledger is historical; the release
# record is written after the checks pass. The l10n
# files are an asset the checks do read (`l10n`, `typography`, `glyphs`), so
# they are not here; nor is the voice provenance, which `voice-text` and
# `player-sex-scan` read. A mod layer's build reads only which clips the
# audio holds (tools/mods/renames.py#Maps.spanish_clips), and its checks are
# never reused (tools/checks/runner.py#mod_commands), so audio stays here.
UNCHECKED: frozenset[str] = frozenset({
    'assets', 'pictures', 'picture-svg', 'ini-built', 'audio', 'voices', 'voice-tones',
    'voice-progress', 'leeme', 'leeme-bundle', 'nexus', 'term-ledger',
    'migration-report', 'releases'})

# The files of a directory part the checks read: the plugin and ini JSON and
# the l10n YAML.
CHECKED_SUFFIXES: tuple[str, ...] = ('.json', '.yaml')


def is_directory(part: str) -> bool:
    """Whether a part is a folder (no file suffix in its name)."""
    return '.' not in PurePosixPath(PARTS[part].path).name


TMP = 'tmp'
# The cache every checkout of the repository shares (`shared_root`).
SHARED = 'tmp/shared'
OUT = 'out'
# The release zips of every layer (Git-ignored).
RELEASE = 'release'
ENGLISH = 'tmp/en'
# Where check runs borrow frozen copies of the tree, one folder per active run
# (tools/checks/runner.py#snapshot).
SNAPSHOTS = f'{TMP}/check-trees'
# Where a mod layer's English source sits, one folder per layer: it is not
# ours to commit, so the folder is Git-ignored (tools/mods/source.py).
MOD_SOURCES = 'references/mods'


class LayoutError(ValueError):
    """A layer declaration or a path query the layout cannot answer."""


@dataclass(frozen=True)
class Plugin:
    """One Spanish plugin: its directory name and the master it translates."""
    directory: str
    master: str


@dataclass(frozen=True)
class Layer:
    """One parsed `layer.toml`."""
    id: str
    parent: str | None
    version: str
    release: str
    masters: tuple[str, ...]
    plugins: tuple[Plugin, ...]
    home: Path = field(compare=False)
    # A mod layer's English mod, by its file name; None for a translation
    # layer. A mod layer declares no master and no plugin directory: the
    # build generates its one plugin (tools/mods/generate.py), which ships
    # under `overlay` and loads on the English mod. A check that replays the
    # build's records alone, with no English mod, names them by this name:
    # they stand in its place (tools/mods/overlay.py).
    mod: str | None = None
    # A mod layer still being built (plan D6 of
    # docs/plans/20261023-pfp-replacement-layer.md): its build emits what it
    # can and reports the rest, its checks print counts without gating, and
    # its release is refused.
    draft: bool = False
    # The tag of the layer's DEV entries (`DEV-<tag>-N`, tools/checks/deviations.py);
    # None only in a fixture, since the deviations check requires one.
    deviations: str | None = None
    # The mod layers of the same parent this mod layer loads after (plan D7
    # of docs/plans/20261023-pfp-replacement-layer.md): the tree orders
    # them first, so `mods`, the check sets and the release blocks follow.
    # A layer below it loads after them too (`Tree.loads_after`).
    after: tuple[str, ...] = ()
    # The layers of the bundle's set that load after this head's set
    # (`Tree.installed`, plan/261126-1044/D14); only a head declares it.
    before: tuple[str, ...] = ()
    # The layers of the bundle's set that this head's players cannot load,
    # as its mod replaces or breaks them; only a head declares it. Its set's
    # install holds none of them, nor a layer that sits on one
    # (`Tree.left_out`); a layer that only loads after one stays.
    without: tuple[str, ...] = ()
    # A mod layer's header author, written whole in place of the mod's
    # author plus our credit when that does not fit
    # (tools/mods/generate.py#Generator.header); None keeps the default.
    author: str | None = None
    # A mod layer that ships inside its parent's release folder
    # (plan/261112-1236/D2): it declares no release name, has no zip, notes
    # or `releases` row of its own, and its plugin's content= line is
    # written commented out in the parent's paste block
    # (tools/build/release.py#write_notes). `Tree` sets its `release` to
    # the parent's.
    in_parent: bool = False
    # False when a mod layer declares `[mod] bundle = false`: it heads a set
    # of its own, out of the bundle's set, and every layer below it joins
    # that set (`Tree.head`, plan/261126-1044/D13).
    bundle: bool = True
    # The head whose set a mod layer joins without sitting on it (`[mod]
    # set`, TOOL-0903): its English mod masters no mod of that set, so its
    # parent stays the layer its records build on, and its players are the
    # head's (`Tree.head`). With `in_parent` it ships in the head's folder
    # (`Tree.host`). None: the set comes from the ancestry.
    joins: str | None = None
    # The mod layers whose own Spanish this mod layer takes, in the order
    # asked, for a string of the same record, field and English that has
    # none of its own and none of the parent's
    # (tools/mods/generate.py#Texts, TOOL-0904), and whose format reviews and
    # player-sex verdicts judge its strings too. A source of text for the
    # build and nothing else: a donor joins no set, order, install or check
    # of the taker's, so its players may never load it, and two layers may
    # donate to each other.
    donors: tuple[str, ...] = ()
    # The later layer of its set to which a mod layer leaves every record
    # that layer's English mod writes too (plan/261113-1846/D5): the later
    # mod's copy is the one every player sees, so this layer's build takes
    # no Spanish for its own and its plugin does not write it
    # (tools/mods/shadow.py). None: it answers for all its mod writes.
    leaves_to: str | None = None
    # True when a mod layer declares `[mod] plain_links = true`: its topics
    # link by plain matching, as core's do, not only by markup
    # (`markup`, tools/links/markup.py). Only a layer released before
    # markup declares it, since its topics link in core's lines.
    plain_links: bool = False

    @property
    def markup(self) -> bool:
        """Whether the topics the layer defines link only by markup: a
        mod layer's do unless it keeps plain links (DEC-0720)."""
        return self.mod is not None and not self.plain_links

    @property
    def overlay(self) -> str | None:
        """A mod layer's shipped plugin (`overlay_name`); None for a
        translation layer."""
        return overlay_name(self.mod) if self.mod is not None else None


def overlay_name(english: str) -> str:
    """The plugin a mod layer ships on top of the English mod `english`:
    its stem, ` (es)`, `.esp`, as core's plugins are named (TOOL-0370,
    plan/261111-1152/D1). It never takes the English file's place
    (plan/261111-1152/I5)."""
    return f'{Path(english).stem} (es).esp'


def _strings(value: object, where: str) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(v, str) and v for v in value):
        raise LayoutError(f'{where}: expected a list of nonempty strings')
    return list(value)


def parse(path: Path) -> Layer:
    """Read one declaration; the directory name must be its id."""
    try:
        data = tomllib.loads(path.read_text(encoding='utf-8'))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise LayoutError(f'{path}: {error}') from error
    # Only the root layer declares a version: the whole tree releases under
    # it (TOOL-0532), since a child's plugins carry its parent's text.
    keys = {'id', 'parent', 'release', 'masters', 'plugins'}
    if not data.get('parent'):
        keys.add('version')
    table = data.get('mod')
    in_parent = table.get('in_parent', False) if isinstance(table, dict) else False
    if not isinstance(in_parent, bool):
        raise LayoutError(f'{path}: [mod] in_parent must be true or false')
    if in_parent:
        # Its release is its parent's (Tree fills it in).
        keys.discard('release')
    if set(data) - {'mod', 'deviations'} != keys:
        raise LayoutError(f'{path}: keys must be exactly {sorted(keys)} (and an optional mod '
                          f'and deviations), not {sorted(data)}')
    tag = data.get('deviations')
    if tag is not None and (not isinstance(tag, str) or not DEVIATION_TAG.fullmatch(tag)):
        raise LayoutError(f'{path}: deviations must be a tag of capital letters and digits')
    mod: str | None = None
    draft = False
    after: list[str] = []
    before: list[str] = []
    without: list[str] = []
    donors: list[str] = []
    author: str | None = None
    bundle = True
    plain_links = False
    joins: str | None = None
    leaves_to: str | None = None
    if 'mod' in data:
        if not isinstance(table, dict) \
                or set(table) - {'draft', 'after', 'before', 'author', 'in_parent', 'bundle',
                                 'plain_links', 'without', 'set', 'donors',
                                 'leaves_to'} \
                != {'plugin'} \
                or not isinstance(table['plugin'], str) or not table['plugin']:
            raise LayoutError(f'{path}: [mod] needs exactly a nonempty plugin and an optional '
                              'draft, after, before, without, author, in_parent, bundle, '
                              'set, donors, leaves_to and plain_links')
        # Only `true` is written: markup is every mod layer's default.
        if 'plain_links' in table:
            if table['plain_links'] is not True:
                raise LayoutError(f'{path}: [mod] plain_links can only be true')
            plain_links = True
        mod = table['plugin']
        draft = table.get('draft', False)
        if not isinstance(draft, bool):
            raise LayoutError(f'{path}: [mod] draft must be true or false')
        # Only `false` is written: the bundle's set is every layer's default.
        if 'bundle' in table:
            if table['bundle'] is not False:
                raise LayoutError(f'{path}: [mod] bundle can only be false')
            if in_parent:
                raise LayoutError(f'{path}: [mod] bundle = false cannot ship in its parent\'s '
                                  'folder, which the bundle holds')
            bundle = False
        if 'set' in table:
            joins = table['set']
            if not isinstance(joins, str) or not joins:
                raise LayoutError(f'{path}: [mod] set must name a layer')
            if not bundle:
                raise LayoutError(f'{path}: [mod] set joins another layer\'s set, so a head '
                                  'with bundle = false declares none')
        if 'after' in table:
            after = _strings(table['after'], f'{path}: [mod] after')
        if 'before' in table:
            before = _strings(table['before'], f'{path}: [mod] before')
            if bundle:
                raise LayoutError(f'{path}: [mod] before places a set among the bundle\'s '
                                  'layers, so only a head with bundle = false declares it')
        if 'without' in table:
            without = _strings(table['without'], f'{path}: [mod] without')
            if bundle:
                raise LayoutError(f'{path}: [mod] without leaves the bundle\'s layers out of a '
                                  'set\'s install, so only a head with bundle = false declares it')
            if len(set(without)) != len(without):
                raise LayoutError(f'{path}: [mod] without repeats a layer')
        if 'donors' in table:
            donors = _strings(table['donors'], f'{path}: [mod] donors')
            if len(set(donors)) != len(donors):
                raise LayoutError(f'{path}: [mod] donors repeats a layer')
        if 'leaves_to' in table:
            leaves_to = table['leaves_to']
            if not isinstance(leaves_to, str) or not leaves_to:
                raise LayoutError(f'{path}: [mod] leaves_to must name a layer')
        if 'author' in table:
            author = table['author']
            if not isinstance(author, str) or not author:
                raise LayoutError(f'{path}: [mod] author must be a nonempty string')
        if '/' in mod or mod in ('.', '..'):
            raise LayoutError(f'{path}: mod plugin {mod!r} is not a file name')
    named = [key for key in ('id', 'parent', 'version', 'release') if key in data]
    for key in named:
        if not isinstance(data[key], str):
            raise LayoutError(f'{path}: {key} must be a string')
    name: str = data['id']
    if not LAYER_ID.fullmatch(name) or name != path.parent.name:
        raise LayoutError(f'{path}: id {name!r} must match its directory name')
    for key in ('version', 'release'):
        if key not in data:
            continue
        if not data[key]:
            raise LayoutError(f'{path}: {key} must not be empty')
    masters = _strings(data['masters'], f'{path}: masters')
    plugins: list[Plugin] = []
    if not isinstance(data['plugins'], list):
        raise LayoutError(f'{path}: plugins must be a list of tables')
    for item in data['plugins']:
        if not isinstance(item, dict) or set(item) != {'directory', 'master'} or not all(
                isinstance(item[k], str) and item[k] for k in ('directory', 'master')):
            raise LayoutError(f'{path}: each plugin needs exactly a directory and a master')
        if '/' in item['directory'] or item['directory'] in ('.', '..'):
            raise LayoutError(f'{path}: plugin directory {item["directory"]!r} is not a name')
        plugins.append(Plugin(item['directory'], item['master']))
    if mod is not None and (not data['parent'] or masters or plugins):
        raise LayoutError(f'{path}: a mod layer needs a parent and declares no master '
                          'and no plugin')
    # A child's version is the root's; Tree fills it in.
    return Layer(id=name, parent=data['parent'] or None, version=data.get('version', ''),
                 release=data.get('release', ''), masters=tuple(masters), plugins=tuple(plugins),
                 home=path.parent, mod=mod, draft=draft, deviations=tag,
                 after=tuple(after), before=tuple(before), without=tuple(without),
                 author=author, in_parent=in_parent,
                 bundle=bundle, joins=joins, donors=tuple(donors), leaves_to=leaves_to,
                 plain_links=plain_links)


class Tree:
    """Every layer of one checkout, validated as one ancestry."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self._plugin_owners: dict[Path, tuple[str, Plugin]] | None = None
        self._english_masters: dict[Path, str] | None = None
        self._resolved_dirs: dict[str, Path] = {}
        base = root / LAYERS_DIR
        declarations = sorted(base.glob(f'*/{DECLARATION}')) if base.is_dir() else []
        if not declarations:
            raise LayoutError(f'no layer declaration under {base}')
        self.layers: dict[str, Layer] = {}
        for path in declarations:
            layer = parse(path)
            self.layers[layer.id] = layer
        roots = [layer.id for layer in self.layers.values() if layer.parent is None]
        if len(roots) != 1:
            raise LayoutError(f'exactly one layer must have no parent, not {roots}')
        self.root_id: str = roots[0]
        version = self.layers[self.root_id].version
        self.layers = {name: replace(layer, version=version)
                       for name, layer in self.layers.items()}
        self.order: list[str] = []
        visiting: set[str] = set()

        def visit(name: str) -> None:
            if name in self.order:
                return
            if name in visiting:
                raise LayoutError(f'layer cycle at {name}')
            if name not in self.layers:
                raise LayoutError(f'missing parent layer: {name}')
            visiting.add(name)
            layer = self.layers[name]
            if layer.parent is not None:
                visit(layer.parent)
            for before in layer.after:
                other = self.layers.get(before)
                if other is None or other.mod is None or other.parent != layer.parent:
                    raise LayoutError(f'layer {name}: after names {before!r}, no mod layer of '
                                      f'its parent {layer.parent!r}')
                visit(before)
            visiting.remove(name)
            self.order.append(name)

        for name in sorted(self.layers):
            visit(name)
        for name in self.order:
            layer = self.layers[name]
            if layer.joins is not None:
                top = self.layers.get(layer.joins)
                if top is None or top.bundle:
                    raise LayoutError(f'layer {name}: set names {layer.joins!r}, no layer that '
                                      'heads a set with bundle = false')
                if any(item.joins is not None or not item.bundle
                       for item in self.ancestry(name)[:-1]):
                    raise LayoutError(f'layer {name}: set is for a layer whose ancestry is in '
                                      'the bundle\'s set; its own already gives it one')
                # Its place beside the head is declared, never left to the
                # ids: after it, or before it where the head says so.
                if layer.parent == top.parent and top.id not in layer.after \
                        and name not in top.after:
                    raise LayoutError(f'layer {name}: it joins the set of {top.id}, so its '
                                      f'after must name {top.id}, or the after of {top.id} must '
                                      f'name {name}, for the order its players load them in')
            for donor in layer.donors:
                # The keys of both layers' entries, and the parent's splits
                # they were written against, are read through one parent.
                other = self.layers.get(donor)
                if donor == name or other is None or other.mod is None \
                        or other.parent != layer.parent:
                    raise LayoutError(f'layer {name}: donors names {donor!r}, no other mod layer '
                                      f'of its parent {layer.parent!r}')
        for name in self.order:
            layer = self.layers[name]
            if layer.leaves_to is None:
                continue
            # The later mod's copy hides this one's only in a game that
            # holds both, in that order.
            other = self.layers.get(layer.leaves_to)
            if other is None or other.mod is None or self.head(other.id) != self.head(name) \
                    or name not in [item.id for item in self.loads_after(other.id)]:
                raise LayoutError(f'layer {name}: leaves_to names {layer.leaves_to!r}, no mod '
                                  'layer of its set that loads after it')
        for name in self.order:
            layer = self.layers[name]
            if layer.in_parent:
                parent = self.layers[self.host(name)]
                # A mod parent only outside the bundle's set, whose block
                # places the root's riders alone (plan/261126-1044/D2, D13);
                # a rider has no folder to hold another.
                if parent.in_parent or (parent.mod is not None
                                        and self.head(parent.id) == self.root_id):
                    raise LayoutError(f'layer {name}: in_parent needs a translation layer, or '
                                      'a mod layer with a folder of its own outside the '
                                      'bundle\'s set, as its parent')
                self.layers[name] = replace(layer, release=parent.release)
        for name in self.order:
            layer = self.layers[name]
            if not layer.bundle and layer.parent and self.head(layer.parent) != self.root_id:
                raise LayoutError(f'layer {name}: bundle = false is declared once, by the head '
                                  f'of its set, and its parent {layer.parent} already sits '
                                  'outside the bundle\'s')
            if self.head(name) == self.root_id:
                outside = [other for other in layer.after if self.head(other) != self.root_id]
                if outside:
                    raise LayoutError(f'layer {name}: the bundle\'s set cannot load after '
                                      f'{", ".join(outside)}, which it does not ship')
            for other in layer.before:
                found = self.layers.get(other)
                if found is None or found.mod is None or self.head(other) != self.root_id:
                    raise LayoutError(f'layer {name}: before names {other!r}, no mod layer of '
                                      'the bundle\'s set')
            for other in layer.without:
                found = self.layers.get(other)
                if found is None or found.mod is None or self.head(other) != self.root_id:
                    raise LayoutError(f'layer {name}: without names {other!r}, no mod layer of '
                                      'the bundle\'s set')
            gone = self.left_out(name) if layer.without else frozenset()
            for relation, needed in (('loads after', layer.after), ('loads before', layer.before),
                                     ('sits on', [a.id for a in self.ancestry(name)])):
                both = [other for other in needed if other in gone]
                if both:
                    raise LayoutError(f'layer {name}: it {relation} {", ".join(both)}, which its '
                                      'without leaves out of its install')
        for name in self.order:
            # A rider that loads after a set keeps its place among the
            # bundle's other layers: every one the bundle loads after it and
            # the set's players have loads after the set too, or the one
            # install would hold them in the other order (TOOL-0915).
            late, gone = {item.id for item in self.late(name)}, self.left_out(name)
            rider = ''
            for item in self.installed(self.root_id) if late else []:
                if item.id in late:
                    rider = rider or (item.id if item.in_parent else '')
                elif rider and item.id not in gone:
                    raise LayoutError(f'layer {name}: its set loads before {rider}, which '
                                      'ships inside its parent\'s folder, so its before must '
                                      f'name {item.id} too, which the bundle loads after it')
        late = self.later_than({other for item in self.layers.values() for other in item.before})
        for name in self.order:
            layer = self.layers[name]
            if layer.mod is None or self.head(name) != self.root_id:
                continue
            # The bundle's block lists the riders after every other layer but
            # those a set loads before (`installed`), so a layer it lists
            # earlier cannot need one before it, nor a rider a later one.
            if layer.in_parent:
                needs = [item.id for item in self.loads_after(name)
                         if item.id in late and not item.in_parent]
                if needs:
                    raise LayoutError(f'layer {name}: it ships inside its parent\'s folder and '
                                      f'loads after {", ".join(needs)}, which the bundle\'s '
                                      'block lists after those, as a set loads before it')
                continue
            if name in late:
                continue
            riders = [item.id for item in self.loads_after(name) + self.ancestry(name)[:-1]
                      if item.in_parent]
            if riders:
                raise LayoutError(f'layer {name}: it loads after {", ".join(riders)}, which '
                                  'ships inside its parent\'s folder, and the bundle\'s block '
                                  'lists those after every other layer but those a set loads '
                                  'before')
        for name in self.order:
            late = {item.id for item in self.late(name)}
            looped = [item.id for item in self.loads_after(name) + self.ancestry(name)
                      if item.id in late]
            if looped:
                raise LayoutError(f'layer {name}: it loads after {", ".join(looped)}, which '
                                  f'its set loads before ({self.head(name)}\'s before)')
        owners: dict[str, str] = {}
        for name in self.order:
            layer = self.layers[name]
            inherited = self.masters(layer.parent) if layer.parent else []
            again = [m for m in layer.masters if m in inherited]
            if again or len(set(layer.masters)) != len(layer.masters):
                raise LayoutError(f'layer {name}: masters {layer.masters} repeat '
                                  f'a master of the layer or its ancestry')
            known = set(self.masters(name))
            for plugin in self.layers[name].plugins:
                if plugin.master not in known:
                    raise LayoutError(f'layer {name}: plugin {plugin.directory!r} '
                                      f'translates {plugin.master!r}, no master of its ancestry')
                if plugin.directory in owners:
                    raise LayoutError(f'plugin directory {plugin.directory!r} claimed by '
                                      f'{owners[plugin.directory]} and {name}')
                owners[plugin.directory] = name

    # --- layers ------------------------------------------------------------

    def layer(self, name: str | None = None) -> Layer:
        """The named layer; None or "" is the root layer."""
        if not name:
            return self.layers[self.root_id]
        if name not in self.layers:
            raise LayoutError(f'unknown layer {name!r}; layers: {", ".join(self.order)}')
        return self.layers[name]

    def ancestry(self, name: str | None = None) -> list[Layer]:
        """The layer and its ancestors, the root first."""
        chain: list[Layer] = []
        layer: Layer | None = self.layer(name)
        while layer is not None:
            chain.append(layer)
            layer = self.layers[layer.parent] if layer.parent else None
        return chain[::-1]

    def ordered(self) -> list[Layer]:
        """Every layer, each parent before its children."""
        return [self.layers[name] for name in self.order]

    def masters(self, name: str | None = None) -> list[str]:
        """The English masters a layer sees: its ancestors' and its own, in load order."""
        out: list[str] = []
        for layer in self.ancestry(name):
            out.extend(m for m in layer.masters if m not in out)
        return out

    def translation(self, name: str | None = None) -> str:
        """The nearest translation layer of a layer's ancestry, the layer
        itself for one: the layer whose alignment a mod layer's maps read
        (tools/mods/renames.py#Maps.id_pairs), on a mod-layer parent too
        (plan/261126-1044/D2)."""
        return next(layer.id for layer in reversed(self.ancestry(name)) if layer.mod is None)

    def english_names(self, name: str | None = None) -> list[str]:
        """The English files a layer's ancestry loads, in load order: each
        layer's masters, then a mod layer's English mod, so a mod layer on
        a mod layer sees its parent's English mod as its parent's other
        files (plan/261126-1044/D2)."""
        out: list[str] = []
        for layer in self.ancestry(name):
            out.extend(f'{m}.esm' for m in layer.masters if f'{m}.esm' not in out)
            if layer.mod is not None:
                out.append(layer.mod)
        return out

    # --- parts -------------------------------------------------------------

    def place(self, name: str | None, part: str) -> Path:
        """Where a part of a layer lives, whether or not it exists yet."""
        layer = self.layer(name)
        if part not in PARTS:
            raise LayoutError(f'unknown part {part!r}')
        return layer.home / PARTS[part].path

    def has(self, name: str | None, part: str) -> bool:
        return self.place(name, part).exists()

    def path(self, name: str | None, part: str) -> Path:
        """An existing part of a layer; a part the layer lacks is an error."""
        found = self.place(name, part)
        if not found.exists():
            raise LayoutError(f'layer {self.layer(name).id} has no {part} ({found})')
        return found

    def chain(self, name: str | None, part: str) -> list[Path]:
        """An inherited part along the ancestry, parents first; none at all is an error."""
        if part not in PARTS or PARTS[part].scope != INHERITED:
            raise LayoutError(f'{part!r} is not an inherited part')
        found = [self.place(layer.id, part) for layer in self.ancestry(name)
                 if self.has(layer.id, part)]
        if not found:
            raise LayoutError(f'no layer of {self.layer(name).id}\'s ancestry has {part}')
        return found

    def plugin_dirs(self, name: str | None = None) -> list[Path]:
        """A layer's own Spanish plugin directories, in load order."""
        base = self.place(name, 'plugins')
        return [base / plugin.directory for plugin in self.layer(name).plugins]

    def errata_plugin(self, name: str | None = None) -> str | None:
        """The stem of the layer's errata, `<English name> - <label> (es)`
        (plan/261111-1730/D8): the English name is the root layer's first
        master, or a mod layer's English mod without its extension. None
        when the root layer keeps no errata log, which builds every
        layer's."""
        layer = self.layer(name)
        if not self.has(self.ancestry(layer.id)[0].id, 'errata'):
            return None
        english = Path(layer.mod).stem if layer.mod is not None else self.masters(layer.id)[0]
        return f'{english} - {ERRATA_LABEL} (es)'

    def errata_files(self, name: str | None = None) -> list[str]:
        """The layer's errata as a content file, when it ships one: the
        root layer's whenever it keeps a log; a mod layer's only when the
        errata build wrote one, as it writes none for a layer with nothing
        to carry (plan/261111-1730/D1) and first deletes every earlier
        one (tools/build/errata.py#build)."""
        layer = self.layer(name)
        stem = self.errata_plugin(layer.id)
        if stem is None or layer.mod is not None and not (
                self.out(layer.id) / f'{stem}.esp').is_file():
            return []
        return [f'{stem}.esp']

    def bundle(self) -> str | None:
        """The name of the bundle that ships every layer of the root's set
        (`members`), each with its errata (plan/261111-1730/D5), or None
        when the root layer keeps no errata log."""
        root = self.layer()
        return f'{root.release}{BUNDLE_SUFFIX}' if self.errata_plugin(root.id) else None

    def shipped(self, name: str | None = None) -> list[str]:
        """What the layer's zip loads, in order: its content files, then its
        errata (`errata_files`), right after them (plan/261111-1730/D2, D3)."""
        return self.content(name) + self.errata_files(name)

    def content(self, name: str | None = None) -> list[str]:
        """The layer's content files in load order: its Spanish plugins; a
        mod layer's is its one shipped plugin, which loads on the English
        mod. No layer's lists its errata (`shipped` does)."""
        layer = self.layer(name)
        if layer.overlay is not None:
            return [layer.overlay]
        return [f'{plugin.directory}.esp' for plugin in layer.plugins]

    def mods(self) -> list[Layer]:
        """Every mod layer, in tree order (parents first, a layer after those
        its `after` names, then by id)."""
        return [layer for layer in self.ordered() if layer.mod is not None]

    def head(self, name: str | None = None) -> str:
        """The layer that heads `name`'s set: the top-most layer of its
        ancestry that declares `bundle = false`, else the root layer, whose
        set the bundle ships and core's checks judge (plan/261126-1044/D5,
        D13); a layer that names a set (`Layer.joins`) puts itself and what
        sits on it there."""
        return next((layer.joins or layer.id for layer in self.ancestry(name)
                     if layer.joins is not None or not layer.bundle), self.root_id)

    def host(self, name: str | None = None) -> str:
        """The layer whose release folder an `in_parent` layer ships in: the
        head of the set it joins by name, else its parent."""
        layer = self.layer(name)
        return layer.joins or str(layer.parent)

    def members(self, name: str | None = None) -> list[Layer]:
        """The mod layers of `name`'s set (`head`), in tree order: for the
        root layer, those the bundle ships."""
        top = self.head(name)
        return [layer for layer in self.mods() if self.head(layer.id) == top]

    def installed(self, name: str | None = None) -> list[Layer]:
        """The mod layers of the install `name`'s set makes, in the order its
        player loads them: the one order the release blocks are written in
        and every order-dependent check judges. The bundle's: its set in
        tree order, then the layers that ship inside their parent's folder
        (`Layer.in_parent`), then the layers any set loads before (`late`),
        as its paste block lists them (tools/build/release.py#assemble_bundle).
        So another set's install keeps the bundle's order and only adds its
        set: the bundle's, then that set in tree order, as its paste block
        follows the bundle's (plan/261126-1044/D5, Q7), with the bundle's
        layers that load after it (`late`), riders among them (TOOL-0915),
        moved below it, as its notes tell the player (plan/261126-1044/D14, Q7), and less the layers its
        players cannot load (`left_out`). No layer of the bundle's set sees
        one outside it."""
        members = self.members(self.root_id)
        late = self.later_than({other for item in self.layers.values() for other in item.before})
        bundle = [item for item in members if not item.in_parent and item.id not in late] \
            + [item for item in members if item.in_parent] \
            + [item for item in members if not item.in_parent and item.id in late]
        if self.head(name) == self.root_id:
            return bundle
        late = {item.id for item in self.late(name)}
        gone = self.left_out(name)
        bundle = [item for item in bundle if item.id not in gone]
        return ([item for item in bundle if item.id not in late] + self.members(name)
                + [item for item in bundle if item.id in late])

    def left_out(self, name: str | None = None) -> frozenset[str]:
        """The layers of the bundle's set that `name`'s set cannot load:
        those its head's `without` names and every one that sits on one,
        whose plugin masters the missing layer's. A layer that only loads
        after one stays: `after` is an order, not a need. Empty for the
        bundle's own set."""
        without = self.layers[self.head(name)].without
        if not without:
            return frozenset()
        return frozenset(item.id for item in self.members(self.root_id)
                         if any(a.id in without for a in self.ancestry(item.id)))

    def apart(self, one: str, other: str) -> bool:
        """Whether no player loads both layers, as the set of one leaves
        the other out (`left_out`)."""
        return other in self.left_out(one) or one in self.left_out(other)

    def late(self, name: str | None = None) -> list[Layer]:
        """The layers of the bundle's set that load after `name`'s set, in
        the bundle's order (`installed`): those its head's `before` names and
        every one that loads after one of them or sits on one, less those
        its install lacks (`left_out`). None for the bundle's set itself."""
        top = self.head(name)
        if top == self.root_id:
            return []
        wanted = self.later_than(set(self.layers[top].before)) - self.left_out(top)
        return [item for item in self.installed(self.root_id) if item.id in wanted]

    def later_than(self, names: set[str]) -> set[str]:
        """`names` and every layer of the bundle's set that loads after one
        of them or sits on one."""
        wanted = set(names)
        for item in self.members(self.root_id):  # tree order puts a parent and what a layer loads after first
            if any(other.id in wanted
                   for other in self.loads_after(item.id) + self.ancestry(item.id)[:-1]):
                wanted.add(item.id)
        return wanted

    def below(self, name: str | None = None) -> list[Layer]:
        """The mod layers of `name`'s set below it, in its install's order
        (`installed`): those a run of its checks and its errata build hold
        besides itself. For the root layer, the bundle's set; for another
        head, its whole set, those that join it by name included."""
        top = self.head(name)
        own = self.layer(name).id
        under = {layer.id for layer in (self.members(top) if own == top != self.root_id
                                        else self.descendants(name)) if layer.id != own}
        return [layer for layer in self.installed(name)
                if layer.id in under and self.head(layer.id) == top]

    def errata_set(self, name: str | None = None) -> list[Layer]:
        """The mod layers whose erratas a run of `name` builds and judges
        beside the root's: for a translation layer, its set below it
        (`below`), the root's being the bundle's; for the head of another
        set, that set (`members`), which no run of the root's sees
        (plan/261126-1044/FU9). Empty for any other mod layer, whose
        erratas its head's run builds."""
        item = self.layer(name)
        if item.mod is None:
            return self.below(item.id)
        if self.head(item.id) == item.id:
            return self.members(item.id)
        return []

    def riders(self, name: str | None = None) -> list[Layer]:
        """The mod layers that ship inside the layer's release folder
        (`Layer.in_parent`), in its install's order (`installed`). A draft
        one ships nothing, so it is left out (plan/261112-1236/D6)."""
        top = self.layer(name).id
        return [layer for layer in self.installed(top)
                if layer.in_parent and self.host(layer.id) == top and not layer.draft]

    def released(self) -> list[Layer]:
        """The layers with a release folder of their own, in tree order."""
        return [layer for layer in self.ordered() if not layer.in_parent]

    def draft_of(self, name: str | None = None) -> Layer | None:
        """The first draft of the layer's ancestry, root first, the layer
        itself included, or None. A layer on a draft ships nothing either:
        its plugin masters the draft's (plan/261126-1044/D15)."""
        return next((layer for layer in self.ancestry(name) if layer.draft), None)

    def loads_after(self, name: str | None = None, seen_from: str | None = None) -> list[Layer]:
        """The mod layers a mod layer loads after, in tree order (plan D7):
        those its `after` or a mod ancestor's names, and theirs, since a
        layer loads after its ancestors (plan/261126-1044/D2); none for any
        other layer. An ancestor is never one: it is the layer's chain. Only
        layers of its set's install count (`left_out`), or of the install of
        `seen_from`'s set, where a bundle layer may load without one it
        loads after in the bundle."""
        chain = self.ancestry(name)
        wanted: set[str] = set()
        todo = [other for item in chain for other in item.after]
        while todo:
            item = todo.pop()
            if item not in wanted:
                wanted.add(item)
                todo += self.layers[item].after
        wanted -= self.left_out(seen_from or name)
        return [layer for layer in self.ordered() if layer.id in wanted]

    def loaded_with(self, name: str | None = None) -> list[Layer]:
        """The mod layers of the game a player of the mod layer `name` loads
        with every layer it loads after (`loads_after`): those, their mod
        ancestors and the layer's own chain, in its install's order
        (`installed`). Empty when it loads after none, so its chain is its
        one game."""
        others = self.loads_after(name)
        if not others:
            return []
        wanted = {item.id for other in others + [self.layer(name)]
                  for item in self.ancestry(other.id) if item.mod is not None}
        out = [item for item in self.installed(name) if item.id in wanted]
        if len(out) != len(wanted):
            missing = sorted(wanted - {item.id for item in out})
            raise LayoutError(f'layer {self.layer(name).id}: its install does not load '
                              f'{", ".join(missing)}, which its game with what it loads '
                              'after holds')
        return out

    def descendants(self, name: str | None = None) -> list[Layer]:
        """Every layer below `name`, in tree order."""
        top = self.layer(name).id
        return [layer for layer in self.ordered()
                if layer.id != top and top in (a.id for a in self.ancestry(layer.id))]

    def source(self, name: str | None = None) -> Path:
        """Where a mod layer's English source file sits (Git-ignored); the
        file name is the one its pin names."""
        layer = self.layer(name)
        if layer.mod is None:
            raise LayoutError(f'layer {layer.id} is no mod layer')
        return self.root / MOD_SOURCES / layer.id

    def _plugin_owner(self, path: str | Path) -> tuple[str, Plugin]:
        if self._plugin_owners is None:
            self._plugin_owners = {
                directory.resolve(): (layer.id, plugin)
                for layer in self.ordered()
                for directory, plugin in zip(self.plugin_dirs(layer.id), layer.plugins)}
        target = self.resolved(path)
        for candidate in (target, *target.parents):
            if candidate in self._plugin_owners:
                return self._plugin_owners[candidate]
        raise LayoutError(f'{path} is in no declared plugin directory')

    def resolved(self, path: str | Path) -> Path:
        """`Path(path).resolve()`, with each directory's resolution kept for
        the life of the Tree, as the plugin directories' are: the plugin
        files of one directory then cost one `lstat` each, not one per
        component of their path. It still resolves, rather than comparing
        paths as given: a plugin folder reached through a symlink must still
        fall inside its layer."""
        absolute = os.path.abspath(path)
        head, name = os.path.split(absolute)
        if (name in ('', '.', '..') or '..' in PurePosixPath(os.fspath(path)).parts
                or os.path.islink(absolute)):
            return Path(path).resolve()
        if head not in self._resolved_dirs:
            self._resolved_dirs[head] = Path(head).resolve()
        return self._resolved_dirs[head] / name

    def plugin_master(self, path: str | Path) -> str:
        """The declared master of the plugin directory that holds `path`."""
        return self._plugin_owner(path)[1].master

    def plugin_layer(self, path: str | Path) -> str:
        """The layer that declares the plugin directory holding `path`."""
        return self._plugin_owner(path)[0]

    # --- shared and per-layer outputs ---------------------------------------

    def english(self, master: str) -> Path:
        """The tes3conv dump of one English master, shared by every layer."""
        return self.root / ENGLISH / f'{master}.json'

    def english_master(self, path: str | Path) -> str:
        """The master whose dump `path` is; any other file is an error."""
        if self._english_masters is None:
            self._english_masters = {self.english(name).resolve(): name
                                     for name in self.masters_everywhere()}
        target = self.resolved(path)
        if target not in self._english_masters:
            raise LayoutError(f'{path} is not the English dump of a declared master')
        return self._english_masters[target]

    def masters_everywhere(self) -> list[str]:
        out: list[str] = []
        for layer in self.ordered():
            out.extend(m for m in layer.masters if m not in out)
        return out

    def file_master(self, path: str | Path) -> str:
        """The master of an English dump or of a file in a plugin directory."""
        try:
            return self.english_master(path)
        except LayoutError:
            return self.plugin_master(path)

    def owner(self, path: str) -> tuple[str, str, str] | None:
        """(layer, part, rest) for a repository-relative path that belongs to
        a layer: its declaration (part "declaration") or one of its parts,
        `rest` being the path inside a directory part. The most specific
        part wins; a path of no layer is None."""
        target = PurePosixPath(path)
        for layer in self.ordered():
            home = PurePosixPath(layer.home.relative_to(self.root).as_posix())
            if target == home / DECLARATION:
                return layer.id, 'declaration', ''
            places = sorted(((PurePosixPath(self.place(layer.id, part).relative_to(self.root)
                                            .as_posix()), part) for part in PARTS),
                            key=lambda item: len(item[0].parts), reverse=True)
            for place, part in places:
                if target == place:
                    return layer.id, part, ''
                if is_directory(part) and place in target.parents:
                    return layer.id, part, target.relative_to(place).as_posix()
        return None

    def inputs(self, name: str | None = None) -> list[Path]:
        """Every existing file the layer's checks read along its ancestry:
        the declarations, the plugin and ini JSON, the l10n YAML and every
        data part."""
        found: set[Path] = set()
        for layer in self.ancestry(name):
            found |= self.own_inputs(layer.id)
        # Path order, keyed once per path: comparing Paths pairwise cost
        # a second per check run (the runner scans the basis twice).
        return sorted(found, key=lambda p: str(p).split(os.sep))

    def own_inputs(self, name: str | None = None) -> set[Path]:
        """The files of `inputs` that belong to the layer itself, not to
        its ancestors."""
        layer = self.layer(name)
        found: set[Path] = {layer.home / DECLARATION}
        for part in PARTS:
            if part in UNCHECKED:
                continue
            place = self.place(layer.id, part)
            if place.is_dir():
                found.update(p for p in place.rglob('*')
                             if p.suffix in CHECKED_SUFFIXES and p.is_file())
            elif place.is_file():
                found.add(place)
        return found

    def aligned(self, name: str | None = None) -> Path:
        """The layer's English/Spanish table, written by `just align`."""
        return self.tmp(name) / 'aligned.tsv'

    def tmp(self, name: str | None = None) -> Path:
        """A layer's scratch outputs (aligned table, reports, receipts)."""
        return self.root / TMP / self.layer(name).id

    def out(self, name: str | None = None) -> Path:
        """A layer's built plugins and archive."""
        return self.root / OUT / self.layer(name).id

    def shared(self) -> Path:
        """The cache every checkout of this repository shares, so a new
        worktree reuses what another made (`shared_root`). Only
        content-addressed entries belong in it: any checkout may read
        what any other wrote."""
        return shared_root(self.root) / SHARED

    def releases(self) -> Path:
        """Where every layer's release zips go."""
        return self.root / RELEASE

    def doc(self, name: str) -> Path:
        if name not in DOCS:
            raise LayoutError(f'unknown doc {name!r}')
        return self.root / DOCS[name]


@cache
def shared_root(root: Path) -> Path:
    """The main checkout of the repository whose tree is `root`: the folder
    that holds git's common dir, so every worktree finds the same one.
    `root` itself when git does not call `root` a worktree's top, or its
    common dir is not a `.git` folder (a bare repository): the cache then
    stays inside this tree."""
    def git(*args: str) -> str:
        result = subprocess.run(['git', 'rev-parse', '--path-format=absolute', *args],
                                cwd=root, capture_output=True, text=True, check=False)
        return result.stdout.strip() if result.returncode == 0 else ''
    top, common = git('--show-toplevel'), git('--git-common-dir')
    if not top or not common or Path(top).resolve() != root.resolve():
        return root
    common_dir = Path(common).resolve()
    return common_dir.parent if common_dir.name == '.git' else root


@cache
def checkout() -> Tree:
    """The checkout's own layers, whatever fixture a test put in place."""
    return Tree(ROOT)


_override: list[Tree] = []


def tree() -> Tree:
    """The checkout's own layers, or the fixture tree a test put in place."""
    return _override[-1] if _override else checkout()


@contextmanager
def override(fixture: Tree) -> Iterator[Tree]:
    """Make `tree()` answer for a fixture tree inside the block (tests only)."""
    _override.append(fixture)
    try:
        yield fixture
    finally:
        _override.pop()


def write_layer(root: Path, name: str, parent: str | None, masters: list[str],
                plugins: list[tuple[str, str]], version: str = '0.0.0',
                release: str | None = None, mod: str | None = None,
                draft: bool = False, deviations: str | None = None,
                after: list[str] | None = None, author: str | None = None,
                in_parent: bool = False, bundle: bool = True,
                before: list[str] | None = None, plain_links: bool = False,
                without: list[str] | None = None, joins: str | None = None,
                donors: list[str] | None = None, leaves_to: str | None = None) -> Path:
    """Declare a layer under `root` (a fixture tree); returns the declaration path.

    `plugins` is (directory, master) in load order; `mod` makes it a mod
    layer generating that plugin, a draft one with `draft`, with its own header
    `author`, one that ships in its parent's folder with `in_parent`, one that
    heads a set outside the bundle's with `bundle=False`, and the bundle's
    layers that set loads before with `before` and cannot load with
    `without`, one that joins a head's set by name with `joins`, one that takes
    the Spanish of the layers `donors`, one that leaves the records it
    shares to the layer `leaves_to`, one whose topics link by plain
    matching with `plain_links`; `deviations` declares the layer's DEV tag;
    `version` is written for a root layer alone, since a child takes the
    root's. Nothing else is created:
    a fixture writes the parts it needs where `Tree.place` says.
    """
    path = root / LAYERS_DIR / name / DECLARATION
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [f'id = {json.dumps(name)}',
             f'parent = {json.dumps(parent or "")}',
             f'masters = {json.dumps(masters, ensure_ascii=False)}']
    if not in_parent:
        lines.insert(2, f'release = {json.dumps(release or name)}')
    if parent is None:
        lines.insert(2, f'version = {json.dumps(version)}')
    if deviations is not None:
        lines.append(f'deviations = {json.dumps(deviations)}')
    if not plugins:
        lines.append('plugins = []')
    for directory, master in plugins:
        lines += ['', '[[plugins]]', f'directory = {json.dumps(directory, ensure_ascii=False)}',
                  f'master = {json.dumps(master, ensure_ascii=False)}']
    if mod is not None:
        lines += ['', '[mod]', f'plugin = {json.dumps(mod, ensure_ascii=False)}']
        if draft:
            lines.append('draft = true')
        if after:
            lines.append(f'after = {json.dumps(after)}')
        if author is not None:
            lines.append(f'author = {json.dumps(author, ensure_ascii=False)}')
        if in_parent:
            lines.append('in_parent = true')
        if not bundle:
            lines.append('bundle = false')
        if plain_links:
            lines.append('plain_links = true')
        if before:
            lines.append(f'before = {json.dumps(before)}')
        if without:
            lines.append(f'without = {json.dumps(without)}')
        if joins:
            lines.append(f'set = {json.dumps(joins)}')
        if donors:
            lines.append(f'donors = {json.dumps(donors)}')
        if leaves_to:
            lines.append(f'leaves_to = {json.dumps(leaves_to)}')
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return path


def _relative(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def build_facts(layout: Tree, name: str | None) -> list[tuple[str, str]]:
    """What the `build` recipe asks of a layer, in one process: a Python
    start and this import cost more than the answers, and the recipe runs
    in every mod build. The layer's id `L` and English `mod` (empty for a
    translation layer); for a mod layer its `parent`, the translation layer
    whose alignment it reads (`aligned`) and the parent's mod
    (`parent_mod`); for a translation layer its `out` and `tmp` folders and
    its ini parts (`ini_source`, `ini_built`)."""
    layer = layout.layer(name)
    root = layout.root
    facts = [('L', layer.id), ('mod', layer.mod or '')]
    if layer.mod:
        parent = layout.layer(layer.parent) if layer.parent else layer
        facts += [('parent', parent.id), ('aligned', layout.translation(layer.id)),
                  ('parent_mod', parent.mod or '')]
    else:
        facts += [('out', _relative(layout.out(layer.id), root)),
                  ('tmp', _relative(layout.tmp(layer.id), root)),
                  ('ini_source', _relative(layout.path(layer.id, 'ini-source'), root)),
                  ('ini_built', _relative(layout.path(layer.id, 'ini-built'), root))]
    return facts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description='Answer a layout query for the justfile and the shell tools; '
                    'paths print relative to the repository root, one per line.')
    parser.add_argument('query', choices=[
        'layer', 'layers', 'ancestry', 'version', 'release', 'masters', 'english',
        'plugins', 'content', 'path', 'place', 'chain', 'tmp', 'out', 'aligned', 'doc', 'mod',
        'translation', 'build'])
    parser.add_argument('layer', nargs='?', default='',
                        help='layer id (default: the root layer); the doc name for `doc`')
    parser.add_argument('part', nargs='?', help='the part, for `path`, `place` and `chain`')
    args = parser.parse_args(argv)
    try:
        layout = tree()
        root = layout.root
        lines: list[str]
        if args.query == 'doc':
            lines = [_relative(layout.doc(args.layer), root)]
        elif args.query == 'layers':
            lines = [layer.id for layer in layout.ordered()]
        elif args.query == 'build':
            # `name=value` lines the recipe reads into its variables.
            lines = [f'{key}={value}' for key, value in build_facts(layout, args.layer)]
        else:
            layer = layout.layer(args.layer)
            if args.query in ('path', 'place', 'chain') and not args.part:
                parser.error(f'{args.query} needs a part')
            lines = {
                'layer': lambda: [layer.id],
                'ancestry': lambda: [item.id for item in layout.ancestry(layer.id)],
                'version': lambda: [layer.version],
                'release': lambda: [layer.release],
                'masters': lambda: layout.masters(layer.id),
                'english': lambda: [_relative(layout.english(m), root)
                                    for m in layout.masters(layer.id)],
                'plugins': lambda: [_relative(p, root) for p in layout.plugin_dirs(layer.id)],
                'content': lambda: layout.content(layer.id),
                'path': lambda: [_relative(layout.path(layer.id, args.part), root)],
                'place': lambda: [_relative(layout.place(layer.id, args.part), root)],
                'aligned': lambda: [_relative(layout.aligned(layer.id), root)],
                'chain': lambda: [_relative(p, root) for p in layout.chain(layer.id, args.part)],
                'tmp': lambda: [_relative(layout.tmp(layer.id), root)],
                'out': lambda: [_relative(layout.out(layer.id), root)],
                # A mod layer's English mod; nothing for any other layer.
                'mod': lambda: [layer.mod] if layer.mod else [],
                'translation': lambda: [layout.translation(layer.id)],
            }[args.query]()
    except LayoutError as error:
        print(f'layout: {error}', file=sys.stderr)
        return 1
    for line in lines:
        print(line)
    return 0


if __name__ == '__main__':
    sys.exit(main())
