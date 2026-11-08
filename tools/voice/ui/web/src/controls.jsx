// Controls every view shares: toasts, the shared audio player and its play
// buttons, the two-click confirm, a voice's tag buttons and a line's layer.
import { createSignal, createSelector, For, onCleanup, Show } from "solid-js";
import { errText } from "./api.js";
import { otherLayer } from "./state.js";

/* ---------- toasts ---------- */

const [toasts, setToasts] = createSignal([]);
let toastSeq = 0;

export function toast(msg, kind) {
  const id = ++toastSeq;
  setToasts((list) => [...list, { id, msg, info: kind === "info" }]);
  if (kind === "info") setTimeout(() => dismiss(id), 4000);
}

function dismiss(id) {
  setToasts((list) => list.filter((t) => t.id !== id));
}

export function Toasts() {
  return (
    <div class="toast-box">
      <For each={toasts()}>
        {(t) => (
          <div class="toast" classList={{ "toast-info": t.info }}>
            <div class="toast-msg">{t.msg}</div>
            <button onClick={() => dismiss(t.id)}>x</button>
          </div>
        )}
      </For>
    </div>
  );
}

/* ---------- shared audio ---------- */

/* One audio element plays one sound at a time. A sound is named by an id, so
   a play button and a shortcut that play the same sound show the same state:
   the button reads whether its id plays, nothing writes to the button. */
const audio = new Audio();
const [playing, setPlaying] = createSignal(null);
const [played, setPlayed] = createSignal(0);
export const isPlaying = createSelector(playing);
let anonymous = 0;
/* What plays next when the sound ends by itself; any stop drops it. */
let afterEnd = null;

export function stopAudio() {
  afterEnd = null;
  try { audio.pause(); } catch { /* ignore */ }
  audio.removeAttribute("src");
  setPlaying(null);
  setPlayed(0);
}

/* Paint the share heard each frame until the sound stops. */
function track(id) {
  if (playing() !== id) return;
  const d = audio.duration;
  if (d && isFinite(d)) setPlayed(Math.min(100, (audio.currentTime / d) * 100));
  requestAnimationFrame(() => track(id));
}

/* Play url; playing the id that plays already stops it. Without an id the
   sound has no button and never toggles. onEnd runs only if the sound plays
   to its end, so a click or a new card cuts a chain of sounds short. */
export function play(url, id, onEnd) {
  if (id && playing() === id) { stopAudio(); return; }
  stopAudio();
  afterEnd = onEnd || null;
  const token = id || "anon:" + ++anonymous;
  setPlaying(token);
  audio.src = url;
  track(token);
  const p = audio.play();
  if (p && p.catch) {
    p.catch((e) => {
      /* switching sources aborts the pending play(); that is not an error */
      if (e && e.name === "AbortError") return;
      if (playing() !== token) return;
      toast("playback failed: " + errText(e));
      stopAudio();
    });
  }
}

audio.addEventListener("ended", () => {
  const next = afterEnd;
  stopAudio();
  if (next) next();
});
audio.addEventListener("error", () => {
  if (!audio.getAttribute("src")) return;
  if (audio.error && audio.error.code === 1) return; /* aborted by a switch */
  toast("could not load audio");
  stopAudio();
});

/* A button that plays props.url under props.id; props.onPlay runs first. */
export function PlayButton(props) {
  const on = () => isPlaying(props.id);
  return (
    <button
      class={props.class}
      classList={{ "btn-playing": on() }}
      style={{ "--played": on() ? played().toFixed(1) + "%" : undefined }}
      disabled={props.disabled}
      title={props.title}
      onClick={(ev) => {
        ev.stopPropagation();
        props.onPlay?.();
        play(typeof props.url === "function" ? props.url() : props.url, props.id);
      }}
    >
      {(on() ? "[]" : ">") + (props.label ? " " + props.label : "")}
    </button>
  );
}

/* ---------- two-click confirm ---------- */

/* The first click arms the button for 3 seconds; the second runs onConfirm. */
export function ConfirmButton(props) {
  const [armed, setArmed] = createSignal(false);
  let timer = null;
  const disarm = () => {
    setArmed(false);
    if (timer) { clearTimeout(timer); timer = null; }
  };
  onCleanup(disarm);
  return (
    <button
      class={props.class}
      classList={{ "btn-armed": armed() }}
      disabled={props.disabled}
      title={props.title}
      onClick={(ev) => {
        ev.stopPropagation();
        if (!armed()) {
          setArmed(true);
          timer = setTimeout(disarm, 3000);
          return;
        }
        disarm();
        props.onConfirm();
      }}
    >
      {armed() ? "Sure?" : props.label}
    </button>
  );
}

