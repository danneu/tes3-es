// One bank's state and every action on it. A view shows this state and calls
// these actions; a shortcut calls the same actions (plan/261024-1212/D4).
// Every change to a line goes through loadBank, loadFiles or putFile, which
// bump the revision and refresh the sidebar (plan/261024-1212/I3).
import { batch, createEffect, createMemo, createRoot, createSelector, createSignal, on } from "solid-js";
import { createStore, reconcile, unwrap } from "solid-js/store";
import { api, enc, errText, fmtClock } from "./api.js";
import { play, stopAudio, toast } from "./controls.jsx";
import {
  allowed, app, bankCharacterId, characterById, filters, loadCharacters, refreshGroups, selected,
  setCharacters,
} from "./state.js";
import { candId, enSound, esSound, forgetTake, forgetTakes, lastPlayedTake, playTake } from "./takes.jsx";

export const MODELS = ["eleven_v4", "eleven_v4_turbo", "eleven_multilingual_v2", "eleven_v3",
  "eleven_flash_v2_5", "eleven_turbo_v2_5"];
const DEFAULT_SETTINGS = {
  stability: 0.5, similarity_boost: 0.75, style: 0.0, use_speaker_boost: true, speed: 1.0,
};
export const CHUNK = 50;

export const [bank, setBank] = createStore({
  key: null,
  detail: null, // GET /api/groups/<key>, files left out
  files: [],
  revision: 0, // bumped by every change to the lines
  error: null,
  samples: [], // newest first
  building: false,
  job: null, // {id, done, total, failed, running}
});
/* The voice panel's unsaved values. */
export const [form, setForm] = createStore(blankForm(null));
/* Unsaved Spanish text and directions, by path. */
export const [edits, setEdits] = createStore({});
export const [directions, setDirections] = createStore({});
/* The lines picked for a voice sample, by path; opening a group drops it. */
export const [selection, setSelection] = createStore({});
export const [voices, setVoices] = createSignal({ loaded: false, list: [] });
export const [modal, setModal] = createSignal(null); // the sample the clone dialog is for

/* The rows the filters show, as paths. It is worked out again when the
   filters change and after bulk actions, but not when one line changes, so
   a row an action takes out of the filter stays in place until then. */
export const [viewPaths, setViewPaths] = createSignal([]);
export const [shown, setShown] = createSignal(CHUNK);
export const [cursor, setCursorIndex] = createSignal(-1);

/* The lines as plain objects, for a loop over the whole bank. Read through
   the store, every line of a 795-line bank would be wrapped in a proxy and
   every field read tracked, which made a bank open twice as slow as the old
   page (plan/261024-1212/I5). Only the shown rows read lines through the
   store; a loop over all of them depends on the revision instead. */
export function rawFiles() {
  void bank.revision;
  return unwrap(bank).files;
}

function bump() {
  setBank("revision", (r) => r + 1);
}

const roots = createRoot(() => {
  const indexByPath = createMemo(() => new Map(rawFiles().map((f, i) => [f.path, i])));
  const shownFiles = createMemo(() => viewPaths().slice(0, shown()).map(fileByPath).filter(Boolean));
  const isCursor = createSelector(cursor);
  createEffect(on(() => [filters.q, filters.needs, filters.missing, filters.spanish, filters.cands,
    filters.skipped, filters.mismatch, filters.stale, filters.grunts, filters.sort, filters.layer], refilter,
  { defer: true }));
  return { indexByPath, shownFiles, isCursor };
});
export const { shownFiles, isCursor } = roots;

/* A line as the store holds it, so a view of it follows its changes. */
export function fileByPath(path) {
  const i = roots.indexByPath().get(path);
  return i === undefined ? null : bank.files[i];
}

