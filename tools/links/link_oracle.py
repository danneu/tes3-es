"""OpenMW's own topic matcher, built from its source and asked over a pipe.

`tools/tree/protect.py` is a hand-written copy of the matcher, and its
tests share its assumptions. This module runs the real one instead
(plan/261113-1855/D1): `tools/links/link_oracle.cpp` is compiled with
`apps/openmw/mwdialogue/keywordsearch.cpp`,
`components/translation/translation.cpp` and the files and encoding
sources its loader reads through, from `references/openmw/`, unmodified,
and `engine_matches` returns what the engine links in each text. Its
`loads` are content files whose `.cel`, `.top` and `.mrk` the engine
reads from a folder as the game does, so a mod layer's built `.mrk`
seeds its topics' keywords (DEC-0720).

The engine holds a text as UTF-8 bytes and answers in byte offsets;
`engine_matches` converts them to the character offsets the copy speaks
(plan/261113-1855/D3).
"""

from collections.abc import Iterable, Mapping, Sequence
import hashlib
from pathlib import Path
import shutil
import subprocess

from tools import layout
from tools.tree.protect import engine_fold

# (begin, end, topic id as the engine folds it, explicit link or not), in
# characters. An explicit link spans its `@` and `#`.
Match = tuple[int, int, str, bool]

REFERENCE = 'references/openmw'
DRIVER = Path(__file__).with_suffix('.cpp')
# The engine files compiled into the driver, relative to the reference tree.
ENGINE_SOURCES = (
    'apps/openmw/mwdialogue/keywordsearch.cpp',
    'components/translation/translation.cpp',
    'components/files/collections.cpp',
    'components/files/multidircollection.cpp',
    'components/files/conversion.cpp',
    'components/toutf8/toutf8.cpp',
)
# The headers those read. A change to any of them rebuilds the driver.
ENGINE_HEADERS = (
    'apps/openmw/mwdialogue/keywordsearch.hpp',
    'components/translation/translation.hpp',
    'components/misc/strings/lower.hpp',
    'components/misc/strings/algorithm.hpp',
    'components/misc/strings/conversion.hpp',
    'components/files/collections.hpp',
    'components/files/multidircollection.hpp',
    'components/files/conversion.hpp',
    'components/toutf8/toutf8.hpp',
    'components/toutf8/tablesgen.hpp',
    'components/debug/debuglog.hpp',
)
COMPILERS = ('clang++', 'c++')
STANDARD = '-std=c++20'


class OracleError(Exception):
    """The engine's matcher could not be built or did not answer."""


def reference(root: Path) -> Path:
    """The OpenMW source tree, or OracleError: a check that skips the
    engine is how a wrong copy ships (plan/261113-1855/D4)."""
    tree = root / REFERENCE
    missing = [name for name in ENGINE_SOURCES + ENGINE_HEADERS if not (tree / name).is_file()]
    if missing:
        raise OracleError(f'{REFERENCE} lacks {missing[0]}: run `just fetch-references`')
    return tree


def compiler() -> str:
    for name in COMPILERS:
        found = shutil.which(name)
        if found:
            return found
    raise OracleError(f'no C++ compiler on PATH (tried {", ".join(COMPILERS)}): run `nix develop`')


