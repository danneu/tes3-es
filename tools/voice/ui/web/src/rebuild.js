// The "Rebuild mods" action (plan/261104-1610/D2): a mod layer whose build
// went stale lists its lines read-only, and this rebuilds every stale mod
// layer on the server, then reloads its catalog, so their lines are writable
// with no restart. The run is a server job polled like generate-missing
// (bank.js#pollJob); core's lines stay usable while it runs.
import { api, enc, errText } from "./api.js";
import { toast } from "./controls.jsx";
import { app, loadGroups, setApp, view } from "./state.js";
import { loadFiles } from "./bank.js";
import { openReview } from "./review.js";

let timer = null;

export async function startRebuild() {
  try {
    const r = await api("POST", "/api/rebuild");
    setApp("rebuild", "job", { id: r.job_id, running: true, layers: [], error: null });
    watch();
  } catch (e) {
    toast(errText(e));
  }
}

/* Poll a running rebuild: after a click, or when the page opens on one. */
export function watch() {
  const job = app.rebuild.job;
  if (timer || !job || !job.running) return;
  timer = setInterval(poll, 1500);
  poll();
}

function stop() {
  if (timer) { clearInterval(timer); timer = null; }
}

async function poll() {
  const job = app.rebuild.job;
  if (!job) { stop(); return; }
  let j;
  try {
    j = await api("GET", "/api/jobs/" + enc(job.id));
  } catch (e) {
    stop();
    toast("rebuild polling stopped: " + errText(e));
    return;
  }
  if (!app.rebuild.job || app.rebuild.job.id !== job.id) return;
  setApp("rebuild", "job", j);
  if (j.running) return;
  stop();
  if (j.error) toast("Rebuild mods failed: " + j.error.split("\n")[0]);
  else toast(j.rebuilt.length ? "rebuilt " + j.rebuilt.join(", ") : "every mod layer was current", "info");
  /* The catalog reloaded: show the lines as it now has them. */
  await loadGroups();
  if (view() === "bank") await loadFiles();
  else if (view() === "review") await openReview();
}
