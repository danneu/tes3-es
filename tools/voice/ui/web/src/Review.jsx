// The review card: a line's takes to use, retake or drop, or a no-speech
// mark to keep or voice.
import { For, Show } from "solid-js";
import { HintWarning, LayerBadge, ModEnglish, PlayButton, TagButtons } from "./controls.jsx";
import { enSound, esSound, Take } from "./takes.jsx";
import {
  autoplay, cardActions, deleteTake, directions, enUrl, esUrl, freeTakes, isMark, item, keep, later, locked,
  noSpeech, reopen, REVIEW_KEYS, retake, rv, saveTags, setAutoplay, setDirection, setSpoken, spoken, spokenText, useTake,
  voiceMark,
} from "./review.js";
import { app } from "./state.js";
import { startRebuild } from "./rebuild.js";
import "./review.css";

/* A read-only line's notice on its card (actions.js): why, and its own
   "Rebuild mods", the sidebar's request (plan/261106-1010/D11); or a bar
   of the rebuild's steps for its layer while one runs. Opening the card
   starts nothing. */
function ReadOnly() {
  const pct = (at) => (at && at.total ? Math.round((100 * at.done) / at.total) : 0);
  const layer = () => rv.file.layer;
  const at = () => ((app.rebuild.job || {}).progress || {})[layer()];
  const can = () => cardActions() || {};
  return (
    <Show when={can().readOnly}>
      <Show when={can().rebuilding} fallback={
        <div class="rev-wait rev-wait-bad">
          <span>
            {layer() + " is read-only: " + can().readOnly +
              (can().error ? "; its rebuild failed: " + can().error.split("\n")[0] : "")}
          </span>
          <button disabled={!can().rebuild} onClick={startRebuild}
                  title="Rebuild every stale mod layer, as the sidebar's button does, then reload its lines">
            Rebuild mods
          </button>
        </div>
      }>
        <div class="rev-wait">
          <span class="rev-wait-badge">rebuilding {layer()}</span>
          <span>{at() ? at().done + "/" + at().total + ": " + at().step : "starting..."}</span>
          <div class="rev-wait-bar"><i style={{ width: pct(at()) + "%" }} /></div>
        </div>
      </Show>
    </Show>
  );
}

