#!/usr/bin/env python3
"""Check the Spanish OpenMW l10n files against the pinned English ones.

Usage:
    python3 -m tools.checks.l10n_check [<es.yaml>...] [--layer <id>]
                  [--reference <dir>] [--gmst <dir>] [--src <dir>...] [--quiet]

With no files, checks every `<context>/es.yaml` of the layer's l10n assets;
the GameSettings come from its ancestry's plugin directories (tools/layout.py).

These files are outside the plugins. `spell.py` and `glossary.py` read
their values as `shown_text` gives them (ICU syntax blanked); `variety.py`
does not, since DEC-0145 frees them from the LatAm target. `typography`
and `glyphs` read them too; this check covers what breaks them. The failure that matters is silent:
OpenMW's `Manager::readLangData` catches a parse or format error, logs
"Cannot load message bundles" and moves on, so one bad file drops its
whole context back to English with nothing on screen to say why.

The English comes from the pinned OpenMW checkout (`just
fetch-references`). An OpenMW upgrade that adds or renames keys leaves
the new ones in English until the Spanish follows; refreshing the
references makes this check report a new key as missing and a
renamed one as missing and extra. A key the upgrade drops moves to
`RETIRED` with its English while the release still supports an OpenMW that
shows it.

Errors (exit 1), each reported as `<file>: <key>: <what>`:

  parse       the file is not valid YAML, or a key appears twice
  missing     a key of the English file, or a retired one, is absent
  extra       a key neither the English file nor `RETIRED` has
  retired     a key of `RETIRED` that the English file has: drop its row
  order       the keys are not in the English file's order
  placeholder the ICU placeholders differ from the English: a different
              argument name, format or plural skeleton. This is the one that
              breaks a context at load time.

Warnings (reported, exit unaffected):

  gmst        the key is mapped to a GameSetting in the engine's gmst.yaml,
              so the ESP wins while `gmst overrides l10n` is true, and the
              value here does not match that GameSetting's Spanish. Flipping
              the "Strings From ESM Files Have Priority" toggle would change
              the words on screen.
  argument    the placeholders parse, but one names a different argument
              than the English does. Sometimes deliberate (German's date
              format uses {month} where English uses {monthInGenitive});
              usually a typo, which renders the name instead of the value.
  english     the value is byte-identical to the English. Sometimes right
              (HUD, Shaders, VSync); usually an untranslated line.
"""

import argparse
import json
import os
import re
import sys
from typing import Iterable, NamedTuple, Optional

import yaml

from tools.repo import ROOT  # noqa: E402
HERE = str(ROOT)
DEF_REFERENCE = os.path.join(HERE, "references/openmw/files/data/l10n")
DEF_GMST = os.path.join(HERE, "references/openmw/files/data-mw/l10n")

# Context -> key -> English of the texts the pinned OpenMW no longer has and
# an older one the release supports still shows. Drop a row, and its Spanish,
# when the release stops supporting that version.
RETIRED: dict[str, dict[str, str]] = {
    # Last in openmw-0.51.0.
    "OMWEngine": {
        "AnisotropyValue": "Anisotropy ({value})",
        "LightingMethod": "Lighting Method",
        "LightingMethodShaders": "Shaders",
        "LightingMethodShadersCompatibility": "Shaders (compatibility)",
        "LightsBoundingSphereMultiplier": "Bounding Sphere Multiplier",
        "LightsBoundingSphereMultiplierValue":
            "Bounding Sphere Multiplier ({value, number, ::.00})",
        "LightsBoundingSphereMultiplierTooltip":
            "Default: 1.65\nMultiplier for bounding sphere of lights.\n"
            "Higher numbers allows for smooth falloff but require an increase in "
            "number of max lights.\n\n"
            "Does not effect the illumination or strength of lights.",
        "LightsLightingMethodTooltip":
            "Set the internal handling of light sources.\n\n "
            "\"Shaders (compatibility)\" It is recommended to use this with older "
            "hardware and a light limit closer to 8.\n\n "
            "\"Shaders\" carries all of the benefits that \"Shaders (compatibility)\" "
            "does, but uses a modern approach that allows for a higher max lights "
            "count with little to no performance penalties on modern hardware.",
    },
}

