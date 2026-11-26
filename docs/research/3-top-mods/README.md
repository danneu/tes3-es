# Spanish for the top N mods

Research started: 2026-11-13.

- `findings.md` -- the append-only evidence chain.
- `decisions.md` -- the auditable decision log.
- `roadmap.md` -- the provisional order of implementation slices.

## Purpose

The owner wants the release to carry Spanish for the top N Morrowind mods,
not only the base game and the few mod layers it has now. This doc owns
what that takes: how the mods are ranked, what each kind of mod needs from
a layer, and how a player with many mod layers switches them on.

Boundary: this doc decides no wording and translates nothing. A mod that
is picked gets a layer and a plan of its own. The rule that a player keeps
the English mod and our plugin loads on top of it (DEC-0612) stands unless
a finding here shows it cannot hold for some kind of mod.

## Investigation rules

- Another translation's practice is evidence, not a reason. A finding that
  says "project X does it this way" also says why that reason holds here,
  or that it does not.
- A claim about another project cites the file or page read and the date.
  Say what was not opened.
- A claim about our own tree names the command or file that showed it.
- Rank mods from a source a fresh agent can read again: a Nexus Mods
  listing with its sort and date, or a named mod list with its version.
- Count a mod's text from its own files, not from another project's count.

## Trigger and current evidence

On 2026-11-13 the owner asked for a look at other big OpenMW translations
that use `.cel` files as we do, and then what to take from them given the
goal of translating the top N mods. F1 records the survey; F2 records what
our tree already does. In short:

- Only the Korean project uses `.cel` our way, and our `cell-names` gate
  already makes its clash checks (F1, F2).
- The lessons that are new to us are about scale: Lua mods keep their text
  in l10n YAML files, the province mods are each as large as the base game,
  and a paste block grows with every layer (F1).

## Current hypotheses

### H1 -- most of the top N are Lua mods whose text is all l10n YAML

Support: the Nexus results of F1 list mostly Lua mods among recent popular
OpenMW mods, and the Polish Dynamic Actors translation is one YAML file.
Competing: a ranking by all-time endorsements favors old plugin and asset
mods, most of which have no text at all. Confirmed or rejected by the
ranked, sorted list of T1.

### H2 -- an `es.yaml` in our own folder is enough to translate a Lua mod

That is: the player keeps the English mod, and a later data folder that
holds only `l10n/<context>/es.yaml` makes the mod show Spanish, with no
copy of the mod's scripts. Support: core already ships l10n files this way
for the engine's own contexts (DEC-0147). Competing: a mod may build text
in Lua outside its l10n context, or ship no `en.yaml` to check against.
Confirmed or rejected by the experiment of T2.

### H3 -- shared parts of place names drift between core and a large mod

Support: no check compares the part after the comma across tables (F2),
and the Korean project needed a table of repeated parts for its mod cells
(F1). Competing: the mods that matter may reuse few of core's parts.
Confirmed or rejected by the count of T3.

### H4 -- hand-edited load order stops working at N layers

Support: each `in_parent` layer adds a commented `content=` line for the
player to uncomment (TOOL-0620), and STATUS already carries a note telling
launcher users to drag files. The Ukrainian project ships an installer for
this and still lists the launcher resetting its lines as its first known
problem (F1). Competing: launcher-first install (TOOL-0638) may already be
enough once the layers sort correctly on their own. Confirmed or rejected
by T4.

### H5 -- each province mod is a pass the size of the base game

Support: the Korean project's field counts for Tamriel Data, Project
Cyrodiil and Skyrim: Home of the Nords (F1). Those are another project's
counts. Confirmed or rejected by our own count in T1.

### H6 -- a mod with no layer of ours splits the topics it writes to

Our plugins rename topics (DEC-0004), so an English mod's line under a
master's topic id lands in an English topic beside our Spanish one: the
player would see both in the list, and Spanish text would link only ours.
Support: F12; research 2 found the same shape for cloned cells (`2/F10`).
Competing: OpenMW may fold the mod's lines some other way, or the cases
may be rare among the mods of D1. Confirmed or rejected by T9.

## Task ledger

### Phase 1 -- establish evidence

- ACTIVE T1: Build the candidate list two ways: the Nexus Mods Morrowind
  listing by endorsements and by recent downloads, and one curated mod
  list. For each of the top entries record its kind (Lua with l10n, Lua
  without, plugin with text, province, no text), its amount of text counted
  from its files, and how often it released in the last year. Result in F3.
  Tests H1 and H5. Ran 2026-11-13: the first 160 by endorsements and three
  MOMW lists are in F3, and D1 holds a provisional order. Next: the kind
  and text count of each mod D1 ranks in its first six places, from its
  files.
- TODO T6: Read the Reddit threads where players recommend mods
  (r/Morrowind, r/tes3mods, the last year), and note which mods of D1 they
  name, which they add, and how often Rebirth comes up against the MOMW
  lists. Result in F8. Revises D1. Blocked for an agent on 2026-11-13:
  `curl` gets a 403, the search tool refuses the domain, and the Chrome
  extension, once connected, answers "This site is not allowed due to
  safety restrictions". It needs the owner to paste the threads' text.
- ACTIVE T7 (the counts are in F9, run 2026-11-13; left: the errata
  check, the renamed cells, and the plugins F9 did not count): Measure Rebirth against the masters and core: how many of its
  records are new, how many restate a master's record with other text, and
  how many cells and topics it adds or renames. Check whether core's
  errata apply over
  `Morrowind Patch Project v1.6.6 [For Rebirth].esm`. Result in F9. Sizes
  roadmap A1.
- TODO T2: Take one popular Lua mod with an `en.yaml`. Put a marked
  `es.yaml` for its context in a folder of its own, load it after the mod
  under `just play`, and record which of the mod's texts show the mark and
  which stay English. Result in F4. Tests H2.
