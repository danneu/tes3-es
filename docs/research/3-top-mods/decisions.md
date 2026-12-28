# Decisions

### D1 -- which mods, in what order

- Status: the first three places selected by the owner (reordered
  2026-11-26); places 4 to 12 are a recommendation awaiting the owner's
  review and the Reddit pass (T6).
- Evidence used: F3, F7.
- Candidate solutions:
  - A. Rank by all-time Nexus Mods endorsements alone.
  - B. Rank by what the curated OpenMW lists install (MOMW).
  - C. Rank by reach per unit of text: endorsements and downloads, list
    membership, how small the text is, and whether the mod sits under
    other mods as a requirement.
- Tradeoffs and correctness risks: A puts old mods first that few install
  now (Morrowind Comes Alive). B leaves Rebirth out altogether (F3). C
  needs a text count per mod, which only Rebirth has so far (F7), so the
  order below rests on kind and on other projects' counts (F1).
- Recommendation: C, in tiers. The numbers are the Nexus Mods rank by
  endorsements (F3).
  1. Morrowind Rebirth (14), with its bundled patch plugin and its
     Firemoth plugin (F7).
  2. Tamriel_Data (10): mostly names, and a requirement of the three
     province mods and of many list mods.
  3. Tamriel Rebuilt (6): the widest reach and by far the largest text.
  4. Unofficial Morrowind Official Plugins Patched (36): small, in I Heart
     Vanilla, and it changes the official plugins we already ship.
  5. OAAB_Data (35): names only, and a requirement of many list mods.
  6. Graphic Herbalism - MWSE and OpenMW Edition (23): little text, in I
     Heart Vanilla.
  7. The small mods of I Heart Vanilla and its Director's Cut that have
     text: Jammings Off, AFFresh, the Tamriel Rebuilt Introduction Quest,
     Wilhelm of the Aedra.
  8. Beautiful Cities of Morrowind (91) and Cutting Room Floor.
  9. Project Cyrodiil (48) and Skyrim Home Of The Nords (38).
  10. Solstheim - Tomb of the Snow Prince (109).
  11. The Lua mods of the MOMW lists, as one group, once T2 shows what a
      Lua layer ships (D2).
  12. Quest and faction mods by endorsements: Rise of House Telvanni (82),
      The Doors of Oblivion, Imperial Legion Expansion.
  - Left out: Morrowind Comes Alive (13; no file since 2015, in no list)
    and Welcome to the Arena (76; in no list). Reopen if T6 shows players
    still use them.
- Direction review: the owner put Morrowind Rebirth first on 2026-11-13
  and asked for the rest as a provisional list.
  On 2026-11-26 the owner moved Tamriel Rebuilt to first place.
- Selected direction: Tamriel Rebuilt first, with Tamriel_Data, its
  master; then Morrowind Rebirth (owner, 2026-11-26). This supersedes the
  owner's order of 2026-11-13, which put Rebirth first. The owner also
  ruled that Tamriel Rebuilt and Tamriel_Data need no permission check
  before work starts. Places 4 to 12 are provisional until the Reddit
  pass (T6).
- Decision and rationale: reach decides the first three places. Rebirth
  and the lists' mods serve two groups of players who do not mix (F3, F7),
  so Tamriel Rebuilt's place does not depend on Rebirth's.

### D5 -- what the first Rebirth layer covers

- Status: selected by the owner on 2026-11-13; the plan is not written.
- Evidence used: F7, F9.
- Candidate solutions: the main plugin alone; the main plugin and its
  add-ons; those and the bundled patch plugin.
- Selected direction: the main plugin, the add-ons and the patch plugin,
  that is everything a player who follows Rebirth's readme loads. The
  owner's conditions: first read what each extra file is for and what it
  means for compatibility with our other layers; translate nothing
  blindly; write a plan before any layer work.
- Behavioral verification: set by the plan.


### D6 -- Rebirth's bundled patch plugin gets a layer of its own

- Status: selected by the owner on 2026-11-13.
- Evidence used: F10.
- Candidate solutions: a layer of its own that reuses core's and our
  Patch for Purists layer's Spanish wherever the English is identical;
  the same, a release later than the main plugin; a sample of its texts
  before deciding.
- Selected direction: a layer of its own, with reuse. The texts found
  nowhere in our tree are translated and reviewed, not copied from
  anywhere.
- Tradeoffs and correctness risks: the plugin is the 2014 Morrowind Patch
  Project, edited, so some of its changes may contradict a ruling made on
  Patch for Purists (DEC-0477). The plan says how such a line is judged.

### D7 -- the Spanish layer serves the main plugin alone

- Status: selected by the owner on 2026-12-22. It replaces the direction
  of 2026-11-13, one layer for the main plugin and its alternate.
- Evidence used: F10, plan/261113-1846/E2.
- Selected direction: `rebirth` pins and supports the main plugin. A
  player of the file in `Alternate Version` who loads our plugin gets the
  main plugin's values on the records it writes.
- Rejected: one layer for both. Six records carry both Spanish text and a
  value the two files disagree on, and a record ships whole, so it needs a
  second plugin and a check of the variants for a file few players take.

### D8 -- one Spanish plugin per add-on that has text

- Status: selected by the owner on 2026-11-13.
- Evidence used: F10.
- Selected direction: Mercenaries, Tools, Races and Birthsigns each get a
  Spanish plugin that loads only beside its English add-on, shipped
  switched off as an `in_parent` layer is (TOOL-0620). Game Settings has
  no text and gets none. Skills has none either, but core's Skill records
  would undo it, so it has one (`rebirth-skills`; owner, 2026-12-28).
- Rejected: folding the add-ons' text into the main layer, which would
  make each add-on a master of it.

### D9 -- our other layers get Rebirth variants, held by a check

- Status: selected by the owner on 2026-11-13.
- Evidence used: F7, F10.
- Selected direction: a Firemoth variant built for Rebirth's Firemoth
  plugin; the notes tell a Rebirth player not to load our Patch for
  Purists layer; a check fails when the notes or the paste block pair
  files that do not belong together.
- Rejected: notes alone.
