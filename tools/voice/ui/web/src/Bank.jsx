// The bank view: its header and voice panel, the filters, the voice sample
// bar and the clone dialog, then one row per line.
import { createMemo, createSignal, For, onCleanup, onMount, Show } from "solid-js";
import { enc, errText, fmtClock, fmtDur } from "./api.js";
import { ConfirmButton, HintWarning, LayerBadge, ModEnglish, PlayButton } from "./controls.jsx";
import { A, useSearchParams } from "@solidjs/router";
import {
  characterById, filterParam, filters, groupByKey, groupHref, selected, setFilters, SORTS,
} from "./state.js";
import { VoicePanel } from "./VoicePanel.jsx";
import { enSound, esSound, isPromoted, Take } from "./takes.jsx";
import {
  acceptCurrentText, BANK_KEYS, bank, buildSample, busy, clearSelection, createVoice,
  deleteCandidate, deleteOtherCandidates, deleteSample, directions, edits, generateOne,
  isCursor, keepMark, markSkip, modal, moveCursor, promote, removeSpanish, rowEls, sampleUrl,
  selectedFiles, selection, selectShown, setDirections, setEdits, setModal, setSelected,
  rawFiles, setLineCharacter, setTone, showMore, shown, shownFiles, textFor, unmarkSkip, viewPaths,
  characterChoices,
} from "./bank.js";
import { allowed, app } from "./state.js";
import "./bank.css";

function Counts() {
  const text = createMemo(() => {
    let wt = 0, we = 0, wc = 0, sk = 0, mm = 0, stale = 0, gr = 0;
    for (const f of rawFiles()) {
      if (f.spanish) wt++;
      if (f.has_spanish) we++;
      if (f.candidates && f.candidates.length) wc++;
      if (f.skipped) sk++;
      if (f.voice_mismatch) mm++;
      if (f.voice_stale) stale++;
      if (f.grunt_candidate) gr++;
    }
    const n = rawFiles().length;
    return n + " files, " + wt + " with text, " + we + " with Spanish audio, " + sk + " skipped, " +
      wc + " with candidates, " + mm + " mismatched, " + stale + " stale, " + gr +
      " grunt candidates, done " + (we + sk) + "/" + n + "  --  key " + bank.key;
  });
  return <div class="bank-sub">{text()}</div>;
}

/* the single tags this group's clips in use were made with (server.py#tag_counts) */
function TagCounts() {
  const tags = () => (bank.detail && bank.detail.tag_counts) || [];
  return (
    <Show when={tags().length}>
      <div class="bank-sub" title="The tags most used by this group's promoted clips">
        {"top tags in use: " + tags().map((t) => t.tag + " " + t.count).join(", ")}
      </div>
    </Show>
  );
}

const FILTER_BOXES = [
  ["needs", "needs voice",
    "Lines not skipped whose Spanish clip is missing or stale: what the sidebar counts as left to voice"],
  ["missing", "missing Spanish only"],
  ["spanish", "has Spanish only"],
  ["cands", "has candidates only"],
  ["skipped", "skipped only"],
  ["mismatch", "voice mismatch only"],
  ["stale", "stale audio only"],
  ["grunts", "grunt candidates only",
    "Unvoiced lines whose Spanish reads as their English: hear each, and mark the grunts"],
];

function Filters() {
  const [, setSearch] = useSearchParams();
  const layers = () => (app.status && app.status.layers) || [];
  /* the box shows the change at once; the route then reads the same back */
  const set = (name, value) => {
    setFilters(name, value);
    setSearch(filterParam(name, value), { replace: true });
  };
  return (
    <div class="bank-filters">
      <input type="search" placeholder="Search path or text" value={filters.q}
             onInput={(ev) => set("q", ev.currentTarget.value)} />
      <For each={FILTER_BOXES}>
        {([name, label, title]) => (
          <label class="bank-fld" title={title}>
            <input type="checkbox" checked={filters[name]} onChange={(ev) => set(name, ev.currentTarget.checked)} />
            {" " + label}
          </label>
        )}
      </For>
      <Show when={layers().length > 1}>
        <select title="The layer whose lines show; each path is one layer's"
                value={filters.layer} onChange={(ev) => set("layer", ev.currentTarget.value)}>
          <option value="">all layers</option>
          <For each={layers()}>{(layer) => <option value={layer}>{layer}</option>}</For>
        </select>
      </Show>
      <select title="Row order; the latest change is a clip's promotion, a mark, or a review decision"
              value={filters.sort} onChange={(ev) => set("sort", ev.currentTarget.value)}>
        <option value="">file order</option>
        <For each={Object.entries(SORTS)}>{([value, label]) => <option value={value}>{label}</option>}</For>
      </select>
      <span class="bank-dur">{viewPaths().length + " of " + rawFiles().length + " rows"}</span>
      <span class="bank-dur bank-help">{BANK_KEYS}</span>
    </div>
  );
}

