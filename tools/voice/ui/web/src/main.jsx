// The voice UI (plan/261024-1212): a sidebar of groups, and either one bank
// of lines or the review queue.
import { render } from "solid-js/web";
import { Match, Switch } from "solid-js";
import { Sidebar } from "./Sidebar.jsx";
import { Bank } from "./Bank.jsx";
import { Review } from "./Review.jsx";
import { Toasts, toast } from "./controls.jsx";
import { applyHash, loadGroups, loadStatus, opener, view } from "./state.js";
import { bankKey, loadBank, modal } from "./bank.js";
import { openReview, reviewKey } from "./review.js";
import { errText } from "./api.js";
import "./base.css";

opener.group = (key) => { loadBank(key); };
opener.review = () => { openReview(); };

function App() {
  return (
    <div class="app">
      <Sidebar />
      <div class="app-main">
        <Switch fallback={<div class="app-empty">Loading groups...</div>}>
          <Match when={view() === "bank"}><Bank /></Match>
          <Match when={view() === "review"}><Review /></Match>
        </Switch>
      </div>
      <Toasts />
    </div>
  );
}

render(() => <App />, document.getElementById("root"));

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

window.addEventListener("hashchange", () => {
  try { applyHash(); } catch (e) { toast(errText(e)); }
});

await loadStatus();
await loadGroups();
applyHash();