export function refilter() {
  const q = filters.q.trim().toLowerCase();
  const out = [];
  for (const f of unwrap(bank).files) {
    if (filters.layer && f.layer !== filters.layer) continue;
    /* the lines the sidebar counts as to voice and not yet approved
       (tools/voice/ui/server.py#State.groups_json) */
    if (filters.needs && (f.skipped || (f.has_spanish && !f.voice_stale))) continue;
    if (filters.missing && f.has_spanish) continue;
    if (filters.spanish && !f.has_spanish) continue;
    if (filters.skipped && !f.skipped) continue;
    if (filters.mismatch && !f.voice_mismatch) continue;
    if (filters.stale && !f.voice_stale) continue;
    if (filters.grunts && !f.grunt_candidate) continue;
    if (filters.cands && !(f.candidates && f.candidates.length)) continue;
    if (q && !((f.path || "") + " " + (f.english || "") + " " + (f.spanish || "")).toLowerCase().includes(q)) continue;
    out.push(filters.sort === "recent" ? f : f.path);
  }
  if (filters.sort === "recent") {
    /* latest change first; lines with no clip or mark keep file order after them */
    out.sort((a, b) => (b.updated || "").localeCompare(a.updated || ""));
    for (let i = 0; i < out.length; i++) out[i] = out[i].path;
  }
  batch(() => {
    setViewPaths(out);
    setShown(CHUNK);
    setCursorIndex(-1);
  });
}

/* the text a generate sends: the owner's edit, else the line's saved hints
   moved onto its Spanish (server.py: suggested_text), else the Spanish */
export function textFor(f) {
  const e = edits[f.path];
  return e !== undefined ? e : f.suggested_text || f.spanish || "";
}

/* ---------- loading ---------- */

function blankForm(voice) {
  const v = voice || {};
  const st = v.settings || {};
  const num = (x, dflt) => (x === undefined || x === null || isNaN(Number(x)) ? dflt : Number(x));
  return {
    voice_id: v.voice_id || "",
    voice_name: v.voice_name || "",
    model_id: v.model_id || MODELS[0],
    settings: {
      stability: num(st.stability, DEFAULT_SETTINGS.stability),
      similarity_boost: num(st.similarity_boost, DEFAULT_SETTINGS.similarity_boost),
      style: num(st.style, DEFAULT_SETTINGS.style),
      speed: num(st.speed, DEFAULT_SETTINGS.speed),
      use_speaker_boost: st.use_speaker_boost === undefined
        ? DEFAULT_SETTINGS.use_speaker_boost : !!st.use_speaker_boost,
    },
    note: v.note || "",
    tags: (v.tags || []).join(", "), // as typed; saveVoice splits it
    cloned_from: v.cloned_from || null,
    tones: JSON.parse(JSON.stringify(v.tones || {})),
  };
}

export function resetForm() {
  setForm(reconcile(blankForm(bank.detail && bank.detail.character)));
}

export async function loadBank(key) {
  stopAudio();
  stopJobPolling();
  forgetTakes();
  batch(() => {
    setBank({ key, detail: null, files: [], error: null, samples: [], building: false, job: null });
    setEdits(reconcile({}));
    setDirections(reconcile({}));
    setSelection(reconcile({}));
    setModal(null);
    setViewPaths([]);
    setBusy(reconcile({}));
  });
  let d;
  try {
    d = await api("GET", "/api/groups/" + enc(key));
  } catch (e) {
    if (selected() === key) setBank("error", errText(e));
    toast(errText(e));
    return;
  }
  if (selected() !== key) return;
  const { files, ...detail } = d;
  batch(() => {
    setBank({ detail, files: files || [] });
    bump();
    resetForm();
    refilter();
  });
  if (!voices().loaded) loadVoices(false);
  loadSamples(key);
}

/* Refetch the bank's lines; the store keeps each unchanged line as it was. */
export async function loadFiles() {
  const key = bank.key;
  if (!key) return;
  let d;
  try {
    d = await api("GET", "/api/groups/" + enc(key));
  } catch (e) {
    toast(errText(e));
    return;
  }
  if (bank.key !== key) return;
  const { files, ...detail } = d;
  batch(() => {
    setBank("detail", detail);
    setBank("files", reconcile(files || [], { key: "path" }));
    bump();
  });
  refreshGroups();
}

