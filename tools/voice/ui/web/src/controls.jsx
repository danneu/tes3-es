// Controls every view shares: toasts, the shared audio player and its play
// buttons, the two-click confirm, and a voice's tag buttons.
import { createSignal, createSelector, For, onCleanup } from "solid-js";
import { errText } from "./api.js";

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

export function stopAudio() {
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
   sound has no button and never toggles. */
export function play(url, id) {
  if (id && playing() === id) { stopAudio(); return; }
  stopAudio();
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

audio.addEventListener("ended", stopAudio);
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
   buttons: one adds its tag to the direction, or takes it out if there. */
export function TagButtons(props) {
  const parts = () => (props.value || "").split(",").map((t) => t.trim()).filter(Boolean);
  const toggle = (tag) => {
    const now = parts();
    props.onChange((now.includes(tag) ? now.filter((t) => t !== tag) : [...now, tag]).join(", "));
  };
  return (
    <span class="tag-buttons">
      <For each={props.tags || []}>
        {(tag) => (
          <button class="tag-btn" classList={{ "tag-on": parts().includes(tag) }}
                  disabled={props.disabled} onClick={() => toggle(tag)}>{tag}</button>
        )}
      </For>
    </span>
  );
}
