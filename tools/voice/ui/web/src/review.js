// Review mode (TOOL-0528): one line at a time from the derived queue (GET
// /api/review), suspects first. A line waits on its unheard takes, a stale
// clip or a tool's no-speech mark. Use publishes a take and keep keeps what
// the line has; both write provenance at once, so the owner can stop
// anywhere. "later" only moves an item to the end of this session's queue.
import { batch } from "solid-js";
import { createStore, reconcile } from "solid-js/store";
import { api, enc, errText } from "./api.js";
import { play, stopAudio, toast } from "./controls.jsx";
import { app, coalesced, refreshGroups, setApp } from "./state.js";
import { setModal, stopJobPolling } from "./bank.js";
import { candId, enSound, esSound, forgetTake, forgetTakes, isPromoted, lastPlayedTake, playTake } from "./takes.jsx";

export const [rv, setRv] = createStore({
  queue: [], // the queue's items, the shown one first
  history: [], // the owner's latest decisions, newest first (State.review_history)
  file: null, // GET /api/file of the shown item
  loaded: false,
  error: null,
  acted: false, // browsers refuse sound before the first click or key
  busy: null, // the action running on the shown item
});
/* The text a retake speaks and its direction, by path, as the owner typed them. */
export const [spoken, setSpoken] = createStore({});
export const [directions, setDirections] = createStore({});
/* The direction the owner last typed or used, by bank and tone: the next card
   of that bank and tone starts from it, over its line's saved one, since a
   run of similar lines tends to need the same nudge. */
const carried = new Map();
const carryKey = (it) => it.group + "|" + it.tone;

/* The card's direction box: what the owner sets here carries to the next card. */
export function setDirection(path, value) {
  setDirections(path, value);
  if (item()) carried.set(carryKey(item()), value);
}

/* Save the shown bank's kept tags; the server answers with them as stored. */
export async function saveTags(tags) {
  const f = rv.file;
  if (!f) return;
  try {
    const saved = await api("PUT", "/api/groups/" + enc(f.group) + "/tags", { tags });
    if (rv.file && rv.file.group === f.group) setRv("file", "voice_tags", saved.tags);
  } catch (e) {
    toast(errText(e));
  }
}

export const REVIEW_KEYS = "keys: 1-9 play a take, p use the take played last, r retake, " +
  "k keep the clip, n no speech, a keep no speech, v voice a marked line, l later, e EN, s ES";

export const item = () => rv.queue[0] || null;

/* What the card's writes wait on (server.py#State.waiting_on): its mod
   layer `rebuilding`, with the rebuild's steps for it when the page has
   them, or `stale` with nothing running, which a write rebuilds first;
   `error` is the last rebuild's when it failed over that layer. */
export function waitOn() {
  const f = rv.file;
  if (!f) return null;
  const job = app.rebuild.job;
  const over = !!job && (job.layers || []).includes(f.layer);
  if (over && job.running) return { layer: f.layer, state: "rebuilding", at: (job.progress || {})[f.layer] };
  if (!f.waiting_on) return null;
  const error = over && !job.running ? job.error : null;
  /* a rebuild the card saw start and the page has not followed yet */
  const state = f.waiting_on.state === "rebuilding" && !job ? "rebuilding" : "stale";
  return { layer: f.waiting_on.layer, state, at: null, error };
}

/* The card's writes are off while an action runs or its layer rebuilds;
   playing and Later stay on. */
export const locked = () => !!rv.busy || (waitOn() || {}).state === "rebuilding";
export const isMark = () => !!item() && item().kind === "mark";
export const enUrl = (f) => "/audio/en/" + enc(f.path);
export const esUrl = (f) => "/audio/es/" + enc(f.path) + "?v=" + Date.now();

/* Play a sound from its start: here a key or a new card always restarts the
   sound, where a play button toggles it. */
function replay(url, id) {
  stopAudio();
  play(url, id);
}

/* The takes the card lists: all but the one in use. */
export const freeTakes = (f) => (f.candidates || []).filter((c) => !isPromoted(f, c));
const firstUnheard = (f) => (f.candidates || []).find((c) => c.unheard) || null;

/* What a new card plays: `first` is "en" or "es", and `both` plays the
   other right after. A per-browser choice, so kept in localStorage. */
const AUTOPLAY_KEY = "voice-ui.review.autoplay";
const AUTOPLAY_DEFAULT = { first: "en", both: true };

function savedAutoplay() {
  try {
    const v = JSON.parse(localStorage.getItem(AUTOPLAY_KEY) || "null");
    if (v && (v.first === "en" || v.first === "es")) return { first: v.first, both: !!v.both };
  } catch { /* no storage, or a bad value */ }
  return { ...AUTOPLAY_DEFAULT };
}