KEY_RE = re.compile(r"^([A-Za-z0-9_]+):")
GMST_TOKEN_RE = re.compile(r"\{gmst:([A-Za-z0-9_]+)\}")
BRANCH_RE = re.compile(r"([A-Za-z0-9_=]+)\s*\{")


def _show(items: list[tuple[str, str]]) -> str:
    return ", ".join("{%s%s}" % (name, ", " + spec if spec else "")
                     for name, spec in items)


class Problem(NamedTuple):
    path: str
    key: str
    kind: str
    detail: str

    @property
    def is_error(self) -> bool:
        return self.kind not in ("gmst", "english", "argument")


# --- placeholders -----------------------------------------------------------

def _spans(text: str) -> list[tuple[int, int]]:
    """Top-level {...} spans, brace-balanced, ignoring the rest of the text."""
    out: list[tuple[int, int]] = []
    depth = 0
    start = 0
    for i, ch in enumerate(text):
        if ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}" and depth:
            depth -= 1
            if depth == 0:
                out.append((start, i + 1))
    return out


def _split_commas(text: str, limit: int) -> list[str]:
    """Split on the first `limit` top-level commas."""
    parts: list[str] = []
    depth = 0
    piece = ""
    for ch in text:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
        if ch == "," and depth == 0 and len(parts) < limit:
            parts.append(piece)
            piece = ""
        else:
            piece += ch
    parts.append(piece)
    return parts


IDENT_RE = re.compile(r"[A-Za-z0-9_=]+")


def _branches(body: str) -> tuple[list[str], list[tuple[str, str]]]:
    """The `one{...} other{...}` branches of a plural or select.

    Scans the top level only, so literal text inside a branch is never
    mistaken for another branch. Returns the branch names and the
    placeholders found inside them.
    """
    names: list[str] = []
    nested: list[tuple[str, str]] = []
    position = 0
    while position < len(body):
        while position < len(body) and body[position].isspace():
            position += 1
        match = IDENT_RE.match(body, position)
        if match is None:
            break
        after = match.end()
        while after < len(body) and body[after].isspace():
            after += 1
        if after >= len(body) or body[after] != "{":
            break
        spans = _spans(body[after:])
        if not spans:
            break
        inner_start, inner_end = spans[0]
        names.append(match.group(0))
        nested.extend(placeholders(
            body[after + inner_start + 1:after + inner_end - 1]))
        position = after + inner_end
    return names, nested


def placeholders(text: str) -> list[tuple[str, str]]:
    """Every ICU placeholder in order, as (argument name, format spec).

    A simple argument gives ("value", "number|::.00"); a plural gives
    ("files", "plural|one,other") plus whatever its branches contain. The
    spec is what ICU must be able to parse; the name is what the engine
    supplies. They are reported separately because a broken spec drops the
    whole context at load and a renamed argument only renders wrong.
    """
    out: list[tuple[str, str]] = []
    for start, end in _spans(text):
        inner = text[start + 1:end - 1]
        parts = _split_commas(inner, 2)
        name = parts[0].strip()
        kind = parts[1].strip() if len(parts) > 1 else ""
        if kind in ("plural", "select", "selectordinal"):
            branch_names, nested = _branches(parts[2] if len(parts) > 2 else "")
            out.append((name, "%s|%s" % (kind, ",".join(sorted(
                set(branch_names))))))
            out.extend(nested)
        else:
            rest = parts[2].strip() if len(parts) > 2 else ""
            out.append((name, "|".join(p for p in (kind, rest) if p)))
    return out


def shown_text(text: str) -> str:
    """The words of a value a player can read: the text outside its ICU
    placeholders plus the text of every plural or select branch, with
    argument names, formats and branch keys blanked. Spelling and the
    glossary read this (`spell.py`, `glossary.py`)."""
    pieces: list[str] = []
    position = 0
    for start, end in _spans(text):
        pieces.append(text[position:start])
        parts = _split_commas(text[start + 1:end - 1], 2)
        kind = parts[1].strip() if len(parts) > 1 else ""
        if kind in ("plural", "select", "selectordinal") and len(parts) > 2:
            for body_start, body_end in _spans(parts[2]):
                pieces.append(" " + shown_text(parts[2][body_start + 1:body_end - 1]) + " ")
        else:
            pieces.append(" ")
        position = end
    pieces.append(text[position:])
    return "".join(pieces)


