## NNN. `rename_topic.py` renames a topic id by case alone (2026-10-19)

Context: DECISIONS 185(1) puts topic ids in sentence case. 347 and 353
left twelve ids with stray capitals ("Metafísica Divina", "La Profecía
Perdida", "ataques de Durmientes", ...) because a case-only rename was not safe through
`scripts/rename_topic.py`. Two gaps made it unsafe. First, the file
rename: the script already went through a temporary name on disk. But
with `core.ignorecase`, the macOS default and this repository's
setting, a plain rename leaves git's index on the old spelling. `git
add` keeps it there, so the commit carried the old file name and a
fresh checkout on a case-sensitive disk would not match a new unpack.
Second, the engine compares topic ids without case. So when the old id
was also a live English topic id, the rename wrote a DELETED stub for
the old id, and that stub would delete the renamed topic itself. The
same match made the reverse-trap check refuse the new id.

Decision: a rename whose ids differ only by case keeps the same id in
the engine's eyes. It never writes the DELETED stub and is never refused
as the reverse trap. A topic file that git tracks moves with `git mv`,
so the index follows: through the temporary name for a case-only rename,
in one step otherwise. An untracked file, or one outside a repository,
moves with `os.rename` as before. Everything else is unchanged: the
record, AddTopic in result scripts and Script records, the topics.tsv
row and the links.tsv rows all follow the rename, comparing without
case.

Rejected: a separate `--case-only` flag. The case is detectable from the
two ids, and a flag the caller could forget would bring back the stub
trap. Also rejected: telling the caller to run `git mv` by hand after
the script. Every earlier rename went through the script so that no
step is manual (185).

Consequences: `scripts/rename_topic.py#move_file` and `#git_tracked`.
Three tests in `tests/test_rename_topic.py`: a case-only rename moves the
record, the file, AddTopic and the manifest without a stub; inside a
git repository with `core.ignorecase` the index takes the new spelling
(the test fails with a plain rename); the registry row follows. The git
test clears every GIT_* variable, since inside the pre-commit hook git
exports GIT_INDEX_FILE and the temporary repository would write the
outer index.
