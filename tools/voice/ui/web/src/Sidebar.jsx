// The sidebar: server status, the group filter, the review and character
// rows, and one row per group with its progress bar.
import { createEffect, createMemo, createSignal, For, on, onCleanup, Show } from "solid-js";
import { useLocation, useNavigate } from "@solidjs/router";
import { api, enc } from "./api.js";
import { app, groupHref, otherLayer, selected, view } from "./state.js";
import { LayerBadge } from "./controls.jsx";
import { startRebuild } from "./rebuild.js";
import "./sidebar.css";

const num = (n) => (n || 0).toLocaleString("en-US");

/* The voicing progress of every group: lines with a clip of their current
   text out of the lines with no no-speech mark (the server's `approved` and
   `to_voice`), mod lines in their bank. */
function Voiced() {
  const total = createMemo(() => {
    let approved = 0;
    let toVoice = 0;
    for (const g of app.groups) {
      approved += g.approved || 0;
      toVoice += g.to_voice || 0;
    }
    return { approved, toVoice };
  });
  const share = () => (total().toVoice ? (100 * total().approved) / total().toVoice : 0);
  return (
    <Show when={total().toVoice}>
      <div title="Lines with a clip of their current text, out of every line not marked no speech">
        Voiced: {num(total().approved)} / {num(total().toVoice)} lines ({share().toFixed(1)}%)
      </div>
      <div class="side-bar">
        <i class="side-seg-heard" style={{ width: share() + "%" }} />
      </div>
    </Show>
  );
}

function Status() {
  const s = () => app.status;
  return (
    <div class="side-status">
      <Show when={s()} fallback="loading...">
        <Show when={!s().error} fallback={"status unavailable: " + s().error}>
          <div>MW data: {s().mw_data || "(unset)"}</div>
          <div>
            API key:{" "}
            <span class={s().has_key ? "side-good" : "side-bad"}>
              {s().has_key ? "present" : "missing"}
            </span>
          </div>
          <Voiced />
          {/* the ElevenLabs account's usage this billing period, not voicing
              progress: a grey bar, so it does not read as Voiced's */}
          <Show when={s().subscription}>
            {(sub) => (
              <>
                <div>
                  ElevenLabs credits this month: {num(sub().character_count)} / {num(sub().character_limit)}
                </div>
                <Show when={sub().character_limit}>
                  <div class="side-bar">
                    <i class="side-seg-silent"
                       style={{ width: Math.min(100, (sub().character_count / sub().character_limit) * 100) + "%" }} />
                  </div>
                </Show>
              </>
            )}
          </Show>
          <Show when={!s().catalog_built}>
            <div class="side-bad">catalog not built</div>
          </Show>
        </Show>
      </Show>
    </div>
  );
}

/* Mod rebuilds (rebuild.js), shown while a mod layer is read-only for its
   stale build, with each one's debt (plan/261106-1010/D5): why, and the
   clips published since it was last current, or that it was stale at start; while
   a rebuild runs, with a bar of each layer's steps; and after one fails,
   with the build's error. Only "Rebuild mods" starts a rebuild. */
function RebuildMods() {
  const r = () => app.rebuild;
  const stale = () => Object.entries(r().stale || {});
  const job = () => r().job;
  const running = () => !!(job() && job().running);
  const failed = () => (job() && !job().running && job().error) || null;
  const debt = (d) => d.at_start ? "stale since start"
    : d.pending + (d.pending === 1 ? " clip" : " clips") + " published since it was current";
  return (
    <Show when={stale().length || running() || failed()}>
      <div class="side-rebuild">
        <Show when={running()} fallback={
          <For each={stale()}>
            {([layer, d]) => (
              <div>
                <div class="side-bad">{layer}: read-only, {debt(d)}</div>
                <div class="side-reason">{d.reason}</div>
              </div>
            )}
          </For>
        }>
          <div>Rebuilding {(job().layers || []).join(", ") || "mods"}...</div>
          <Show when={(job().notes || []).length}>
            <div class="side-n">{job().notes[job().notes.length - 1]}</div>
          </Show>
          <For each={job().layers || []}>
            {(layer) => {
              const at = () => (job().progress || {})[layer];
              return (
                <div>
                  <div class="side-n">
                    {layer + " " + (at() ? at().done + "/" + at().total + ": " + at().step : "waiting")}
                  </div>
                  <div class="side-bar">
                    <i class="side-seg-heard"
                       style={{ width: (at() && at().total ? (100 * at().done) / at().total : 0) + "%" }} />
                  </div>
                </div>
              );
            }}
          </For>
        </Show>
        <Show when={failed()}>
          <pre class="side-rebuild-error">{failed()}</pre>
        </Show>
        <button disabled={running()} onClick={startRebuild}
                title="Rebuild every stale mod layer here, as `just build` does but installing nothing, then reload its lines">
          {running() ? "Rebuilding..." : "Rebuild mods"}
        </button>
      </div>
    </Show>
  );
}