- TODO T3: For one province mod, list its cell names, split each at its
  first comma, and count the parts that core's `cell-names.tsv` also has.
  Result in F5. Tests H3.
- TODO T4: Write out the paste block and the launcher steps a player would
  follow with ten mod layers under today's rules, and count the manual
  steps. Read how the Ukrainian installer finds OpenMW and edits
  `openmw.cfg` (`installer/` in its repository). Result in F6. Tests H4.
- TODO T5: Close the gaps F1 names: open the Tamriel Rebuilt RU archive
  and confirm its `.cel` files; read the Korean project's
  `translations/openmw_kr_replacement.py` for a check our gates lack; read
  the Runtime Localization Fork's wiki for its file format and whether it
  is offered upstream.
- DONE T8 (F10, 2026-11-13; the Project Cyrodiil, Skyrim, Uvirith and
  Julan replacement plugins were not dumped): Read each extra Rebirth file before any plan (D5): the six
  add-ons, the alternate main plugin, the bundled patch plugin and the
  "[For Rebirth]" replacement plugins. For each: what it is for, its
  masters, its records sorted as in F9, and what it means for our Patch
  for Purists, Firemoth and errata layers. Result in F10. Feeds roadmap
  A1.
- DONE T9 (F13, 2026-11-13, by replaying the merge, not in the game, and
  for Rebirth only; H6 holds): Load core with one English mod that adds a line under a
  master's topic and has no layer of ours (Rebirth's main plugin serves),
  under `just play`, and record what the topic list and the links show.
  Count, for Rebirth and for each mod D1 ranks next, the lines written
  under a master's topic id and the `AddTopic` calls and filters that name
  one. Result in F13. Tests H6.
- DONE T10 (F16, 2026-11-26, from `references/mods/`; topic loss by
  replaying the merge, not in the game): Size Tamriel_Data 12 and Tamriel Rebuilt 26.08 from their
  files, as F9 does for Rebirth: records by type, words of text, records
  new against those restating a master, and, as T9 asks, the lines under
  a master's topic id and the `AddTopic` calls and filters that name one.
  Also list both mods' l10n YAML files. The English files sit in
  `references/mods/tamriel-data/` and `references/mods/tamriel-rebuilt/`
  (since F17; F16 ran on 26.11.01, now `tamriel-rebuilt@26.11.01/`)
  (core and its two add-ons), git-ignored. Result in F16. Feeds roadmap B1.
- RESEARCH D10: whether topics keep their English ids as cells do, the
  Spanish title coming from a sidecar row. Gate: F13 shows H6 holds, and
  the topic-list title has an answer in stock OpenMW or upstream (F12).
  F14 sizes the engine row: small, proven in a fork, not asked upstream
  yet. Recommendation: keep Spanish ids, open an upstream issue, and pivot
  only when a stock OpenMW release carries the row. A fork of ours is not
  recommended (F14). Waits on the owner. Tamriel Rebuilt does not wait
  on it: the owner chose Spanish topic ids for TR (plan/261126-1044 Q6,
  2026-11-26).
- RESEARCH D1: how "top N" is ranked and what N is. The owner put
  Tamriel Rebuilt first, with Tamriel_Data, then Morrowind Rebirth
  (2026-11-26, reordering 2026-11-13). Gate for places 4 to 12: the owner reviews them with the
  Reddit pass (T6) in hand.
- RESEARCH D2: what a layer for a Lua mod ships, and when the file goes to
  the mod's author instead. Gate: F4 shows H2 holds or names what breaks.
- RESEARCH D3: whether a check holds shared place-name parts together.
  Gate: F5 shows enough shared parts to matter.
- RESEARCH D4: whether the release gains a tool that writes the player's
  load order. Gate: F6.

## Rejected

Each was weighed on 2026-11-13 against F1 and F2.

### Replacing the mod's ESM with a translated file of the same name

The Korean project ships its mod translations this way. It hands out the
mod's own content and breaks DEC-0612, and our overlay plugin already
shows Spanish without it. Reopen if a kind of mod turns up whose text an
overlay cannot reach.

### UTF-8 sidecar files and a `.jrn` file

Both need the Korean project's engine patches. Spanish fits the encoding
stock OpenMW reads. Reopen if OpenMW takes either upstream.

### Patching the player's own files at install time

The Ukrainian installer does this, so it works on any version of a mod.
It must run again after every mod update, and our store already marks a
string stale when its English moves on a re-pin (F2). Reopen if T1 shows
the picked mods release faster than we can re-pin.

### Building on the Runtime Localization Fork

It swaps shown text at run time and overrides no record, so no mod logic
can drift. It needs a custom engine, and this release targets stock
OpenMW. Reopen if the fork's sidecar format lands upstream (T5).

### Deferring to, or building on, the Spanish Rebirth on Nexus Mods

`Morrowind_Rebirth_ES` (F3) already covers Rebirth 7.2. The owner ruled on
2026-11-13 that ours goes ahead regardless: it runs through our own
pipeline and is vetted by us, and another Spanish translation is
informative only (AGENTS.md). Nobody needs to open that mod before A1.
Reopen only if its author asks to work together.

## Open questions and caveats

- F1 comes from web searches and three GitHub repositories read on one
  day. No archive was downloaded and no other project's build was run.
- Which locale name a Lua mod's Spanish file takes when our core files and
  the player's `preferred locales` setting are both in play is not known;
  T2 records it.
- A mod's license may forbid shipping a translated copy of its text even
  as an overlay. T1 records each candidate's permissions line. The owner
  ruled that Tamriel Rebuilt and Tamriel_Data need no such check (D1,
  2026-11-26).

## Outcome

Investigation in progress.
