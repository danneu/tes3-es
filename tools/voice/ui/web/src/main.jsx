// The voice UI (plan/261024-1212): a sidebar of groups, and either one bank
// of lines or the review queue.
import { render } from "solid-js/web";
import { Match, Switch } from "solid-js";
import { Sidebar } from "./Sidebar.jsx";
import { Toasts } from "./controls.jsx";
import { applyHash, groupByKey, loadGroups, loadStatus, selected, view } from "./state.js";
import { errText } from "./api.js";
import { toast } from "./controls.jsx";
import "./base.css";

function App() {
  return (
    <div class="app">
      <Sidebar />
      <div class="app-main">
        <Switch fallback={<div class="app-empty">Loading groups...</div>}>
          <Match when={view() === "bank"}>
            <div class="app-empty">{(groupByKey(selected()) || {}).label || selected()}</div>
          </Match>
          <Match when={view() === "review"}>
            <div class="app-empty">Review</div>
          </Match>
        </Switch>
      </div>
      <Toasts />
    </div>
  );
}

render(() => <App />, document.getElementById("root"));

window.addEventListener("hashchange", () => {
  try { applyHash(); } catch (e) { toast(errText(e)); }
});

await loadStatus();
await loadGroups();
applyHash();