function SampleBar() {
  const chosen = () => selectedFiles();
  const total = () => chosen().reduce((sum, f) => sum + (Number(f.duration_en) || 0), 0);
  const sample = () => bank.samples[0];
  return (
    <div class="bank-sample">
      <span class="bank-sample-ttl">Voice sample</span>
      <span class="bank-sample-tally">{chosen().length} selected, total {fmtClock(total())}</span>
      <button onClick={() => selectShown()}>Select shown</button>
      <button disabled={chosen().length === 0} onClick={() => clearSelection()}>Clear</button>
      <button class="btn-primary" disabled={bank.building || chosen().length === 0} onClick={() => buildSample()}>
        {bank.building ? "Building..." : "Build sample"}
      </button>
      <Show when={sample()}>
        {(s) => (
          <>
            <span class="bank-sample-sep">|</span>
            <PlayButton label="sample" id={"sample:" + s().sample} url={sampleUrl(s())} />
            <span class="bank-dur">
              {[s().duration ? fmtClock(s().duration) : "", (s().paths || []).length + " lines"]
                .filter(Boolean).join(", ")}
            </span>
            <ConfirmButton class="btn-link" label="Delete sample" onConfirm={() => deleteSample(s().sample)} />
            <button class="btn-primary" onClick={() => setModal(s())}>Create voice</button>
          </>
        )}
      </Show>
    </div>
  );
}

/* An in-page dialog, so no browser dialog is used and the row shortcuts are
   off while the name is typed. */
function CloneModal(props) {
  const s = props.sample;
  const label = (bank.detail && bank.detail.label) || bank.key;
  const [name, setName] = createSignal(label + " clone");
  const [desc, setDesc] = createSignal("");
  const [noise, setNoise] = createSignal(false);
  const [busy, setBusy] = createSignal(false);
  const [error, setError] = createSignal("");
  /* the borrowers that keep the old voice as their own (plan/261109-1221/D12);
     the rest follow the new one */
  const borrowers = () => (bank.detail && bank.detail.character && bank.detail.character.voice_id &&
    bank.detail.character.borrowers) || [];
  const [keep, setKeep] = createSignal(new Set());
  const toggle = (id, on) => {
    const next = new Set(keep());
    if (on) next.add(id); else next.delete(id);
    setKeep(next);
  };
  let nameEl;
  onMount(() => { nameEl.focus(); nameEl.select(); });
  const submit = async () => {
    if (busy() || !name().trim()) return;
    setBusy(true);
    setError("");
    try {
      await createVoice(s, name().trim(), desc(), noise(), [...keep()]);
    } catch (e) {
      setBusy(false);
      setError(errText(e));
    }
  };
  return (
    <div class="modal-back"
         on:keydown={(ev) => {
           ev.stopPropagation();
           if (ev.key === "Escape") { ev.preventDefault(); if (!busy()) setModal(null); }
           else if (ev.key === "Enter") { ev.preventDefault(); submit(); }
         }}
         onMouseDown={(ev) => { if (ev.target === ev.currentTarget && !busy()) setModal(null); }}>
      <div class="modal">
        <h2>Create a cloned voice</h2>
        <div class="modal-hint">
          Uploads this sample to ElevenLabs instant voice cloning and assigns the new voice to {label}.
        </div>
        <div class="modal-summary">
          <span>{(s.paths || []).length} lines</span>
          <span class="bank-dur">total {fmtClock(s.duration)}</span>
          <PlayButton label="sample" id={"sample:" + s.sample} url={sampleUrl(s)} />
        </div>
        <div class="modal-field">
          <label>voice name</label>
          <input type="text" ref={nameEl} value={name()} onInput={(ev) => setName(ev.currentTarget.value)} />
        </div>
        <div class="modal-field">
          <label>description (optional)</label>
          <input type="text" value={desc()} onInput={(ev) => setDesc(ev.currentTarget.value)} />
        </div>
        <label class="bank-fld">
          <input type="checkbox" checked={noise()} onChange={(ev) => setNoise(ev.currentTarget.checked)} />
          <span>remove background noise</span>
        </label>
        <Show when={borrowers().length}>
          <div class="modal-hint">
            These characters borrow this voice and will speak with the new one. Tick one to keep
            the old voice as its own instead:
          </div>
          <For each={borrowers()}>
            {(id) => (
              <label class="bank-fld">
                <input type="checkbox" checked={keep().has(id)}
                       onChange={(ev) => toggle(id, ev.currentTarget.checked)} />
                <span>{"keep the old voice for " + ((characterById(id) || {}).name || "character " + id)}</span>
              </label>
            )}
          </For>
        </Show>
        <Show when={error()}><div class="modal-err">{error()}</div></Show>
        <div class="modal-buttons">
          <button disabled={busy()} onClick={() => setModal(null)}>Cancel</button>
          <button class="btn-primary" disabled={busy() || !name().trim()} onClick={() => submit()}>
            {busy() ? "Creating..." : "Create"}
          </button>
        </div>
      </div>
    </div>
  );
}

