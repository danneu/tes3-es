// Review mode (plan/261023-0940/D11): one clip or mark at a time from the
// derived queue (GET /api/review), suspects first. Approve writes provenance
// at once, so the owner can stop anywhere; "later" only moves an item to the
// end of this session's queue.
import { batch } from "solid-js";
import { createStore, reconcile } from "solid-js/store";
import { api, enc, errText } from "./api.js";
import { play, stopAudio, toast } from "./controls.jsx";
import { refreshGroups, setApp } from "./state.js";
import { setModal, stopJobPolling } from "./bank.js";
import { enSound, esSound, forgetTake, forgetTakes, isPromoted, lastPlayedTake, playTake } from "./takes.jsx";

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
/* The direction the owner last typed, chose or retook with, and its bank: the
   next card of that bank starts from it, unless its line has its own. */
let carried = null;

/* The card's direction box: what the owner sets here carries to the next card. */
export function setDirection(path, value) {
  setDirections(path, value);
  carried = { group: item() && item().group, direction: value };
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

export const REVIEW_KEYS = "keys: a approve, r retake, n no speech, v voice a marked line, l later, " +
  "e EN, s ES, 1-9 candidate, p use last played";

export const item = () => rv.queue[0] || null;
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

export async function openReview() {
  stopAudio();
  stopJobPolling();
  setModal(null);
  forgetTakes();
  carried = null;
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
  if (carried && carried.group === shown.group && directions[f.path] === undefined &&
      !f.line_direction) {
    setDirections(f.path, carried.direction);
  }
  setRv("file", f);
  if (rv.acted) shown.kind === "mark" ? replay(enUrl(f), enSound(f)) : replay(esUrl(f), esSound(f));
}

/* Run one action on the shown item at a time. */
async function act(name, fn) {
  if (!rv.file || rv.busy) return;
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
  /* the bars' yellow share shrinks as the owner hears clips */
  refreshGroups();
  loadHistory();
  showItem();
}

/* The queue stays this session's order; only the decision list is fetched again. */
async function loadHistory() {
  try {
    setRv("history", reconcile((await api("GET", "/api/review")).history || []));
  } catch (e) {
    toast(errText(e));
  }
}

/* Send a past decision back to the queue and show it on the card, where the
   card's own actions change it. */
export async function reopen(h) {
  if (rv.busy) return;
  setRv("busy", "reopen");
  try {
    const f = await api("POST", "/api/reopen", { path: h.path });
    batch(() => {
      setRv("acted", true);
      setRv("file", null);
      setRv("queue", (q) => [{ path: f.path, group: f.group, kind: h.kind, tone: f.tone,
        review: "auto", reason: h.reason, stale: !!f.voice_stale, suspect: [] }, ...q]);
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

export const approve = () => act("approve", async (f) => {
  await api("POST", "/api/approve", { path: f.path });
  done();
});

/* A take the owner picked by ear is promoted as approved. */
export const useTake = (id) => act("use", async (f) => {
  await api("POST", "/api/promote", { path: f.path, candidate: id });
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

/* A line fill marked no speech, voiced after all: it becomes an unheard clip
   and is reviewed in place. */
export const voiceMark = () => act("voice", async (f) => {
  if (!isMark()) return;
  const fresh = await api("POST", "/api/voice-mark", { path: f.path });
  batch(() => {
    setRv("queue", 0, { path: fresh.path, group: fresh.group, kind: "clip", tone: fresh.tone,
      review: "auto", stale: false, suspect: [] });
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
    if (k === "a") return run(approve);
    if (k === "v") return run(voiceMark);
    if (k === "l") return run(later);
    if (k === "e") return run(() => replay(enUrl(f), enSound(f)));
    return;
  }
  if (k === "a") return run(approve);
  if (k === "r") return run(retake);
  if (k === "n") return run(noSpeech);
  if (k === "l") return run(later);
  if (k === "e") return run(() => replay(enUrl(f), enSound(f)));
  if (k === "s") return run(() => replay(esUrl(f), esSound(f)));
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

