// The bank header's voice panel: the group's default character (on a
// character's page, its name), the character it borrows a voice from and
// those that borrow its own, then that character's voice picker,
// model and settings, each tone's voice, the note, the generate-missing job
// and the two bulk no-speech marks (plan/261109-1221/D9).
import { createEffect, createMemo, createSignal, For, Index, on, Show } from "solid-js";
import { enc } from "./api.js";
import { ConfirmButton, PlayButton, toast } from "./controls.jsx";
import { A } from "@solidjs/router";
import { app, characterById, characterHref } from "./state.js";
import {
  bank, cancelJob, characterChoices, edits, form, gruntFiles, MODELS, previewVoice, rawFiles,
  renameCharacter, saveVoice, setDefaultCharacter, setForm, setVoiceFrom, skipGroup, startJob,
  textlessFiles, voices,
} from "./bank.js";
import { modelReads } from "./takes.jsx";

const CAT_ORDER = ["cloned", "professional", "generated", "premade"];
const catRank = (c) => {
  const i = CAT_ORDER.indexOf(String(c || "").toLowerCase());
  return i < 0 ? CAT_ORDER.length : i;
};
const labelsText = (v) => (v.labels && typeof v.labels === "object" ? Object.values(v.labels).join(" ") : "");

function Picker() {
  const [query, setQuery] = createSignal(form.voice_name || form.voice_id || "");
  const [open, setOpen] = createSignal(false);
  const [active, setActive] = createSignal(-1);
  const optEls = [];
  /* the box shows the chosen voice, also after a save or a clone resets it */
  createEffect(on(() => [form.voice_name, form.voice_id], () => setQuery(form.voice_name || form.voice_id || ""),
    { defer: true }));
  /* the voices that match, sorted by category then name */
  const matches = createMemo(() => {
    let q = query().trim().toLowerCase();
    /* an unmodified value equal to the chosen voice name shows the full list */
    if (q === String(form.voice_name || "").toLowerCase()) q = "";
    return voices().list
      .filter((v) => !q || ((v.name || "") + " " + (v.category || "") + " " + (v.description || "") +
        " " + labelsText(v)).toLowerCase().includes(q))
      .sort((a, b) => catRank(a.category) - catRank(b.category) ||
        String(a.name || "").localeCompare(String(b.name || "")));
  });
  const choose = (v) => {
    setForm({ voice_id: v.voice_id, voice_name: v.name || v.voice_id });
    setOpen(false);
  };
  const move = (n) => {
    setActive(n);
    optEls[n]?.scrollIntoView({ block: "nearest" });
  };
  const meta = (v) => {
    const m = [labelsText(v), v.description || ""].filter(Boolean).join(" -- ").trim();
    return m.length > 90 ? m.slice(0, 90) + "..." : m;
  };
  return (
    <div class="pick">
      <input type="text" value={query()}
             placeholder={voices().loaded ? "Search voices" : "Loading voices..."}
             onFocus={() => { setOpen(true); setActive(-1); }}
             onInput={(ev) => { setQuery(ev.currentTarget.value); setOpen(true); setActive(-1); }}
             onBlur={() => setTimeout(() => setOpen(false), 120)}
             onKeyDown={(ev) => {
               if (ev.key === "ArrowDown") { ev.preventDefault(); move(Math.min(matches().length - 1, active() + 1)); }
               else if (ev.key === "ArrowUp") { ev.preventDefault(); move(Math.max(0, active() - 1)); }
               else if (ev.key === "Enter" && matches()[active()]) { ev.preventDefault(); choose(matches()[active()]); }
               else if (ev.key === "Escape") { setOpen(false); ev.currentTarget.blur(); }
             }} />
      <Show when={open()}>
        <div class="pick-list">
          <Show when={voices().loaded} fallback={<div class="pick-none">loading voices...</div>}>
            <Show when={matches().length} fallback={<div class="pick-none">no voices match</div>}>
              <For each={matches()}>
                {(v, i) => (
                  <>
                    <Show when={i() === 0 || String(matches()[i() - 1].category || "other") !== String(v.category || "other")}>
                      <div class="pick-cat">{String(v.category || "other")}</div>
                    </Show>
                    <div class="pick-opt" classList={{ "pick-active": active() === i() }}
                         ref={(el) => { optEls[i()] = el; }}
                         onMouseDown={(ev) => { ev.preventDefault(); choose(v); }}>
                      <div>{v.name || v.voice_id}</div>
                      <Show when={meta(v)}><div class="pick-meta">{meta(v)}</div></Show>
                    </div>
                  </>
                )}
              </For>
            </Show>
          </Show>
        </div>
      </Show>
    </div>
  );
}

