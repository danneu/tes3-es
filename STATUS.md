# STATUS.md

The working board of the project: what is in flight, what is done, what is
queued and what was deferred. ROADMAP.md keeps the pass-level view and the
done tests; DECISIONS.md keeps the why. This file is the one place any agent
reads first to know where things stand, and the one file subagents are
expected to edit when they finish or defer something. Update it in the same
commit as the work. Plain ASCII except Spanish text.

## Current position (2026-09-10)

Pass 6, "Naturalness in prose". Morrowind and Tribunal dialogue are done
(runs 1-30). Bloodmoon quest dialogue and journals are done (runs 31-50).
The game-opening unit is done (DECISIONS 135). Bloodmoon dialogue is
complete (run 51) and the journals the `Espanol - Correccion Quests`
plugin then carried too (run 52; that plugin was retired in run E02), so every
dialogue and journal unit has been reviewed once. The Morrowind.ini strings
(class quiz, level-up messages) are done as `Ini` records in ini/ (DECISIONS
139, TOOLING 137-138), and `just release` builds the one-line-install folder
for players. What remains in the required queue is the books: 579 units.
The books brief is `scratch/20260909-books-brief.md` (it supplements the
prose brief; the workflow's `brief` argument points at it). Book units are
one whole record each, 24 per run. The loop is

    sh scripts/pass6/make_book_units.sh 49 72   # extract the 49th..72nd book units of the plan
    # Workflow translate-batches, args {chunks:[...], brief:"scratch/20260909-books-brief.md", what:"books (...)", writer:"opus"}
    # dispute review: an Opus agent decides each dispute and patches the verified files
    sh scripts/pass6/apply_run.sh                     # apply the reviewed batches
    sh scripts/pass6/checks.sh                        # the pre-commit check set

The "Remaining units" table under "Queue and recorded completions" holds the
current counts.

Books are parked. Pass 7 ("Flavor and whimsy") started on 2026-09-10 with
the spell names (run S01, DECISIONS 152), absorbed the deferred naming
items (D02, DECISIONS 153) and continued with the creature names (C01,
DECISIONS 154) and the NPC epithets, bynames and labels (N01, DECISIONS
155), the artifact and unique item names (I01, DECISIONS 156), the book titles (T01, DECISIONS 157) the 36 Lessons register (V01, DECISIONS 158) and the closing terms check (X01, DECISIONS 159). The loop: a brief in `scratch/` (the spells one
is `scratch/archive/20260909-spells-brief.md`), alphabetical slices reviewed by Opus
agents, one reconciliation agent for the cross-slice families, then
`tmp/pass7/apply_names.py <Type> <glob> --write --decision N` (untracked)
sets the names, sweeps prose that quotes them, renames topics whose English
id is the name, and appends the `terms/core` entries. Pass 7 is complete and the legacy-term freeze is retired
(TOOLING 160, DECISIONS 161: the 39 held rows applied). DECISIONS 163 is complete: the Spanish dialogue offers exactly the English's hyperlinks, and `just topic-graph` keeps it so (DECISIONS 173, TOOLING 174). Next: books run 03,
or the small sweeps under deferred items.

A side track opened on 2026-09-09: the OpenMW Options menu still shows English
for the strings that belong to the engine rather than to any content file.
Translating them means writing `data/l10n/<Context>/es.yaml`, 456 keys across
eight contexts, of which OMWEngine (177) is what a player actually sees.
DECISIONS 145 exempts the engine UI from the neutral LatAm target and draws
the line by file location, so `src/` is unaffected and pass 5 stays closed.
The surface is smaller than the key counts suggest: the engine's own
`files/data-mw/l10n/*/gmst.yaml` maps 127 of the 456 keys to GameSettings,
which win while `gmst overrides l10n` is true, so 329 keys are real work and
those 127 are copied from the ESP rather than translated. Terms are settled in
`scratch/archive/20260909-l10n-term-table.md`, the spec in
`scratch/archive/20260909-l10n-brief.md`, and `just l10n` checks a written file
(TOOLING 146). All eight contexts are written (DECISIONS 147), the release
recipe ships `data/l10n`, and the two open calls are decided (DECISIONS 148),
so the pass is closed. The books remain the required queue.

## Run log

| run | scope | units | accepted | corrected | disputed | commit |
|---|---|---|---|---|---|---|
| E02 | `Espanol - Correccion Quests` retired: the fourth plugin only re-declared journal records the other three already carry, so its effect was folded into them and the plugin deleted (2005 DialogueInfo, 559 Journal headers). 888 overrides (quest_state Finished/Restart, the journal index the Morrowind layer wiped, and five that also change text or data: `FG_SilenceTaxgirl` 2714128743174428550 index 0 -> 50, `IC18_Silver_Staff`, `VA_VampCountess`, `FG_DebtOrc`, `DA_Mephala`) were applied onto the record in the plugin that last declares the id -- 885 in `Espanol - Morrowind`, one each in Tribunal and Bloodmoon, and `DA_Mephala` 2039573792836428252, declared only by Bloodmoon.esm, added to `Espanol - Bloodmoon`. The 558 quest titles moved off Correccion's own ids onto the vanilla-id Name record in both `Espanol - Tribunal` and `Espanol - Bloodmoon`, so a Tribunal-only install keeps its titles; 32 of them took Correccion's wording, which was the live one (`Gremio de los Guerreros` -> `Gremio de Luchadores` x6, `HT_DrakePride` Redoran -> Telvanni, `HH_EbonyDelivery` envio -> cargamento, ...), and `VA_VampChild` 102598898599515294, whose Name flag the expansions had dropped, got it back instead of being deleted and re-added. The one genuinely new entry (`A1_6_AddhiranirrInformant` 3227018532120027082, a twin of the vanilla 5594065291889243 at index 45) moved into `Espanol - Morrowind` and needed a `coverage-keep.tsv` row, because the English it translates now pairs with the vanilla id. `scratch/_cq_replay.py` replays the load order over the masters and the src plugins and prints, per Journal topic, the live title text and every live non-Name info; before (with Correccion) and after (without) are byte-identical. Dead with the plugin: `align.rename_stubs` (proved to change no aligned row) and the `PATCH` master in `align`/`topics`, which existed for a plugin that patches all three masters; `dupes.report` keeps its own stub detector for the delete-and-add class. Also dropped from `dupes.py`, `l10n_check.py`, `migrate_terms.py`, `prose_report.py` (the `Correccion` plugin key and the 44 `cq-journal` units), `terms/core/collection.json`, the release `openmw.cfg` in the justfile, and the docs of `topics.py`/`topics.tsv`. aligned.tsv 45533 -> 44971 rows (559 keys removed, none added, 33 rows changed text: the 32 titles and `VA_VampCountess`), topics.tsv 2204 rows unchanged. `sh scripts/pass6/checks.sh` all passed; 421 tests | | | | | (next commit fills) |
| E03 | Bloodmoon ghost cells (DECISIONS 203): the 49 renamed interiors were deleted bare, with no reference list, and OpenMW leaves such a cell live (`Store<ESM::Cell>` has no `eraseStatic`), so 47 English-named interiors sat populated with 5281 vanilla objects. Each DELETED cell record now carries the vanilla references flagged deleted in the Morrowind plugin's shape (`mast_index` remapped, position zeroed); the two Vor Lair cells are empty in vanilla and stay bare; every Spanish clone was checked to carry the full vanilla reference set. DialogueInfo 18355254251923415665 (Captain Carius) filtered on "Fort Frostmoth, Supply Room" and now on "Fuerte Frostmoth, Almacén"; no other speaker cell, `Cell`/`NotCell` filter, script, door destination or pathgrid in the three plugins names one of the 49. Built plugin dumped: deleted-reference count equals the vanilla count for all 49. `sh scripts/pass6/checks.sh` all passed | 49 | | 48 | 0 | (next commit fills) |
| E01 | Expansion overrides reverted by the Morrowind layer: an ESP loads after every ESM, so each base-game record our plugin re-declares in its pre-expansion shape silently undoes the Tribunal/Bloodmoon patch of it. `scripts/check_esm_reverts.py` compares every non-Dialogue record the masters define more than once against the last-loaded master and reports the fields where ours matches an earlier one instead; it found 118 such fields in 112 records, all in `src/Espanol - Morrowind/` (`Espanol - Tribunal`, `Espanol - Bloodmoon` and `Espanol - Correccion Quests` are clean). Rebased onto the last-loaded master, keeping the Spanish name: 39 Weapon `data.flags` that had lost `SILVER` (silver weapons did not count as silver against werewolves, the bug that started this) plus `dire viperarrow`'s enchantment; 34 Bloodmoon werewolf GameSettings and `fMagicDetectRefreshRate`; 17 summoned-creature `sound` fields; 3 female cuirass `biped_objects`; 4 Npc (Ekkhi, Glonagoth, achel inventories and heads, `sjoring hard-heart`'s auto-calculated stats, `Sirollus Saccus` unblocked); 3 Light radii/colours and the `fab_attack_disable` script; 2 Container inventories; `in_impsmall_loaddoor_01`'s two sounds; `devote_Brinne_Dust_00` unblocked. The six GameSettings Bloodmoon fills in were still the upstream id placeholders: `sMagicCreature01-03ID` take the creature ids verbatim (allow-listed for `spell`), `sEffectSummonCreature01-03` are translated ("Llamar al lobo", "Llamar al oso", "Invocar lobo de hueso"), and the same-shaped `sEffectSummonFabricant` placeholder is fixed with them ("Invocar fabricado"). Six Script records take the expansion source and carry the Spanish strings into it: `CavernIncarnateDoor` (the `A2_6_Incarnate < 15` gate, 4 Say lines), `CharGen_ring_keley` (the state-5 button wait, 5 MessageBox lines), `VampireCheck` (the two werewolf guards, the dream MessageBox), `Float` and `SignRotate` (`SetAtStart`, no strings), `treboniusScript` (Tribunal's second `PCRaiseRank`, keeping the Spanish `GetPCCell "Vivec, Foso del Coliseo"`). Compiled bytecode is left alone, as for every other translated script: tes3conv never recompiles it and OpenMW compiles from the source text. 125 fields in 10 files. `sh scripts/pass6/checks.sh` all passed | 118 | | 125 | 0 | (next commit fills) |
| infra-46 | `topic-graph` performance (TOOLING 199): retained the essential bidirectional link check and removed redundant work inside it. Each text now takes one trie walk for both exact and whole-word views; speaker compatibility is cached; only Dialogue source files are opened; English parsing produces both link and pairing views; the committed topic registry is read directly instead of re-running heuristic pairing and scanning aligned.tsv. The report remains 0 missing / 0 stray / 0 stale with 2421 kept; warm runtime 8.7 s -> 4.0 s (54%). The obsolete `unpaired=1` ratchet is gone because `tumbas de skaalara` is explicitly settled as Spanish-only in topics.tsv. 420 tests and the full check set pass. | | | | | (next commit fills) |
| infra-45 | Check-value audit (TOOLING 198): the specialized inverted-mark `links` detector is no longer a gate because `topic-graph` checks the resulting player-visible links regardless of cause; `just links` remains an optional diagnostic. The hook runs `checks.py --staged`, comparing indexed Dialogue JSON with `HEAD`: prose-only `DialogueInfo.text` edits skip `topics` and skip `dupes` when the record remains speaking, while every structural or uncertain change fails safe to both checks. The full runner stays unconditional. Audited warm savings for ordinary dialogue prose: 16.7 s (links 3.4, topics 7.0, dupes 6.3). | | | | | (next commit fills) |
| infra-44 | `just variety` performance (TOOLING 197): profiling found 82% of time in regex matching -- the 47 lexicon rules and vosotros rules traversed 54,461 fields -- against 15% loading 9,180 JSON files. A broad candidate prefilter now rejects fields that cannot match any lexicon rule before the unchanged exact matcher runs; changed lexicons fail safe to that exact matcher until reviewed. Combined-full-regex and combined-vosotros prototypes were measured and rejected. Identical report; warm runtime 14.5 s -> 11.2 s (23%); 415 tests pass. | | | | | 3e328cd4 |
| infra-43 | Pre-commit check-set cost (TOOLING 196): `checks.py` now records one explicit alignment and invokes dependency-free leaf recipes for lint, typecheck, links, topic-graph, topics, coverage and dupes, while their public `just` recipes retain standalone alignment and `just lint` remains the aggregate. This removes repeated alignment and the second execution of five gates without changing metrics, logs, ratchets or source binding. 412 tests pass; the live warm check set passes in 65.61 s, down from 140.4 s (53%). | | | | | 45a5006a |
| J01 | Voice-line judgment pass (DECISIONS 195): the 624 sense, meaning, twin and dialect findings of the voice review, 964 records with twins, through `translate-batches` with an Opus writer under `scratch/voice-review/judgment-brief.md`; the reviewer's proposal in each item's flags. 908 accepted, 44 verifier corrections, 12 disputes settled by the owner (see the entry). Applied from `tmp/voice/judgment.*.verified.json`: 883 records in 12 files, 81 no-ops. `just voice-stale` 14 generated clips stale. `sh scripts/pass6/checks.sh` all passed. The apply's three blocked checks were settled in the same commit: `Esstúpido` (the Argonian "Stoopid.") added to spell-allow.txt, 26 lines reworded so the Spanish links exactly what the English links (8 "sigue tu camino" barks, 5 "las manos", 4 "pantalones", 2 "ropa de lana", and one each for suerte, un pedazo, órdenes, forastero, el crimen and trabajo) with 3 "busy" keep rows for the female "ocupada" barks and the stale Hands row 465 deleted, and the five "horker hide" twins unified on "piel" with their three stale term exceptions dropped. | 964 | 908 | 44 | 12 | (next commit fills) |
| M01 | Voice-line mechanical sweep (`scratch/voice-review/mechanical.tsv`, DECISIONS 194): 161 DialogueInfo text fields corrected across `3549_Hello.json`, `3670_Hit.json`, `3437_Attack.json`, `3625_Idle.json` (Morrowind), `0839_Idle.json` (Bloodmoon), `0876_Hello.json` (Tribunal) -- 44 class-3 (a stage direction like "Gemido."/"Gruñido." swapped for a sayable bark: "¡Nnngh!", "¡Ugh!", "¡Cof, cof!"...), 46 class-4 (onomatopoeia meaning something else in Spanish: hiss/hmph/uh-huh/ha/sneeze families moved to dialect-neutral sounds -- "¡Sssss!", "¡Bah!", "Ajá.", "¡Ja!", "¡Ah... ah... AH... ACHÍS!"), 71 mech/typo (accents, stray capitals, misplaced ¿¡, doubled spaces, gender agreement). Two named-endpoint rows expanded to their full sibling set by sound name in `all.tsv`: the 18-row "debería de hablar" -> "debería hablar" Redguard-greeting family (Hlo_OM/OF032-040) and the Hlo_NF000c "Hmph" sibling. Two Hit_KM "Growl" fixes conformed to the settled term (`growl.legacy`: "Grrrr", not the tsv's "Grrr") after `just lint` flagged a new prose divergence. 14 rows skipped: their live text had already moved past the tsv's "es" snapshot (9 already carry the intended fix from another pass; 5 bIdl_DF001 "AQUI" siblings were re-quoted by another pass and still want the accent). Two deliberate deviations from the literal proposal, for the owner: Hlo_NM061 "Venga" replaced with neutral "Vamos" (peninsular); Hlo_DM186/DM189 kept their own "cómo estás"/"qué puedo hacer por ti" since the tsv's proposed text had copied Hlo_DM146's answer verbatim, fixing only the mark placement. bIdl_DF011 "snow" family: two records' unrelated "ir afuera" ending standardized to the sibling "salir cuando nieva" so the quote-mark proposal would apply to real text. Owner rejection honored: Hlo_AM021 keeps "¡Hiss!". 18 onomatopoeia words added to `spell-allow.txt`. `nix develop -c just spell` 0 unknown. `sh scripts/pass6/checks.sh`: ratchet passed with no problems (lint.prose_issues 50=50, variety.stale 10=10, topics.warnings 18=18, topic-graph.unpaired 1=1); overall run still exits failed because `variety` reports 11 non-gated hits, all the new "ACHÍS" sneeze spelling false-flagged by the vosotros heuristic (any word ending unaccounted-for in -ís); `topic-graph`'s stray/unpaired 1 is the pre-existing "tumbas de skaalara" entry, untouched here | 169 | | 161 | 0 | (next commit fills) |
| S01 | Dunmer slur sweep (owner decisions 2026-09-10, DECISIONS 192): "fetcher" is no longer "entrometido" (a meddler, the wrong insult) but "recadero", inflected for the person insulted -- "esa recadera" for Galuro Belan, "esos recaderos" for the Verethi gang and the guar-hide thieves. 36 records: 35 DialogueInfo plus the `bookskill_short blade1` passage, where "Stab the fetcher in the back." had dropped the insult and read "Apuñalarle por la espalda" with a leismo. Where the line had replaced the insult it comes back: "desgraciados" (124578435416012955), "idiotas" -> "esos recaderos estúpidos" (247051467517838384), "ese bastardo barato" -> "ese recadero tacaño" (tIdl_DF013). Two records the English text does not name were found by sweeping the leftover `entrometido`: the Bloodmoon `alcohol` line (5203324011619413226, whose id differs from the master's) and `Hit_KM003` (1818418124142572451), whose English text is "Hugnh!" but whose script comment reads "todd - wav is 'Fetcher!'" -- the clip says the slur, so the Spanish follows the clip. "guar fetcher" stays "pastor de guars" (DECISIONS 508 point 6) and takes the term exception that keeps lint prose at 50. "s'wit" is kept verbatim like "n'wah", lower-case mid-sentence: 7 of its 8 records rewritten, replacing "inútil" (Hlo_DF027/DM027), "villano" (the two Thief twins), "botarate" (the Hentus pants line) and restoring it where Atk_DM005/DF005 had dropped it ("Este es tu fin, s'wit."); the "S'wit imperial" prose line was already right. "n'wah" verified untouched, including "esos bastardos n'wahs". New terms `fetcher.slur` and `swit.slur` in `terms/core/collection.json`. 20 of the touched records carry a `sound_path` (18 distinct clips; the three Hlo_DF027 records share one), so those clips need regenerating. `sh scripts/pass6/checks.sh` all passed | 43 | | 43 | 0 | (next commit fills) |
| K01 | "killing" versus "asesinato" (deferred item from run 21, DECISIONS 189): the law-and-honor conflation swept corpus-wide off `tmp/aligned.tsv`. 258 rows inventoried in `tmp/killing/inventory.tsv` -- 224 whose Spanish said `asesin*` where the English says no *murder*, 34 the other way. 117 left as class (a) (the English says murder, or the deed is plainly a criminal murder: the Vivec seven-victims quest, the Black Dart Gang, Nerevar's betrayal, Almalexia and Sotha Sil, Llethan's death, and the agent nouns `killer`/`killers` for which Spanish has no neutral word). 92 rewritten as class (b): 77 forward (`matar` plainly, `dar muerte` for councilors, Temple priests and the six Morag Tong writ journals, which now read "Le di muerte a X conforme al mandato de ejecución honorable"; `murió`/`muerto a manos de` for the passives) and 15 reverse, where the English says *murder* and the Spanish said `matar` -- the three House Redoran rules lines, the two "do not murder Alvis Teri" lines, the Telvanni "murdering your opponents", Salyn Sarethi, Processus Vitellius, Zallay Subaddamael, Lugrub, the Camonna Tong "in your beds" line and the Khajiit joke. Applied by full-text match so twins and layer duplicates move together: 152 DialogueInfo fields in 67 files plus the `bk_ravilamemorial` plaque in `28_Book.json` (153 lines, 68 files). Topic ids untouched, so the three that encode the old reading (`Drerel fue asesinado`, `asesinado por los de tu clase`, `alguien asesinado`) keep their lines in class (a). Out of scope and flagged: the 12 pass-7 `-slayer` weapon names (`Asesina de hierro abrasadora`), which want a `-slayer` term and a naming pass, and 37 whole-book records the books pass has not reached. Report `scratch/archive/20260911-killing-report.md`. `sh scripts/pass6/checks.sh` all passed | 258 | 117 | 92 | 0 | (next commit fills) |
| C09 | Cell-name pass (DECISIONS 162 follow-up): the two groups recomputed against `tmp/en/*.json` and both closed with no rename. The 92 English-named cells with content are all proper place names identical in Spanish -- 67 named exterior squares (Balmora, Vivec, Seyda Neen, Sadrith Mora, Ald-ruhn...) and 25 ruin interiors (Ainab, Tukushapal, Corprusarium, Norenen-dur...) -- overridden only to retarget doors at the Spanish-renamed interior on the other side: 84 of the 92 carry nothing but references whose sole difference from the master's is `destination.cell`, and the other 8 add the same kind of door plus a position nudge on a stronghold door (Marandus, Hlormaren) or refs the master keeps in a neighbouring grid square (Ebonheart, Ald-ruhn, Seyda Neen x2, Khuul). The 17 empty unflagged files are no-op header overrides of cells the tree never renamed: 12 Bloodmoon barrow and cave interiors with bare Nordic names (Benkongerike, Bjorn, Fjell, Frossel, Frykte, Gronn, Legge, Rimhull, Sjobal, Skygge, Solvjord, Thirsk -- their descriptive siblings did get translated, "Solstheim, Túmulo Bloodskal"), the two Bloodmoon dev cells (`Draugr Test`, `Mark's Script Testing Cell`), and the three vanilla dummies (`Solstheim`, `Mournhold`, `Sotha Sil,`); 15 restate the master's header byte for byte, and the two dummies differ only in the unused interior grid field. Harmless under OpenMW: `Store<ESM::Cell>::load` replaces `mName`/`mData` and appends the plugin's context to `mContextList` (`apps/openmw/mwworld/store.cpp:643`, `components/esm3/loadcell.cpp:187`, openmw-0.51.0 f4bec414), so an override with no references adds none and hides none. Zero live duplicates: no exterior grid carries two live cell names, and no live English-named interior duplicates a Spanish-named one. A sweep of the 1326 live cell names for English words turned up only Spanish false positives (Interior, Exterior, Plaza, Canal), so no cell name is left untranslated. Casing item closed with the cell name as it stands: cell names are title case in this tree (`del Ashkhan`, `del Gobernador`, `del Rey`, `del Canónigo` x2), so "Vivec, Oficinas del Canónigo" is right and the 7 prose lines that named it in lower case now carry it verbatim (6 Mehra Milo lines, 1 `pequeño consejo`). Scripts and evidence in `tmp/cells/`; report `scratch/archive/20260911-cells-report.md`. `sh scripts/pass6/checks.sh` all passed | 109 | 102 | 7 | 0 | (next commit fills) |
| C08 | Small wording cleanup (owner decisions 2026-09-11, DECISIONS 186): `sAttributeWillpower` "Fuerza voluntad" -> "Fuerza de voluntad" (no other quotations found); `sEditNote` "Edit note" -> "Editar nota"; `sSkillClassMajor`/`sSkillClassMinor` and `sChooseClassMenu3`/`4` "Habilidades primarias/secundarias" -> "Habilidades mayores/menores", plus the two `sNotifyMessage24`/`27` prose lines that quoted the old wording (8 GameSetting fields). "mujer sabia" casing (DECISIONS 63(3)): 13 DialogueInfo records lowercased against `tmp/aligned.tsv` where the English says lowercase "wise wom" (14 file edits, one record duplicated across the Morrowind/Correccion Quests layers); one record (23960298212587767) has mixed English case in the same line ("an Ashlander Wise Woman ... a wise woman") so only its second "Mujer Sabia" is lowered, leaving the first capitalized -- a deliberate deviation from the brief's flat 12-record estimate. No Spanish topic ids were involved. DECISIONS 173 leftovers: the "armor eater" spell was already "Comearmaduras" (term `armor-eater.spell`, DECISIONS 152) -- nothing to change, the deferred note was stale; "la cilicio" -> "el cilicio" fixed in 3 unique TT_HairShirt lines (5 edits across the Morrowind and Correccion Quests layers, `el cilicio` already correct elsewhere in `Kogoruhn_Perdido.json`); DialogueInfo 25257250481672719256 "la única fianza" -> "el donativo único" (matches the sibling line 1699416384765524239 in the same topic); DialogueInfo 12088220111058631751 "la ha tomado contigo" -> "te ha pasado factura", and its twin 313185713448211022 (identical English and Spanish) fixed the same way though the brief named only the first. Sermon 13 (`BookSkill_Alteration4`): 9 straight double quotes changed by hand to the single-quote shape of Sermons 1, 4, 12, 17, 20-27, 30, 32-33 (`variety-keep.txt` record, edited directly per the brief, not through a script). 31 field-level edits across 16 src files. `sh scripts/pass6/checks.sh` all passed | 28 | | 31 | 0 | d70c35db |
| C07 | Topic-id cleanup (owner decisions 2026-09-11, DECISIONS 185): nine ids renamed through `scripts/rename_topic.py`. Title Case left by the gmst-case sweep goes to sentence case (`pociones de restaurar salud`, `poción de curar enfermedad común`, `pergaminos de intervención divina`, `Intervención divina`, `Armadura ligera sanguínea` -- the first capital follows the English id's own); the two accent-less ids are fixed (`luchar contra mí`, `Último enano vivo`); `Lanza de la Piedad Amarga` takes the Weapon records' name `Lanza de la amarga piedad` (the `spear-of-bitter-mercy.legacy` term already said so); the Bloodmoon `Reavers` becomes `Asoladores`. Two `AddTopic` calls followed (`08_Script.json`, Tribunal `04_Script.json`) and one result script (`2455_encantamiento.json`). Prose sweep: 21 dialogue lines recased or reworded, plus the Reavers gloss line (80362073947489036) rewritten so no gloss is needed now that the id is Spanish. New term `reaver.npc` (Asolador; rejected "Asaltantes"), which turned up the rest of the English word: the six `bm_reaver_*` NPCs are renamed "Asolador" (same faction), the vampire clan rank 7 keeps "Segador" as a qualified alternative (a different sense), and four "sea reaver" prose rows take term exceptions. Renaming the topic left the English `Reavers` Dialogue record alive beside it, so `24_Dialogue/0996_Reavers.json` deletes it, the shape every earlier rename uses. Four keep rows that named the old ids are resolved: `topic-graph-keep.tsv` loses the `Last Living Dwarf` row and `topic-collisions-ok.tsv` the two `lanza` rows (the rename is exactly the fix they asked for); the `Reavers` collision row is re-keyed to `Asoladores`. `Tumbas de Skaalara` kept as a Spanish-only topic, its registry note updated; the `Hands` deferral was already stale. The `speaker_cell` filter "Tierra Salvaje" in `24_Dialogue/0832_Hello.json` stays: OpenMW compares it case-insensitively. 40 fields touched in all (9 Dialogue ids, 3 AddTopic calls, 21 dialogue texts, 6 NPC names, 1 deletion record). Checks all passed, 406 tests pass | 9 | | 40 | 0 | 0ad7406f |
| gmst-case | GameSetting string values to sentence case (owner decision 2026-09-11, DECISIONS 184): `scripts/gmst_case.py` walks `value.data` with the pass-4 proper-noun and exception tables, splitting a value into sentences first so every sentence keeps its own first word; 318 strings converted in `01_GameSetting.json` (314 Morrowind, 4 Bloodmoon), including `sDefaultCellname` "Tierra Salvaje" -> "Tierra salvaje" (a common-noun map label, not a place name). Exempt: the 142 `sKeyName_*` key caps and `sStartCell`/`sStartCellError` (new `gmst` rows in the exception table), the 28 engine ids with an underscore, and 18 upstream placeholders whose value is their own setting id. `Xbox` and `Warnings` added to the proper-noun table. Prose sweep: 13 quotations of a converted label fixed in `06_Skill.json` (6), `28_Book.json` (6) and `03_Class.json` (1); 17 left alone because they carry a live topic id or a case-insensitive cell filter (see Deferred). 17 new tests, 406 pass, checks all passed | 318 | | 331 | 0 | 5f6e631c |
| flamebolt-family | owner decision (DECISIONS 183): the flame ammunition family uses "de llamas" on every rung, including the base; `flame_bolt` "Virote de fuego" -> "Virote de llamas", `flame arrow` "Flecha de fuego" -> "Flecha de llamas", `flamestar` "Estrella de fuego" -> "Estrella de llamas" in `14_Weapon.json`; `flamebolt.legacy` term updated (old form moved to rejected, new form accepted); lint name rows 0 | 3 | | 3 | 0 | d031de10 |
| ui-l10n-close | the pass's two owner calls (DECISIONS 148): `sDifficulty`/`sEasy`/`sHard` added to `src/Espanol - Morrowind` so the Difficulty row is Spanish, and `WindowModeWindowedFullscreen` shortened to "Ventana sin bordes" (18 chars against a 200px box; the literal was 28, upstream's longest is 24); term table and brief revised | 1 | | 5 | 0 | |
| ui-l10n-rest | the remaining seven contexts: OMWControls (97), Interface (58), OMWShaders (39), OMWCamera (36), Calendar (35), OMWCombat (9); OMWControls takes Morrowind's own key-binding vocabulary, Calendar the Tamrielic weekdays (DECISIONS 147); `data/l10n` added to the release recipe; l10n 0 errors, 10 accounted-for warnings across 8 files | 6 | | | | |
| ui-l10n-engine | OMWEngine, all 177 keys: 112 written against the brief, 65 copied from the GameSettings they are mapped to; `Difficulty`/`DifficultyEasy`/`DifficultyHard` map to GameSettings the Spanish Morrowind.esm does not carry, so the menu shows OpenMW's English fallback there (see Open owner calls); l10n 0 errors, 4 expected warnings | 1 | | | | |
| ui-l10n-tools | `scripts/l10n_check.py` and `just l10n`: key parity, order, duplicates, ICU placeholder and plural identity against the pinned `en.yaml`, GMST-drift and untranslated-line warnings (TOOLING 146); brief in `scratch/archive/20260909-l10n-brief.md`; OMWMusic (5 keys) written as the first unit; 18 new tests, 179 pass, l10n 0 errors | 1 | | | | |
| ui-l10n-prep | engine UI dialect split decided (DECISIONS 145, TOOLING 146); term table in `scratch/archive/20260909-l10n-term-table.md`; two "vídeo" GameSettings fixed with a lexicon row; variety/spell/typecheck 0, lint name rows 0, build clean | 2 | | 2 | 0 | |
| ini | the 60 Morrowind.ini strings: class quiz and level-up messages as one batch, Opus writer and verifier (DECISIONS 139); variety 0, spell 0, 144 tests | 1 | 53 | 7 | 0 | 1283cfcc |
| terms-follow-up | reconcile eight Bloodmoon journal titles with approved terms and live Tribunal copies (DECISIONS 81); lint/typecheck/spell 0, build clean | | | 8 | 0 | 6bdc145b |
| 1 | main quest mw-mq-01..14 | 14 | | | | beb71769 |
| 2 | main quest mw-mq-15..28 | 14 | | | | 973ec294 |
| 3 | main quest mw-mq-29..42 (first Opus writer) | 14 | | | | a8ecb80a |
| 4 | main quest mw-mq-43..56 | 14 | | | | 0b49768d |
| 5 | main quest mw-mq-57..70 | 14 | | | | cb612efa |
| 6 | main quest mw-mq-71..74, journal 01..07 | 11 | | | | 89675549 |
| 7 | side quests mw-quest-001..014 | 14 | | | | b10f264c |
| 8 | side quests mw-quest-015..028 | 14 | | | | 9bb5bbbf |
| 9 | side quests mw-quest-029..042 | 14 | 448 | 18 | 9 | 46315575 |
| 10 | side quests mw-quest-043..056 | 14 | 384 | 13 | 8 | bb284e38 |
| 11 | side quests mw-quest-057..070 | 14 | 407 | 24 | 14 | f680c8a6 |
| 12 | side quests mw-quest-071..084 | 14 | 442 | 30 | 6 | 9cf91748 |
| 13 | side quests mw-quest-085..098 | 14 | 439 | 22 | 18 | 008848ab |
| 14 | side quests mw-quest-099..112 | 14 | 383 | 41 | 6 | 687c710e |
| 15 | side quests mw-quest-113..126 | 14 | 405 | 34 | 15 | 0c1fdc24 |
| 16 | side quests mw-quest-127..142 | 16 | 455 | 29 | 11 | de061fa9 |
| 17 | side-quest journals mw-quest-journal-01..41 | 41 | 1242 | 119 | 34 | 04134b81 |
| 18 | greetings mw-greeting-01..54 | 54 | 1357 | 98 | 49 | c4ba7e6e |
| 19 | generic topics mw-topic-001..050 | 49 | 1394 | 119 | 40 | abdb4894 |
| 20 | generic topics mw-topic-051..100 | 50 | 1519 | 137 | 50 | d653ec68 |
| 21 | generic topics mw-topic-101..150 | 50 | 1489 | 126 | 42 | c0127376 |
| 22 | generic topics mw-topic-151..175 (writer: Codex CLI, retired; verifier Opus) | 25 | 555 | 177 | 28 | ddebc3c6 |
| 23a | generic topics mw-topic-176..200 | 25 | 750 | 60 | 22 | 8758dc07 |
| 23b | generic topics mw-topic-201..225 | 25 | 806 | 62 | 16 | efdc4687 |
| 24 | generic topics mw-topic-226..255 | 30 | 821 | 61 | 15 | 86bc334a |
| 25 | persuasion mw-persuasion-01..16 | 16 | 445 | 11 | 3 | 2667fadc |
| 26 | Tribunal quests tr-quest-01..24 | 24 | 624 | 47 | 19 | ff27c3e7 |
| 27 | Tribunal quests tr-quest-25..48 | 24 | 539 | 29 | 15 | 1eab773b |
| 28 | Tribunal topics tr-topic-01..24 | 24 | 677 | 48 | 24 | 19883e51 |
| 29 | Tribunal topics tr-topic-25..48 | 24 | 687 | 47 | 23 | efc1f998 |
| 30 | Tribunal greetings tr-greeting-01..07 and journals tr-journal-01..13; DECISIONS 82-84 | 20 | 519 | 47 | 16 | cdae18b2 |
| 31 | Bloodmoon bm-quest-01; direct Codex trial, DECISIONS 86; all checks clean | 1 | 25 | 0 | 0 | 51665316 |
| 32 | Bloodmoon bm-quest-02; full-path trial, DECISIONS 90; all checks clean | 1 | 28 | 0 | 0 | 613f1f5c |
| 33 | Bloodmoon bm-quest-03 plus one Ristaag invitation twin; DECISIONS 91; all checks clean | 1 | 29 | 0 | 0 | 5de79cbf |
| 34 | Bloodmoon bm-quest-04 plus four dialogue twins; DECISIONS 93; all checks clean | 1 | 27 | 0 | 0 | 11c3afc1 |
| 35 | Bloodmoon bm-quest-05; DECISIONS 95; all checks clean | 1 | 36 | 0 | 0 | 0db1721a |
| 36 | Bloodmoon bm-quest-06 plus one curse journal companion; DECISIONS 97; all checks clean | 1 | 30 | 4 | 0 | 764a0f9b |
| 37 | Bloodmoon bm-quest-07 plus three strength-test journal companions; DECISIONS 99; all checks clean | 1 | 25 | 0 | 0 | 1d3f925f |
| 38 | Bloodmoon bm-quest-08; generated writer/verifier handoffs; DECISIONS 103; all checks clean | 1 | 19 | 3 | 0 | 13ce7d72 |
| 39 | Bloodmoon bm-quest-09 plus refusal companion; DECISIONS 104; all checks clean | 1 | 14 | 1 | 0 | ddc60095 |
| 40 | Bloodmoon bm-quest-10 plus prophecy twin; DECISIONS 105; all checks clean | 1 | 20 | 2 | 0 | 237d7e6d |
| 41 | Bloodmoon bm-quest-11 plus prophecy twin; early spelling allowance; DECISIONS 107 | 1 | 20 | 1 | 0 | aff54ae2 |
| 42 | Bloodmoon bm-quest-12; Castle Karstaag siege, dead horkers and exact topic exception; DECISIONS 108 | 1 | 10 | 0 | 0 | 53d79176 |
| 43 | Bloodmoon bm-quest-13 plus nine armor-response twins; DECISIONS 109 | 1 | 35 | 0 | 0 | 43517357 |
| 44 | Bloodmoon bm-quest-14; DECISIONS 117 | 1 | 26 | 0 | 0 | e3fd3092 |
| 45 | Bloodmoon bm-quest-15 plus three companions; DECISIONS 125 | 1 | 36 | 4 | 0 | ac1a9137 |
| 46 | Bloodmoon bm-quest-16 plus one companion; DECISIONS 126 | 1 | 4 | 1 | 0 | e61f83f7 |
| 47 | Bloodmoon bm-quest-17; DECISIONS 127 | 1 | 28 | 0 | 0 | 52f0236d |
| 48 | Bloodmoon quests bm-quest-18..41; DECISIONS 128 | 24 | 593 | 54 | 22 | d2da83f9 |
| 49 | Bloodmoon quests bm-quest-42..65; matanza topic id; DECISIONS 132 | 24 | 615 | 39 | 8 | bcff5b1a |
| 50 | Bloodmoon journals bm-journal-01..34; quest-title conventions, ten sweeps, two topic renames; DECISIONS 133, TOOLING 134 | 34 | 1033 | 51 | 44 | d093b73d |
| opening | The game opening: 18 CharGen scripts and 20 census-office lines, one voice; DECISIONS 135 | 1 | 35 | 3 | 0 | 2ec9d3ea |
| 51 | Bloodmoon topics, greetings, persuasion (bm-topic-01..23, bm-greeting-01..05, bm-persuasion-01); DECISIONS 136 | 29 | 761 | 63 | 7 | 9424536e |
| 52 | Correccion journals cq-journal-01..44; three item/topic renames; link check mirrors the engine; DECISIONS 141, TOOLING 142 | 44 | 1368 | 62 | 23 | be5c3d82 |
| B01 | Books 1-24 of the plan (book-bk_bm_stockcert .. book-sc_frosselnote, Bloodmoon); books brief; month names and Caída de la Escarcha; DECISIONS 143 | 24 | 14 | 9 | 2 | 5822e10f |
| B02 | Books 25-48 of the plan (book-sc_fur_armor .. book-bookskill_armorer1); Torre Adamantina, Dualidad Hendida, gormanzanas; DECISIONS 144 | 24 | 8 | 15 | 4 | 5a617be7 |
| L01 | Inverted-mark link audit: 162 (line, topic) pairs in 152 records, `just links` added to the check set; TOOLING 149, DECISIONS 150 | 162 | 10 | 147 | 0 | 21497b80 |
| D01 | Deferred dialogue items: CharGen correlative, cursed captain renames (desvelo eterno, mi única amiga), N de oro sweep (130), five items closed; DECISIONS 151 | 5 | 2 | 142 | 0 | 7b0baa18 |
| S01 | Pass 7 spell names: 858 reviewed in six Opus slices, reconciled by family; 205 names, 256 sweeps, 7 topic renames, 205 terms; DECISIONS 152 | 858 | 653 | 205 | 0 | 53ec547e |
| D02 | Deferred naming items: wolfgiver pair, homonym topic ids (3 renamed, 3 kept), Viejo aleta azul, book gold sums; DECISIONS 153 | 5 | 0 | 5 | 0 | 53ec547e |
| C01 | Pass 7 creature names: 396 reviewed in three Opus slices; 36 names, 146 sweeps, 4 topic renames, 13 held behind the legacy freeze; DECISIONS 154 | 396 | 347 | 36 | 13 | 63417a6b |
| N01 | Pass 7 NPC epithets, bynames and labels: 392 reviewed in three Opus slices; 120 names, 65 sweeps, 1 topic rename, 85 terms, The Good Beast casing closed; DECISIONS 155 | 392 | 272 | 120 | 0 | f9524839 |
| I01 | Pass 7 artifact and unique item names: 809 reviewed in four Opus slices; 174 names, 83 sweeps plus hand sweeps, 6 topic renames, 9 held behind the legacy freeze; DECISIONS 156 | 809 | 626 | 174 | 9 | 3ff08a35 |
| T01 | Pass 7 book titles: 635 reviewed in four Opus slices; 234 names, 96 sweeps plus hand sweeps, 4 topic renames, title lines inside the books, Oblivion swept corpus-wide, 17 rows held behind the legacy freeze; DECISIONS 157 | 635 | 384 | 234 | 17 | cd9fd6c2 |
| V01 | Pass 7 sermon register: the 15 unlisted 36 Lessons read against the English by three Opus writers under a written convention; 7 volumes changed (7 lines), 8 already conformed, all 15 into variety-keep; Barenziah 4 incantation raised by hand, sermon 6 corrected, the two DECISIONS 144 alignments made; DECISIONS 158 | 17 | 10 | 10 | 0 | 16cba5a8 |
| X01 | Pass 7 closing: every renamed English name checked against `terms/core`; 13 terms added (the apply step's skips, the DECISIONS 153 names, the mercy seat), 7 common-word names recorded in the entry only, 5 names annotated behind the legacy freeze, index regenerated; DECISIONS 159 | 25 | 7 | 13 | 5 | 71314a7b |
| H01 | Held pass 7 rows applied after the legacy freeze was retired (TOOLING 160): 40 names, 225 sweeps, 8 topic renames, 12 legacy terms retargeted, 8 duplicate terms removed; DECISIONS 161 | 44 | 0 | 44 | 0 | 760e4fbd |
| C01 | Topic-collision triage, renames: 175 topics triaged (Opus), 23 ids renamed with every English link rewritten to carry the new id (235 records, 188 of them Writ -> mandato), terms writ.concept and bounty.crime; collision report 2819 -> 1943 hits; DECISIONS 163(1) | 235 | 0 | 235 | 0 | 68f85b3e |
| C02 | Magicka as a loanword: 177 fields across six record types, the topic magia -> magicka with its links rewritten, 6 terms; collision report 1943 -> 1860; DECISIONS 164 | 177 | 0 | 177 | 0 | 5ff1ffcd |
| C03 | Topic graph to zero: 3507 dialogue lines through the reviewed-batch workflow (92 chunks, Opus writer and verifier), 1503 rewritten, 2451 English-accident and same-concept links accepted per line, 24 residue rows by hand; Hands topic id corrected to "las Manos", Gudling el Granuja, close-combat term; `just topic-graph` 0/0 and in the gate; DECISIONS 173, TOOLING 174 | 3507 | 0 | 1515 | 0 | 16606b77 |
| infra-37 | `topics.tsv`, the committed topic registry, and `scripts/topics.py seed`/`check`: 2195 rows (2192 Topic, 3 Journal), 13 without an English topic and 39 without a Spanish one, each with a note; stage 0 of `align.pair_topics` (the four stages now only run for what the registry does not name), `topic-pairs.tsv` retired into it, `rename_topic.py` rewrites the row it renames; `just topics` in `just lint` and the check set at 0 problems; aligned.tsv byte-identical, topic-graph 0/0, 320 tests; TOOLING 175 | 2195 | | | | c1078e01 |
| C04 | Topic-registry residue (TOOLING 175, DECISIONS 176): the nine unsettled pairings settled by reading both topics -- six rows filled, the `Risi Ice-Mane` leftover folded into `Risi Melena-Helada` and the split `armadura de Stalhrim` / `proteger a Barenziah` records merged; two lost Tribunal `Services` lines translated; the three mangled `HH_...TreaClaro` journal ids renamed to `HH_BuriedTreasure` / `HH_SunkenTreasure` and restored as overrides of the English Name entries (the Correccion Quests duplicate dropped); seven dialogue lines rewritten and four exception rows added for the links the new pairs exposed; registry 2195 -> 2183 rows, 1 without an English topic and 33 without a Spanish one; `just topic-graph` 0/0, checks and 320 tests pass | 9 | 0 | 9 | 0 | 16bcac72 |
| infra-38 | Alignment coverage gate: `scripts/align.py` writes `tmp/aligned.coverage.tsv`, the two remainders the pair table cannot hold (a live English field no Spanish record translates, a live Spanish field with no English original), and `scripts/coverage.py check` gates on it against `coverage-keep.tsv` (side, type, id, field, note; `*` for every field), a stale row counting as its own problem class; `align.rename_stubs` reads the vanilla id off the DELETED stub a rename left beside a regenerated entry, which paired 160 journal and quest-name lines (aligned.tsv additions only, no row changed, 45485 -> 45645); first reading 122 en-only, 46 es-only, 0 stale, 2 kept; `coverage` command and metrics branch in `scripts/pass6/checks.py`; lint name rows 0, topic-graph 0/0, topics 0, 337 tests | 168 | | | | 3180d8f6 |
| C05 | Coverage gate closed (TOOLING 177, DECISIONS 178): 122 en-only and 46 es-only to 0. Translated 21 GameSettings never overridden (persuasion result titles, the refusal titles, `sand`, `sLoadingMessage5` in the Bloodmoon plugin, the launcher leftovers), 73 Voice grunts added to the Hit/Attack/Hello/Idle records under the English ids, 9 vampire `Greeting 2` lines with their Spanish cell filters, and 16 Topic/Journal lines. Three records had a text sitting on its neighbour's id (`archimagíster` choices 3/4, `profecías Nerevarine`, `lugar específico`), now restored to their English originals, and `archimagíster` choices 5 and 6 took their English ids too. Es-only side: the Spanish Tribunal `últimos rumores` record carried 311 invented ids -- the 266 that re-translate Morrowind rumours the Spanish Morrowind plugin already overrides were deleted and the 45 Tribunal-only ones took the English ids; the museum's two "GUARDS!" lines took theirs back and regained the `bipolarblade`/`iceblade` local the Spanish had turned into a nonexistent `active`; four phantom `A1_6_AddhiranirrInformant 70` twins folded back onto the vanilla ids; four Correccion Quests duplicates dropped, and the four corrected quest names given the wording the Tribunal and Bloodmoon plugins already use, which is what lets `align.rename_stubs` pair them through the DELETED stub that plugin leaves under the master's id (a Name on the stub itself would be dropped by `Dialogue::postLoad`). `just coverage` 0/0/0 (2 kept), aligned.tsv 45645 -> 45534 (173 keys added, 284 removed, 2 corrected, none changed partner), topic-graph 0/0, lint 44 stale after five term exceptions retired, checks and 337 tests pass | 168 | 0 | 168 | 0 | ef8302ee |
| infra-39 | Duplicate-dialogue gate: `scripts/dupes.py` replays the four Spanish plugins over the three English masters with the loader's dialogue semantics (topics shared by case-folded id, `InfoOrder::insertInfo` overwrite-and-reflag so a later live record resurrects a deleted one, `removeDeleted` once at the end, a DELETED Dialogue erasing the whole topic, and the latent bug that an INFO after a DELETED DIAL lands in the previous topic) and reports `line` (a live Spanish info a surviving English info of the topic still fires beside, on `align.entry_shape`; both the invented and the English id, blank Voice gate records excluded), `topic` (a `topics.tsv` Topic row whose English original survives beside the renamed Spanish topic) and `stale`, against `dupes-keep.tsv` (kind, topic, id, note; `*` id for a whole topic); `report` prints the probe's plugin x class table; `dupes` command and metrics branch in `scripts/pass6/checks.py`, `dupes` on the `lint` line; first reading 7 line, 335 topic, 0 stale; 359 tests | 342 | | | | 82e11976 |
| C06 | Duplicate dialogue closed (TOOLING 179, DECISIONS 180): 7 lines and 333 topics. The six Spanish `berserkers` entries and the `Greeting 5` Dram Bero line took their English ids, prev/next chain and filters, keeping the Spanish text; the `Greeting 5` neighbours had the English id sitting one link further down the chain and were re-linked to the master. 333 one-record DELETED Dialogue files added, one per English topic a Spanish topic renames and nothing deleted -- 175 in `Espanol - Tribunal`, 152 in `Espanol - Bloodmoon`, 6 in `Espanol - Morrowind` (the plugin of the master that owns the topic), numbered after the last file of each `NN_Dialogue` directory so no existing file is renumbered and no info ever follows a deletion. Every English info of every erased topic was confirmed present under the Spanish partner topic first, and no English id being deleted is also a Spanish topic id. `just dupes` 0/0/0, aligned.tsv 45534 rows unchanged (7 keys added, 7 removed, none changed partner), the `ropa` stray exception re-keyed to the new `berserkers` id, build round trip confirms 1662 DELETED Dialogue records and none followed by an info, checks and 359 tests pass | 340 | 0 | 340 | 0 | 82e11976 |
| infra-40 | Uniform exception files (TOOLING 181): `scripts/keeps.py` is the one reader and the one policy for the TSV exception files -- `#` comments, a `# col1<TAB>col2...` header line the reader checks against the columns the checker asks for, every field required and stripped, a `*` only in the column the file allows it, duplicate rows refused, keys compared case-folded -- plus `Keeps.match`, `Keeps.stale(used)` and the standard `K stale (J kept)` summary fragment. `links`, `topic-graph`, `coverage` and `dupes` read their files through it, print one line per stale row (`<check>: stale <file>:<line> <key> <note>`) and exit 1 on one; `glossary.py check` keeps its JSON term exceptions but prints and fails the same way. `scripts/pass6/checks.py` requires stale 0 for links, topic-graph and lint. Brought to zero: the one `link-keep.tsv` row (the line was rewritten in DECISIONS 173, so the topic links again) and 44 stale term exceptions (43 whose Spanish now carries the term or whose record DECISIONS 178 deleted; `recall.legacy` 20813494252707603 re-keyed to the renamed topic `regreso a la Ciudad Imperial`). `just variety` gained the notion and reports it without gating (10 rows, see the owner call); 381 tests | 45 | | | | 47993090 |
| infra-41 | Ratchet baseline for the counts that cannot be zero yet (TOOLING 182): `ratchet.tsv` at the root (check, metric, value, note), read through `scripts/keeps.py`, names the metrics that are recorded but not gated and the value each may report: lint `prose_issues` 50, variety `stale` 10, topics `warnings` 18, topic-graph `unpaired` 1. `scripts/pass6/checks.py` compares every row after the run -- above the baseline fails, below it fails too with `lower it`, a row naming a metric the run did not produce is stale -- records the comparison in receipt.json and rewrites the values from the last receipt with `--ratchet`, keeping the notes. `scripts/topics.py` prints its heuristic-warning count unconditionally and `topic_collisions.pair_topics` gained `topic-pairing: N tied, M unpaired`, so both counts are parsed from a summary line; the topics and topic-graph metrics branches read them. Checks pass with the ratchet in the receipt; `tests/test_ratchet.py`, 389 tests | 4 | | | | d36db478 |
| infra-42 | Pre-commit hook (TOOLING 182): `.githooks/pre-commit` (sh, executable) runs `sh scripts/pass6/checks.sh` when the staged tree touches anything the checks read (`src/`, `scripts/`, `terms/`, `ini/`, `tests/`, the root `*.tsv` and `*.txt` files, `justfile`) and `python3 -m unittest discover -s tests` as well when `scripts/` or `tests/` are staged; a docs-only commit (`*.md`, `scratch/`, `docs/`, `voice/`, `data/`) prints one line and exits 0, and `SKIP_CHECKS=1 git commit` bypasses it with a warning. The staged tree is read against HEAD, so `git commit --amend` of a docs-only change is docs-only here too, and the hook adds no requirement of its own (a missing `nix` still fails the spell check). Installed with `git config core.hooksPath .githooks` (`just hooks`); 2:34 on a full run (2:28 of check set, 6 s of tests), 0.05 s on a docs-only one; its obsolete untracked throwaway-repository fixture was retired after the behavior moved into maintained tests | | | | | d36db478 |
| infra-43 | `spell-allow.txt` pruned of rows whose word no longer occurs: recomputed by reusing `align.load_src_dirs`/`spell.record_texts`/`spell.tokens`/`spell.fold` directly against `src/*/` and `ini`, skipping records named by `spell-allow.txt`'s own `id:` rows and `spell-nofix.txt` exactly as `scripts/spell.py` does, instead of trusting the earlier `tmp/keeps-allow-unused.txt` measurement (514 words), which had not applied that skip and so undercounted; 717 rows (688 distinct words, duplicate case/accent rows counted separately) removed, kept in `tmp/allow-clean/removed.tsv`; `just spell` 0 unknown, checks and 389 tests pass | | | | | 261fcea4 |

Runs 1-8 predate the counts in the run headers; their details are in
`scratch/archive/20260904-prose-disputes.md`. The unit partition is frozen in
`tables/prose-plan.tsv` (written once by `just prose-report
--write-plan`); do not regenerate it mid-pass, unit membership would shift.

## Queue and recorded completions

### Remaining units

Hand-kept: `tables/prose-plan.tsv` minus the runs in the run log
above. Update it in the same commit as the run.

Required units remaining: 579. Optional units remaining: 189.
Next required unit: book-bookskill_armorer2 (plan row 49; `sh scripts/pass6/make_book_units.sh 49 72`).

| Family | Remaining | Next unit | Priority |
|---|---:|---|---|
| books | 531 | book-bookskill_armorer2 | required |
| mw-voice | 143 | mw-voice-001 | optional |
| tr-voice | 21 | tr-voice-01 | optional |
| bm-voice | 25 | bm-voice-01 | optional |

## Deferred items

Each has an owning DECISIONS entry; close it by doing the work, updating the
entry's status with a new entry (never edit an old one) and removing the row.

- No-op records (DECISIONS 203): 4574 records in the three plugins are
  byte-identical to their last English master (Npc 2374, GameSetting 637,
  Activator 814, Light 527, Enchanting 89...), 1M of 43M and mod-conflict
  surface for nothing. Deleting them fails `just coverage` with 2727 en-only
  fields, because the gate pairs records field by field and reads an absent
  Spanish record as untranslated. Owner call: teach the gate that a record
  identical to its last master needs no override (and lose the gate's
  ability to see an untranslated name that happens to be absent), keep the
  copies, or replace the check with a per-record "reviewed identical" list.
- Prefix strays (TOOLING 201): `just topic-collisions` now uses the engine's
  prefix-anchored match and reports 2478 hits on 100 topics, 2054 of them
  prefix links the old whole-word model could not see (`deber` 308, `servir`
  232, `fe` 227, `guardia` 187, `salud` 164...). `just topic-graph` reads 0
  stray with the same engine walk, so either its speaker-filter test hides
  them or they are real in-game links; reconcile the two reports, then
  decide whether short-word topic ids (`fe`, `plan`, `ley`) want renaming.
- Invented info ids: closed by run C06; `just dupes` is the gate and reads
  0 line, 0 topic, 0 stale. The one shape it deliberately leaves standing is
  an entry of a renamed Spanish topic whose English original a DELETED
  Dialogue record now erases (3073 entries); the other, a Correccion Quests
  twin beside a DELETED stub of the master's id (559 entries), went with that
  plugin in run E02. The Spanish
  Bloodmoon `ultimos rumores` entries (33) and the two museum blade records
  (8 each) were in neither class once the replay was honest: the English
  `latest rumors` topic was already deleted and the blade topics are among
  the 333 now deleted, so no English line survives beside them. Standing rule
  from the same reading: a deletion file carries one DELETED Dialogue record
  and no infos, because the engine sends an INFO after a DELETED DIAL into
  the previous topic.
- "-slayer" weapon names (from run K01): the 12 `Iron/Silver/Steel
  Flameslayer|Shardslayer|Sparkslayer|Viperslayer` weapons are "Asesina de
  ..." in Spanish, the same kill/murder conflation DECISIONS 188 settled for
  prose. "-slayer" is the heroic word, so a Matalobos-pattern coinage
  (Mataserpientes, Matachispas) is the fix; it needs a `-slayer` term entry,
  one decision for all 12 names and a prose sweep, so it belongs with a
  naming pass.
- Books: two owner calls left from the September 4 book pass, both in
  `scratch/20260911-book-notes-triage.md`, class (c). (1) "glorifica"
  versus "honra" for English "honors": the dialogue pass kept "glorifica"
  in the sixth trial (15906308612994716580) and deferred the verse's book
  twin `bk_a2_1_sevenvisions` to this decision; 11 Book records use
  "glorificar" for "honors". (2) `bk_vivecs_plan` carries one of the two
  deferred Heartwight `prose-ok` rows but sits in `variety-keep.txt`, so no
  books run reaches it; the other row (`bk_Dagoth_Urs_Plans`) is now a brief
  rule. Everything else in the two earlier book-pass notes is settled: the
  triage sorts all 30 items, and the six live rules moved into
  `scratch/20260909-books-brief.md` ("Carried over from the September 4
  pass"), with a draft DECISIONS entry in the triage, now 188.
- Voice units: optional, not planned.

## Open owner calls

Rows of the two `Type:id` lists that no longer excuse what they were written
for (TOOLING 181). They are a call rather than a finding because those files
are also the tree's registry of records no script may rewrite (`just replace
--exclude`, `lint-fix`, the book, case and rank scripts all read them), so a
row can stop excusing a hit and still be earning its place:

- `variety-keep.txt`: closed (owner call, 2026-09-11). The 10 rows on 36
  Lessons volumes with no peninsular usage left stay as sermon protection;
  `just variety` keeps printing them and that is expected.
- `spell-nofix.txt`: closed. The 16 rows counted as no longer needed were
  stale only because `spell-allow.txt` also carried their misspellings;
  after the allow-list sweep (261fcea4) the nofix rows are again the only
  thing keeping those records quiet, so all 28 rows stay.

Noted, not a call: nothing in the release sets `preferred locales`, so a
player installing it picks "español" once from the Language dropdown, which
now lists it. A `settings.cfg` in `release/tes3-es/` would preset it, but that
directory is last in the config chain, which makes it OpenMW's *user* settings
file -- it would be rewritten on exit and would collide with a player's own
settings. Worth raising only if the dropdown proves too obscure.

## Conventions worth remembering

- Sweeps keyed on an English word must check the speaker and the English of
  every hit (DECISIONS 55, the honey lesson). Replacing "el X" inside "del X"
  needs a word-boundary aware pattern (the "dla señora" slip of run 21).
- `--force` on a batch apply is only for links the reviewer listed as
  accidental (DECISIONS 54, 67); a topical link is never forced away.
- Twins: identical English and filters get identical Spanish; a single
  out-of-batch twin is swept to the faithful reading rather than matched.
- Two processes never write `src/` at once: a review agent patches only
  `tmp/batches/*.verified.json`; sweeps and renames wait for the workflow.
- Subagents never edit ROADMAP.md, DECISIONS.md, GUIDELINES.md, README.md
  or justfile, never `git add` or commit, never run `just lint` or `just
  align` while the orchestrator might. They may and should edit this file.