/* Put the server's new state of one line in the store. */
export function putFile(entry) {
  if (!entry || !entry.path) return;
  const i = roots.indexByPath().get(entry.path);
  if (i === undefined) return;
  batch(() => {
    setBank("files", i, reconcile(entry));
    bump();
  });
  refreshGroups();
}

async function reloadFile(path) {
  putFile(await api("GET", "/api/file?path=" + enc(path)));
}

export async function loadVoices(refresh) {
  try {
    const v = await api("GET", "/api/voices" + (refresh ? "?refresh=1" : ""));
    setVoices({ loaded: true, list: Array.isArray(v) ? v : (v && v.voices) || [] });
  } catch (e) {
    toast("could not load voices: " + errText(e));
  }
}

export function findVoice(id) {
  return voices().list.find((v) => v.voice_id === id) || null;
}

/* ---------- the voice panel ---------- */

export async function saveVoice() {
  const f = form;
  if (!f.voice_id) { toast("pick a voice first"); return; }
  const body = {
    voice_id: f.voice_id,
    voice_name: f.voice_name,
    model_id: f.model_id,
    settings: {
      stability: f.settings.stability,
      similarity_boost: f.settings.similarity_boost,
      style: f.settings.style,
      use_speaker_boost: !!f.settings.use_speaker_boost,
      speed: f.settings.speed,
    },
    note: f.note,
    tags: f.tags.split(",").map((t) => t.trim()).filter(Boolean),
    tones: JSON.parse(JSON.stringify(f.tones)),
  };
  /* keep the clone record of a voice this tool created for the character */
  if (f.cloned_from) body.cloned_from = f.cloned_from;
  try {
    const own = bankCharacterId(bank.key);
    let saved;
    if (own !== null) {
      /* a character's page saves to the character itself */
      setCharacters((await api("PUT", "/api/characters/" + own + "/voice", body)).characters);
      saved = characterById(own);
    } else {
      /* saved as the group's default character's own voice, one named after
         the group made first if it has none (server.py#save_group_voice) */
      saved = await api("PUT", "/api/groups/" + enc(bank.key) + "/voice", body);
    }
    setBank("detail", "character", saved);
    refreshGroups();
    toast("voice saved for " + saved.name, "info");
  } catch (e) {
    toast(errText(e));
  }
}

/* Play a voice's preview; a freshly cloned voice gets its preview a little
   after creation, so a missing one is refetched once. */
export async function previewVoice(voiceId, id) {
  let v = findVoice(voiceId);
  if (!v || !v.preview_url) {
    await loadVoices(true);
    v = findVoice(voiceId);
  }
  if (!v || !v.preview_url) { toast("no preview for this voice"); return; }
  play(v.preview_url, id);
}

/* ---------- the generate-missing job ---------- */

let jobTimer = null;

export async function startJob(onlyWithout) {
  try {
    const r = await api("POST", "/api/generate-missing", {
      key: bank.key, only_without_spanish: !!onlyWithout,
    });
    setBank("job", { id: r.job_id, done: 0, total: 0, failed: [], running: true });
    stopJobPolling();
    jobTimer = setInterval(pollJob, 1500);
    pollJob();
  } catch (e) {
    toast(errText(e));
  }
}

export function stopJobPolling() {
  if (jobTimer) { clearInterval(jobTimer); jobTimer = null; }
}

async function pollJob() {
  const job = bank.job;
  if (!job) { stopJobPolling(); return; }
  try {
    const j = await api("GET", "/api/jobs/" + enc(job.id));
    if (!bank.job || bank.job.id !== job.id) return;
    setBank("job", { done: j.done || 0, total: j.total || 0, failed: j.failed || [], running: !!j.running });
    if (!j.running) {
      stopJobPolling();
      await loadFiles();
      refilter();
    }
  } catch (e) {
    stopJobPolling();
    toast("job polling stopped: " + errText(e));
  }
}

