"""Generate the README progress block for Spanish voice files."""

from __future__ import annotations

import argparse
from pathlib import Path


START = "<!-- voice-progress:start -->"
END = "<!-- voice-progress:end -->"
AUDIO_SUFFIXES = {".mp3", ".wav"}


def audio_paths(directory: Path) -> set[str]:
    """Return case-insensitive audio paths relative to directory."""
    if not directory.is_dir():
        raise NotADirectoryError(directory)
    return {
        path.relative_to(directory).as_posix().casefold()
        for path in directory.rglob("*")
        if path.is_file() and path.suffix.casefold() in AUDIO_SUFFIXES
    }


def progress_block(ported: int, total: int) -> str:
    """Render the generated Markdown block."""
    percent = ported / total * 100 if total else 0.0
    return (
        f'{START}\n<progress value="{ported}" max="{total}">'
        f"{ported} of {total:,} files</progress>\n\n"
        f"{ported:,} / {total:,} English voice files ported to Spanish "
        f"({percent:.2f}%).\n{END}"
    )


def update_readme(readme: Path, block: str) -> bool:
    """Replace the marked block and report whether it changed."""
    text = readme.read_text(encoding="utf-8")
    start = text.find(START)
    end = text.find(END)
    if start < 0 or end < start:
        raise ValueError(f"voice progress markers are missing or out of order in {readme}")
    updated = text[:start] + block + text[end + len(END):]
    if updated == text:
        return False
    readme.write_text(updated, encoding="utf-8")
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("english", type=Path, help="English Sound/Vo directory")
    parser.add_argument("spanish", type=Path, help="Spanish Sound/Vo directory")
    parser.add_argument("readme", type=Path, nargs="?", default=Path("README.md"))
    args = parser.parse_args()

    english = audio_paths(args.english)
    spanish = audio_paths(args.spanish)
    ported = len(english & spanish)
    unmatched = spanish - english
    if unmatched:
        names = ", ".join(sorted(unmatched))
        raise ValueError(f"Spanish voice files without an English counterpart: {names}")
    changed = update_readme(args.readme, progress_block(ported, len(english)))
    state = "updated" if changed else "already current"
    print(f"voice progress: {ported}/{len(english)} ({state})")


if __name__ == "__main__":
    main()
