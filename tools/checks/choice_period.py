"""A Choice button ends as its English ends (DEC-0454, TOOL-0802).

Usage: python3 -m tools.checks.choice_period [--layer ID]

DEC-0454: a Choice button takes a final period only where its English has
one. The check pairs every Choice label of the layer with its English and
reports, one line each:

  * unwanted period: the Spanish ends in a period and the English ends in
    none ("Follow me" as "Sígueme.");
  * missing period: the English ends in a period and the Spanish ends in
    no mark at all ("Keep the item." as "Quédate con el objeto"), or an
    `EXEMPT` button lost its period.

An ellipsis is no period, and a Spanish question or exclamation ends as
Spanish punctuation needs. "Olvídalo." keeps its period whatever its
English ends in (DEC-0339).

A translation layer's labels pair as twin drift pairs its literals
(tools/checks/twin_drift.py#literal_pairs, `call` "choice"). A mod layer's
are the literals of its last build's strings report whose record the build
writes (tools/mods/generate.py#read_strings), each a Choice label when the
built script shows it on a Choice line; its parent's labels are the
parent's run's. Prints `choice-period: <n> problems, <m> labels` last;
exits 1 on any problem.
"""
from __future__ import annotations

import argparse
import sys

from tools.layout import tree
from tools.tree import align
from tools.tree.aligned import read_aligned
from tools.tree.fold import engine_fold

# Buttons whose period no English decides (DEC-0339).
EXEMPT: frozenset[str] = frozenset({"Olvídalo."})
# The marks a Spanish button may end on where its English ends in a period.
ENDINGS: tuple[str, ...] = (".", "?", "!", "…", "»", '"', "'", ")")
UNWANTED, MISSING = "unwanted period", "missing period"


def ends_in_period(text: str) -> bool:
    """Whether `text` ends in a period, not an ellipsis: a doubled period
    (an English typo, "I can repair them..") is a period."""
    return text.endswith(".") and not text.endswith("...")


def problem(en: str, es: str) -> str:
    """Why a Choice label's end breaks DEC-0454, or ""."""
    en, es = en.strip(), es.strip()
    if not en or not es or es in EXEMPT:
        return ""
    if es + "." in EXEMPT:
        return MISSING
    if ends_in_period(es) and not ends_in_period(en):
        return UNWANTED
    if ends_in_period(en) and not es.endswith(ENDINGS):
        return MISSING
    return ""


def core_labels(layer: str) -> list[tuple[str, str, str]]:
    """(English, Spanish, "Type:id") for each Choice label of a translation
    layer."""
    from tools.checks.twin_drift import aligned_lines, literal_pairs  # noqa: E402
    layout = tree()
    files = list(align.src_files([str(d) for d in layout.plugin_dirs(layer)]))
    english_text, _twins, _texts = aligned_lines(
        list(read_aligned(layout.aligned(layer), core_only=True)))
    return literal_pairs([layout.english(m) for m in layout.masters(layer)],
                         layout.place(layer, "topics"), files, english_text, call="choice")


def mod_labels(layer: str) -> list[tuple[str, str, str]]:
    """(English, Spanish, "Type:id") for each Choice label a mod layer's
    build writes."""
    from tools.checks.twin_drift import shown_literals  # noqa: E402
    from tools.mods import generate  # noqa: E402
    layout = tree()
    # (type, id, topic) folded -> each built script field's Choice labels:
    # a text the field also shows on another call is left out, as the
    # strings report does not say which call its row is.
    choices: dict[tuple[str, str, str], dict[str, set[str]]] = {}
    for rec, dial in generate.with_dialogue(generate.read_built(layout, layer, world=False)):
        kind = str(rec.get("type"))
        if kind not in ("Script", "DialogueInfo"):
            continue
        topic = engine_fold(str((dial or {}).get("id") or "")) if kind == "DialogueInfo" else ""
        fields: dict[str, set[str]] = {}
        for field in ("text", "script_text"):
            if not isinstance(rec.get(field), str):
                continue
            shown = shown_literals(str(rec[field]))
            other = {text.strip() for text, call in shown if call != "choice"}
            fields[field] = {text.strip() for text, call in shown
                             if call == "choice" and text.strip() not in other}
        choices[(kind, engine_fold(str(rec.get("id") or "")), topic)] = fields
    out: list[tuple[str, str, str]] = []
    for item in generate.read_strings(layout, layer):
        field = str(item["field"])
        if not field.endswith(":literal") or not item.get("spanish"):
            continue
        kind = str(item["type"])
        topic = engine_fold(str(item.get("topic") or "")) if kind == "DialogueInfo" else ""
        shown = choices.get((kind, engine_fold(str(item["id"])), topic), {})
        spanish = str(item["spanish"]).strip()
        if spanish in shown.get(field.removesuffix(":literal"), set()):
            out.append((str(item["english"]).strip(), spanish, f"{kind}:{item['id']}"))
    return out


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    args = parser.parse_args(argv[1:])
    layout = tree()
    layer = layout.layer(args.layer).id
    labels = mod_labels(layer) if layout.layer(layer).mod is not None else core_labels(layer)
    found = sorted({(why, where, en, es) for en, es, where in labels
                    for why in [problem(en, es)] if why})
    for why, where, en, es in found:
        print(f"choice-period: {why}\t{where}\t{en}\t{es}")
    print(f"choice-period: {len(found)} problems, {len(labels)} labels")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