export async function cancelJob() {
  if (!bank.job) return;
  try {
    await api("POST", "/api/jobs/" + enc(bank.job.id) + "/cancel");
    toast("cancel requested", "info");
  } catch (e) {
    toast(errText(e));
  }
}

/* ---------- bulk no-speech marks ---------- */

export const textlessFiles = () => rawFiles().filter((f) =>
  !f.english && !f.spanish && !f.has_spanish && !f.skipped);
/* the bank's grunt candidates keep their English audio in one click; a word
   among them ("Fetcher!") is unmarked by hand afterwards */
export const gruntFiles = () => rawFiles().filter((f) =>
  f.grunt_candidate && !f.has_spanish && !f.skipped);

export async function skipGroup(grunts) {
  try {
    const r = await api("POST", "/api/skip-group", { key: bank.key, grunts: !!grunts });
    toast("marked " + ((r && r.marked) || 0) + " files as no speech", "info");
    await loadFiles();
    refilter();
  } catch (e) {
    toast(errText(e));
  }
}

/* ---------- the voice sample ---------- */

export function selectedFiles() {
  const chosen = new Set(Object.keys(selection));
  return rawFiles().filter((f) => chosen.has(f.path));
}

export function setSelected(path, on) {
  setSelection(path, on ? true : undefined);
}

export function selectShown() {
  batch(() => { for (const path of viewPaths()) setSelection(path, true); });
}

export function clearSelection() {
  setSelection(reconcile({}));
}

export async function loadSamples(key) {
  let samples = [];
  try {
    const s = await api("GET", "/api/samples/" + enc(key));
    samples = Array.isArray(s) ? s : [];
  } catch { /* no samples */ }
  if (bank.key === key) setBank("samples", samples);
}

export function sampleUrl(sample) {
  return "/audio/sample/" + enc(bank.key) + "/" + enc(sample.sample) +
    (sample.created ? "?v=" + enc(sample.created) : "");
}

export async function buildSample() {
  const paths = selectedFiles().map((f) => f.path);
  if (!paths.length) { toast("select some English lines first"); return; }
  setBank("building", true);
  try {
    const made = await api("POST", "/api/samples", { key: bank.key, paths });
    await loadSamples(bank.key);
    toast("built a " + fmtClock(made && made.duration) + " sample from " + paths.length + " lines", "info");
  } catch (e) {
    toast(errText(e));
  } finally {
    setBank("building", false);
  }
}

export async function deleteSample(id) {
  try {
    const left = await api("DELETE", "/api/samples", { key: bank.key, sample: id });
    stopAudio();
    setBank("samples", Array.isArray(left) ? left : []);
  } catch (e) {
    toast(errText(e));
  }
}

/* Clone a voice from a sample; each borrower in `keep` keeps the old voice
   as its own first (plan/261109-1221/D12). Throws so the dialog can show
   the error. */
export async function createVoice(sample, name, description, removeNoise, keep) {
  const made = await api("POST", "/api/voices", {
    key: bank.key, sample: sample.sample, name, description,
    remove_background_noise: !!removeNoise, keep: keep || [],
  });
  setModal(null);
  if (!made) return;
  if (made.character) setBank("detail", "character", made.character);
  resetForm();
  await loadCharacters();
  await loadVoices(true);
  await loadFiles();
  const label = (made.saved && made.saved.voice_name) || made.voice_id;
  toast("created voice " + label + (made.requires_verification ? " (needs verification)" : "") +
    " for " + ((made.character && made.character.name) || bank.key), "info");
}

/* ---------- one line ---------- */

/* The action running on each line, by path: a line runs one at a time, and
   its buttons show it whether a click or a key started it. */
export const [busy, setBusy] = createStore({});

/* Every write to a line goes through here; a key on a read-only line says
   why instead (actions.js). */
