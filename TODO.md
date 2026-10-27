# TODO

Tooling to build for later layers such as Tamriel Rebuilt, in order. Each open item
names the pain point it removes.

- [x] **Structured term store with scopes.** Done: `layers/core/terms/`,
      `just term` (TOOL-0080).
- [x] **Explicit matching rules in the glossary checker.** Done: a term's
      `matching.excluded_english` and `matching.names_only` (TOOL-0080).
- [x] **One-command run loop.** Done as a thin loop over the existing
      pieces: `just run` (TOOL-0345). It does not own the workflow launch
      (the session's Workflow tool) or the sweeps (judgment, different every
      run).
- [ ] **Topic graph enforced by the batch checker.** Ids, the speakers who
      answer each topic, prefix relations, deleted topics. Turns the speaker
      test (DEC-0067(1), DEC-0076), the prefix-id rule (DEC-0075) and
      dead-topic links into hard failures with a reason. Needed before TR,
      whose topics overlap Morrowind's ids; it can wait until TR's topic
      list is in hand. Status: partly. For a spoken line, `batch-apply`
      refuses a batch whose links disagree with `layers/core/links.tsv`,
      judged by the engine model `linkmap check` uses (TOOL-0325). What TR
      needs beyond that is not assessed.
- [x] **Bundle `just ctx` output into each batch file.** Done: each
      DialogueInfo item carries `context`, and the journals sit once in
      `<batch>.journals.json` (TOOL-0327).
- [ ] **Ship all the errata ourselves, without Patch for Purists.**
      Removes the bundle's dependency on PfP: we may not redistribute its
      meshes and textures, so a `tes3-es-completo` player must download
      the English PfP, and our fixes reach players only on top of PfP's
      records (DEC-0534). The idea: an `errata.tsv` that covers every
      PfP fix we want, built into an errata plugin on core alone, with pfp-es
      dropped from the bundle. PfP's dialogue leads are already judged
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

## Owner

Owner and other blocked items live in STATUS.md#open-owner-calls.

Not planned: an Obsidian-style wiki (the knowledge is structured and
should be queryable by scripts; generate a browsable view from the store
if wanted), and merging the ESP sources into one layout.