/* a line fill marked no speech: keep the English audio, or voice the line */
function MarkCard(props) {
  const f = () => props.file;
  return (
    <div class="rev">
      <div class="rev-meta">
        {[f().path, f().group, "marked no speech by fill: " + (item().reason || f().skip_reason || "")].join("  --  ")}
        <LayerBadge layer={f().layer} can={cardActions()} />
      </div>
      <ReadOnly />
      <div class="rev-lines">
        <PlayButton label="EN" id={enSound(f())} url={enUrl(f())} />
        <div>{f().english || "(no text)"}</div>
        <span class="rev-lang">ES text</span>
        <div>{f().spanish || "(no text)"}</div>
      </div>
      <div class="rev-actions">
        <button class="btn-primary" title="Confirm the mark: the line keeps its English audio"
                disabled={locked()} onClick={() => keep()}>Keep no speech (a)</button>
        <button title="Drop the mark and make a take; it stays here to use or retake"
                disabled={locked()} onClick={() => voiceMark()}>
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
  const direction = () =>
    directions[f().path] !== undefined ? directions[f().path] : f().direction || "";
  const meta = () => {
    const waiting = (f().candidates || []).filter((c) => c.unheard).length;
    const bits = [f().path, f().group, "tone " + f().tone, f().has_spanish ? "has a clip" : "no clip yet"];
    if (waiting) bits.push(waiting + (waiting === 1 ? " new take" : " new takes"));
    if (it().stale) bits.push("stale: made from " + (f().generated_text || "older text"));
    return bits.join("  --  ");
  };
  return (
    <div class="rev">
      <div class="rev-meta">{meta()}<LayerBadge layer={f().layer} can={cardActions()} /></div>
      <ReadOnly />
      <Show when={(it().suspect || []).length}>
        <div class="rev-suspect">suspect: {it().suspect.join("; ")}</div>
      </Show>
      <ModEnglish file={f()} />
      <div class="rev-lines">
        <PlayButton label="EN" id={enSound(f())} url={enUrl(f())} />
        <div>{f().english || ""}</div>
        <Show when={f().has_spanish} fallback={<button disabled>{"> ES"}</button>}>
          <PlayButton label="ES" id={esSound(f())} url={() => esUrl(f())} />
        </Show>
        <div class="rev-es">
          <span>{f().spanish || ""}</span>
          <Show when={f().has_spanish}>
            <button title="Keep the clip in use over the takes made since; nothing new is published"
                    disabled={locked()} onClick={() => keep()}>Keep clip (k)</button>
          </Show>
        </div>
        {/* what a retake speaks: respell it to steer the pronunciation; the
            translation is not changed. It starts from what the clip spoke. */}
        <span class="rev-lang">spoken</span>
        <textarea class="rev-spoken" rows="1"
                  title="The text a retake sends. Respell words to fix how they sound; the translation stays as it is"
                  value={spokenText(it(), f())}
                  onInput={(ev) => setSpoken(f().path, ev.currentTarget.value)} />
        <HintWarning file={f()} edited={spoken[f().path] !== undefined} />
      </div>
      <div class="rev-actions">
        <input type="text" class="rev-direction"
               placeholder="direction for a retake"
               value={direction()}
               onInput={(ev) => setDirection(f().path, ev.currentTarget.value)} />
        <button disabled={locked()} onClick={() => retake()}>
          {rv.busy === "retake" ? "..." : "Retake (r)"}
        </button>
        <button title="Delete the clip and keep the English audio" disabled={locked()}
                onClick={() => noSpeech()}>No speech (n)</button>
        <button onClick={() => later()}>Later (l)</button>
      </div>
      <div class="rev-actions">
        <span class="rev-lang">tags</span>
        <TagButtons tags={f().voice_tags} value={direction()} disabled={!!rv.busy}
                    onChange={(value) => setDirection(f().path, value)} onTags={saveTags} />
      </div>
      {/* the directions this voice's clips in use were made with (server.py#tag_combos) */}
      <Show when={(f().tag_combos || []).length}>
        <div class="rev-actions">
          <span class="rev-lang">used</span>
          <For each={f().tag_combos}>
            {(combo) => (
              <button class="tag-btn" classList={{ "tag-on": combo.direction === direction() }}
                      title="Use this direction for the retake" disabled={!!rv.busy}
                      onClick={() => setDirection(f().path, combo.direction)}>
                {"[" + combo.direction + "] " + combo.count + "x"}
              </button>
            )}
          </For>
        </div>
      </Show>
      <Show when={freeTakes(f()).length}>
        <div class="takes">
          <For each={freeTakes(f())}>
            {(c, i) => (
              <Take file={f()} take={c} index={i()} pick="Use" disabled={locked()}
                    onPick={(id) => useTake(id)} onDelete={(id) => deleteTake(id)} />
            )}
          </For>
        </div>
      </Show>
    </div>
  );
}

/* A decision's time in the owner's clock: the date only when not today. */
function decidedAt(stamp) {
  const d = new Date(stamp);
  if (isNaN(d)) return stamp || "";
  const time = d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  return d.toDateString() === new Date().toDateString() ? time : d.toLocaleDateString() + " " + time;
}

/* The owner's latest decisions, to hear again and reopen one onto the card. */
function History() {
  return (
    <Show when={rv.history.length}>
      <div class="rev-history">
        <h2>Recent decisions</h2>
        <For each={rv.history}>
          {(h) => (
            <div class="rev-hist-row">
              <span class="rev-hist-time">{decidedAt(h.reviewed)}</span>
              <PlayButton label="EN" id={enSound(h)} url={enUrl(h)} />
              <Show when={h.kind === "clip"} fallback={<button disabled>{"> ES"}</button>}>
                <PlayButton label="ES" id={esSound(h)} url={() => esUrl(h)} />
              </Show>
              <span class="rev-hist-what">{h.kind === "clip" ? "chose the clip" : "kept English"}</span>
              <span class="rev-hist-tags" title={h.direction || ""}>
                {h.direction ? "[" + h.direction + "]" : ""}
              </span>
              <span class="rev-hist-path">{h.path}</span>
              <span class="rev-hist-text">{h.spanish || h.english || ""}</span>
              <button title="Put it back on the card to decide again: another take, a retake, or no speech"
                      disabled={!!rv.busy} onClick={() => reopen(h)}>Reopen</button>
            </div>
          )}
        </For>
      </div>
    </Show>
  );
}

/* What a new card plays first, and whether the other language follows. */
function AutoplayPicker() {
  return (
    <div class="rev-autoplay">
      <span class="rev-lang">autoplay</span>
      {/* each select lets go of the focus, which would hold the shortcut keys */}
      <select value={autoplay.first}
              onChange={(ev) => { setAutoplay("first", ev.currentTarget.value); ev.currentTarget.blur(); }}>
        <option value="en">English first</option>
        <option value="es">Spanish first</option>
      </select>
      <select value={autoplay.both ? "both" : "one"}
              onChange={(ev) => { setAutoplay("both", ev.currentTarget.value === "both"); ev.currentTarget.blur(); }}>
        <option value="both">then the other</option>
        <option value="one">only that one</option>
      </select>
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
          <AutoplayPicker />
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
      <History />
    </>
  );
}