/* Run an async action with a busy flag set, always clearing it. */
export async function busyWhile(setBusy, fn) {
  setBusy(true);
  try { return await fn(); } finally { setBusy(false); }
}

/* ---------- a voice's tags ---------- */

/* The audio tags the owner keeps for a voice (the bank's `tags`), as
   buttons: one adds its tag to the direction, or takes it out if there.
   With `onTags`, the owner also edits the kept list: x drops a tag, and the
   box adds tags (comma-separated) to the list and to the direction. */
export function TagButtons(props) {
  const split = (s) => (s || "").split(",").map((t) => t.replace(/[[\]]/g, "").trim()).filter(Boolean);
  const parts = () => split(props.value);
  const toggle = (tag) => {
    const now = parts();
    props.onChange((now.includes(tag) ? now.filter((t) => t !== tag) : [...now, tag]).join(","));
  };
  const add = (ev) => {
    if (ev.key !== "Enter") return;
    const typed = split(ev.currentTarget.value);
    if (!typed.length) return;
    ev.currentTarget.value = "";
    const tags = props.tags || [];
    props.onTags([...tags, ...typed.filter((t) => !tags.includes(t))]);
    const now = parts();
    props.onChange([...now, ...typed.filter((t) => !now.includes(t))].join(","));
  };
  return (
    <span class="tag-buttons">
      <For each={props.tags || []}>
        {(tag) => (
          <span class="tag-item">
            <button class="tag-btn" classList={{ "tag-on": parts().includes(tag) }}
                    disabled={props.disabled} onClick={() => toggle(tag)}>{tag}</button>
            <Show when={props.onTags}>
              <button class="tag-drop" title={"Drop " + tag + " from this voice's tags"}
                      disabled={props.disabled}
                      onClick={() => props.onTags((props.tags || []).filter((t) => t !== tag))}>x</button>
            </Show>
          </span>
        )}
      </For>
      <Show when={props.onTags}>
        <input type="text" class="tag-add" placeholder="add tag, Enter"
               title="Keep a new tag for this voice and use it in the direction"
               disabled={props.disabled} onKeyDown={add} />
      </Show>
    </span>
  );
}

/* ---------- a line's layer ---------- */

/* The mod layer that owns a line's path (plan/261103-1304/D9); a line of
   the root layer has none. `props.can`, the line's actions (actions.js),
   says while its layer is read-only and why, or that it is rebuilding
   (plan/261106-1010/D4). */
export function LayerBadge(props) {
  const why = () => props.can && props.can.readOnly;
  const rebuilding = () => !!(props.can && props.can.rebuilding);
  return (
    <Show when={otherLayer(props.layer)}>
      {(layer) => (
        <span class="layer-badge" classList={{ "layer-badge-ro": !!why() }}
              title={why()
                ? (rebuilding() ? "rebuilding; writable once the rebuild is done"
                  : "read-only until its build is current: " + why() + "; use Rebuild mods")
                : "This path's clip is the " + layer() + " layer's"}>
          {layer() + (why() ? (rebuilding() ? " (rebuilding)" : " (read-only)") : "")}
        </span>
      )}
    </Show>
  );
}

/* ---------- a mod's other words for a recording ---------- */

/* Other words a mod gives this recording (the catalog's mod_english): a mod
   that fixes a subtitle often writes what the actor says, so the owner plays
   the English before voicing core's translation of the old words. */
export function ModEnglish(props) {
  return (
    <For each={props.file.mod_english || []}>
      {(m) => (
        <div class="mod-english"
             title="A mod gives this recording other words. Play the English: if the actor says these, fix core's text before voicing">
          {m.layer} says: {m.text}
        </div>
      )}
    </For>
  );
}

/* ---------- the owner's saved hints on a reworded line ---------- */

/* What the text box's suggestion could not carry over from the line's saved
   hinted text (server.py: unplaced_hints, dropped_brackets; TOOL-0605):
   hints whose words are gone, and brackets of the Spanish the suggestion
   left out. Shown until the owner edits the box. */
export function HintWarning(props) {
  const unplaced = () => props.file.unplaced_hints || [];
  const dropped = () => props.file.dropped_brackets || [];
  return (
    <Show when={!props.edited && (unplaced().length || dropped().length)}>
      <div class="hint-warning"
           title={"Saved hinted text: " + (props.file.hinted_text || "")}>
        <Show when={unplaced().length}>
          <span>{"place these hints by hand: " + unplaced().join(" ") + " "}</span>
        </Show>
        <Show when={dropped().length}>
          <span>{"left out of the Spanish: " + dropped().join(" ")}</span>
        </Show>
      </div>
    </Show>
  );
}