function ToneSelect(props) {
  const f = props.file;
  const current = () => (f.tone_source === "override" ? f.tone : "");
  return (
    <select class="row-tone" title="The line's tone: it picks the voice the line speaks with"
            disabled={!!busy[f.path] || !allowed(f).write}
            onChange={async (ev) => {
              const box = ev.currentTarget;
              if (!(await setTone(f, box.value))) box.value = current();
            }}>
      <option value="" selected={current() === ""}>auto: {f.rule_tone}</option>
      <For each={(app.status && app.status.tones) || []}>
        {(name) => <option value={name} selected={current() === name}>{name}</option>}
      </For>
    </select>
  );
}

/* The character that speaks the line: auto is its group's default, or a
   character the owner picks (plan/261109-1221/D3). */
function VoiceSelect(props) {
  const f = props.file;
  const current = () => f.character_choice || "";
  const label = (id) => {
    const c = app.characters.find((x) => String(x.id) === String(id));
    return c ? c.name : "character " + id;
  };
  return (
    <select class="row-voice" title="The character the line speaks as: its group's, or another"
            disabled={!!busy[f.path] || !allowed(f).write}
            onChange={async (ev) => {
              const box = ev.currentTarget;
              if (!(await setLineCharacter(f, box.value))) box.value = current();
            }}>
      <option value="" selected={current() === ""}>
        {"auto" + (!current() && f.character_name ? ": " + f.character_name : "")}
      </option>
      <For each={characterChoices(false)}>
        {(c) => <option value={String(c.id)} selected={current() === String(c.id)}>{c.name}</option>}
      </For>
      {/* a pick of a character that has lost its voice still shows, so the owner sees it */}
      <Show when={current() && !characterChoices(false).some((c) => String(c.id) === current())}>
        <option value={current()} selected>{label(current()) + " (no voice)"}</option>
      </Show>
    </select>
  );
}

function sourceText(s) {
  return [s.speaker_id, s.topic, s.plugin, s.kind].filter(Boolean).join(" / ");
}