def inputs(root: Path) -> str:
    """The digest of what the driver is built from: the compiler, the
    driver's source and the engine files, by content, so a local edit of
    the reference counts. The unit tests' key holds it too
    (tools/checks/cache.py#oracle_inputs)."""
    tree = reference(root)
    digest = hashlib.sha256(compiler().encode())
    for path in (DRIVER, *(tree / name for name in ENGINE_SOURCES + ENGINE_HEADERS)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def binary(root: Path | None = None) -> Path:
    """The built driver, compiled on first use and whenever the driver, an
    engine file it reads or the compiler changes (`inputs`)."""
    root = root or layout.tree().root
    tree = reference(root)
    cxx = compiler()
    folder = root / layout.TMP / 'link-oracle' / inputs(root)[:16]
    built = folder / 'link-oracle'
    if built.is_file():
        return built
    folder.mkdir(parents=True, exist_ok=True)
    partial = folder / 'link-oracle.partial'
    command = [cxx, STANDARD, '-O1', '-I', str(tree), '-o', str(partial), str(DRIVER),
               *(str(tree / name) for name in ENGINE_SOURCES)]
    done = subprocess.run(command, capture_output=True, text=True)
    if done.returncode:
        raise OracleError(f'the driver did not build:\n{done.stderr.strip()}')
    partial.replace(built)
    return built


def request(ids: Iterable[str], forms: Mapping[str, str], texts: Iterable[bytes],
            loads: Iterable[tuple[Path, str]] = ()) -> bytes:
    """The driver's input: every load, every id and form, then every text."""
    out: list[bytes] = []
    for folder, content in loads:
        left, right = str(folder).encode('utf-8'), content.encode('utf-8')
        out += [b'L %d %d\n' % (len(left), len(right)), left, right, b'\n']
    for name in ids:
        raw = name.encode('utf-8')
        out += [b'K %d\n' % len(raw), raw, b'\n']
    for phrase, topic in forms.items():
        left, right = phrase.encode('utf-8'), topic.encode('utf-8')
        out += [b'F %d %d\n' % (len(left), len(right)), left, right, b'\n']
    for raw in texts:
        out += [b'T %d\n' % len(raw), raw, b'\n']
    return b''.join(out)


def parsed(answer: bytes, texts: list[bytes]) -> list[list[Match]]:
    """The driver's answer as matches in character offsets, one list per text."""
    out: list[list[Match]] = []
    at = 0

    def line() -> bytes:
        nonlocal at
        end = answer.index(b'\n', at)
        found, at = answer[at:end], end + 1
        return found

    try:
        for raw in texts:
            matches: list[Match] = []
            for _ in range(int(line())):
                begin, end, explicit, size = (int(field) for field in line().split())
                topic = answer[at:at + size].decode('utf-8')
                at += size + 1
                matches.append((len(raw[:begin].decode('utf-8')), len(raw[:end].decode('utf-8')),
                                engine_fold(topic), bool(explicit)))
            out.append(matches)
    except (ValueError, UnicodeDecodeError) as error:
        raise OracleError(f'the driver answered out of form: {error}') from error
    if at != len(answer):
        raise OracleError('the driver answered more than it was asked')
    return out


def acted_on(matches: Iterable[Match], topics: set[str]) -> list[Match]:
    """The matches the engine acts on: those naming a live Topic record.

    `topics` holds those ids as `engine_fold` keys them. The matcher also
    answers for an id of another type and for an explicit link that names
    no record, and `DialogueManager::addTopicsFromText` drops both. Such a
    match still shows where it took a span from a topic: the topic is then
    missing here (plan/261113-1855/D2).
    """
    return [match for match in matches if match[2] in topics]


def engine_matches(ids: Iterable[str], forms: Mapping[str, str], texts: Iterable[str],
                   root: Path | None = None,
                   loads: Iterable[tuple[Path, str]] = ()) -> list[list[Match]]:
    """What the engine links in each of `texts`, in one run of the driver.

    `ids` are the Dialogue record ids the engine's store holds, as written;
    each is seeded as `DialogueManager::getKeywordSearch` seeds it. `forms`
    are the `.top` rows, shown form -> topic id. `loads` are (folder,
    content file name): the engine reads that content file's companion
    files from the folder before it seeds an id.
    """
    raws = [text.encode('utf-8') for text in texts]
    done = subprocess.run([str(binary(root))], input=request(ids, forms, raws, loads),
                          capture_output=True)
    if done.returncode:
        raise OracleError(f'the driver failed: {done.stderr.decode("utf-8", "replace").strip()}')
    return parsed(done.stdout, raws)


# A topic seeding of the keyword search and a text matched under it: the
# dialogue window seeds only the topics its actor offers and the player
# knows (apps/openmw/mwgui/dialogue.cpp#DialogueWindow::updateTopicsPane),
# the journal only the topics it holds (journalviewmodel.cpp).
Ask = tuple[Sequence[str], str]


def views_request(forms: Mapping[str, str], asks: Iterable[tuple[Sequence[str], bytes]],
                  loads: Iterable[tuple[Path, str]] = ()) -> bytes:
    """The driver's input for `engine_views`: every load and form, then for
    each ask a clear, its ids and its text."""
    out = [request((), forms, (), loads)]
    for ids, raw in asks:
        out.append(b'C 0\n')
        for name in ids:
            encoded = name.encode('utf-8')
            out += [b'K %d\n' % len(encoded), encoded, b'\n']
        out += [b'T %d\n' % len(raw), raw, b'\n']
    return b''.join(out)


def engine_views(forms: Mapping[str, str], asks: Sequence[Ask], root: Path | None = None,
                 loads: Iterable[tuple[Path, str]] = ()) -> list[list[Match]]:
    """What the engine matches in each ask's text with only the ask's ids
    seeded (Dialogue ids as the store writes them, each seeded through its
    `.mrk` keyword as `loads` give it), in one run of the driver."""
    raws = [(ids, text.encode('utf-8')) for ids, text in asks]
    done = subprocess.run([str(binary(root))], input=views_request(forms, raws, loads),
                          capture_output=True)
    if done.returncode:
        raise OracleError(f'the driver failed: {done.stderr.decode("utf-8", "replace").strip()}')
    return parsed(done.stdout, [raw for _ids, raw in raws])


# A displayed link: its begin and end in the shown text, in characters, and
# the topic it opens (engine_fold).
Span = tuple[int, int, str]


def displayed(text: str, matches: Iterable[Match], links: set[str]) -> tuple[str, list[Span]]:
    """The text the window shows and its links, as `Response::write`
    (apps/openmw/mwgui/dialogue.cpp) and the journal's `BaseEntry::ensureLoaded`
    (journalviewmodel.cpp) build them from `parseHyperText`'s matches: each
    explicit link is shown by its name (`Match::getDisplayName`, its
    trailing pseudo-asterisks dropped), and a match is a link only when its
    topic is one the window holds (`links`, engine_fold)."""
    shown: list[str] = []
    size = 0
    spans: list[Span] = []
    at = 0
    for begin, end, topic, explicit in matches:
        name = text[begin + 1:end - 1].rstrip('\x7f') if explicit else text[begin:end]
        shown.append(text[at:begin])
        size += begin - at
        shown.append(name)
        if topic in links:
            spans.append((size, size + len(name), topic))
        size += len(name)
        at = end
    shown.append(text[at:])
    return ''.join(shown), spans
