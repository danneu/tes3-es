# TODO

Tooling to build for later layers such as Tamriel Rebuilt, in order. Each open item
names the pain point it removes.

- [ ] **Topic graph enforced by the batch checker.** Ids, the speakers who
      answer each topic, prefix relations, deleted topics. Turns the speaker
      test (DEC-0067(1), DEC-0076), the prefix-id rule (DEC-0075) and
      dead-topic links into hard failures with a reason. Needed before TR,
      whose topics overlap Morrowind's ids; it can wait until TR's topic
      list is in hand. Status: partly. For a spoken line, `batch-apply`
      refuses a batch whose links disagree with `layers/core/links.tsv`,
      judged by the engine model `linkmap check` uses (TOOL-0325), and a
      mod layer's run checks every spoken line of its game against the
      English game with the mod (TOOL-0652). What TR needs beyond that is
      not assessed.
- [ ] **Ship all the errata ourselves, without Patch for Purists.**
      Removes the bundle's dependency on PfP: we may not redistribute its
      meshes and textures, so a `tes3-es-completo` player must download
      the English PfP, and our fixes reach players only on top of PfP's
      records (DEC-0534). The idea: an `errata.tsv` that covers every
      PfP fix we want, built into an errata plugin on core alone, with
      patch-for-purists-es dropped from the bundle. PfP's dialogue leads are already judged
      and logged (`layers/core/tables/pfp-leads.tsv`). Open:
      - PfP's fixes the log cannot express yet: scripts, cells, and
        objects beyond `tools/build/errata.py#TYPES`;
      - its asset fixes, which need our own art or permissive sources;
      - crediting PfP for the fixes we take from its leads;
      - whether it replaces the PfP layer or becomes a second bundle.
      Not before the bundle (plan C6) ships.
- [ ] **One source for the player-facing page text.** The Nexus page
      (`layers/core/nexus/description.bbcode`), `README.md` and
      `LEEME.txt` repeat the same features, requirements, install steps,
      credits and licence, and each change is copied by hand: dropping
      the upstream credit (DEC-0469) touched README and both LEEMEs, and
      the Nexus page must follow. The Nexus page and LEEME are Spanish
      and README is English, so the idea is one structured Spanish source
      that renders the Nexus BBCode and LEEME's sections, plus a check that
      fails when README's English sections drift from it (or an English
      twin of each section in the same source). Open: how much of README
      is developer text that stays its own; whether LEEME's plain-text
      layout can come from the same source as BBCode.

## To reconsider

Ideas the owner wants to think about later. None is decided.

- [ ] **Coined compounds for the -bloom and storm families** (owner,
      2026-11-12). The English names get their flair from compounds:
      Shockbloom, Poisonbloom, Frostbloom, Firestorm. Core renders the
      spells plainly ("Brote eléctrico", "Brote venenoso", "Brote de
      hielo", "Tormenta de fuego", DEC-0152), and the AreaEffectArrows
      names follow them ("Flecha horrenda de brote eléctrico"), so each
      arrow names the spell it bursts into. The idea: one-word verb plus
      noun compounds, as core's "Túnica tragafuegos" already is. Sketches,
      not researched: "siembrarrayos", "siembraveneno", "siembrahielo",
      "lluevefuego" ("Flecha horrenda siembrarrayos"). To keep the link
      between an arrow and its spell, the spells, their rings and the
      arrows of `layers/areaeffectarrows/` would change together, which
      reopens DEC-0152 and touches core records. Read the family whole
      first (`just term`, GUIDELINES "Context before interpretation").

## Owner

Owner and other blocked items live in STATUS.md#open-owner-calls.

Not planned: an Obsidian-style wiki (the knowledge is structured and
should be queryable by scripts; generate a browsable view from the store
if wanted), and merging the ESP sources into one layout.