function Row(props) {
  const f = props.file;
  const working = () => busy[f.path];
  /* every write control is off while one runs or the line is read-only */
  const can = () => allowed(f);
  const off = () => !!working() || !can().write;
  const hasText = () => !!f.spanish || edits[f.path] !== undefined;
  const esDuration = () => {
    if (f.duration_es !== undefined && f.duration_es !== null) return f.duration_es;
    const c = (f.candidates || []).find((x) => isPromoted(f, x) && x.duration !== undefined);
    return c ? c.duration : null;
  };
  const others = () => (f.candidates || []).filter((c) => !isPromoted(f, c)).length;
  onCleanup(() => { if (rowEls.get(f.path)) rowEls.delete(f.path); });
  return (
    <div class="row"
         classList={{
           "row-notext": !f.spanish, "row-skipped": !!f.skipped, "row-mismatch": !!f.voice_mismatch,
           "row-unheard": f.review === "auto" || (f.candidates || []).some((c) => c.unheard),
           "row-stale": !!f.voice_stale, "row-cursor": isCursor(props.index),
         }}
         ref={(el) => rowEls.set(f.path, el)}
         onMouseDown={() => moveCursor(props.index)}>
      <div class="row-main">
        <div class="row-sel">
          <input type="checkbox" checked={!!selection[f.path]} title="include this English line in the voice sample"
                 onChange={(ev) => setSelected(f.path, ev.currentTarget.checked)} />
        </div>
        <div class="row-path">
          <span>{f.path}</span>
          <LayerBadge layer={f.layer} can={can()} />
          <Show when={can().readOnly}>
            <span class="row-src">{can().rebuilding ? "rebuilding" : "read-only: " + can().readOnly}</span>
          </Show>
          <Show when={(f.sources || []).length}>
            <span class="row-src">{sourceText(f.sources[0])}</span>
          </Show>
          {/* A person's recording, which no take replaces (TOOL-0618). */}
          <Show when={f.actor}>
            <span class="row-src" title="An actor's recording: drop it (just voice-drop) before a take can replace it">
              actor's recording
            </span>
          </Show>
          {/* No record plays this clip: its text comes from a table (TOOL-0598). */}
          <Show when={f.unscripted}>
            <span class="row-src">{"unscripted: text from " + f.unscripted + ", not a record"}</span>
          </Show>
          {/* On a character's page, the group the line belongs to (plan/261109-1221/D9). */}
          <Show when={bank.detail && bank.detail.kind === "character" && !f.video}>
            <span class="row-src">
              {"group "}<A href={groupHref(f.group)}>{(groupByKey(f.group) || {}).label || f.group}</A>
            </span>
          </Show>
          {/* A line of a video's sound track, from core's video table (TOOL-0600). */}
          <Show when={f.video}>
            <span class="row-src">{"video: " + f.video.file + " line " + f.video.line
              + " from " + f.video.start + " s; text from core's videos.tsv"}</span>
          </Show>
          {/* A female twin (DEC-0399(3)): it plays the male clip until a clip
              is promoted here, which moves it onto this path. */}
          <Show when={f.twin_of}>
            <span class="row-src">
              {"female twin of " + f.twin_of + (f.has_spanish ? "" : "; plays its clip until one is promoted here")}
            </span>
            <Show when={(f.twin_texts || []).length > 1}>
              <span class="row-src">twins differ: {f.twin_texts.join(" | ")}</span>
            </Show>
          </Show>
        </div>
        <div class="row-en">
          {f.english || ""}
          <ModEnglish file={f} />
        </div>
        <div class="row-es">
          <Show when={hasText()} fallback={<div class="row-notextlbl">no text</div>}>
            <textarea value={textFor(f)}
                      title="Temporary ElevenLabs pronunciation text; this does not edit the source line"
                      onInput={(ev) => setEdits(f.path, ev.currentTarget.value)} />
            <HintWarning file={f} edited={edits[f.path] !== undefined} />
            <div class="row-tonerow">
              <ToneSelect file={f} />
              <VoiceSelect file={f} />
              <input type="text" class="row-direction" list="bank-tags"
                     placeholder="direction, e.g. sneering or slow, furious"
                     title={"This line's audio tags, sent ahead of it (v3/v4 models); saved on " +
                       "Generate. Empty sends none. Never part of the source line"}
                     value={directions[f.path] !== undefined ? directions[f.path] : f.direction || ""}
                     onInput={(ev) => setDirections(f.path, ev.currentTarget.value)} />
            </div>
          </Show>
          <Show when={f.voice_error && !f.skipped}>
            <div class="row-stalelbl">{"no voice: " + f.voice_error}</div>
          </Show>
          <Show when={f.skipped}>
            <div class="row-skiplbl">
              <b>no speech</b>
              <span>{" -- " + (f.skip_reason || "no speech")}</span>
              <Show when={f.review === "auto"}>
                <span class="row-unheardlbl"> -- marked by fill, not reviewed </span>
                <button class="btn-link" title="Keep this mark: the line keeps its English audio"
                        disabled={off()} onClick={() => keepMark(f)}>Keep</button>
              </Show>
            </div>
          </Show>
          <Show when={f.voice_stale}>
            <div class="row-stalelbl">
              <span>{"stale audio -- generated from: " + (f.generated_text || "unknown text") + " "}</span>
              <button class="btn-link" title="Keep this audio and acknowledge the current source text"
                      disabled={off()} onClick={() => acceptCurrentText(f)}>Audio still matches</button>
            </div>
          </Show>
        </div>
        <div class="row-act">
          <div class="row-line">
            <PlayButton label="EN" id={enSound(f)} url={"/audio/en/" + enc(f.path)} />
            <Show when={f.duration_en !== undefined && f.duration_en !== null}>
              <span class="bank-dur">{fmtDur(f.duration_en)}</span>
            </Show>
          </div>
          <div class="row-line">
            <Show when={f.has_spanish} fallback={<><button disabled>{"> ES"}</button><span class="bank-dur">none</span></>}>
              <PlayButton label="ES" id={esSound(f)} url={"/audio/es/" + enc(f.path)} />
              <Show when={esDuration() !== null}><span class="bank-dur">{fmtDur(esDuration())}</span></Show>
              <ConfirmButton class="btn-link" label="Remove" disabled={off()} onConfirm={() => removeSpanish(f)} />
            </Show>
          </div>
          <Show when={f.has_spanish}>
            <div class="row-prov" classList={{ "row-prov-warn": !!f.voice_mismatch }}>
              {f.actor ? "an actor's recording" :
                "made with " + (f.voice_name || "an unrecorded voice") +
                (f.voice_mismatch ? " -- not the voice its tone uses" : "")}
            </div>
          </Show>
          <Show when={(f.spanish || edits[f.path]) || !f.has_spanish}>
            <div class="row-line">
              <Show when={f.spanish || edits[f.path]}>
                <button disabled={off()} onClick={() => generateOne(f)}>
                  {working() === "generate" ? "..." : "Generate"}
                </button>
              </Show>
              <Show when={!f.has_spanish}>
                <Show when={f.skipped} fallback={
                  <button class={f.spanish ? undefined : "btn-primary"} disabled={off()}
                          title={f.grunt_candidate ? "Its Spanish reads as its English; if the English is a grunt, keep it" : undefined}
                          onClick={() => markSkip(f)}>No speech</button>
                }>
                  <ConfirmButton class="btn-link" label="Unmark" disabled={off()} onConfirm={() => unmarkSkip(f)} />
                </Show>
              </Show>
            </div>
          </Show>
        </div>
      </div>
      <Show when={(f.candidates || []).length}>
        <div class="takes">
          <For each={f.candidates}>
            {(c, i) => (
              <Take file={f} take={c} index={i()} pick="Promote" disabled={!!working()}
                    onPick={(id) => promote(f, id)} onDelete={(id) => deleteCandidate(f, id)} />
            )}
          </For>
          <Show when={others() > 1 || (others() === 1 && f.candidates.length > 1)}>
            <ConfirmButton class="btn-link" label="Delete all but promoted" disabled={off()}
                           onConfirm={() => deleteOtherCandidates(f)} />
          </Show>
        </div>
      </Show>
    </div>
  );
}