function GroupRow(props) {
  const g = () => props.group;
  const navigate = useNavigate();
  const location = useLocation();
  const n = (field) => g()[field] || 0;
  /* green: heard clips; grey: heard no-speech marks (nothing to voice);
     yellow: clips and marks waiting in the review queue. A line with no
     clip and a take to hear is in the queue too, but not yet in the bar.
     The count is the group's voicing progress, as Voiced sums it. */
  const clipsWait = () => Math.min(n("clips_to_review"), n("with_spanish"));
  const marksWait = () => Math.min(n("marks_to_review"), n("skipped"));
  const share = (count) => (n("files") ? Math.min(100, (count / n("files")) * 100) : 0) + "%";
  return (
    <div
      class="side-row"
      classList={{ "side-row-sel": view() === "bank" && selected() === g().key }}
      title={g().key + " -- " + n("files") + " files, " + n("with_text") + " with text, " +
        n("with_spanish") + " with Spanish audio, " + n("skipped") + " skipped, " +
        (clipsWait() + marksWait() + n("takes_to_review")) + " to review, " + n("with_candidates") +
        " with candidates, " + n("stale") + " stale; voiced " + n("approved") + " of " +
        n("to_voice") + " to voice"}
      /* a bank's filters carry over to the next bank, as they read the same */
      onClick={() => navigate(groupHref(g().key) + (view() === "bank" ? location.search : ""))}
    >
      <div class="side-label">
        <span>{g().label || g().key}</span>
        <span class="side-n">
          {n("approved") + "/" + n("to_voice") +
            (n("stale") ? " / " + n("stale") + " stale" : "")}
        </span>
      </div>
      <div class="side-bar">
        <i class="side-seg-heard" style={{ width: share(n("with_spanish") - clipsWait()) }} />
        <i class="side-seg-silent" style={{ width: share(n("skipped") - marksWait()) }} />
        <i class="side-seg-wait" style={{ width: share(clipsWait() + marksWait()) }} />
      </div>
    </div>
  );
}

/* The filter's text this long or longer also searches every group's lines. */
const FIND_MIN = 3;

/* A line the search found: its bank opens filtered to its path. */
function LineRow(props) {
  const navigate = useNavigate();
  const m = () => props.match;
  return (
    <div class="side-row" title={m().path + " -- in " + m().group +
           (otherLayer(m().layer) ? ", the " + m().layer + " layer's" : "")}
         onClick={() => navigate(groupHref(m().group) + "?q=" + enc(m().path))}>
      <div class="side-label">
        <span>{m().path.split("/").pop()}<LayerBadge layer={m().layer} /></span>
        <span class="side-n">{m().group}</span>
      </div>
      <Show when={m().spanish || m().english}>
        <div class="side-line-text">{m().spanish || m().english}</div>
      </Show>
    </div>
  );
}

/* The lines of every group that hold the query (GET /api/find), fetched a
   moment after typing stops; a late answer to an older query is dropped. */
function useFind(query) {
  const [found, setFound] = createSignal(null);
  let timer = null;
  let asked = 0;
  createEffect(on(query, (raw) => {
    clearTimeout(timer);
    const q = raw.trim();
    if (q.length < FIND_MIN) { setFound(null); return; }
    const ask = ++asked;
    timer = setTimeout(async () => {
      try {
        const r = await api("GET", "/api/find?q=" + enc(q));
        if (ask === asked) setFound(r);
      } catch {
        if (ask === asked) setFound(null);
      }
    }, 150);
  }));
  onCleanup(() => clearTimeout(timer));
  return found;
}

export function Sidebar() {
  const navigate = useNavigate();
  const [query, setQuery] = createSignal("");
  const found = useFind(query);
  const sections = createMemo(() => {
    const q = query().trim().toLowerCase();
    const banks = [];
    const misc = [];
    for (const g of app.groups) {
      if (q && !((g.label || "") + " " + (g.key || "")).toLowerCase().includes(q)) continue;
      if (g.kind === "misc" || String(g.key).startsWith("Misc/")) misc.push(g);
      else banks.push(g);
    }
    return [["Banks", banks], ["Misc", misc]].filter(([, items]) => items.length);
  });
  return (
    <div class="side">
      <Status />
      <RebuildMods />
      <div class="side-filter">
        <input type="search" placeholder="Filter groups, find lines" value={query()}
               onInput={(ev) => setQuery(ev.currentTarget.value)} />
      </div>
      <div class="side-list">
        <div
          class="side-row side-review"
          classList={{ "side-row-sel": view() === "review" }}
          title="Step through the clips nobody has heard yet, suspects first"
          onClick={() => navigate("/review")}
        >
          <div class="side-label">
            <span>Review unheard clips</span>
            <span class="side-n">{app.reviewCount === undefined ? "" : String(app.reviewCount)}</span>
          </div>
        </div>
        <div
          class="side-row side-review"
          classList={{ "side-row-sel": view() === "characters" ||
            (view() === "bank" && String(selected() || "").startsWith("characters/")) }}
          title="Every character, each with its voice and the lines that speak as it"
          onClick={() => navigate("/characters")}
        >
          <div class="side-label">
            <span>Characters</span>
            <span class="side-n">{app.characters.length ? String(app.characters.length) : ""}</span>
          </div>
        </div>
        <For each={sections()}>
          {([name, items]) => (
            <>
              <div class="side-head">{name} ({items.length})</div>
              <For each={items}>{(g) => <GroupRow group={g} />}</For>
            </>
          )}
        </For>
        <Show when={found() && found().total}>
          <div class="side-head">
            Lines ({found().total > found().matches.length
              ? found().matches.length + " of " + found().total : found().total})
          </div>
          <For each={found().matches}>{(m) => <LineRow match={m} />}</For>
        </Show>
      </div>
    </div>
  );
}
