# Voice UI on SolidJS

Status: approved by the owner on 2026-10-24 ("execute the plan"); D2
moved to Vite and JSX the same day on the owner's offer.

## Problem

`tools/voice/ui/ui.html` is about 2,700 lines of hand-built DOM, and the
owner reports it getting buggier as it grows. The bugs fall into classes
that the structure invites:

- Derived state is refreshed by hand. Counts, the generate estimate, the
  bulk-mark counts, the sidebar bars and single rows each have their own
  refresh call, and every action must remember to call the right ones.
  A missed call leaves a stale view, as with Promote showing on a take
  already promoted.
- Two copies of one thing drift apart. The bank view's candidate chips
  and the review card's are separate code with different rules.
- Shortcuts act by finding buttons through their text or position: `e`
  looks for "EN" and `g` reads the row's last line. Rewording a button
  breaks a key without anyone noticing.
- CSS classes collide. The phantom yellow on every bar came from the bar
  segment sharing the class name of the Review panel.

## Decision

- D1. Port the page to SolidJS. Rows, chips, counts and bars become
  views of one reactive store of what the server sent, so an action
  updates the store and every view of that data follows.
- D2. Solid in JSX, built by Vite (the owner offered it, 2026-10-24).
  Solid's JSX compiler wraps every dynamic expression in the tracking
  function itself, so a view cannot silently render a value once and go
  stale. The project lives in `tools/voice/ui/web/`, its versions pinned
  by `pnpm-lock.yaml`; the build lands in its git-ignored `dist/`.
  `just voice-ui` builds before it starts the server, and the dev shell
  carries node and pnpm. Nothing loads from a CDN, so the UI works
  offline.
- D3. The server API is unchanged. The server's only change is a static
  route for the built UI.
- D4. Shortcuts call the same actions the buttons call, never the DOM.
- D5. One candidate component serves both the bank view and the review
  card. Class names are scoped per component, so a view's styles cannot
  reach another's elements.
- D6. Keep the behavior and the look. This is a port, not a redesign;
  improvements found along the way go to Follow Up.
- D7. Build the new UI beside the old one. It is served at `/next` while
  `/` keeps `ui.html`, and `/` switches only once the owner has checked
  parity. The owner reviews clips in this UI daily, so they always have
  a working page.

## Invariants

- I1. Every URL the current UI understands opens the same view:
  `#/`, `#/review`, and `#/g/<key>` with its filter query.
- I2. Every feature and shortcut of the current UI exists, as the parity
  list in PO2 names them.
- I3. After any action, every view of the changed data shows the new
  state without a reload: the row and its chips, the counts and
  estimates, the sidebar bar, and the review count.
- I4. The server's static route serves only files inside the built UI
  folder, with the right content type, and refuses any path outside it.
- I5. A bank of d/m's size (795 rows) opens as fast as it does now:
  rows render in chunks as the owner scrolls.

## Proof obligations

The owner wants no UI tests. The JS is verified by hand in Chrome on
`127.0.0.1`, and only the server change gets a Python test.

- PO1. A test shows the static route serving a module with a JavaScript
  content type and refusing paths that leave the UI folder (I4).
- PO2. A parity walk-through in Chrome before `/` switches (I1, I2, I3):
  - sidebar, its filter and bars
  - the hash and filter round trip, including reload and back
  - the voice panel: picker keyboard, sliders, tones, note, save
  - the generate-missing job, its progress and cancel
  - the two bulk no-speech buttons
  - the voice sample bar and the clone dialog
  - every row action: play, Remove, Generate, No speech, Unmark, tone,
    direction, "Audio still matches", selection
  - candidate chips: play, Delete, Promote, "Delete all but promoted"
  - every bank and review shortcut
  - the review clip card and mark card: Approve, Retake, No speech,
    Later, Use, Delete, Voice it, spoken text
  - shared audio with its progress fill, toasts, and the two-click
    confirm
  Paid actions (Generate, Retake, Voice it, Create voice, Generate
  missing) are run once each, only with the owner's okay.
- PO3. First paint of d/m measured on `/` and `/next` before the switch
  (I5).

## Non-goals / Accepted risks / Rejected ideas

- OOS1. The load-time fixes (status loaded separately, parallel
  requests, warming Spanish durations). They change the server, and
  mixing them in would make parity impossible to judge. A follow-up.
- OOS2. UI tests; the owner declined them. Node is in the dev shell for
  the build only.
- AR1. A value read in a component body outside JSX or a memo is read
  once. Accepted: the compiler covers everything inside JSX, and the
  PO2 walk-through checks I3 per action.
- RI1. No build step, with `solid-js/html` tagged templates and a
  vendored Solid. Every dynamic value needs a hand-written function
  wrapper or it goes stale silently, and the template runtime calls any
  zero-argument function passed to a component as a getter, so a
  callback prop like `onPick=${() => use(take)}` would run at render.
  Both are the stale-view class of bug this port exists to remove.
- RI2. Preact with htm, or Lit. Equally build-free, but the owner chose
  Solid, and Solid's fine-grained updates suit long lists of rows.

## Implementation discretion

- How the UI splits into modules and where the store's mutations live.
- How the chunked row rendering is done, within I5.

## Commit progress

- [x] C1. feat(voice-ui): serve a Solid shell at /next with the sidebar and router
- [x] C2. feat(voice-ui): port the bank view to Solid
- [x] C3. feat(voice-ui): port review mode to Solid
- [ ] C4. feat(voice-ui): switch / to the Solid UI and delete ui.html
  - Waits on the owner's parity walk-through (PO2) and the first-paint numbers (PO3).

## Implementation notes

- The review card's takes come from the bank view's take component
  (D5), so they now carry the bank's yellow outline for a take made with
  another voice than the line's tone uses.
- When a generate-missing job ends, the filters run again and the cursor
  resets; the old page patched up to 24 changed rows in place and kept
  the cursor.
- The shown rows are recomputed when the filters change and after bulk
  actions, not when one line changes, so a row an action takes out of the
  filter stays until then, as before.
- In review, `e`, `s` and the card's autoplay restart a sound; a play
  button toggles it, as in the bank view.
- PO3, measured 2026-10-24 on the owner's machine: switching from d/f to
  d/m in the sidebar, from the `responseEnd` of `/api/groups/d%2Fm` to
  two frames after the first d/m row. Old page 47 to 59 ms (3 runs); the
  first port 102 to 173 ms, because every loop over the bank read all 795
  lines through the store, wrapping each in a proxy and tracking each
  field. With those loops on the plain lines (`bank.js#rawFiles`), 63 to
  108 ms (6 runs), of which the 50 rows take about 25 ms. The machine was
  noisy (single runs of 1 to 2.6 s), so the rest of the gap was not
  chased; the owner accepted the port at this speed.