export function Bank() {
  let top;
  let sentinel;
  onMount(() => {
    /* the pinned block's height varies with the panel; expose it so
       scrollIntoView clears it */
    const main = top.closest(".app-main");
    const update = () => main.style.setProperty("--top-h", top.offsetHeight + "px");
    const resize = new ResizeObserver(update);
    resize.observe(top);
    /* rows render a chunk at a time as the owner scrolls (plan/261024-1212/I5) */
    const io = new IntersectionObserver((entries) => {
      if (entries.some((e) => e.isIntersecting)) showMore();
    }, { root: main, rootMargin: "400px" });
    io.observe(sentinel);
    onCleanup(() => { resize.disconnect(); io.disconnect(); });
  });
  const more = () => {
    const total = viewPaths().length;
    if (!total) return "no rows match the filters";
    const n = Math.min(shown(), total);
    return n < total ? "showing " + n + " of " + total + " (scroll for more)" : "";
  };
  return (
    <>
      <div class="bank-top" ref={top}>
        <div class="bank-header">
          <Show when={bank.detail} fallback={
            <div class="bank-sub">{bank.error ? "could not load group: " + bank.error : "Loading " + selected() + "..."}</div>
          }>
            <h1>{bank.detail.label || bank.key}</h1>
            <Counts />
            <TagCounts />
            <VoicePanel />
          </Show>
        </div>
        <Show when={bank.detail}>
          <Filters />
          <SampleBar />
        </Show>
      </div>
      <datalist id="bank-tags">
        <For each={(bank.detail && bank.detail.character && bank.detail.character.tags) || []}>
          {(tag) => <option value={tag} />}
        </For>
      </datalist>
      <div class="bank-rows">
        <For each={shownFiles()}>{(f, i) => <Row file={f} index={i()} />}</For>
      </div>
      <div class="bank-sentinel" ref={sentinel} />
      <Show when={bank.detail}><div class="bank-more">{more()}</div></Show>
      <Show when={modal()}>{(s) => <CloneModal sample={s()} />}</Show>
    </>
  );
}