def values(layer_dir: str) -> list[tuple[str, str, str]]:
    """Every (context, key, value) of the `<context>/es.yaml` files under
    `layer_dir`, in file order; a file that does not parse is this check's
    error, so it is skipped here."""
    out: list[tuple[str, str, str]] = []
    for context in sorted(os.listdir(layer_dir)) if os.path.isdir(layer_dir) else []:
        path = os.path.join(layer_dir, context, "es.yaml")
        if not os.path.isfile(path):
            continue
        data, _error = load_yaml(path)
        for key, value in (data or {}).items():
            if isinstance(value, str):
                out.append((context, key, value))
    return out


# --- loading ----------------------------------------------------------------

def load_yaml(path: str) -> tuple[Optional[dict[str, object]], Optional[str]]:
    try:
        with open(path, encoding="utf-8") as handle:
            # BaseLoader keeps every value a string: `On`, `Off`, `Yes` and `No`
            # are real keys in the Interface context, and the default loader
            # would read them as booleans.
            data = yaml.load(handle, Loader=yaml.BaseLoader)
    except (OSError, yaml.YAMLError) as exc:
        return None, str(exc).replace("\n", " ")
    if data is None:
        return {}, None
    if not isinstance(data, dict):
        return None, "top level is %s, not a mapping" % type(data).__name__
    return data, None


def key_order(path: str) -> list[str]:
    """Keys in file order, duplicates included (yaml.safe_load hides them)."""
    with open(path, encoding="utf-8") as handle:
        return [m.group(1) for m in
                (KEY_RE.match(line) for line in handle) if m]


def gamesettings(dirs: Iterable[str]) -> dict[str, str]:
    """GameSetting id (lower-cased) -> Spanish, later plugins winning."""
    out: dict[str, str] = {}
    for directory in dirs:
        path = os.path.join(directory, "01_GameSetting.json")
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as handle:
            for record in json.load(handle):
                value = record.get("value") or {}
                if isinstance(value, dict) and value.get("type") == "String":
                    out[record["id"].lower()] = value.get("data", "")
    return out


def gmst_expected(mapping: object, settings: dict[str, str]) -> Optional[str]:
    """What a gmst.yaml entry resolves to, or None if it cannot be resolved."""
    if isinstance(mapping, str):
        return settings.get(mapping.lower())
    if isinstance(mapping, dict):
        pattern = mapping.get("pattern")
        if not isinstance(pattern, str):
            return None
        missing = False

        def swap(match: re.Match[str]) -> str:
            nonlocal missing
            value = settings.get(match.group(1).lower())
            if value is None:
                missing = True
                return match.group(0)
            return value

        resolved = GMST_TOKEN_RE.sub(swap, pattern)
        return None if missing else resolved
    return None


# --- the check --------------------------------------------------------------