export const [autoplay, setAutoplayStore] = createStore(savedAutoplay());

export function setAutoplay(field, value) {
  setAutoplayStore(field, value);
  try { localStorage.setItem(AUTOPLAY_KEY, JSON.stringify(autoplay)); } catch { /* ignore */ }
}

/* A new card plays the English and the Spanish in the order the header
   picks, or only the first. The Spanish is what put the line in the queue:
   its first unheard take, else its clip, else its first take. A mark, or a
   line with neither, plays its English alone. */
function playCard(shown, f) {
  stopAudio();
  const en = (next) => play(enUrl(f), enSound(f), next);
  let es = null;
  if (shown.kind !== "mark") {
    const take = firstUnheard(f) || (f.has_spanish ? null : (f.candidates || [])[0]);
    if (take) es = (next) => playTake(f, take, next);
    else if (f.has_spanish) es = (next) => play(esUrl(f), esSound(f), next);
  }
  if (!es) return en();
  const [first, second] = autoplay.first === "es" ? [es, en] : [en, es];
  first(autoplay.both ? () => { if (item() === shown) second(); } : undefined);
}

export async function openReview() {
  stopAudio();
  stopJobPolling();
  setModal(null);
  forgetTakes();
  carried.clear();
  batch(() => {
    setRv({ queue: [], history: [], file: null, loaded: false, error: null, acted: false,
      busy: null });
    setSpoken(reconcile({}));
    setDirections(reconcile({}));
  });
  try {
    const r = await api("GET", "/api/review");
    setRv({ queue: r.queue || [], history: r.history || [], loaded: true });
  } catch (e) {
    setRv("error", errText(e));
    return;
  }
  setApp("reviewCount", rv.queue.length);
  await showItem();
}

async function showItem() {
  const shown = item();
  setRv("file", null);
  if (!shown) return;
  let f;
  try {
    f = await api("GET", "/api/file?path=" + enc(shown.path));
  } catch (e) {
    toast(errText(e));
    return;
  }
  if (item() !== shown) return;
  const carry = carried.get(carryKey(shown));
  if (carry !== undefined && directions[f.path] === undefined && carry !== (f.direction || "")) {
    setDirections(f.path, carry);
  }
  setRv("file", f);
  if (rv.acted) playCard(shown, f);
  /* a card that waits on a rebuild the page may not know of yet: its
     status starts the following (rebuild.js#followRebuilds) */
  if (f.waiting_on) {
    try {
      setApp("rebuild", reconcile(await api("GET", "/api/rebuild")));
    } catch { /* the card still says it waits */ }
  }
}

/* Read the shown card again, keeping the queue: after a rebuild the line
   is writable and its records may have changed. */
export async function refreshCard() {
  const shown = item();
  if (!shown || !rv.file) return;
  let f;
  try {
    f = await api("GET", "/api/file?path=" + enc(shown.path));
  } catch (e) {
    toast(errText(e));
    return;
  }
  if (item() === shown && rv.file && rv.file.path === f.path) setRv("file", reconcile(f));
}

/* Run one action on the shown item at a time. */
async function act(name, fn) {
  if (!rv.file || rv.busy) return;
  const wait = waitOn();
  if (wait && wait.state === "rebuilding") {
    toast("waiting on " + wait.layer + " rebuild", "info");
    return;
  }
  setRv("busy", name);
  try {
    await fn(rv.file);
  } catch (e) {
    toast(errText(e));
  } finally {
    setRv("busy", null);
  }
}

function done() {
  batch(() => {
    setRv("acted", true);
    /* drop the file with its item, so no card shows it against the next one */
    setRv("file", null);
    setRv("queue", (q) => q.slice(1));
    setApp("reviewCount", rv.queue.length);
  });
  /* the next card first: the counts' fetches would hold up its own on the
     server. The bars' yellow share shrinks as the owner hears clips. */
  showItem().finally(() => {
    refreshGroups();
    loadHistory();
  });
}

/* The queue stays this session's order; only the decision list is fetched
   again, one fetch at a time however fast the owner decides. */
const loadHistory = coalesced(async () => {
  try {
    setRv("history", reconcile((await api("GET", "/api/review")).history || []));
  } catch (e) {
    toast(errText(e));
  }
});

/* Show a past decision on the card, where the card's own actions change it.
   A mark goes back to the server's queue; a clip is never unheard, so it
   reopens on this session's card alone, and a retake, an older take, keep
   or no speech decides it again. */
