// The app's shared state: what the server sent for the sidebar, which view
// is open, and the hash router that keeps the URL in step with it.
import { createSignal } from "solid-js";
import { createStore, reconcile } from "solid-js/store";
import { api, enc, errText } from "./api.js";
import { toast } from "./controls.jsx";

export const [app, setApp] = createStore({
  status: null, // GET /api/status
  groups: [], // GET /api/groups
  reviewCount: undefined, // the review queue's length
});

/* "bank" with a selected group, "review", or null while loading. */
export const [view, setView] = createSignal(null);
export const [selected, setSelected] = createSignal(null);

export const NO_FILTERS = {
  q: "", missing: false, spanish: false, cands: false,
  skipped: false, mismatch: false, stale: false, grunts: false,
};
export const [filters, setFilters] = createStore({ ...NO_FILTERS });

export async function loadStatus() {
  try {
    setApp("status", await api("GET", "/api/status"));
  } catch (e) {
    setApp("status", { error: errText(e) });
  }
}

export async function loadGroups() {
  try {
    setApp("groups", reconcile((await api("GET", "/api/groups")) || [], { key: "key" }));
  } catch (e) {
    toast("could not load groups: " + errText(e));
  }
  try {
    setApp("reviewCount", ((await api("GET", "/api/review")).queue || []).length);
  } catch {
    setApp("reviewCount", undefined);
  }
}

/* The sidebar's counts and bars follow every change to a line; actions call
   this after they write, and calls close together share one refetch. */
let groupsTimer = null;
export function refreshGroups() {
  if (groupsTimer) return;
  groupsTimer = setTimeout(() => {
    groupsTimer = null;
    loadGroups();
  }, 150);
}

export function groupByKey(key) {
  return app.groups.find((g) => g.key === key) || null;
}

/* ---------- hash router ----------

   The URL carries the open view and the bank's filters:
     #/review
     #/g/<encoded group key>[?q=...&missing=1&spanish=1&cands=1&skipped=1&mismatch=1&stale=1&grunts=1]
   so a reload or a shared link restores the view. pushState and
   replaceState fire no hashchange, so writing the hash never re-enters the
   router. */

const FLAGS = ["missing", "spanish", "cands", "skipped", "mismatch", "stale", "grunts"];

export function buildHash(key, f) {
  if (!key) return "#/";
  const parts = [];
  if (f.q && f.q.trim()) parts.push("q=" + enc(f.q));
  for (const name of FLAGS) if (f[name]) parts.push(name + "=1");
  return "#/g/" + enc(key) + (parts.length ? "?" + parts.join("&") : "");
}

function decodeOr(s, dflt) {
  try { return decodeURIComponent(String(s).replace(/\+/g, " ")); } catch { return dflt; }
}

export function parseHash(raw) {
  let h = String(raw || "");
  if (h.charAt(0) === "#") h = h.slice(1);
  if (!h.startsWith("/g/")) return null;
  let rest = h.slice(3);
  let qs = "";
  const cut = rest.indexOf("?");
  if (cut >= 0) { qs = rest.slice(cut + 1); rest = rest.slice(0, cut); }
  const key = rest ? decodeOr(rest, null) : null;
  if (!key) return null;
  const f = { ...NO_FILTERS };
  for (const pair of qs ? qs.split("&") : []) {
    if (!pair) continue;
    const eq = pair.indexOf("=");
    const name = eq < 0 ? pair : pair.slice(0, eq);
    const val = eq < 0 ? "" : decodeOr(pair.slice(eq + 1), "");
    if (name === "q") f.q = val;
    else if (FLAGS.includes(name)) f[name] = val === "" || val === "1" || val === "true";
  }
  return { key, filters: f };
}

/* Write the open bank and its filters to the URL; push adds a history entry. */
export function syncHash(push) {
  if (view() !== "bank") return;
  const h = buildHash(selected(), filters);
  if (h === location.hash) return;
  if (push) history.pushState(null, "", h);
  else history.replaceState(null, "", h);
}

/* What opening a view does beyond setting it; the views register these. */
export const opener = { group: (_key) => {}, review: () => {} };

export function openGroup(key, push = true) {
  setView("bank");
  setSelected(key);
  syncHash(push);
  opener.group(key);
}

export function openReview() {
  setView("review");
  setSelected(null);
  opener.review();
}

export function applyHash() {
  if (location.hash === "#/review") { openReview(); return; }
  const p = parseHash(location.hash);
  if (!p || !groupByKey(p.key)) {
    /* an empty or unknown hash opens the first group */
    if ((view() === "bank" && selected()) || !app.groups.length) return;
    openGroup(app.groups[0].key, false);
    return;
  }
  setFilters({ ...p.filters });
  if (view() !== "bank" || selected() !== p.key) openGroup(p.key, false);
}