def check_file(path: str, reference_dir: str, gmst_dir: Optional[str],
               settings: dict[str, str],
               retired: Optional[dict[str, str]] = None) -> list[Problem]:
    """The problems of one `<context>/es.yaml` against
    `<reference_dir>/<context>/en.yaml`; with no `gmst_dir` (a mod's Lua
    context, which no GameSetting backs) the gmst warning is not judged.
    `retired` is the context's `RETIRED` rows: English keys an older OpenMW
    has, held to the same rules but the order."""
    context = os.path.basename(os.path.dirname(path))
    problems: list[Problem] = []

    english_path = os.path.join(reference_dir, context, "en.yaml")
    if not os.path.exists(english_path):
        return [Problem(path, "", "parse",
                        "no English reference at %s" % english_path)]
    english, error = load_yaml(english_path)
    if english is None:
        return [Problem(path, "", "parse",
                        "the English reference does not parse: %s" % error)]

    spanish, error = load_yaml(path)
    if spanish is None:
        return [Problem(path, "", "parse", error or "unreadable")]

    order = key_order(path)
    seen: set[str] = set()
    for key in order:
        if key in seen:
            problems.append(Problem(path, key, "parse",
                                    "the key appears twice"))
        seen.add(key)

    english_order = key_order(english_path)
    older = retired or {}
    for key in older:
        if key in english:
            problems.append(Problem(path, key, "retired",
                                    "en.yaml has it: drop its RETIRED row"))
    sources: dict[str, object] = {**older, **english}
    for key in sources:
        if key not in spanish:
            problems.append(Problem(path, key, "missing", "not translated"))
    for key in order:
        if key not in sources:
            problems.append(Problem(path, key, "extra",
                                    "not a key of en.yaml"))
    shared_here = [k for k in order if k in english]
    shared_there = [k for k in english_order if k in spanish]
    if shared_here != shared_there:
        for position, (here, there) in enumerate(
                zip(shared_here, shared_there)):
            if here != there:
                problems.append(Problem(
                    path, here, "order",
                    "key %d is %r in en.yaml" % (position + 1, there)))
                break

    gmst_map: dict[str, object] = {}
    gmst_path = os.path.join(gmst_dir, context, "gmst.yaml") if gmst_dir else ""
    if gmst_path and os.path.exists(gmst_path):
        loaded, _ = load_yaml(gmst_path)
        gmst_map = loaded or {}

    for key, source in sources.items():
        if key not in spanish:
            continue
        target = spanish[key]
        if not isinstance(source, str) or not isinstance(target, str):
            continue
        want = placeholders(source)
        got = placeholders(target)
        if [spec for _, spec in want] != [spec for _, spec in got]:
            problems.append(Problem(
                path, key, "placeholder",
                "en has [%s], es has [%s]" % (_show(want), _show(got))))
        elif [name for name, _ in want] != [name for name, _ in got]:
            problems.append(Problem(
                path, key, "argument",
                "en uses [%s], es uses [%s]"
                % (", ".join(n for n, _ in want),
                   ", ".join(n for n, _ in got))))
        if key in gmst_map:
            expected = gmst_expected(gmst_map[key], settings)
            if expected is not None and expected.strip() != target.strip():
                problems.append(Problem(
                    path, key, "gmst",
                    "the GameSetting says %r" % expected))
        elif target == source and source.strip():
            problems.append(Problem(path, key, "english",
                                    "identical to the English"))
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*")
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    parser.add_argument("--reference", default=DEF_REFERENCE)
    parser.add_argument("--gmst", default=DEF_GMST)
    parser.add_argument("--src", action="append")
    parser.add_argument("--quiet", action="store_true",
                        help="report errors only, not warnings")
    args = parser.parse_args()

    from tools.layout import tree
    layout = tree()
    layer = layout.layer(args.layer).id
    files: list[str] = args.files
    if not files:
        if not layout.has(layer, "l10n"):
            print(f"l10n: layer {layer} has no l10n assets, nothing to check")
            return 0
        l10n = str(layout.path(layer, "l10n"))
        for context in sorted(os.listdir(l10n)):
            candidate = os.path.join(l10n, context, "es.yaml")
            if os.path.exists(candidate):
                files.append(candidate)
    if not files:
        print("l10n: no es.yaml files found, nothing to check")
        return 0

    # openmw.cfg order: a later plugin's GameSetting wins.
    settings = gamesettings(args.src or [str(d) for item in layout.ancestry(layer)
                                         for d in layout.plugin_dirs(item.id)])
    problems: list[Problem] = []
    for path in files:
        problems.extend(check_file(
            path, args.reference, args.gmst, settings,
            RETIRED.get(os.path.basename(os.path.dirname(path)))))

    errors = [p for p in problems if p.is_error]
    warnings = [p for p in problems if not p.is_error]
    for problem in (problems if not args.quiet else errors):
        print("%s: %s: %s: %s" % (os.path.relpath(problem.path, HERE),
                                  problem.key or "-", problem.kind,
                                  problem.detail))
    print("l10n: %d errors, %d warnings in %d file(s)"
          % (len(errors), len(warnings), len(files)))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