async function onLine(f, action, fn) {
  if (busy[f.path]) return;
  const can = allowed(f);
  if (!can.write) {
    toast(f.path + " is read-only: " + (can.rebuilding ? "its layer is rebuilding" : can.readOnly), "info");
    return;
  }
  setBusy(f.path, action);
  try {
    await fn();
  } catch (e) {
    toast(errText(e));
  } finally {
    setBusy(f.path, undefined);
  }
}

export const generateOne = (f) => onLine(f, "generate", async () => {
  const body = { path: f.path };
  const t = textFor(f);
  if (!t) { toast("no text to synthesize"); return; }
  if (t !== (f.spanish || "")) body.text = t;
  /* a touched direction box replaces the line's saved direction ("" clears it) */
  const d = directions[f.path];
  if (d !== undefined) body.direction = d.trim();
  const cand = await api("POST", "/api/generate", body);
  setDirections(f.path, undefined);
  await reloadFile(f.path);
  if (cand) playTake(f, cand);
});

/* Resolves to whether the server took the tone. */
export async function setTone(f, tone) {
  let done = false;
  await onLine(f, "tone", async () => {
    putFile(await api("PUT", "/api/tone", { path: f.path, tone }));
    done = true;
  });
  return done;
}

/* Make a line speak as another character; "" goes back to its group's
   default (plan/261109-1221/D3). */
export async function setLineCharacter(f, character) {
  let done = false;
  await onLine(f, "voice", async () => {
    const entry = await api("PUT", "/api/line-character", { path: f.path, character });
    putFile(entry);
    /* A line that left this character's page goes, selection and all, so
       its clone sample can't take it (plan/261109-1221/D10). */
    const own = bankCharacterId(bank.key);
    if (own !== null && entry && entry.character !== own) {
      batch(() => {
        setBank("files", (files) => files.filter((x) => x.path !== entry.path));
        setSelection(entry.path, undefined);
        bump();
      });
    }
    done = true;
  });
  return done;
}

/* The characters a line, a group or a borrower may pick: each that has a
   voice. A lender must have its own, since borrowing is one hop
   (plan/261109-1221/I3). */
export function characterChoices(own) {
  return app.characters.filter((c) => c.has_voice && (!own || (c.voice_id && !c.voice_from)));
}

/* Make a character the bank's default, or clear it with ""; the lines are
   refetched to show who speaks them now. */
export async function setDefaultCharacter(character) {
  try {
    await api("PUT", "/api/groups/" + enc(bank.key) + "/character", { character });
    await loadFiles();
    resetForm();
    toast(character ? "speaks as " + bank.detail.character.name : "has no character", "info");
    return true;
  } catch (e) {
    toast(errText(e));
    return false;
  }
}

/* Make the bank's character borrow another's voice, or its own with "";
   every line that speaks as it is refetched. */
export async function setVoiceFrom(from) {
  const c = bank.detail && bank.detail.character;
  if (!c) { toast("the group has no character"); return false; }
  try {
    const r = await api("PUT", "/api/characters/" + c.id + "/voice-from", { from });
    setCharacters(r.characters);
    await loadFiles();
    resetForm();
    toast(from ? c.name + " borrows a voice" : c.name + " speaks with its own voice", "info");
    return true;
  } catch (e) {
    toast(errText(e));
    return false;
  }
}

/* Rename the page's character; its id, and so its page, stay
   (plan/261109-1221/I6). The route follows the new slug. */
export async function renameCharacter(name) {
  const c = bank.detail && bank.detail.character;
  if (!c) return false;
  try {
    const r = await api("PUT", "/api/characters/" + c.id + "/name", { name });
    setCharacters(r.characters);
    const now = characterById(c.id);
    setBank("detail", { character: now, label: now.name });
    return true;
  } catch (e) {
    toast(errText(e));
    return false;
  }
}

export const acceptCurrentText = (f) => onLine(f, "accept", async () => {
  putFile(await api("POST", "/api/accept-current-text", { path: f.path }));
  refilter();
  toast("kept existing audio for " + f.path, "info");
});

