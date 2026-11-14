# Decisions

### D1 -- which mods, in what order

- Status: first place selected by the owner; the rest is a recommendation
  awaiting the owner's review and the Reddit pass (T6).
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
- Selected direction: Morrowind Rebirth first, then Tamriel_Data and
  Tamriel Rebuilt (owner, 2026-11-13, over the recommendation to put the
  small mods before Tamriel Rebuilt). Places 4 to 12 are provisional
  until the Reddit pass (T6).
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

