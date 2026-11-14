"""The engine's case fold, the one key every tool compares a record id by.

It stands alone, importing nothing of the tree, so that any module may
key by it: the link tools, the keep file reader, the mod store and the
aligner.
"""

from __future__ import annotations


def engine_fold(text: str) -> str:
    """`text` as the engine folds it to compare a record id or match a topic.

    `Misc::StringUtils::toLower` (references/openmw,
    components/misc/strings/lower.hpp) lowers A to Z and leaves every other
    character alone, so "Ó" and "ó" never match, and `StringRefId`
    compares ids through it. It is the tools' only key for a record id, so
    no tool asks "is this the same id?" differently from the engine.
    """
    # Hot: every link tool keys every id through here. On ASCII text
    # str.lower is the same fold; bytes.lower lowers only A to Z, and UTF-8
    # never encodes another character with a byte in that range.
    if text.isascii():
        return text.lower()
    return text.encode("utf-8", "surrogatepass").lower().decode("utf-8", "surrogatepass")
