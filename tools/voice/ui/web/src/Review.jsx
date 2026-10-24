// The review card: a clip to approve, retake or drop, or a no-speech mark
// to keep or voice.
import { For, Show } from "solid-js";
import { PlayButton } from "./controls.jsx";
import { enSound, esSound, Take } from "./takes.jsx";
import {
  approve, deleteTake, directions, enUrl, esUrl, freeTakes, isMark, item, later, noSpeech,
  REVIEW_KEYS, retake, rv, setDirections, setSpoken, spokenText, useTake, voiceMark,
} from "./review.js";
import "./review.css";

/* a line fill marked no speech: keep the English audio, or voice the line */
function MarkCard(props) {
  const f = () => props.file;
  return (
    <div class="rev">
      <div class="rev-meta">
        {[f().path, f().group, "marked no speech by fill: " + (item().reason || f().skip_reason || "")].join("  --  ")}
      </div>
      <div class="rev-lines">
        <PlayButton label="EN" id={enSound(f())} url={enUrl(f())} />
        <div>{f().english || "(no text)"}</div>
        <span class="rev-lang">ES text</span>
        <div>{f().spanish || "(no text)"}</div>
      </div>
      <div class="rev-actions">
        <button class="btn-primary" title="Confirm the mark: the line keeps its English audio"
                disabled={!!rv.busy} onClick={() => approve()}>Keep English (a)</button>
        <button title="Drop the mark and generate a take; it comes back here to approve"
                disabled={!!rv.busy} onClick={() => voiceMark()}>
          {rv.busy === "voice" ? "..." : "Voice it (v)"}
        </button>
        <button onClick={() => later()}>Later (l)</button>
      </div>
    </div>
  );
}

function ClipCard(props) {
  const f = () => props.file;
  const it = () => item();
  const meta = () => {
    const bits = [f().path, f().group, "tone " + f().tone, it().review === "auto" ? "unheard" : "approved"];
    if (it().stale) bits.push("stale: made from " + (f().generated_text || "older text"));
    return bits.join("  --  ");
  };
  return (
    <div class="rev">
      <div class="rev-meta">{meta()}</div>
      <Show when={(it().suspect || []).length}>
        <div class="rev-suspect">suspect: {it().suspect.join("; ")}</div>
      </Show>
      <div class="rev-lines">
        <PlayButton label="EN" id={enSound(f())} url={enUrl(f())} />
        <div>{f().english || ""}</div>
        <PlayButton label="ES" id={esSound(f())} url={() => esUrl(f())} />
        <div>{f().spanish || ""}</div>
        {/* what a retake speaks: respell it to steer the pronunciation; the
            translation is not changed. It starts from what the clip spoke. */}
        <span class="rev-lang">spoken</span>
        <textarea class="rev-spoken" rows="1"
                  title="The text a retake sends. Respell words to fix how they sound; the translation stays as it is"
                  value={spokenText(it(), f())}
                  onInput={(ev) => setSpoken(f().path, ev.currentTarget.value)} />
      </div>
      <div class="rev-actions">
        <button class="btn-primary" disabled={!!rv.busy} onClick={() => approve()}>Approve (a)</button>
        <input type="text" class="rev-direction"
               placeholder={f().tone_direction ? "tone direction: " + f().tone_direction : "direction for a retake"}
               value={directions[f().path] !== undefined ? directions[f().path] : f().line_direction || ""}
               onInput={(ev) => setDirections(f().path, ev.currentTarget.value)} />
        <button disabled={!!rv.busy} onClick={() => retake()}>
          {rv.busy === "retake" ? "..." : "Retake (r)"}
        </button>
        <button title="Delete the clip and keep the English audio" disabled={!!rv.busy}
                onClick={() => noSpeech()}>No speech (n)</button>
        <button onClick={() => later()}>Later (l)</button>
      </div>
      <Show when={freeTakes(f()).length}>
        <div class="takes">
          <For each={freeTakes(f())}>
            {(c, i) => (
              <Take file={f()} take={c} index={i()} pick="Use" disabled={!!rv.busy}
                    onPick={(id) => useTake(id)} onDelete={(id) => deleteTake(id)} />
            )}
          </For>
        </div>
      </Show>
    </div>
  );
}

export function Review() {
  return (
    <>
      <div class="rev-header">
        <Show when={rv.loaded} fallback={
          <div class="rev-sub">{rv.error ? "could not load the review queue: " + rv.error : "Loading the review queue..."}</div>
        }>
          <h1>Review</h1>
          <div class="rev-sub">{rv.queue.length + " left  --  " + REVIEW_KEYS}</div>
        </Show>
      </div>
      <Show when={rv.loaded && !rv.queue.length}>
        <div class="rev">Nothing left to review.</div>
      </Show>
      <Show when={rv.file}>
        {(f) => (
          <Show when={isMark()} fallback={<ClipCard file={f()} />}>
            <MarkCard file={f()} />
          </Show>
        )}
      </Show>
    </>
  );
}
