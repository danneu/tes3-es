// A line's takes (candidates): one component for the bank view and the
// review card (plan/261024-1212/D5), and the take played last, which "p"
// keeps in both.
import { Show } from "solid-js";
import { enc, fmtDur } from "./api.js";
import { ConfirmButton, play, PlayButton } from "./controls.jsx";
import { allowed } from "./state.js";
import "./takes.css";

export const candId = (c) =>
  c && c.candidate !== undefined && c.candidate !== null ? String(c.candidate) : null;

export function candUrl(f, c) {
  return "/audio/cand/" + enc(f.path) + "/" + enc(candId(c)) + (c && c.created ? "?v=" + enc(c.created) : "");
}

export function isPromoted(f, c) {
  if (c && c.promoted) return true;
  const id = candId(c);
  if (id === null || !f.provenance || f.provenance.candidate === undefined) return false;
  return !!f.has_spanish && String(f.provenance.candidate) === id;
}

/* The ids the shared player knows each sound by, so a key and a button that
   play the same sound show the same state. */
export const takeSound = (f, c) => "take:" + f.path + ":" + candId(c);
export const enSound = (f) => "en:" + f.path;
export const esSound = (f) => "es:" + f.path;

let lastTake = null; // {path, id}

function noteTake(f, c) {
  lastTake = { path: f.path, id: candId(c) };
}

export function playTake(f, c, onEnd) {
  noteTake(f, c);
  play(candUrl(f, c), takeSound(f, c), onEnd);
}

export const lastPlayedTake = () => lastTake;

export function forgetTakes() {
  lastTake = null;
}

/* Forget the last take of path unless keep(its id) holds. */
export function forgetTake(path, keep) {
  if (lastTake && lastTake.path === path && !keep(lastTake.id)) lastTake = null;
}

/* Whether a model reads a voice setting: Eleven v4 reads stability and
   similarity alone (tools/voice/ui/eleven.py#model_settings). */
const V4_MODELS = ["eleven_v4", "eleven_v4_turbo"];
export const modelReads = (model, name) =>
  !V4_MODELS.includes(model) || name === "stability" || name === "similarity_boost";

/* what a take was made with: voice, tags, model and the settings its model reads */
export function candInputs(c) {
  const s = c.settings || {};
  const num = (v) => (typeof v === "number" ? v.toFixed(2) : "?");
  const tags = (c.direction || "").replace(/\[([^\]]*)\]/g, "$1, ").replace(/[,\s]+$/, "");
  const settings = [["speed", "speed"], ["stability", "stability"],
    ["similarity_boost", "similarity"], ["style", "style"]]
    .filter(([name]) => modelReads(c.model_id, name))
    .map(([name, label]) => label + " " + num(s[name])).join(", ");
  return [c.voice_name || c.voice_id || "unknown voice",
    tags ? "tags: " + tags : "no tags",
    c.model_id || "",
    settings,
    c.text && c.source_text !== undefined && c.text !== c.source_text ? "spoken: " + c.text : ""]
    .filter(Boolean).join("  ·  ");
}

/* One take of props.file: play, delete, what it was made with, and the
   button that keeps it (props.pick) at the far end, hidden on the take in
   use. Delete and pick are off while props.disabled (an action runs) or
   the line allows no writes (actions.js). */
export function Take(props) {
  const f = () => props.file;
  const c = () => props.take;
  const off = () => !!props.disabled || !allowed(f()).write;
  const promoted = () => isPromoted(f(), c());
  /* a take is checked against the voice the line's tone speaks with */
  const mismatch = () => (c().voice_id || "") !== (f().tone_voice_id || "");
  return (
    <div class="take"
         classList={{ "take-promoted": promoted(), "take-mismatch": mismatch(), "take-unheard": !!c().unheard }}
         title={[candId(c()), c().seed !== undefined ? "seed " + c().seed : "", c().created || ""]
           .filter(Boolean).join(" / ")}>
      <span class="take-num">#{props.index + 1}</span>
      <Show when={promoted()}><span class="take-chk">[x]</span></Show>
      {/* a take the owner has not heard waits in review (State.review_queue) */}
      <Show when={c().unheard}><span class="take-new">new</span></Show>
      <PlayButton id={takeSound(f(), c())} url={candUrl(f(), c())}
                  onPlay={() => noteTake(f(), c())} />
      <Show when={c().duration !== undefined && c().duration !== null}>
        <span class="take-dur">{fmtDur(c().duration)}</span>
      </Show>
      <ConfirmButton class="btn-link" label="Delete" disabled={off()}
                     onConfirm={() => props.onDelete(candId(c()))} />
      <span class="take-inputs">{candInputs(c())}</span>
      <Show when={!promoted()}>
        <button class="take-pick" disabled={off()}
                onClick={() => props.onPick(candId(c()))}>{props.pick}</button>
      </Show>
    </div>
  );
}
