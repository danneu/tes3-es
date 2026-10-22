#!/usr/bin/env python3
"""Read-only terminology lookup and generated decision index."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from tools.layout import Tree
from tools.terms.term_store import Store


def human(results: list[dict[str, Any]]) -> str:
    """Render every payload fact; nested historical definitions remain visible."""
    def render(value: Any, indent: int = 0) -> list[str]:
        prefix = " " * indent
        if isinstance(value, dict):
            lines: list[str] = []
            for key, item in value.items():
                if isinstance(item, (dict, list)) and item:
                    lines.append(f"{prefix}{key}:")
                    lines.extend(render(item, indent + 2))
                else:
                    lines.append(f"{prefix}{key}: {json.dumps(item, ensure_ascii=False)}")
            return lines
        if isinstance(value, list):
            lines = []
            for item in value:
                if isinstance(item, (dict, list)):
                    lines.append(f"{prefix}-")
                    lines.extend(render(item, indent + 2))
                else:
                    lines.append(f"{prefix}- {item}")
            return lines
        return [f"{prefix}{value}"]

    return "\n\n".join("\n".join(render(result)) for result in results)


def main(argv: list[str] | None = None, layout: Tree | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", nargs="?")
    parser.add_argument("--layer", help="layer to resolve (default: the root layer)")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--index", action="store_true", help="print generated Markdown decision index")
    parser.add_argument("--write-index", action="store_true",
                        help="write the decision index under tmp/ (it is not tracked)")
    args = parser.parse_args(argv)
    if not (args.index or args.write_index) and args.query is None:
        parser.error("supply a term query, --index or --write-index")
    try:
        store = Store.load(layout)
        if args.index:
            print(store.decision_index(), end="")
            return 0
        if args.write_index:
            store.term_index_path.parent.mkdir(parents=True, exist_ok=True)
            store.term_index_path.write_text(store.decision_index(), encoding="utf-8")
            print(store.term_index_path.relative_to(store.layout.root))
            return 0
        ambiguities = store.ambiguities(args.layer)
        results = []
        for resolved in store.lookup(args.query, args.layer):
            payload = resolved.as_dict()
            payload["non_enforcement"] = {
                form: ids for form, ids in ambiguities.items()
                if resolved.definition["id"] in ids}
            payload["matching_limitations"] = (
                "legacy-v1: whole-word, case/accent folding, escaped whitespace; "
                "only explicit forward forms enforce; linguistic inflections and "
                "alternative reasons do not select senses or expand matching.")
            payload["decision_links"] = [
                {"token": n, "path": str(store.decisions_path),
                 "title": store.decision_titles[n]}
                for n in resolved.definition["decision_refs"]]
            results.append(payload)
        if args.json:
            print(json.dumps(results, ensure_ascii=False, indent=2))
        elif results:
            print(human(results))
        else:
            print(f"No term matches {args.query!r} in {args.layer or store.root_layer}.")
        return 0 if results else 1
    except (ValueError, OSError) as exc:
        print(f"term: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