/* Preview and training-audio buttons for the voice props.voiceId names. */
function VoiceButtons(props) {
  const id = () => props.voiceId;
  return (
    <>
      <button onClick={() => {
        if (!id()) { toast("pick a voice first"); return; }
        previewVoice(id(), "preview:" + id());
      }}>{props.previewLabel}</button>
      <PlayButton label={props.trainingLabel} id={"training:" + id()}
                  title="Play the audio ElevenLabs cloned this voice from"
                  url={() => "/audio/training/" + enc(id())} />
    </>
  );
}

function Slider(props) {
  const value = () => form.settings[props.field];
  return (
    <div class="vp-fld">
      <label>{props.label}</label>
      <div class="vp-slider">
        <input type="range" min={props.min} max={props.max} step="0.01" value={value()}
               onInput={(ev) => setForm("settings", props.field, Number(ev.currentTarget.value))} />
        <span class="vp-val">{Number(value()).toFixed(2)}</span>
      </div>
    </div>
  );
}

/* One row per tone: the voice it speaks with, to judge it by, and how many
   of the bank's lines take it. A tone has no direction: a line's direction
   is its own (TOOL-0527). */
function Tones() {
  const names = () => (app.status && app.status.tones) || [];
  /* how many of the bank's lines take each tone */
  const lines = createMemo(() => {
    const out = {};
    for (const f of rawFiles()) out[f.tone] = (out[f.tone] || 0) + 1;
    return out;
  });
  return (
    <>
      <div class="vp-tonevoices">
        <For each={names()}>
          {(name) => {
            const tv = () => form.tones[name] || {};
            const count = () => lines()[name] || 0;
            const used = () => count() + (count() === 1 ? " line" : " lines");
            return (
              <div class="vp-row vp-fld">
                <label>{name} voice</label>
                <Show when={tv().voice_id} fallback={
                  <span class="vp-tonevoice-none">
                    {!count() ? "no lines in this bank" : used() + "; the base voice" +
                      (name === "neutral" ? " (cloned from these lines)" : "")}
                  </span>
                }>
                  <span class="vp-tonevoice">{tv().voice_name || tv().voice_id}</span>
                  <VoiceButtons voiceId={tv().voice_id} previewLabel="Preview" trainingLabel="Training audio" />
                  <span class="vp-tonevoice-none">{used()}; its own clone</span>
                </Show>
              </div>
            );
          }}
        </For>
      </div>
    </>
  );
}

/* The group's default character, which speaks its lines unless a line
   picks another, and whose voice the panel below edits (plan/261109-1221/D1).
   A borrowing bank has none: its lines speak as the race bank their file
   names code (TOOL-0593). */
function DefaultCharacter() {
  const [saving, setSaving] = createSignal(false);
  const current = () => String((bank.detail && bank.detail.character && bank.detail.character.id) || "");
  return (
    <Show when={bank.detail && !bank.detail.borrowing && bank.detail.kind !== "character"}>
      <div class="vp-row">
        <div class="vp-fld" title="The character that speaks this group's lines; a line may pick another">
          <label>character</label>
          <select disabled={saving()}
                  onChange={async (ev) => {
                    const box = ev.currentTarget;
                    setSaving(true);
                    if (!(await setDefaultCharacter(box.value))) box.value = current();
                    setSaving(false);
                  }}>
            <option value="" selected={current() === ""}>none (a saved voice makes one)</option>
            <For each={characterChoices(false)}>
              {(c) => <option value={String(c.id)} selected={current() === String(c.id)}>{c.name}</option>}
            </For>
            {/* a default with no voice yet still shows, so the owner sees it */}
            <Show when={current() && !characterChoices(false).some((c) => String(c.id) === current())}>
              <option value={current()} selected>{bank.detail.character.name + " (no voice)"}</option>
            </Show>
          </select>
        </div>
      </div>
    </Show>
  );
}

