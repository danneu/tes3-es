// Mod rebuilds (TOOL-0577): after a write voice-ui rebuilds each stale mod
// layer by itself, and "Rebuild mods" starts the same rebuild by hand. The
// page follows GET /api/rebuild while a check or a rebuild runs, so the
// sidebar and the review card show each layer's steps, then reloads what
// it shows once the rebuild is done. Core's lines stay usable meanwhile.
import { createEffect, createRoot } from "solid-js";
import { reconcile } from "solid-js/store";
import { api, errText } from "./api.js";
import { toast } from "./controls.jsx";
import { app, loadGroups, setApp, view } from "./state.js";
import { loadFiles } from "./bank.js";
import { refreshCard } from "./review.js";

let timer = null;
let polling = false;
/* The finished job the page last told the owner about. */
let reported = null;

/* Whether a check or a rebuild is asked or running (State.rebuild_json). */
export const busy = (r) => !!(r && (r.checking || (r.job && r.job.running)));

export async function startRebuild() {
  try {
    const r = await api("POST", "/api/rebuild");
    setApp("rebuild", "job", { id: r.job_id, running: true, layers: [], notes: [], progress: {},
      error: null, auto: false });
  } catch (e) {
    toast(errText(e));
  }
}

/* Follow every rebuild the page learns of: a click, the status an action's
   group reload fetched, or a page opened on one. */
export function followRebuilds() {
  createRoot(() => createEffect(() => {
    if (busy(app.rebuild)) follow();
  }));
}

function follow() {
  if (timer) return;
  timer = setInterval(poll, 1000);
  poll();
}

function stop() {
  if (timer) { clearInterval(timer); timer = null; }
}

async function poll() {
  if (polling) return;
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
  setApp("rebuild", reconcile(r || { read_only: {}, job: null, checking: false }));
  if (busy(r)) return;
  stop();
  const job = r.job;
  /* a superseded job went stale under a publish and a later pass
     followed it (State._run_rebuild): nothing to tell */
  if (job && job.id !== reported && !job.superseded) {
    reported = job.id;
    if (job.error) toast("Rebuilding " + (job.layers || []).join(", ") + " failed: " + job.error.split("\n")[0]);
    else if (!job.auto) {
      toast(job.rebuilt.length ? "rebuilt " + job.rebuilt.join(", ") : "every mod layer was current", "info");
    }
  }
  /* The catalog may have reloaded: show the lines as it now has them. The
     review queue keeps its order; only the card is read again. */
  await loadGroups();
  if (view() === "bank") await loadFiles();
  else if (view() === "review") await refreshCard();
}
