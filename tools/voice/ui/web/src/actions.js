// Which actions a line allows (plan/261106-1010/D4, D11): the one rule the
// bank rows, the takes and the review card read every write control's
// state from, so no view keeps a read-only flag of its own. No imports: the
// unit tests run it under Node (tests/test_voice_web.py).

/* What `line` (a GET /api/file entry: its `layer` and `read_only`) allows
   under `status` (GET /api/rebuild, or null before the page has one).
   The status's `read_only` wins over the entry's, so a write that stales
   or a check that clears a layer reaches every line on screen at once; the
   entry's mark serves until the page holds a status. Returns:
     readOnly: why the line's writes are off, or null;
     rebuilding: a rebuild over the line's layer runs;
     error: the last rebuild failed over the layer, with its error;
     play, later: always on;
     write: every action that writes the line's state;
     rebuild: the line's own "Rebuild mods", on a read-only line with no
       rebuild running. */
export function lineActions(line, status) {
  const shown = status && status.read_only;
  const readOnly = (shown ? shown[line.layer] : line.read_only) || null;
  const job = status && status.job;
  /* a job just clicked has no layers yet: it covers every stale one */
  const over = !!job && (!(job.layers || []).length || job.layers.includes(line.layer));
  const rebuilding = !!readOnly && over && !!job.running;
  const error = readOnly && over && !job.running && job.error ? job.error : null;
  return {
    readOnly,
    rebuilding,
    error,
    play: true,
    later: true,
    write: !readOnly,
    rebuild: !!readOnly && !rebuilding,
  };
}
