// The character list (plan/261109-1221/D9): every character with its voice,
// who lends or borrows it, and its lines' progress, and a box to add one.
import { createSignal, For, onMount, Show } from "solid-js";
import { A, useNavigate } from "@solidjs/router";
import { api, errText } from "./api.js";
import { toast } from "./controls.jsx";
import { characterById, characterHref, setCharacters } from "./state.js";
import "./characters.css";

const num = (n) => (n || 0).toLocaleString("en-US");

/* One character's link, or its id when it is gone. */
function CharacterLink(props) {
  const c = () => characterById(props.id);
  return <Show when={c()} fallback={"character " + props.id}><A href={characterHref(c())}>{c().name}</A></Show>;
}

/* Where a character's voice comes from: its own, a lender's, or none. */
function Voice(props) {
  const c = () => props.character;
  return (
    <Show when={!c().voice_from} fallback={<>from <CharacterLink id={Number(c().voice_from)} /></>}>
      <Show when={c().voice_id} fallback={<span class="chars-none">no voice</span>}>
        {c().voice_name || c().voice_id}
      </Show>
    </Show>
  );
}

export function Characters() {
  const navigate = useNavigate();
  /* GET /api/characters?counts=1: the list with each one's line counts,
     which the sidebar's list leaves out to stay fast */
  const [listed, setListed] = createSignal(null);
  const [name, setName] = createSignal("");
  const [adding, setAdding] = createSignal(false);
  const load = async () => {
    try {
      const all = (await api("GET", "/api/characters?counts=1")) || [];
      setListed(all);
      setCharacters(all);
    } catch (e) {
      toast("could not load characters: " + errText(e));
    }
  };
  onMount(load);
  const add = async () => {
    if (adding() || !name().trim()) return;
    setAdding(true);
    try {
      const r = await api("POST", "/api/characters", { name: name().trim() });
      setCharacters(r.characters);
      setName("");
      navigate(characterHref(characterById(r.character)));
    } catch (e) {
      toast(errText(e));
    } finally {
      setAdding(false);
    }
  };
  const toReview = (n) => (n.clips_to_review || 0) + (n.marks_to_review || 0) + (n.takes_to_review || 0);
  return (
    <div class="chars">
      <h1>Characters</h1>
      <div class="chars-add">
        <input type="text" placeholder="New character's name" value={name()}
               onInput={(ev) => setName(ev.currentTarget.value)}
               onKeyDown={(ev) => { if (ev.key === "Enter") add(); }} />
        <button class="btn-primary" disabled={adding() || !name().trim()} onClick={add}>Add character</button>
      </div>
      <Show when={listed()} fallback={<div class="chars-none">Loading characters...</div>}>
        <table class="chars-table">
          <thead>
            <tr>
              <th>Character</th>
              <th>Voice</th>
              <th title="Lines that speak as the character, across groups, videos and layers">Lines</th>
              <th title="Lines with a clip of their current text, out of the lines not marked no speech">Voiced</th>
              <th title="Clips, marks and takes waiting in the review queue">To review</th>
              <th>Borrowed by</th>
            </tr>
          </thead>
          <tbody>
            <For each={listed()}>
              {(c) => (
                <tr>
                  <td><A href={characterHref(c)}>{c.name}</A> <span class="chars-id">{c.id}</span></td>
                  <td><Voice character={c} /></td>
                  <td class="chars-n">{num(c.counts.files)}</td>
                  <td class="chars-n">{num(c.counts.approved) + " / " + num(c.counts.to_voice)}</td>
                  <td class="chars-n">{toReview(c.counts) ? num(toReview(c.counts)) : ""}</td>
                  <td>
                    <For each={c.borrowers || []}>
                      {(id, i) => <>{i() ? ", " : ""}<CharacterLink id={id} /></>}
                    </For>
                  </td>
                </tr>
              )}
            </For>
          </tbody>
        </table>
      </Show>
    </div>
  );
}
