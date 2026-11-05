// Mod rebuilds (TOOL-0577): after a write voice-ui rebuilds each stale mod
// layer by itself, and "Rebuild mods" starts the same rebuild by hand. The
// page holds one stream of the rebuild status (GET /api/rebuild/events), or
// polls GET /api/rebuild while a check or a rebuild runs when the stream is
// down, so the sidebar and the review card show each layer's steps, then
// reloads what it shows once the rebuild is done. Core's lines stay usable
// meanwhile.
import { createEffect, createRoot, untrack } from "solid-js";
import { reconcile } from "solid-js/store";
import { api, errText } from "./api.js";
import { toast } from "./controls.jsx";
import { app, loadGroups, setApp, view } from "./state.js";
import { loadFiles } from "./bank.js";
import { refreshCard } from "./review.js";
import { finishedJobs } from "./finished.js";

const EMPTY = { read_only: {}, job: null, checking: false };
let timer = null;
let polling = false;
/* The page's one event stream, one connection of the browser's few per
   host; null once it is closed for good. */
let stream = null;
/* The finished jobs the page has acted on (finished.js). */
const newlyFinished = finishedJobs();

/* Whether a check or a rebuild is asked or running (State.rebuild_json). */
export const busy = (r) => !!(r && (r.checking || (r.job && r.job.running)));

const streaming = () => !!stream && stream.readyState === EventSource.OPEN;

export async function startRebuild() {
  try {
    const r = await api("POST", "/api/rebuild");
    setApp("rebuild", "job", { id: r.job_id, running: true, layers: [], notes: [], progress: {},
      error: null, auto: false });
  } catch (e) {
    toast(errText(e));
  }
}

/* Follow every rebuild the page learns of: by its stream, or, while that is
   down, by polling once a click, an action's group reload or the opened
   page shows one. Whatever path sets the status, a newly finished job is
   acted on once (`finish`). Called once the page holds the server's first
   status, which sets where it starts (finished.js). */
export function followRebuilds() {
  listen();
  createRoot(() => {
    createEffect(() => {
      if (busy(app.rebuild)) follow();
    });
    createEffect(() => {
      const job = app.rebuild.job;
      const done = newlyFinished(job ? { id: job.id, running: !!job.running } : null);
      if (done) untrack(() => finish(job));
    });
  });
}

/* Open the stream. The browser retries a dropped one by itself; until it
   is back, or for good when the server has none (an older voice-ui), the
   page polls. */
function listen() {
  if (typeof EventSource === "undefined") return;
  const es = new EventSource("/api/rebuild/events");
  stream = es;
  es.onmessage = (ev) => {
    let r;
    try { r = JSON.parse(ev.data); } catch { return; }
    stop();
    take(r);
  };
  es.onerror = () => {
    if (es.readyState === EventSource.CLOSED) stream = null;
    if (busy(app.rebuild)) follow();
  };
}

function follow() {
  if (timer || streaming()) return;
  timer = setInterval(poll, 1000);
  poll();
}

function stop() {
  if (timer) { clearInterval(timer); timer = null; }
}

async function poll() {
  if (polling) return;
  if (streaming()) { stop(); return; }
  polling = true;
  let r;
  try {
    r = await api("GET", "/api/rebuild");
  } catch (e) {
    stop();
    toast("rebuild polling stopped: " + errText(e));
    return;
  } finally {
    polling = false;
  }
  if (!busy(r)) stop();
  take(r);
}

/* Show a rebuild status, from the stream or a poll. */
function take(r) {
  setApp("rebuild", reconcile(r || EMPTY));
}

/* A job the page sees finished for the first time: tell the owner, and
   read the lines again. */
async function finish(job) {
  /* a superseded job went stale under a publish and a later pass
     follows it (State._run_rebuild): nothing to tell, nothing to read */
  if (job.superseded) return;
  if (job.error) toast("Rebuilding " + (job.layers || []).join(", ") + " failed: " + job.error.split("\n")[0]);
  else if (!job.auto) {
    toast((job.rebuilt || []).length ? "rebuilt " + job.rebuilt.join(", ") : "every mod layer was current", "info");
  }
  /* The catalog may have reloaded: show the lines as it now has them. The
     review queue keeps its order; only the card is read again. */
  await loadGroups();
  if (view() === "bank") await loadFiles();
  else if (view() === "review") await refreshCard();
}
