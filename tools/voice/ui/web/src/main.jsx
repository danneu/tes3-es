// The voice UI (plan/261024-1212): a sidebar of groups, and one bank of
// lines (a group's or a character's), the review queue or the character
// list, each behind its own route.
import { render } from "solid-js/web";
import { createEffect, createMemo, on, onMount, Show } from "solid-js";
import {
  HashRouter, Navigate, Route, useLocation, useNavigate, useParams, useSearchParams,
} from "@solidjs/router";
import { Sidebar } from "./Sidebar.jsx";
import { Bank } from "./Bank.jsx";
import { Review } from "./Review.jsx";
import { Characters } from "./Characters.jsx";
import { Toasts } from "./controls.jsx";
import {
  app, characterBank, characterById, characterHref, filtersFrom, groupByKey, groupHref, loadGroups,
  loadStatus, setFilters, setSelected, setView, view,
} from "./state.js";
import { bankKey, loadBank, modal } from "./bank.js";
import { openReview, reviewKey } from "./review.js";
import { checkRebuilds, followRebuilds } from "./rebuild.js";
import "./base.css";

/* The routes render once the groups are in, since every route needs them. */
function Layout(props) {
  return (
    <div class="app">
      <Sidebar />
      <div class="app-main">
        <Show when={app.groups.length} fallback={<div class="app-empty">Loading groups...</div>}>
          {props.children}
        </Show>
      </div>
      <Toasts />
    </div>
  );
}

/* An empty or unknown route opens the first group. */
function FirstGroup() {
  return <Navigate href={groupHref(app.groups[0].key)} />;
}

function decodeKey(raw) {
  try { return decodeURIComponent(raw); } catch { return null; }
}

/* #/g/<key>: the bank of the group the key names, with the URL's filters.
   A bank loads when its key changes, not when only the filters do. */
function BankRoute() {
  const params = useParams();
  const [search] = useSearchParams();
  const key = createMemo(() => decodeKey(params.key));
  const known = createMemo(() => !!groupByKey(key()));
  createEffect(() => setFilters(filtersFrom(search)));
  createEffect(on([key, known], ([k, ok]) => {
    if (!ok) return;
    setView("bank");
    setSelected(k);
    loadBank(k);
  }));
  return <Show when={known()} fallback={<FirstGroup />}><Bank /></Show>;
}

/* #/characters/<id>-<slug>: the bank of every line that speaks as the
   character, with the URL's filters. A link with a stale or missing slug
   goes to the current one (plan/261109-1221/D2); an unknown id goes to the
   list. The bank loads when the id changes, not on a rename, which only
   rewrites the URL. */
function CharacterRoute() {
  const params = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const [search] = useSearchParams();
  const id = createMemo(() => {
    const m = /^(\d+)/.exec(params.ref || "");
    return m ? Number(m[1]) : null;
  });
  const character = createMemo(() => (id() === null ? null : characterById(id())));
  createEffect(() => setFilters(filtersFrom(search)));
  createEffect(() => {
    const c = character();
    if (c && params.ref !== c.id + "-" + c.slug) {
      navigate(characterHref(c) + location.search, { replace: true });
    }
  });
  createEffect(on(() => (character() ? id() : null), (cid) => {
    if (cid === null) return;
    const key = characterBank(cid);
    setView("bank");
    setSelected(key);
    loadBank(key);
  }));
  return (
    <Show when={app.charactersLoaded} fallback={<div class="app-empty">Loading characters...</div>}>
      <Show when={character()} fallback={<Navigate href="/characters" />}><Bank /></Show>
    </Show>
  );
}

function CharactersRoute() {
  onMount(() => {
    setView("characters");
    setSelected(null);
  });
  return <Characters />;
}

function ReviewRoute() {
  onMount(() => {
    setView("review");
    setSelected(null);
    openReview();
  });
  return <Review />;
}

render(() => (
  <HashRouter root={Layout}>
    <Route path="/review" component={ReviewRoute} />
    <Route path="/characters" component={CharactersRoute} />
    <Route path="/characters/:ref" component={CharacterRoute} />
    <Route path="/g/:key" component={BankRoute} />
    <Route path="*" component={FirstGroup} />
  </HashRouter>
), document.getElementById("root"));

function isTyping(t) {
  const tag = String((t && t.tagName) || "").toLowerCase();
  return tag === "input" || tag === "textarea" || tag === "select" || !!(t && t.isContentEditable);
}

document.addEventListener("keydown", (ev) => {
  if (modal()) return; /* the dialog handles its own keys */
  if (isTyping(ev.target)) return;
  if (ev.metaKey || ev.ctrlKey || ev.altKey) return;
  if (view() === "review") reviewKey(ev);
  else if (view() === "bank") bankKey(ev);
});

await loadStatus();
/* which mod layers are read-only, before any route shows a line */
await checkRebuilds();
await loadGroups();
followRebuilds(); // a page opened while a rebuild runs follows it