export async function reopen(h) {
  if (rv.busy) return;
  setRv("busy", "reopen");
  try {
    const f = h.kind === "mark"
      ? await api("POST", "/api/reopen", { path: h.path })
      : await api("GET", "/api/file?path=" + enc(h.path));
    batch(() => {
      setRv("acted", true);
      setRv("file", null);
      setRv("queue", (q) => [{ path: f.path, group: f.group, kind: h.kind, tone: f.tone,
        reason: h.reason, has_spanish: !!f.has_spanish, stale: !!f.voice_stale, unheard: 0,
        suspect: [] }, ...q.filter((it) => it.path !== f.path)]);
      setApp("reviewCount", rv.queue.length);
    });
  } catch (e) {
    toast(errText(e));
    return;
  } finally {
    setRv("busy", null);
  }
  refreshGroups();
  loadHistory();
  showItem();
}

/* Keep what the line has: a tool's mark, or the clip over the takes made
   since. It publishes nothing new. */
export const keep = () => act("keep", async (f) => {
  if (!isMark() && !f.has_spanish) { toast("no clip to keep; use a take"); return; }
  await api("POST", "/api/keep", { path: f.path });
  done();
});

/* A take the owner picked by ear is promoted as approved: the only way a
   take reaches the game. */
export const useTake = (id) => act("use", async (f) => {
  await api("POST", "/api/promote", { path: f.path, candidate: id });
  const used = (f.candidates || []).find((c) => candId(c) === id);
  if (used && item()) carried.set(carryKey(item()), used.direction || "");
  done();
});

export const noSpeech = () => act("nospeech", async (f) => {
  await api("POST", "/api/no-speech", { path: f.path });
  done();
});

export function later() {
  if (rv.queue.length < 2) return;
  batch(() => {
    setRv("acted", true);
    setRv("queue", (q) => [...q.slice(1), q[0]]);
  });
  showItem();
}

/* the text a retake speaks: the owner's edit, else what the current clip
   spoke, else the translation (a stale clip spoke an older text) */
export function spokenText(it, f) {
  if (spoken[f.path] !== undefined) return spoken[f.path];
  if (it && !it.stale && f.generated_text) return f.generated_text;
  return f.spanish || "";
}

export const retake = () => act("retake", async (f) => {
  const body = { path: f.path };
  const d = directions[f.path];
  if (d !== undefined) body.direction = d.trim();
  const text = spokenText(item(), f).trim();
  if (text && text !== (f.spanish || "").trim()) body.text = text;
  const cand = await api("POST", "/api/generate", body);
  setDirections(f.path, undefined);
  const fresh = await api("GET", "/api/file?path=" + enc(f.path));
  if (!rv.file || rv.file.path !== f.path) return;
  setRv("file", reconcile(fresh));
  if (cand) playTake(fresh, cand);
});

export const deleteTake = (id) => act("delete", async (f) => {
  await api("DELETE", "/api/candidates", { path: f.path, candidate: id });
  forgetTake(f.path, (taken) => taken !== id);
  const fresh = await api("GET", "/api/file?path=" + enc(f.path));
  if (rv.file && rv.file.path === f.path) setRv("file", reconcile(fresh));
});

/* A line fill marked no speech, voiced after all: the mark goes and a take
   is made, which the owner uses or retakes in place. */
export const voiceMark = () => act("voice", async (f) => {
  if (!isMark()) return;
  const fresh = await api("POST", "/api/voice-mark", { path: f.path });
  batch(() => {
    setRv("queue", 0, { path: fresh.path, group: fresh.group, kind: "clip", tone: fresh.tone,
      has_spanish: false, stale: false, unheard: 1, suspect: [] });
    setRv("acted", true);
  });
  showItem();
});

export function reviewKey(ev) {
  const k = ev.key;
  const run = (fn) => { ev.preventDefault(); fn(); };
  if (k === "Escape") return stopAudio();
  const f = rv.file;
  if (!f) return;
  if (isMark()) {
    if (k === "a") return run(keep);
    if (k === "v") return run(voiceMark);
    if (k === "l") return run(later);
    if (k === "e") return run(() => replay(enUrl(f), enSound(f)));
    return;
  }
  if (k === "k") return run(keep);
  if (k === "r") return run(retake);
  if (k === "n") return run(noSpeech);
  if (k === "l") return run(later);
  if (k === "e") return run(() => replay(enUrl(f), enSound(f)));
  if (k === "s") return run(() => { if (f.has_spanish) replay(esUrl(f), esSound(f)); });
  if (k >= "1" && k <= "9") {
    return run(() => {
      const c = freeTakes(f)[Number(k) - 1];
      if (c) playTake(f, c);
    });
  }
  if (k === "p") {
    return run(() => {
      const taken = lastPlayedTake();
      if (taken && taken.path === f.path) useTake(taken.id);
      else toast("play a candidate first");
    });
  }
}