/* Keep a fill's no-speech mark, as the review card's keep does. */
export const keepMark = (f) => onLine(f, "keep", async () => {
  putFile(await api("POST", "/api/keep", { path: f.path }));
  refilter();
});

export const promote = (f, id) => onLine(f, "promote", async () => {
  putFile(await api("POST", "/api/promote", { path: f.path, candidate: id }));
  toast("promoted " + f.path + " candidate " + id, "info");
});

export const deleteCandidate = (f, id) => onLine(f, "delete", async () => {
  putFile(await api("DELETE", "/api/candidates", { path: f.path, candidate: id }));
  forgetTake(f.path, (taken) => taken !== id);
});

export const deleteOtherCandidates = (f) => onLine(f, "delete", async () => {
  const entry = await api("DELETE", "/api/candidates/others", { path: f.path });
  putFile(entry);
  forgetTake(f.path, (taken) => (entry.candidates || []).some((c) => candId(c) === taken));
});

export const removeSpanish = (f) => onLine(f, "remove", async () => {
  const entry = await api("DELETE", "/api/spanish", { path: f.path });
  if (entry && entry.path) putFile(entry);
  else await reloadFile(f.path);
});

/* A grunt candidate marked no-speech records the grunt reason (plan/261023-0940/D4). */
function skipReason(f) {
  return f.grunt_candidate ? (app.status && app.status.grunt_reason) || null : null;
}

export const markSkip = (f) => onLine(f, "mark", async () => {
  const body = { path: f.path };
  const reason = skipReason(f);
  if (reason) body.reason = reason;
  putFile(await api("POST", "/api/skip", body));
});

export const unmarkSkip = (f) => onLine(f, "mark", async () => {
  putFile(await api("DELETE", "/api/skip", { path: f.path }));
});

/* ---------- cursor ---------- */

export const rowEls = new Map();

export function moveCursor(index) {
  const total = viewPaths().length;
  if (index === undefined || index < 0 || index >= total) return;
  if (shown() <= index) setShown(Math.ceil((index + 1) / CHUNK) * CHUNK);
  setCursorIndex(index);
  const node = rowEls.get(viewPaths()[index]);
  if (node) node.scrollIntoView({ block: "nearest" });
}

export function cursorFile() {
  const path = viewPaths()[cursor()];
  return path ? fileByPath(path) : null;
}

export function showMore() {
  if (shown() < viewPaths().length) setShown(shown() + CHUNK);
}

/* ---------- shortcuts ---------- */

export const BANK_KEYS = "keys: j/k row, e EN, s ES, g generate, x select, n no speech, " +
  "1-9 candidate, p promote last played, Esc stop";

export function bankKey(ev) {
  const k = ev.key;
  const act = (fn) => { ev.preventDefault(); fn(); };
  if (k === "j") return act(() => moveCursor(cursor() < 0 ? 0 : cursor() + 1));
  if (k === "k") return act(() => moveCursor(cursor() <= 0 ? 0 : cursor() - 1));
  if (k === "Escape") return stopAudio();
  const f = cursorFile();
  if (!f) return;
  if (k === "e") return act(() => play("/audio/en/" + enc(f.path), enSound(f)));
  if (k === "s") return act(() => { if (f.has_spanish) play("/audio/es/" + enc(f.path), esSound(f)); });
  if (k === "g") return act(() => { if (textFor(f)) generateOne(f); });
  if (k === "x") return act(() => setSelected(f.path, !selection[f.path]));
  if (k === "n") {
    return act(() => {
      if (f.has_spanish) toast("remove the Spanish audio before marking it no speech");
      else if (f.skipped) unmarkSkip(f);
      else markSkip(f);
    });
  }
  if (k >= "1" && k <= "9") {
    return act(() => {
      const c = (f.candidates || [])[Number(k) - 1];
      if (c) playTake(f, c);
    });
  }
  if (k === "p") {
    return act(() => {
      const taken = lastPlayedTake();
      const target = taken && fileByPath(taken.path);
      if (!target) toast("play a candidate first");
      else promote(target, taken.id);
    });
  }
}
