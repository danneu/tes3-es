# STATUS.md

The working board of the project: what is in flight, what is done, what is
queued and what was deferred. ROADMAP.md keeps the pass-level view and the
done tests; DECISIONS.md keeps the why. This file is the one place any agent
reads first to know where things stand, and the one file subagents are
expected to edit when they finish or defer something. Update it in the same
commit as the work. Plain ASCII except Spanish text.

## Current position (2026-10-19)

Every numbered pass in ROADMAP.md is closed. Pass 6 ("Naturalness in
prose") ended with the protected books (run P01, DECISIONS 312-313), and
every required unit has been reviewed once; the "Remaining units" table
below holds the counts, and only the optional voice units are left. Pass 7
("Flavor and whimsy") and the engine UI side track (`data/l10n`, DECISIONS
145-148) are closed too. 0.0.1 is a private build for testers.

Open: the ROADMAP Deferred item (the player-sex split, DECISIONS 243), the
Deferred items below, the optional voice units, and what waits on the owner
under "Open owner calls"; read that first. For history, see ROADMAP.md for
the passes, DECISIONS.md and TOOLING.md for the why, and
docs/run-log-archive.md for the older run rows.

A run goes through `just run` (TOOLING 345). For books, with the combined
brief `scratch/20260924-books-brief-combined.md` (the books brief
`scratch/20260909-books-brief.md` plus the addendum
`scratch/20260924-books-brief-addendum.md`):

    just run prepare book <from> <to> --brief scratch/20260924-books-brief-combined.md --what "books (...)"
    # Workflow translate-batches, args: the JSON prepare wrote (tmp/runs/book-<from>-<to>.args.json)
    just run finish tmp/runs/book-<from>-<to>.args.json   # disputes -> tmp/runs/<name>.disputes.json, dry-run, spelling, draft row
    # dispute review: an Opus agent decides each dispute and patches the verified files
    just run finish tmp/runs/book-<from>-<to>.args.json --apply --decided   # apply, then the check set

Pass 7 set names with `tmp/pass7/apply_names.py`, a local-only helper that
was never tracked; DECISIONS 152-159 record what it did.

## Run log

Older rows (every run before A200) are in docs/run-log-archive.md; nothing there is queued.

| run | scope | units | accepted | corrected | disputed | commit |
|---|---|---|---|---|---|---|
| A252 | LEEME.txt names OpenMW 0.51 as the minimum, not 0.48: the engine behaviour the release relies on (l10n loading, the Language dropdown, the cfg layout) was checked against references/openmw 0.51 only. | 0 | 0 | 0 | 0 | this commit |
| A251 | README follow-ups from the release check: `nix develop` needs flakes enabled (the nix.conf line or the command-line flag); "What tes3conv normalizes" adds the reordered cell references, the recomputed header num_objects and that a split of a built plugin need not match src/'s `NN_` numbering; Players says why the release ships loose files (any loose file in a data dir overrides a BSA, references/openmw f4bec414 components/vfs/registerarchives.cpp#VFS::registerArchives) and that the BSA stays for TOOLING 210. | 0 | 0 | 0 | 0 | this commit |
| A250 | The dev shell gains git, rsync and zip, which `just bsa` and `just release` call and the release check found missing from a clean shell. Verified: `nix develop --ignore-environment -c just release` writes release/tes3-es-0.0.1.zip, with all three tools resolved from the Nix store. | 0 | 0 | 0 | 0 | this commit |
| A249 | Release version (owner 2026-10-20): root file `VERSION` (0.0.1), read by the justfile as `version := trim(read(...))`. `just release` clears release/tes3-es and every release/tes3-es*.zip, stamps the version into LEEME.txt (`@VERSION@` in dist/LEEME.txt) and the pegar-en-openmw.cfg comment, copies VERSION into the folder and writes release/tes3-es-<version>.zip; the folder is still tes3-es. README Workflow says where the version lives. Draft entry scratch/20261020-release/entries/tooling-version.md. | 0 | 0 | 0 | 0 | this commit |
| A248 | Four stray files removed from data/Textures (owner approved 2026-10-20): variacion.AVA, variacion2.AVA, alpha.AVA (binary files from upstream) and Color.txt (three hex colours with Spanish names, a note). No plugin, script, test, ini or doc names them. They no longer reach the BSA or the release folder. | 0 | 0 | 0 | 0 | this commit |
| A247 | Release install method (owner 2026-10-20): the release folder no longer ships an `openmw.cfg` for a `config=` line, because OpenMW makes the last config directory the user one (references/openmw f4bec414, components/files/configurationmanager.cpp#ConfigurationManager::getUserConfigPath), so settings.cfg, keybindings, launcher state, Lua storage and logs would land in the folder and be lost on upgrade. `just release` now ships `pegar-en-openmw.cfg` (a marked block: data= with a placeholder path, the three content= lines, the fallback= lines) and `LEEME.txt` from the new `dist/LEEME.txt` (install, language option, upgrade, uninstall). A repeated fallback= key takes the last value (components/fallback/validate.cpp#Fallback::validate), so pasting at the end overrides the English. README Layout and Players, the justfile comments, the dupes.py and fallback.py comments and the locale note under Open owner calls updated. The development setup uses data= lines only and needs no change. Draft entry scratch/20261020-release/entries/tooling-install.md. | 0 | 0 | 0 | 0 | this commit |
| A245 | sEffectLock keeps "Cerradura" (owner 2026-10-20, left open by DECISIONS 359): the effect is plainly about locks (its magnitude is the lock level, sLockLevel "Nivel de cerradura"), and object nouns already name effects ("Escudo"). No text changed. New term lock.effect so it is not reopened, rejecting "Cierre" (reads as closing, and as the Mexican zipper) and "Cerrojo" (provenance partial; matches only "Lock Level", since a bare "Lock" would catch the kept name "Perg. rompecerrojos de Ekash" and the Num/Scroll Lock keys); `just term-index`. | 0 | 0 | 0 | 0 | this commit |
| A246 | Dispel description "No afecta a habilidades, enfermedad" now "No afecta a rasgos, enfermedades": the English "abilities" there is the Ability spell type, which sTypeAbility now calls "Rasgos" (A242). | 1 | 1 | 0 | 0 | this commit |
| A244 | The "Ha!" Attack twins (left open by DECISIONS 359): laughter is "ja" (194(2)), so the four that still said "¡Ha!", 1100350952746527226, 53783046152005794, 2056722926397718930 and 25898138414280219, now say "¡Ja!" like their eight siblings. By script with an expected-before check and the clip gate (no Spanish clip). The High Elf "Hah!" 28931117591670927209 keeps "¡Hah!" (owner). | 4 | 4 | 0 | 0 | this commit |
| A243 | The Feather effect is "Levedad" (owner 2026-10-20, left open by DECISIONS 359), by script with an expected-before check (no line voiced or keep-listed): sEffectFeather; the Spells feather, great feather, strong feather ("Levedad", "Levedad mayor", "Levedad superior", the 152 rungs as "Apertura mayor/superior"); the four potions "Poción de levedad asequible/barata/exclusiva/de calidad"; the three items enchanted with feather_en on plain meshes, "Escudo de levedad", "Cinturón de levedad", "Anillo de levedad" (they said "de plumas", but no feather is in them; the editor's scope call); the Ahnassi journal line 145681740250505141; the alteration lists "sobrecarga, levedad ..." in "pociones de alteración" (4 twins) and "hechizos de alteración" (7 twins); bk_alchemistsformulary "La levedad aligera la carga ...". Real feathers stay "pluma" (Juicedaw, Ulm Juiceda, Tern-Feather, riscazor, the feathered serpents). No spell-allow row used "emplumar". New term feather.effect (provenance partial; matches only effect-specific English, since a bare "Feather" would catch the kept Juicedaw names); `just term-index`. | 24 | 24 | 0 | 0 | this commit |
| A242 | The ability list is "Rasgos" (owner 2026-10-20, left open by DECISIONS 359): sTypeAbility "Habilidades" -> "Rasgos" and sBirthsignmenu1 "Habilidades:" -> "Rasgos:", by script with an expected-before check. Both sat on screens beside the skills, "Habilidad" (sSkill). No data/l10n copy names the list. sTraits already says "Rasgos" but OpenMW never reads it (references/openmw f4bec414: no use outside opencs/model/world/defaultgmsts.cpp). Prose "habilidades" for abilities stays (owner). Not changed, for the owner: the Dispel description's "No afecta a habilidades", which names the Ability spell type, and the ability Spell names "Habilidades de Gaenor", "Habilidades divinas", "Habilidad fantasmal". New term abilities.ui (provenance partial; matches only "Abilities:", since a bare "Abilities" would catch those Spell names); `just term-index`. Draft entry scratch/20261019-review/entries/decisions-names.md. | 2 | 2 | 0 | 0 | this commit |
| A240 | Dialogue follow-ups to the targeted review (left open by DECISIONS 359), by script with an expected-before check and the clip gate (no line has a Spanish clip). Greeting 9 282526135538415897 "Ah... eres tú. ¿Te ayudo en algo?" takes its four Hello twins' "Oh... eres tú. ¿Puedo ayudarte?" (same English). The "find a healer" calque in 28 Hello lines: the voice review settled "buscar" where it rewrote the sentence (Argonian, Khajiit, Redguard, Dark Elf), but its Orc and Breton keeps left "Deberías encontrar un sanador", splitting identical English (Breton 342413152212409201 "buscar" beside 4476259601365829465 "encontrar"). Now "buscar un sanador" in all 24 such lines, the verified keeps 112412351821125110, 2207517519112845481, 5642167481976028211, 2678024696101274678, 10813100682656728900, 142281836626533556, 1667978492228615500, 169831073331280678, 23076263212403013430, 19736202825734272, 21283201721506616014, 281612457733514864, 1160120209287024916, 1944127328613410493 and 658320893317438137 included, and Imperial 6823287775412758 as its male twin. "Deberías encontrar cura" follows the verified wording of the same English: Dark Elf 26375119232684115296 and 104482703066921245 "Deberías buscar a alguien que te cure." (male siblings), Redguard 559325501206443780 as 1099427324863111344 (English differs only in commas). Nord 2509216744128259547 "Ve con un sanador" as 141562072444683633. | 29 | 29 | 0 | 0 | this commit |
| A241 | DetectAnimal "todas las clases de monstruos" back to "todos los tipos de monstruos": "clase" is the game's word for a character Class (sClass). | 1 | 1 | 0 | 0 | this commit |
| A239 | Two MagicEffect descriptions brought back to their English (left open by DECISIONS 359), by script with an expected-before check. DetectAnimal had dropped the English clause that lists what counts: it now reads "cualquier entidad animada por un espíritu" and "incluye a todos los personajes y a todas las clases de monstruos (criaturas, humanoides, elementales, daedra, no-muertos, artefactos, plantas, vampiros)", in the family's own list words (the Calm, Frenzy, Demoralize and Rally descriptions' "humanoides, no-muertos, daedra ni artefactos"); its range sentence from 359(4) is unchanged. Shield, FireShield, LightningShield and FrostShield said "puntos de armadura" for the English "Armor Rating", which is one term with sArmorRating: they now say "a la clase de armadura del sujeto", the GameSetting's term in lower case mid-sentence like the other stats. No data/l10n copy. | 5 | 5 | 0 | 0 | this commit |
| A238 | Witchhunter is "Cazador de brujas" (owner 2026-10-20, left open by DECISIONS 359): witch is "bruja" (witch.legacy) and warlock is "brujo" (warlock.legacy), so "Cazador de brujos" named the warlocks only; bk_ArkayTheEnemy already said "cazadores de brujas". By script with an expected-before check: Class Witchhunter (name and the description's opening; its "brujas, brujos y nigromantes" stays, the English list), sWitchhunter (no data/l10n copy), "mi oficio" 27418283354703857 / 2856837943004247143 ("Soy cazador/cazadora de brujas") and "pequeño consejo" 260773163107962111. None voiced. New term witchhunter.class (provenance partial until the entry has a number); `just term-index`. Draft entry scratch/20261019-review/entries/decisions-witchhunter.md. | 5 | 5 | 0 | 0 | this commit |
| A237 | `just ctx` glossed FactionRankDifference the wrong way round ("speaker rank minus player rank"). OpenMW returns the player's rank in the speaker's faction minus the speaker's rank (references/openmw f4bec414, apps/openmw/mwdialogue/filter.cpp#Function_FactionRankDifference), so the gloss now reads "player rank minus speaker rank". Found by the voice-review verifier on 3375291193212815445. tests/test_ctx_filters.py +1; 607 tests. | 0 | 0 | 0 | 0 | this commit |
| A236 | Input verb "presiona" everywhere (DECISIONS 135(4)), routed by the gmst verifier: the GameSettings sDialogText1Xbox ("PRESIONAR"), sGameWithoutLauncherXbox, sNotifyMessage55, 56, 57 and 58, by script with an expected-before check; in data/l10n, OMWEngine FrameRateHint ("presiona F3") and the missing-files message ("Haz clic en Copiar", a button), and OMWControls "mantén presionado/presionada" in five descriptions. None of these settings has a YAML copy, and `just l10n` is unchanged. The "pulsar" left in books and dialogue is the heartbeat sense. | 8 | 8 | 0 | 0 | this commit |
| A235 | Stage directions follow vanilla (owner 2026-10-20, amends DECISIONS 194(1)): where the English subtitle is a direction for the actor, the Spanish is the same direction. 93 lines in every plugin, by script with an expected-before check and the clip gate (no line with a Spanish clip needed a change): "Gemido.", "Gruñido.", "Tos.", "Silbido.", "Olfateo.", "Se aclara la garganta.", "Jadeo.", "Canturreo.", and for directions the owner did not name, "Siseo." / "Sisea" (Hiss, Hisses), "¡Gruñido!" / "Gruñe" (Growl, Growls), "¡Rugido!" (Roar), "¡Resuello!" (Wheeze). Lines whose English writes a sound ("Ungh!", "Oof!", "Hissss!") keep it (194(2)). The table is scratch/20261019-review/entries/decisions-stage-directions.md. spell-allow drops the 23 sound rows only these lines used (331(8)). | 93 | 93 | 0 | 0 | this commit |
| A234 | Targeted review, voice set (DECISIONS 348(7)): 2,857 Voice lines identical to upstream and in no pass-6 unit (the 191 with a Spanish clip held, scratch/20261019-review/voiced-held.tsv), 30 chunks, Opus writer and verifier. 783 changed, the rest kept. Verifier corrected 34, disputed 6. Owner: 31363293692332619486 "¡Tu sufrimiento será grande!" and 9782187182290312729 "Oigámoslo." keep; 11541843770315869 keeps "señor" and 480311581823216025 takes "¿Sí, señora?" (the Spanish follows the sex filter, 195(1)); 80861185667517266 and its twin 1561987462632625156 "Si tienes fuerzas para caminar, deberías ir a que te curen."; the "Gemido." dispute goes to the stage-direction rule (next run). The writers' sound rewrites of stage directions ("Tos.", "Suspiro.", "Jadeo.", "Grito.", 35 items) were left out of this apply for that rule. 31 routed twins and siblings outside the batches copied by script (expected-before check, clip gate; none has a clip): among them 324268252142623579 "Entonces, ¿de dónde eres?", 1904368641859326109 "¿Qué ordenas, señor?", 8228414974017522, Bathmar's male Hello 193547054475829552 and Sweetshare's Hello 302631425188925509 after the book. 14615830121175759 and 1205032534119873784 were in the batches and already match their siblings; 25085226282290030887 keeps its wording with its kept sibling. spell-allow: "Arrh" for the unused "Arrg"/"Arrgg", "indignante" added, the unused "Fiuu" removed. | 2857 | 2817 | 34 | 6 | this commit |
| A233 | Targeted review, gmst set (DECISIONS 348(7)): 524 items, the GameSetting strings and the Class, Birthsign, Skill and MagicEffect descriptions identical to upstream, 15 chunks, Opus writer and verifier. 137 changed, 387 kept. Verifier corrected 7 ("Presiona" in sControlsMenu3/6 and sInvalidSaveGameMsgXBOX, sBarterDialog5, the "Se recalculan los atributos derivados" passive in drainhealth/drainfatigue, "brujos" for warlocks in the Witchhunter description). Disputes, owner: sMouse keeps "Ratón" (new term mouse.ui); restorehealth/restorefatigue/restoreskill take the active "Si un ataque mágico ha reducido ...". Routed siblings swept by script with an expected-before check: RestoreAttribute and RestoreMagicka to the same Restore shape; "Se recalculan los atributos derivados" in DrainAttribute, DrainMagicka, DamageAttribute, DamageHealth, DamageMagicka, FortifyAttribute, FortifyMagicka; DetectAnimal's range sentence as DetectEnchantment's; Trollkin as Beggar's Nose ("Constelación del Señor, cuya faceta principal es Masser."); sSkillProgress "Progreso hacia el aumento de habilidad" beside sLevelProgress. YAML copies updated (Interface Local, Topics; OMWEngine RebindAction); `just l10n` has no new warning. spell-allow: "recalculan" replaces the now unused "recalculado"; "JHat" added. Open for the owner: the Witchhunter class name, sEffectLock "Cerradura", sTypeAbility "Habilidades", sEffectFeather, the shield descriptions' "puntos de armadura". | 524 | 513 | 7 | 4 | this commit |
| A232 | Targeted review, outside set (DECISIONS 348(7); plan scratch/20261019-review/plan.md, brief brief.md): the 78 Topic and Greeting lines identical to upstream and in no pass-6 unit, 4 chunks, Opus writer and verifier, applied with batch-apply. 33 lines changed, 45 kept. The verifier corrected 1 (4786211471979416427 "Te han expulsado" for the passive). No out-of-batch twin needed a copy (twins 0). None voiced. | 78 | 77 | 1 | 0 | this commit |
| A231 | `original/` retired (DECISIONS 348(5)): the three upstream plugins removed from the tree (git history keeps them, last in fc08b69d). The justfile loses `unpack`, `check` (it diffed out/ against original/ with tes3cmd; parity is now checked against the masters) and the `tes3cmd` variable. README, the TODO licence item and the rename_topic.py docstring no longer name them. No script or test read original/; ini_text.py's `unpack` subcommand reads an INI and stays. Draft entry scratch/20261019-retire-original/tooling.md. | 0 | 0 | 0 | 0 | this commit |
| A230 | 'Diez-Lenguas' Weerhat: 1910120722584628677 and 244499154941416119 (TR09_Journalist journal) go back to the Npc's single-quoted name, as DECISIONS 333 has it. The quotes are part of the Npc's name, which is a label, not a quotation. A224 had put them in double quotes under the brief, which was wrong. The open owner call is removed. None voiced. | 2 | 2 | 0 | 0 | this commit |
| A229 | Titles follow-up (coordinator, 2026-10-19). J'Zhirr takes the Npc record's spelling (304(4)) in MiscItem key_j'zhirr ("Llave de J'Zhirr") and in 3 dialogue lines (19521152372291710481, 274292533383316844, 29246122175967962), through scratch/20261019-titles/apply.py jzhirr. Ids, owners, speakers and filters keep "J'zhirr". The proper-nouns row "J'zhirr" is removed. The Gnisis names stay as they are (owner). The 3 'Diez-Lenguas' journals and the Npc name are unchanged, because DECISIONS 333 settles their single quotes; the conflict with A224's two lines is now an open owner call. None voiced. | 4 | 4 | 0 | 0 | this commit |
| A228 | tests/test_rename_topic.py: CaseOnlyTests clears every GIT_* variable before it builds its temporary repository. Inside the pre-commit hook, git exports GIT_INDEX_FILE, so the test's `git add` and rename_topic's `git mv` could write the outer repository's index. That path is relative in the main checkout and absolute in a linked worktree. Shown by running the tests with GIT_INDEX_FILE pointed at a scratch path: the file appeared before the fix and does not after it. The items held from A224-A227 move to Open owner calls. | 0 | 0 | 0 | 0 | this commit |
| A227 | Topic ids in sentence case (owner 2026-10-19; DECISIONS 185(1): the case follows the English word's own, so a mid-id English capital is lowered as in "pergaminos de intervención divina"), 12 case-only renames through scripts/rename_topic.py (A226): La lengua común, El progreso de la verdad, Metafísica divina (AddTopic in 08_Script and a tareas result script follow), Huevo del tiempo, Secretos de cocina Redoran, Thirsk, una historia, Antecedentes de la ley dwemer, Jardines colgantes, La profecía perdida, Las siete maldiciones, el extraño, ataques de durmientes (member noun, 347(2)). "Durmientes" stays: one word, and English "Sleepers" starts with a capital. 12 Dialogue records and file names (git records each as a rename), 6 AddTopic calls (3 in result scripts, 3 in Script records), 12 topics.tsv rows, 76 links.tsv rows. Links ignore case, so no line links differently. The deferred item on these ids is closed. tables/prose-plan.tsv keeps the old spellings: its selectors compare without case. | 12 | 12 | 0 | 0 | this commit |
| A226 | scripts/rename_topic.py renames a topic id by case alone (owner 2026-10-19, brief scratch/20261019-titles/brief.md): a case-only rename never writes the DELETED stub (ids compare without case, so it would delete the renamed topic) and is never refused as the reverse trap; a tracked topic file moves with `git mv`, through a temporary name when only the case changes, so the index takes the new spelling under core.ignorecase. tests/test_rename_topic.py +3; 606 tests. Draft entry scratch/20261019-titles/tooling-rename-case.md. | 0 | 0 | 0 | 0 | this commit |
| A225 | Names beside the titles rule (owner 2026-10-19, scratch/20261019-titles/brief.md), through scratch/20261019-titles/apply.py names, plus bk_vivec_no_murder and bk_vivecs_plan by hand (variety-keep). 39 records: "la batalla de la Montaña Roja" lower case mid-sentence in 18 (the book name and title line "La batalla..." keep their sentence-initial capital); "las Herramientas de Kagrenac" capitalized in 12 (bk_vivecs_plan's heading included); the 9 Wolf Queen Book names and title lines "La Reina Loba, libro N" / "Biografía de la Reina Loba" (Potema's byname, the proper-nouns row); bk_NoteFromJ'Zhirr named "Nota de J'Zhirr" (304(4), the NPC record's spelling). tables/proper-nouns.tsv gains the phrase rows "batalla de la Montaña Roja" and "Herramientas de Kagrenac". No term in terms/ or earlier entry settled either. None voiced. Held for the owner: the Gnisis pass and ledger names (the ledger cannot carry the cell name inside 31 characters); the key "Llave de J'zhirr" still has the lower-case z. | 39 | 39 | 0 | 0 | this commit |
| A224 | Cited work titles, owner rule 2026-10-19 (scratch/20261019-titles/brief.md; generalizes DECISIONS 353): a cited title is sentence case in straight double quotes; laws and charters keep capitals and take no quotes; labels (Book names, quest names, title lines) take none. Through scratch/20261019-titles/apply.py (expected-before span per record, refuses voiced and keep-listed records) plus BookSkill_Acrobatics2 by hand (spell-nofix). 120 records: 84 audit fixes (Crónicas de Nchuleft, Chimarvamidium, Libro de alcoba de Boethiah, Cuatro Esquinas de la Casa de los Problemas, El camino del peregrino, Vampiros de Vvardenfell and "volumen II", Sermones de Saryoni, Secretos de cocina Redoran, Legiones de muertos, Thirsk/Sovngarde, La guerra del Primer Consejo, Metafísica divina, Jardines colgantes, A contrapelo, Escritos de Galur Rithari, Libro rojo de los acertijos, Ley y costumbres en Morrowind, Canción del retorno, the Red Book lines and bk_redbook426); the 21 Kagrenac lines ("Libro de planos de Kagrenac", "Diarios de Kagrenac"); "papeles de hospitalidad" lower case in 5 lines; Trebonius 25870222012130220462 'Este libro, "El huevo del tiempo",'; "Enciclopedia tamriélica" (BookSkill_Alteration2); the Bosmer titles quoted in Acrobatics2, Block3, Marksman2; "Ley de Gremios" unquoted in both charters; "Diez-Lenguas" in double quotes in 1910120722584628677 and 244499154941416119; Sharn's notes '1. "Las profecías perdidas"'. Quest names and 'Casa Redoran: Informe de Shishi' unchanged. 289922690152114837 was already quoted. None voiced. Draft entry scratch/20261019-titles/decisions-titles.md. | 120 | 120 | 0 | 0 | this commit |
| A223 | Drift phase 2, commit 7 (second half), plan 4.1: scripts/check_esm_reverts.py compares every non-text value with the masters (records any master defines, cells and clones, path grids, DialogueInfo fields, info order, unpaired infos, journal indexes written). `--json` {"reverts", "drift", "stale"}; 0/0/0 now, 855 drift on the tree before A211. The structural exceptions of DECISIONS 348(3) need no row; esm-drift-keep.tsv holds the two journal slips the owner kept ('compasión' 613064632292223605, 'falso encarnado' 98417052332465). checks.py reads the new receipt and, in --staged mode, also runs it for Cell files, the keep file and dialogue whose non-text shape changed; keeps.py lists the keep file. tests/test_check_esm_reverts.py (27) and 1 more in test_checks.py; 603 tests. Draft entry scratch/20261019-eval/drift/entries/tooling-esm-reverts-drift.md. | 0 | 0 | 0 | 0 | this commit |
| A222 | 'Botas del apóstol': each re-created info once in every install (orchestrator's call). Bloodmoon.esm re-saves Tribunal.esm's infos under the same ids, and neither expansion masters the other. The Bloodmoon plugin's copies 931617458253864008 and 484428438144599013 take the Tribunal plugin's ids 2453316687458629356 and 9517257952310121711, so they override in a full install. prev_id/next_id in both plugins name the Spanish topic's ids in the English order (1972225609398918055, 29065245643252516221, 14011281241423210826); the Tribunal copies had come first (empty prev_id). The other three Bloodmoon re-saves have no Bloodmoon-plugin copy; the Morrowind plugin carries them under their own ids. Checked by scratch/20261019-eval/drift/phase2/installs.py, which replays the topic for Tribunal only (20 infos), Bloodmoon only (11) and both (20): same order as English, each once. linkmap/links.tsv drops the 7 rows of the old Bloodmoon id 484428438144599013 (the Tribunal id carries the same links). | 4 | 0 | 4 | 0 | this commit |
| A221 | Prophecy verse titles in sentence case and in quotes, owner call 2026-10-19 (amends DECISIONS 347(7)), by hand through scratch/20261019-eval/drift/phase2/titles.py: "El extraño", "Las siete maldiciones" (and "Las siete maldiciones del Sharmat", the same prophecy), "La profecía perdida". 9 lines and journal entries lose the capitals (A2_4 journal 210245154569010987 and 253481798128665567, 'Las Siete Maldiciones' ×2, 'profecías perdidas' ×3, 'siete maldiciones', A2_1 2590938892420412739); 5 unquoted title uses gain quotes ('Herramientas de Kagrenac', 'profecías Nerevarine', 'pasar la prueba', 'Primera prueba', Sharn's notes). "las Siete Visiones" keeps its capitals (264(2)); book headings that are the verse stay unquoted. None of the 14 records is voiced or keep-listed. The `Siete Maldiciones` row leaves tables/proper-nouns.tsv. Not done, for the orchestrator: the topic ids "La Profecía Perdida", "Las Siete Maldiciones", "el Extraño" (a case-only rename). Draft entry scratch/20261019-eval/drift/entries/decisions-prophecy-titles.md. | 14 | 0 | 14 | 0 | this commit |
| A220 | 'Tumbas de Skaalara' removed by owner call 2026-10-19 (vanilla parity, DECISIONS 348(3); amends 185(3)): the upstream Spanish-only topic and its one Korst Wind-Eye info 1287921638283156835 are gone, with their topics.tsv, coverage-keep.tsv and links.tsv rows. No AddTopic or test named it. The directions stay in journal BM_Ceremony1 index 20; other mentions of the place are unchanged. Draft entry scratch/20261019-eval/drift/entries/decisions-skaalara-removed.md. | 1 | 0 | 1 | 0 | this commit |
| A219 | Drift phase 2, commit 7 (first half): the stub gate, plan 4.2. scripts/check_cell_stubs.py (`just cell-stubs`): for every interior a plugin DELETEs, the union of the plugins' deleted RefNums (owner file through each file's own masters list, refr_index) covers every live vanilla RefNum (missing) and names no reference vanilla lacks or holds as another object (orphan); `--json` {"missing": N, "orphan": M}. In checks.py after esm-reverts, structural (runs when an NN_Cell file or 00_Header.json is staged), no ratchet row. 0/0 now; 5674 missing on the tree before A212. tests/test_check_cell_stubs.py (8) and 3 tests in tests/test_checks.py; 575 tests. The extended esm-reverts check (plan 4.1) is written and tested in scratch/20261019-eval/drift/phase2/ (check_drift.py, test_check_esm_reverts.py, esm-drift-keep.tsv) but not landed: it reports 5 findings (with the compasión row, 4) that wait on the owner. Draft entry scratch/20261019-eval/drift/entries/tooling-cell-stubs-gate.md. | 0 | 0 | 0 | 0 | this commit |
| A218 | Drift phase 2, commit 6, owner call F1 (DECISIONS 348 Rejected(1)): Script logic equals the masters, through scratch/20261019-eval/drift/phase2/scriptfix.py (line merge on logic; our literals kept; variable counts and list from the master; bytecode untouched, 200(4)). 10 scripts, as the plan counted: PfP_umbraScript and BAR_packrat_scr removed (unreferenced since A213); sealedTreasuryOrders, yellowBookScript, AzuraEnd (EnableTeleporting; the teleport_enabler is back since A212), bloodmoonScript, dbFixScript, plant2Script, MirisaTeleport and dariusScript (LtM_MaduraQuest) as vanilla. No literal changed. | 10 | 10 | 0 | 0 | this commit |
| A217 | Drift phase 2, commit 5c, owner call F2 (DECISIONS 348 Rejected(1)): the foreign quest content goes. Darius's 'Órdenes' 26152322701389323290 no longer sets LtM_MaduraQuest and checks MaduraRescued == 0 again; 'Órdenes' 1557214595312296170 and Greeting 5 2552425192600632346 no longer require it; Kaye's IC16_Haunting greeting 26309109213216639 no longer gives 200 gold. Filters and scripts equal Morrowind.esm; the only literal dropped is the id gold_001. dariusScript still declares the variable until the next commit. | 4 | 4 | 0 | 0 | this commit |
| A216 | Drift phase 2, commit 5b: dialogue order equals the masters' (DECISIONS 348(3)). scratch/20261019-eval/drift/phase2/orderfix.py gives each live info in the 49 flagged topics the prev_id of its nearest English predecessor (same id or refit partner; Female copies never count, and a prev_id naming a Female copy of the wanted info counts as right); ordermin.py then put back every change the order did not need. 107 prev_id changes (Morrowind 59, Tribunal 43, Bloodmoon 5); no reset, no next_id touched. The longest-run test of order.py flags the infos outside the longest English-ordered run, which is not always the wrong record: in 'anillo del brujo' the flagged Morrowind infos were right and the Tribunal plugin's first re-created info, with an empty prev_id, had jumped above them. So 53 of the changes are on flagged infos and 54 on others. order.py: 133 rows -> 2; every Female copy still follows its original. The 2 left are 'botas del apóstol': the Tribunal plugin (2453316687458629356, 9517257952310121711) and the Bloodmoon plugin (931617458253864008, 484428438144599013) re-created the same two Bloodmoon.esm infos under different ids, so both copies are live in a full install where English has one; no order edit fixes that. Effects restored include Volmyni Dral's confession, Nerile Andaren's "healer of Mournhold", Carnius Magius's own Fort Frostmoth line, Karrod's combat barks and the TR08 Hlaalu greetings. No text changed. | 107 | 107 | 0 | 0 | this commit |
| A215 | Drift phase 2, commit 5a: DialogueInfo non-text fields equal the last master (DECISIONS 348(3)), through scratch/20261019-eval/drift/phase2/dialogfix.py. 127 infos, 114 of the plan's 130 same-id RESTORE/DOUBT field rows (9 went in A211; 7 held) and the 25 re-created-info rows: the expansion reverts (the 'cazavampiros' AddTopic "futuros incentivos" ×5, 'futuros incentivos' no longer sets VA_VampHunter 100, HH_WinCamonna 100, the Dram Bero/Larrius/Therana writ gates, B2_AhemmusaSafe, Addhiranirr's Goodbyes, CountMonopolyVotes, Trebonius's "Huevo del Tiempo"/"Metafísica Divina", the HT_DwemerLaw updates, NotLocal NoLore, "Keep moving." at 10%), "Who's there?" back to Ulfgar, the orc female race hellos, the Thieves Guild bounty deal and greeting gates, and the F1 quest fixes (Caldera, Hides-His-Eyes, the dagger denials, Irarak, Tul, the scrib jelly, Ocato, Milyn Faram, Sharn, Satyana, Viatrix, Arrille, Elone, the Breton crime hello, the Nord ash hello, the Khajiit female Argonian/Bosmer clips Hlo_KF101/102). 24 Topic infos lose quest_state Restart; 'informe' 45868055315181185 gets its Goodbye. Literals added or dropped are ids only (journal, item, NPC, topic ids); no Spanish text changed. Held: compasión 613064632292223605 (kept by the brief), falso encarnado 98417052332465 (TT_FalseIncarnate 55 exists, the master's TT_Compassion 55 does not; owner), peregrinaje 389879302635925829 (equals the live 'pilgrimage' copy, TOOLING 167), and the four F2 infos (next commit). No changed info has a sound path with a key in voice/provenance.json; voice-held.md is empty. 'Elone' answers for Caius again, so linkmap/links.tsv drops the three `link Elone` rows (Arrille 16890297712091512590, 38488615252471229, Elone 57923086347817297) whose notes named this filter as the cause, and the two Talk notes lose that clause; linkmap check 0 problems, learnable 2032 ok. | 127 | 127 | 0 | 0 | this commit |
| A214 | Drift phase 2, commit 4: cells and path grids equal the merged vanilla values (DECISIONS 348(3)), through scratch/20261019-eval/drift/phase2/cellfix.py. Overrides by RefNum: the two Daedric strongholds (6 references) and the ebony shortsword at -5,-5 back in place; the 3 Tribunal same-name interiors take the master's data.grid. Clones against the English cell's merged references (union of every plugin's record of the clone): 351 reference fields (154 health_left, among them the 63 carried lights with 0 time; 101 owners, among them Caldera Mine's hlaalu guard, Dagon Fel's fryfnhild and the 79 Morvayn Manor items of F1; 91 object_count; 4 locks; 1 charge), 93 cell-data fields (91 interior data.grid, Abaelun Mine's ambient, Sarys Ancestral Tomb's resting flag and ToddTest's atmosphere), 5 moved objects (Abassel, a mud rock, the Buckmoth cell key, Thalestris, Asciene Rane), the extra furn_de_ashl_post in Arenim Ancestral Tomb removed, and Gnisis, Lower Eggmine's path grid (102 points) replaced by the vanilla grid (52). Asciene Rane's own reference in the Tribunal plugin shared refr_index 1 with a Bamz-Amschend door; it is renumbered to 14656. No text changed. | 462 | 462 | 0 | 0 | this commit |
| A213 | Drift phase 2, commit 3: every non-text record field takes its last master's value (DECISIONS 348(3)), through scratch/20261019-eval/drift/phase2/records.py; Script records wait for commit 6. 271 fields and 1 record, the plan's 42 RESTORE, 219 NOEFFECT-RESTORE and 11 DOUBT exactly: light times, the Venim chest and Anararen chest inventories, Goris, Luven, crazy_batou, paur maston (stats and 5 spells), the two Ebonheart-Mournhold travel buttons, hecerinde's restocking tools, Thalestris, dilami androm, huleeya, mebestian ence, yakov's dance mesh, the Pawnbroker services, fryfnhild, Sirollus Saccus, helljoint, skillmephala_sp, stroris_en, the three viper weapons; 37 marksman weapons, 132 beast meshes, 7 race spell orders, 4 case-only meshes, viras guls; and F1: umbra and Rat_pack_rerlas lose PfP_umbraScript/BAR_packrat_scr, Drarayne Girith is a Trader again without Pub_TelAruhn_Plot, SummonWolf/SummonBear visuals blank as Bloodmoon.esm has them, the unreferenced Bodypart A_Ice_F_gauntlet.1st removed (13_Bodypart.json is now an empty list). No text changed. | 272 | 272 | 0 | 0 | this commit |
| A212 | Drift phase 2, commit 2: the partial DELETED stubs (plan section 3, by RefNum = owner file and refr_index). 5674 vanilla references appended, deleted, to 43 stubs (Bloodmoon 34 stubs/5503, Tribunal 2/161, Morrowind 4/4), as the plan counted. New DELETED stubs: Tribunal "Ebonheart, Grand Council Chambers" (asciene rane #7404) and "Dagoth Ur, Facility Cavern" (teleport_enabler #26303); Bloodmoon "Dagoth Ur, Facility Cavern" (teleport_enabler #30809) and "ToddTest" (three test crates). The clones gain the references vanilla puts there: Tribunal and Bloodmoon re-declare "Dagoth Ur, Complejo Caverna" with teleport_enabler, Bloodmoon re-declares "Prueba de Todd" with the crates (cell data from its own master), and the Morrowind clone of Venim Manor Guard Quarters gets exquisite_amulet_hlervu1 back. stubs.py: 0 stubs short, 0 extra. No text changed. Draft entry scratch/20261019-eval/drift/entries/decisions-stubs-refnum.md. | 5680 | 5680 | 0 | 0 | this commit |
| A211 | Drift phase 2 (scratch/20261019-eval/drift/phase2-brief.md), commit 1: the A1_6 index-70 slip. 'culto de la Sexta Casa' 19596203352217613160 and 305462521182802563 wrote `Journal "A1_6_AddhiranirrInformant" 70`, an index no master or plugin defines; both now write 45 (the "smugglers" entry 5594065291889243), as Morrowind.esm does. Seven infos (those two, agente del Censo e Impuestos 28811203441048816615, Greeting 5 32854963209943687, 2450371581675710047 and 165229120911723349, Nerevarine 1309130593113325373) drop the `< 70` filter, and 305462521182802563 tests `== 60` again; filters equal the master. Text untouched, no voiced line affected. | 7 | 0 | 7 | 0 | this commit |
| A210 | The owner's calls 1-8 on the pre-release evaluation (scratch/20261019-eval/owner-calls.md), spans from an rg sweep of src/ (not only the verifier's CALL spans) through batch-extract/batch-apply. 05991ea4: (1) "tu/su/mi Lord, Dagoth Ur" -> "señor" in 21 lines; "Lord Dagoth" before a name, the epithets "el Lord Despertado" and "el Lord Loco", the Irarak and Tribunal "Lord" kept; (2) "Durmiente" lower case mid-sentence in 47 records (46 lines and bk_Dagoth_Urs_Plans), "El durmiente despierta." included (English clip only). e79676a6: (3) the five unfiltered %Faction lines say "la facción %Faction"; the twins-keep row of the Greeting 6 group stays (filtered and unfiltered copies still differ), its note rewritten. 6a348153: (4) "moverme a escondidas" in the 4 thief lines (the 2 pequeño consejo "con ocultación" lines keep their deliberate "ocultación" link); (5) "labores forzadas" -> "trabajo forzado" in 55 records (74 uses), "Pagará con trabajo forzado" too; 46 lines now link the topic "trabajo" (work, nine named speakers) by accident and carry accident rows. 034b1390: (6) "gigante de (la) escarcha" -> "gigante de hielo" in 8 records (3 Thirsk books, 4 lines, hircine1Script). (7) no change. This commit: (8) the Balmora Servicios line 238503076378412623 puts the Distrito Comercial west of the river and the Ciudad Obrera east, as bk_guide_to_balmora and both lugar específico lines do. Not applied, for the orchestrator: the topic ids "Durmientes" and "ataques de Durmientes" (a case-only rename); "Soñador(es)" capitals beside "durmientes"; a frost-giant term. No touched record has a Spanish clip or is keep-listed; linkmap check 0 problems, learnable 2032 ok. | 136 | 136 | 0 | 0 | this commit |
| A209 | The pre-release evaluation's fixes (scratch/20261019-eval/verified.md and verified.json): its CLEAR and LINK entries applied, CALL and REJECT untouched; spans through `scratch/20261019-eval/fix.py` into batch-extract/batch-apply, each span required once per plugin copy. 1c672742: sMagicFabricantID "Fabricant_summon" (Summon Fabricant spawned nothing) and sLevelUpMenu1 "Has subido al nivel" (levelupdialog.cpp adds the space). 707c00c9: 265 CLEAR entries on 270 records plus the L10n keys UntilHealed and InvertXAxis; twins-keep.tsv row for the Greeting 6 %Faction group until the unfiltered-line call. 8079b44b: the six link-changing text fixes ("Soy mercader.", "Camonna Tong", "peces carniceros", five BM_WildHunt "colaborar"). Topic renames through rename_topic.py: 61b7d182 "altos cargos" -> "lugares altos" (3 Ajira lines; the 4 "amigos en altos cargos" rumor rows became en-accident "high places"); 0b5abc2c "Informar a Caius Cosades" -> "Presentarse ante Caius Cosades" (Órdenes line, 2 Greeting 5 quotes); 019779b4 "amistad del Lord" -> "amistad del señor" (1 greeting); this commit "esta materia" -> "este asunto" (8 lines and the TR_Champion journal reworded, 6 Helseth Almalexia lines say "al respecto" so they do not link the informant topic by accident). Not applied, for the owner: the 6 BUILD entries (Bloodmoon.esm leaves the SummonWolf/SummonBear visuals empty and the plugin sets VFX_Conjure*, the reverse of the report), the 4 "Hacha. batalla" names (term berserker-silver-battleaxe.weapon) and bk_Artifacts_Tamriel "sabiduría tamriélica" (term tamrielic-lore.book). No touched record is voiced or keep-listed; linkmap check 0 problems, learnable 2032 ok before and after. | 304 | 286 | 18 | 11 | this commit |
| A208 | The four per-book notes left open in A207, by owner call 2026-10-19, all by hand. A school in running text is lower case (DECISIONS 250): BookSkill_Alchemy1 "Ningún hechizo de restauración", BookSkill_Alteration1 "La escuela de alteración trata" and "los hechizos de alteración"; no other school name in either book. The people are lower case (DECISIONS 288(2)): bookskill_long blade3 (variety-keep) "del rey tsaesci", "Las serpientes tsaesci"; nothing else in the sermon touched. "Wastes" is "los Yermos" in every other text (8 dialogue lines, bk_a1_11_zainsubaninotes and bk_a1_7_huleeyainformant): Huleeya 54798713897229548 "las tribus de los Yermos". "khan" is kept with its kh by DECISIONS 331(6), as in "ashkhan", the Nerevar retelling and Erabenimsun's "khanes de guerra": Sul-Matuul's Casa Redoran 1799429480260485692, Casa Hlaalu 1249730581815419782 and Casa Telvanni 20296190472462631138 say "khanes" (two each). All four dialogue lines are unvoiced (empty sound path); linkmap check and learnable clean. | 7 | 0 | 7 | 0 | this commit |
| A207 | Pre-release cleanup by owner call 2026-10-19 (from the audit scratch/20261019-cleanup-audit.md, a local file that is not tracked), in five commits. 6db994b2: `MW_DATA` has no default (justfile `_need-mw-data`, `scripts/voice_ui/server.py#mw_data_dir` stop with a message; README and .envrc.example say how to set it), `apply_run.sh` finds the repo root itself, `checks.py#basis` stops hashing tools/bin/tes3conv, the release openmw.cfg comments say "español" and "línea", the keeps.py docstring names the cell keep files, TODO gains the licence item. 6e01c413: removed the finished structured-term-store plan (and plans/), topic-pairings.json (no reader), the linkmap DECISIONS/TOOLING drafts and `original/Espanol - Correccion Quests.esp` (retired by DECISIONS 202; `just unpack` would have rebuilt it); linkmap/README.md open questions 3, 5 and 6 answered as recommended. cc2d1e5f: removed 21 scratch drafts byte-identical to DECISIONS 288-309, 339-342 and TOOLING 344-345, the two applied pending notes and 24 uncited archive files (20260911-prefix-link-triage.md kept: row E06 cites it). ee3601ec: `git add -f` of the 68 ignored scratch files that DECISIONS, TOOLING or STATUS name by exact path (scratch/20260924-writer25/ stays local), and 20260904-leismo.md and -dialogue-case.md restored from b9e3024c^ into scratch/archive/ under the names DECISIONS cites. This commit: run-log rows before A200 moved to docs/run-log-archive.md; the finished per-book notes cut (the four left open are kept); the closed Deferred rows removed, their loose end (sermons 8 and 30) moved to Open owner calls; Current position and the owner preamble brought up to date. | 0 | 0 | 0 | 0 | this commit |
| A206 | The owner's answers of 2026-10-16 recorded under Open owner calls: what was done (A202-A205, 9add51ad, 2d480a75), what was declined (voice units; notes on accident rows, closing linkmap/README.md open question 4; removing sermon 15's keep row; vetoes), and what stays open (No-op deletion; the player-sex smoke test, prepared in scratch/20261016-smoke/ and tracked here; 7 stale clips). linkmap/ORCHESTRATOR-todo.md section 2 marked done. | 0 | 0 | 0 | 0 | this commit |
| A205 | One-command run loop (TOOLING 345, owner's yes 2026-10-16): `scripts/pass6/run_loop.py` (`just run`). `prepare` runs make_units.sh or make_book_units.sh and writes the workflow args to tmp/runs/<name>.args.json; `finish` reads the journals, lists disputes, dry-runs every verified file, spellchecks with meta joined from the chunk, drafts the run-log row, and with `--apply` applies (per-file `--force`, gated on `--decided`) and runs checks.sh. No state beyond the args file. 11 tests; a dry run on mw-mq-04 left src/ untouched. apply_run.sh stays for hand runs until one real run goes through the loop. The loop block under Current position now uses it. | 0 | 0 | 0 | 0 | this commit |
| A204 | Tooling, linkmap step 4 by owner call 2026-10-16 (TOOLING 344; justfile and root README text in scratch/20261016-keepfiles-delete-pending.md): `topic-graph-keep.tsv` and `topic-collisions-ok.tsv` deleted, with `scripts/keep_freeze.py`, the `keep-freeze` check and its metrics branch, `batch.py#orphaned_keeps`, their `scripts/keeps.py` rows, `topic_graph.py`'s `--ok`/`--keep` (`just topic-graph` is now raw: 1496 missing, 701 stray), `linkmap seed`'s `--ok`/`--keep` (reseeding links.tsv without them is byte-identical) and `topic_collisions.py`'s `--ok` (report byte-identical, 241 hits on 113 topics). Tests follow: tests/test_keep_freeze.py removed; topic-graph exception tests removed; seed tests now cover kept en-* rows, notes and `*` rows from links.tsv; the hook test stages `dupes-keep.tsv` and `ratchet.tsv`. links.tsv is the one list of link exceptions. | 0 | 0 | 0 | 0 | this commit |
| A203 | "Lord" before a name keeps its capital in names too (DECISIONS 343, owner call 2026-10-16): "Cenizas de Lord Brinne", "Llave del cofre de Lord Brinne", the urn "Lord Brinne", "Perg. venganza de Lord Mhas", "Último baile de Lord Jornibret" (name and body heading). The term scroll-of-lord-mhas-vengeance.book follows. | 5 | 0 | 5 | 0 | this commit |
| A202 | E1 of DECISIONS 341, by owner call 2026-10-16 ("fix E1, regenerate later"): the Nord bounty greeting 295937765471428980 says "Deberían colgarlos a todos ustedes." for "They should hang the lot of you", as its female twin does. Its clip n/m/Hlo_NM019.mp3 is now stale: `just voice-stale` lists 7 clips, to be regenerated together. | 1 | 0 | 1 | 0 | this commit |
| A201 | The voiced items DECISIONS 336-340 froze for a clip, checked against DECISIONS 341's rule: apart from A199's Navaja, only DECISIONS 338's D7 was rejected as voiced. Its sound path Vo\ord\Idl_ORM001.mp3 has no key in voice/provenance.json. The Temple guard bark 2823228763200130073 mixed tú and vos in one sentence ("Sométete ... Vuestros Señores"). It now says "Someteos a los Tres, los Espíritus y vuestros Señores.", edited by hand. The verb follows the possessive, not the review's "tus": the record is keep-listed for its archaic register, and DECISIONS 338 keeps a keep-listed record's vos. The keep row stays live, and the variety stale count stays at 14. | 1 | 0 | 1 | 0 | this commit |
| A200 | Follow-up to A198: the play's Anara (playScript, Tribunal) opens with "Buenas noches, serjo." She says tú to the serjo in every other line, and DECISIONS 342 already gave her "ofrecerte"; the lone "a usted" was the last usted. voice/provenance.json has no key on ms_performers1.mp3. The sweep's side finding, English "ANARA: ..." MessageBox literals in the same script, needs no pass: all eight are commented out (`;MessageBox`), and the player never sees them. | 1 | 0 | 1 | 0 | this commit |

Runs 1-8 predate the counts in the run headers; their details are in
`scratch/archive/20260904-prose-disputes.md`. The unit partition is frozen in
`tables/prose-plan.tsv` (written once by `just prose-report
--write-plan`); do not regenerate it mid-pass, unit membership would shift.

## Queue and recorded completions

### Remaining units

Hand-kept: `tables/prose-plan.tsv` minus the runs in the run log (here and in docs/run-log-archive.md);
update it in the same commit as the run.

Required units remaining: 0 (the books finished with run B24). Optional units remaining: 189.
Next required unit: none.

| Family | Remaining | Next unit | Priority |
|---|---:|---|---|
| books | 0 | (done) | required |
| mw-voice | 143 | mw-voice-001 | optional |
| tr-voice | 21 | tr-voice-01 | optional |
| bm-voice | 25 | bm-voice-01 | optional |

The per-book notes the runs queued are done, or recorded in DECISIONS
283-313 (git history keeps the notes). The last four were fixed in A208;
none is open.

## Deferred items

Each has an owning DECISIONS entry; close it by doing the work, updating the
entry's status with a new entry (never edit an old one) and removing the row.

- No-op records (DECISIONS 204): 4574 records byte-identical to their last
  English master stay in the plugins until the coverage pass is closed;
  deleting them fails `just coverage` (2727 en-only) and a gate that accepts
  absence would hide untranslated names. Revisit after coverage. Owner's
  call, 2026-09-11.
- Voice units: optional, not planned; outside pass 6's done test
  (DECISIONS 311). Run them with the same workflow and brief if a later
  pass reaches them.

## Open owner calls

### Waiting on the owner (from 2026-10-15)

The owner is back and answers questions interactively; ask one call at a
time, with a recommendation and the option rejected (AGENTS.md). This list
keeps what is still open. Wording and register calls are the editor's;
destructive steps, rows of the two protected lists, and reversals of an
earlier owner call go to the owner.

Owner answers of 2026-10-16 (asked interactively): the keep files deleted
(A204, TOOLING 344); the owner's README edit committed (9add51ad) and the
pending README text applied (2d480a75); "Lord" capitalized in names
(A203, DECISIONS 343); E1 fixed now with its clip regenerated later (A202);
no notes on accident rows (linkmap/README.md open question 4 closed as
the README recommends); the run loop built (A205, TOOLING 345); the
voice units not run; sermon 15's stale variety-keep row kept; no veto of
the editor calls below. Still open:

- No-op records deletion (Deferred items, DECISIONS 204): the owner said
  keep waiting (2026-10-16). Revisit at the end of the project.
- Player-sex split (ROADMAP Deferred, DECISIONS 243). The design is
  `scratch/20261015-player-sex-split-design.md`. Step 0, an in-game smoke
  test only the owner can run, is prepared: `scratch/20261016-smoke/STEPS.md`
  (a separate test plugin with one female-only greeting for Ra'Virr in
  Balmora, and an `Espanol - Morrowind.top` with an ASCII and an accented
  row; src/ and the build untouched). After it, the design's four
  questions, each with a recommendation:
  1. Lost links: `@word#` with a `.top` file (recommended) or a silent
     AddTopic. The first supersedes 243(2) with a new entry.
  2. Scope: split the Voice lines too (recommended) or leave their 562
     masculine.
  3. Prophecy titles for a female player: "la Encarnada" / "la Elegida"
     (recommended) or a fixed masculine title.
  4. Storage: a stored female copy gated against the masculine line plus a
     substitution table (recommended), or a copy generated at build time.
- 36 Lessons address, left from the meaning review (DECISIONS 336, 337),
  not blocking: sermon 8's Nerevar addresses Ayem in tú, a mortal to a
  goddess, where 158(1) gives vos; sermon 30's City-Face addresses Vivec
  in tú (kept, the pair is consistent).
- Voice clips: `just voice-stale` lists 7 clips (the 6 from earlier
  passes and n/m/Hlo_NM019.mp3 since A202), to regenerate together when
  the owner next runs voice.

Editor calls made while the owner was away (to 2026-10-16), open to veto
(each reversible with a new entry):

- DECISIONS 337, the largest edit to protected text in this stretch: the
  36 Lessons were read again sentence by sentence against the English and
  about 300 meaning errors were fixed by hand in 41 keep-listed records
  (reversals, wrong subjects, false friends, misread idioms), with one
  word per image across the series ("Rostro de Agua", "el simulacro",
  "tablilla"). The evidence is tracked: scratch/20261016-lessons-review-*.md,
  scratch/20261016-lessons-rulings.md, scratch/20261016-d337-notes.md.
  Sermon 15's Vivec now uses tú to the Hortator (158(1)), and its
  variety-keep row goes stale; the owner kept the row (2026-10-16).
- DECISIONS 338: the other protected records got the same meaning read
  (13 fixes). The address ruling: 158(1)'s tú/vos/vosotros rule governs
  the 36 Lessons; elsewhere a keep-listed record's archaic vos is kept as
  written (bk_LegendaryScourge, as run P01 kept it; the mother and son of
  BookSkill_Athletics1; Nerevar and Dumac in bk_vivec_murders; the frost
  atronach). The alternative is to apply 158(1) to every keep-listed
  record (the spans are in scratch/20261016-protected-review-b.md).
- DECISIONS 342 reverses one item of 339: Mehrunes Dagon's Say line now
  says "digno portador de la Navaja de Mehrunes". 339 had frozen "del
  Navaja" on the belief that the line had a clip, but provenance.json has
  none, so 341's rule applies. It is the editor's correction of the
  editor's own ruling. The other 99 dropped minor items are listed with
  their reasons in scratch/20261016-minor-sweep.md.
- A201 reverses 338's rejection of D7 for the same reason: the Temple
  guard bark has no clip. It now says "Someteos a los Tres, los Espíritus
  y vuestros Señores." The alternative is review B's tú ("Sométete ... y
  tus Señores"), which would leave the record's variety-keep row stale.
- DECISIONS 317 supersedes 76(3): "Lady Barenziah" and "Lady Almalexia"
  replace "la señora X". 76(3) had declined entry 46's "Lady" licence on
  purpose, so this reverses a considered ruling, not a slip.
- DECISIONS 316, Pride grace: "y los haré valer, a ellos y a mis antiguos
  derechos" (the researcher's option a) over "y me afirmaré en ellos".
- DECISIONS 319(1): the witches' "the Lord Hircine" is "Lord Hircine",
  not a devotional "el señor Hircine".
- DECISIONS 318: the two quest names "Templo: La gracia del valor/de la
  audacia" lose their article, as the English and the other five.
- DECISIONS 329: "master of security" (Hecerinde, the South Wall quest) is
  "maestro de la seguridad" everywhere, as the quest title and journal
  already had it, not "jefe de seguridad".
- DECISIONS 331: the five Tribunal "Hand X" NPC names are "Mano X";
  "golem" is "gólem" by the DLE spelling; English interjections become
  Spanish only on unvoiced lines, so 11 voiced barks (Hiss, Hah, Oomph,
  Humph) keep their English with their clips.
- DECISIONS 333, banners: entry 215 ("the Vivec district signs carry their
  cells' names") is read as covering every shop banner, so 55 Activator
  banners went back to their cells' Title Case, reversing the DECISIONS
  26/30 sentence case on those records, and `sentence_case.py` now keeps
  them. The likeliest veto: the alternative is banners in sentence case
  that differ from their cell only in case.
- DECISIONS 333, cells: "Balmora, Gremio de la Morag Tong", "Tel Branora,
  Mazmorras de la Torre", "Tel Vos, Mazmorra", "Ebonheart, Misión
  argoniana", and the feminine "Milie Hastien: Ropera Exquisita" for a
  female shopkeeper.
- DECISIONS 333, "Jon Buhonero": the Choice follows the NPC record and its
  journals; the alternative is restoring the English surname "Hawker"
  everywhere.
- DECISIONS 335: "Alfhedil Taja-Elfos", "Livia la Roja", "Arroyo-Turbio"
  (Breech-Star kept in English, as 155(9)); the ship "Bella Helas";
  "Brea de tumba" for Gravetar, a coinage; the engine strings
  "Preferencias" (the widest tab label; unseen in game) and "Habilitar
  control", LatAm "control" over peninsular "mando".
- DECISIONS 336: meaning fixes in seven keep-listed books (sermons 3, 10,
  17, 19, 26 and 32, and bk_manyfacesmissinggod), made by hand after the
  length and negation screens; the sermons keep the register of entry
  158.
- DECISIONS 330: the Imperial greetings' "Drake" is "Draque" ("Draque y
  Dragón", "Salve bajo el Draque"), the coin's word, which is itself the
  dragon; and Ennbjof's "old reaver" is "viejo asolador", the reaver.npc
  word, not raider's "saqueador".

Rows of the two `Type:id` lists that no longer excuse what they were written
for (TOOLING 181). They are a call rather than a finding because those files
are also the tree's registry of records no script may rewrite (`just replace
--exclude`, `lint-fix`, `batch.py` and `sentence_case.py` all read them), so a
row can stop excusing a hit and still be earning its place:

- `variety-keep.txt`: closed (owner call, 2026-09-11). The rows with no
  peninsular usage left stay as protection: 11 on 36 Lessons volumes and 3
  books P01 reviewed by hand, 14 in all (`ratchet.tsv` row `variety stale`
  explains each). `just variety` keeps printing them and that is expected.
- `spell-nofix.txt`: closed. The 16 rows counted as no longer needed were
  stale only because `spell-allow.txt` also carried their misspellings;
  after the allow-list sweep (261fcea4) the nofix rows are again the only
  thing keeping those records quiet, so all 28 rows stayed. Owner
  2026-09-23: the row for DialogueInfo:32065163782607818 (no misspelled
  word) is dropped; 30296141122756419159 stays. 26 rows now (P01, 12c02d3c,
  touched it last).

Noted, not a call: nothing in the release sets `preferred locales`, so a
player installing it picks "español" once from the Language dropdown, which
now lists it (LEEME.txt says where). The release folder is a plain data
directory, not a config directory, so a `settings.cfg` in it would not be
read; presetting the locale would mean one more line for the player to paste
into their own settings.cfg. Worth raising only if the dropdown proves too
obscure.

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
