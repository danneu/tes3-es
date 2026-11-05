// Which finished rebuild job a status brings that the page has not acted on
// yet (rebuild.js). A job is known by its id, so the page acts once on each,
// whichever path brought its status (the stream, a poll, a click or a group
// reload), and even when it never saw the job running. No imports: the unit
// tests run it under Node (tests/test_voice_web.py).

/* A tracker: call it with each status's job (State.rebuild_json's `job`,
   or null); it returns the job to act on, or null. The first status only
   sets where the page starts: a job finished before the page opened is
   not news. */
export function finishedJobs() {
  let started = false;
  let handled = null;
  return (job) => {
    if (!started) {
      started = true;
      if (job && !job.running) handled = job.id;
      return null;
    }
    if (!job || job.running || job.id === handled) return null;
    handled = job.id;
    return job;
  };
}