/* A character's page renames it; its id and page stay (plan/261109-1221/I6). */
function Rename() {
  const [name, setName] = createSignal("");
  const [saving, setSaving] = createSignal(false);
  const c = () => bank.detail && bank.detail.character;
  createEffect(on(() => c() && c().name, (now) => setName(now || "")));
  const changed = () => name().trim() && c() && name().trim() !== c().name;
  const save = async () => {
    if (!changed() || saving()) return;
    setSaving(true);
    await renameCharacter(name().trim());
    setSaving(false);
  };
  return (
    <Show when={bank.detail && bank.detail.kind === "character" && c()}>
      <div class="vp-row">
        <div class="vp-fld">
          <label>name</label>
          <input type="text" style={{ width: "260px" }} value={name()}
                 onInput={(ev) => setName(ev.currentTarget.value)}
                 onKeyDown={(ev) => { if (ev.key === "Enter") save(); }} />
        </div>
        <button disabled={!changed() || saving()} onClick={save}>Rename</button>
        <span class="vp-dur">{"character " + c().id}</span>
      </div>
    </Show>
  );
}

/* The characters that speak with this one's voice IDs, which a re-clone
   carries over unless the clone dialog keeps the old voice for them
   (plan/261109-1221/D12). */
function Borrowers() {
  const ids = () => (bank.detail && bank.detail.character && bank.detail.character.borrowers) || [];
  return (
    <Show when={ids().length}>
      <div class="vp-row">
        <span class="vp-dur">
          {"borrowed by "}
          <For each={ids()}>
            {(id, i) => {
              const c = () => characterById(id);
              return (
                <>
                  {i() ? ", " : ""}
                  <Show when={c()} fallback={"character " + id}><A href={characterHref(c())}>{c().name}</A></Show>
                </>
              );
            }}
          </For>
          {"; a re-clone of this voice reaches them unless the clone dialog keeps the old one"}
        </span>
      </div>
    </Show>
  );
}

/* The character whose voice IDs this one speaks with, keeping its own
   model, settings and effect (plan/261109-1221/D4). */
function VoiceFrom() {
  const [saving, setSaving] = createSignal(false);
  const c = () => bank.detail && bank.detail.character;
  const current = () => String((c() && c().voice_from) || "");
  const choices = () => characterChoices(true).filter((x) => !c() || x.id !== c().id);
  return (
    <Show when={c()}>
      <div class="vp-row">
        <div class="vp-fld" title="Speak with another character's voice, its tones included; a re-clone of that voice carries over">
          <label>voice from</label>
          <select disabled={saving()}
                  onChange={async (ev) => {
                    const box = ev.currentTarget;
                    setSaving(true);
                    if (!(await setVoiceFrom(box.value))) box.value = current();
                    setSaving(false);
                  }}>
            <option value="" selected={current() === ""}>its own voice</option>
            <For each={choices()}>
              {(x) => <option value={String(x.id)} selected={current() === String(x.id)}>{x.name}</option>}
            </For>
          </select>
        </div>
        <Show when={current()}>
          <span class="vp-dur">its own voice below is unused; saving one makes it the character's own again</span>
        </Show>
      </div>
    </Show>
  );
}

function Job() {
  const j = () => bank.job;
  return (
    <Show when={j()}>
      <div class="vp-job">
        <div class="vp-row">
          <div class="vp-jobbar">
            <i style={{ width: (j().total ? Math.min(100, (j().done / j().total) * 100) : 0) + "%" }} />
          </div>
          <span class="vp-dur">
            {j().done + " / " + j().total + (j().running ? " running" : " done") +
              (j().failed.length ? ", " + j().failed.length + " failed" : "")}
          </span>
          <Show when={j().running}><button onClick={() => cancelJob()}>Cancel</button></Show>
        </div>
        <Show when={j().failed.length}>
          <div class="vp-failed">
            {j().failed.slice(0, 8).map((x) => x.path + ": " + x.error)
              .concat(j().failed.length > 8 ? ["... " + (j().failed.length - 8) + " more"] : []).join("\n")}
          </div>
        </Show>
      </div>
    </Show>
  );
}

