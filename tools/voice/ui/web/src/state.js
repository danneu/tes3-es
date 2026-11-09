// The app's shared state: what the server sent for the sidebar, which view
// is open, and the URL format the routes keep it in step with.
import { createSignal } from "solid-js";
import { createStore, reconcile } from "solid-js/store";
import { api, enc, errText } from "./api.js";
import { toast } from "./controls.jsx";
import { lineActions } from "./actions.js";

export const [app, setApp] = createStore({
  status: null, // GET /api/status
  groups: [], // GET /api/groups
  characters: [], // GET /api/characters, by name (plan/261109-1221/D9)
  /* whether the first answer for `characters` came, so a character route
     tells an id still loading from an unknown one */
  charactersLoaded: false,
  reviewCount: undefined, // the review queue's length
  /* GET /api/rebuild: the read-only mod layers, each with why, and their
     debt, the last rebuild and whether a check runs (rebuild.js);
     `read_only` is null until the page has the server's answer
     (actions.js) */
  rebuild: { read_only: null, stale: {}, job: null, checking: false },
});

/* "bank" with a selected group or character bank, "review", "characters",
   or null while loading. */
export const [view, setView] = createSignal(null);
export const [selected, setSelected] = createSignal(null);

export const NO_FILTERS = {
  q: "", needs: false, missing: false, spanish: false, cands: false,
  skipped: false, mismatch: false, stale: false, grunts: false,
  sort: "", // "" in file order; SORTS names the others
  layer: "", // "" for every layer's lines, else one layer's (plan/261103-1304/D8)
};
/* The bank's row orders besides file order, by their `sort` param. */
export const SORTS = { recent: "latest change first" };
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
  await loadCharacters();
  /* A catalog load or a write may have left a mod layer read-only. */
  try {
    setApp("rebuild", reconcile((await api("GET", "/api/rebuild")) ||
      { read_only: {}, stale: {}, job: null, checking: false }));
  } catch { /* keep the last answer */ }
  /* Review counts its own queue (review.js#done); /api/review is slow. */
  if (view() === "review") return;
  try {
    setApp("reviewCount", ((await api("GET", "/api/review")).queue || []).length);
  } catch {
    setApp("reviewCount", undefined);
  }
}

export async function loadCharacters() {
  try {
    setCharacters((await api("GET", "/api/characters")) || []);
  } catch (e) {
    toast("could not load characters: " + errText(e));
  }
  setApp("charactersLoaded", true);
}

/* A character change answers with the whole list (server.py#character_change). */
export function setCharacters(list) {
  setApp("characters", reconcile(list, { key: "id" }));
  setApp("charactersLoaded", true);
}

export function characterById(id) {
  return app.characters.find((c) => c.id === id) || null;
}

/* A character's bank key: its page's lines, samples and jobs go by it as a
   group's go by the group key (server.py#CHARACTER_BANK). */
export const characterBank = (id) => "characters/" + id;
/* The character a bank key names, or null for a group's. */
export function bankCharacterId(key) {
  const m = /^characters\/(\d+)$/.exec(String(key || ""));
  return m ? Number(m[1]) : null;
}

/* Run fn now or, while a run is in flight, once more after it: calls during
   a run share that one rerun, so a server slower than the owner's keys
   never has more than one of these fetches queued. */
export function coalesced(fn) {
  let running = null;
  let again = false;
  const run = () => {
    if (running) {
      again = true;
      return running;
    }
    running = (async () => {
      try {
        await fn();
      } finally {
        running = null;
        if (again) {
          again = false;
          run();
        }
      }
    })();
    return running;
  };
  return run;
}

/* The sidebar's counts and bars follow every change to a line; actions call
   this after they write, and calls close together share one refetch. */
const reloadGroups = coalesced(loadGroups);
let groupsTimer = null;
export function refreshGroups() {
  if (groupsTimer) return;
  groupsTimer = setTimeout(() => {
    groupsTimer = null;
    reloadGroups();
  }, 150);
}

/* What a line allows now (actions.js), under the page's rebuild status. */
export const allowed = (line) => lineActions(line, app.rebuild);

/* A line's layer when it is not the root layer's, for its badge; null else. */
export function otherLayer(layer) {
  const root = app.status && app.status.root_layer;
  return layer && root && layer !== root ? layer : null;
}

export function groupByKey(key) {
  return app.groups.find((g) => g.key === key) || null;
}

/* ---------- routes ----------

   The URL carries the open view and the bank's filters (main.jsx holds
   the routes):
     #/review
     #/characters
     #/characters/<id>-<slug>[?the bank's filters]
     #/g/<encoded group key>[?q=...&needs=1&missing=1&spanish=1&cands=1&skipped=1&mismatch=1&stale=1&grunts=1&sort=recent&layer=<id>]
   so a reload or a shared link restores the view. The routes set `view`
   and `selected`, and copy the search params into `filters`. */

const FLAGS = ["needs", "missing", "spanish", "cands", "skipped", "mismatch", "stale", "grunts"];

/* The route of a group's bank; the key's slashes stay inside one segment. */
export const groupHref = (key) => "/g/" + enc(key);
/* The route of a character's page; the slug is cosmetic (plan/261109-1221/D2). */
export const characterHref = (c) => "/characters/" + c.id + "-" + c.slug;

/* The bank's filters a route's search params name. */
export function filtersFrom(search) {
  const f = { ...NO_FILTERS, q: typeof search.q === "string" ? search.q : "" };
  if (Object.hasOwn(SORTS, search.sort)) f.sort = search.sort;
  if (typeof search.layer === "string") f.layer = search.layer;
  for (const name of FLAGS) {
    const v = search[name];
    f[name] = v === "" || v === "1" || v === "true";
  }
  return f;
}

/* The search param that sets one filter; a cleared filter leaves the URL. */
export function filterParam(name, value) {
  if (name === "q" || name === "sort" || name === "layer") return { [name]: value || undefined };
  return { [name]: value ? "1" : undefined };
}