export function VoicePanel() {
  const [onlyMissing, setOnlyMissing] = createSignal(true);
  const [saving, setSaving] = createSignal(false);
  const [starting, setStarting] = createSignal(false);
  const [marking, setMarking] = createSignal(false);
  const estimate = createMemo(() => {
    let n = 0;
    let chars = 0;
    const typed = { ...edits };
    for (const f of rawFiles()) {
      const t = typed[f.path] !== undefined ? typed[f.path] : f.spanish || "";
      if (!t || f.skipped || (onlyMissing() && f.has_spanish)) continue;
      n++;
      chars += t.length;
    }
    return n + " files, about " + chars + " characters";
  });
  const textless = createMemo(() => textlessFiles().length);
  const grunts = createMemo(() => gruntFiles().length);
  const models = () => (MODELS.includes(form.model_id) ? MODELS : [...MODELS, form.model_id]);
  return (
    <div class="vp">
      <Rename />
      <DefaultCharacter />
      <VoiceFrom />
      <Borrowers />
      <div class="vp-row">
        <Picker />
        <VoiceButtons voiceId={form.voice_id} previewLabel="Preview voice" trainingLabel="Training audio" />
        <div class="vp-fld">
          <label>model</label>
          <select value={form.model_id} onChange={(ev) => setForm("model_id", ev.currentTarget.value)}>
            <Index each={models()}>{(m) => <option value={m()} selected={m() === form.model_id}>{m()}</option>}</Index>
          </select>
        </div>
      </div>
      <div class="vp-row">
        <Slider field="stability" label="stability" min="0" max="1" />
        <Slider field="similarity_boost" label="similarity" min="0" max="1" />
        {/* only what the model reads: v4 has no style, speed or speaker boost */}
        <Show when={modelReads(form.model_id, "style")}>
          <Slider field="style" label="style" min="0" max="1" />
          <Slider field="speed" label="speed" min="0.5" max="1.2" />
          <label class="vp-fld">
            <input type="checkbox" checked={form.settings.use_speaker_boost}
                   onChange={(ev) => setForm("settings", "use_speaker_boost", ev.currentTarget.checked)} />
            <span>speaker boost</span>
          </label>
        </Show>
      </div>
      <Tones />
      <div class="vp-row">
        <div class="vp-fld">
          <label>note</label>
          <input type="text" placeholder="note" style={{ width: "420px" }} value={form.note}
                 onInput={(ev) => setForm("note", ev.currentTarget.value)} />
        </div>
        <div class="vp-fld" title="Audio tags that nudge this voice well, comma-separated: review offers them as buttons, and a line's direction box suggests them">
          <label>tags</label>
          <input type="text" placeholder="taunting, sharply" style={{ width: "260px" }} value={form.tags}
                 onInput={(ev) => setForm("tags", ev.currentTarget.value)} />
        </div>
        <button class="btn-primary" disabled={saving()}
                onClick={async () => { setSaving(true); await saveVoice(); setSaving(false); }}>Save</button>
      </div>
      <div class="vp-row">
        <button class="btn-primary" disabled={starting()}
                onClick={async () => { setStarting(true); await startJob(onlyMissing()); setStarting(false); }}>
          Generate candidates for all missing
        </button>
        <label class="vp-fld">
          <input type="checkbox" checked={onlyMissing()} onChange={(ev) => setOnlyMissing(ev.currentTarget.checked)} />
          <span>only files without Spanish audio</span>
        </label>
        <span class="vp-dur">{estimate()}</span>
      </div>
      {/* mark every textless file of the group as needing no translation */}
      <div class="vp-row">
        <ConfirmButton label="Mark all textless as no speech" disabled={marking() || textless() === 0}
                       onConfirm={async () => { setMarking(true); await skipGroup(false); setMarking(false); }} />
        <span class="vp-dur">{textless()} files would be marked</span>
        <ConfirmButton label="Mark all grunt candidates as no speech" disabled={marking() || grunts() === 0}
                       onConfirm={async () => { setMarking(true); await skipGroup(true); setMarking(false); }} />
        <span class="vp-dur">{grunts()} grunt candidates would keep their English audio</span>
      </div>
      <Job />
    </div>
  );
}

