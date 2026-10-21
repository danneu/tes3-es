# STATUS.md

The working board: what is in flight, done, queued and deferred.
docs/ROADMAP.md keeps the passes and their done tests; docs/DECISIONS.md
and docs/TOOLING.md keep the why. Every agent reads this file first, and
subagents edit it when they finish or defer something. Update it in the
same commit as the work. Plain ASCII except Spanish text.

## Current position (2026-10-20)

Every numbered pass in ROADMAP.md is closed, and so is the engine UI track
(`layers/core/assets/l10n`, DECISIONS 145, 147, 148; TOOLING 146).
Release 0.0.4 is built (`tes3-es-0.0.4.zip`), a private build for testers.
It restores names to the 38-character cap (DECISIONS 377) and lowers
honorifics before a name (DECISIONS 378, 379); 0.0.3 added the project's
own font (TOOLING 374); 0.0.2 renamed the plugins to
`Morrowind (es).esp` and so on (TOOLING 370).

Settled on 2026-10-20: the targeted review of the never-reviewed text
(DECISIONS 359) and its follow-ups (DECISIONS 364); stage directions stay
directions (DECISIONS 360, amends DECISIONS 194(1)); "ratón" for the mouse
(DECISIONS 361); the `just ctx` FactionRankDifference gloss (TOOLING 362);
"Cazador de brujas" (DECISIONS 363); "Rasgos", "Levedad", "Cerradura" and
"¡Ja!" (DECISIONS 365); the paste-block install (TOOLING 366); the
per-layer version and the loose-file release (TOOLING 367, its version part
now in `layer.toml`); DIGEST.md and its gate (TOOLING 368); the layer-first
layout (TOOLING 369); the "<master> (es)" plugin names (TOOLING 370); the
project font, so "¿", "¡" and "Ñ" show in game (TOOLING 374).

Open: everything blocked or deferred is in "Open owner calls"; read it
first.

A run goes through `just run` (TOOLING 345). For books, use the combined
brief `docs/briefs/20260924-books-brief-combined.md` (the books brief
`docs/briefs/20260909-books-brief.md` plus
`docs/briefs/20260924-books-brief-addendum.md`):

    just run prepare book <from> <to> --brief docs/briefs/20260924-books-brief-combined.md --what "books (...)"
    # Workflow translate-batches, args: the JSON prepare wrote (tmp/runs/book-<from>-<to>.args.json)
    just run finish tmp/runs/book-<from>-<to>.args.json   # disputes -> tmp/runs/<name>.disputes.json, dry-run, spelling, draft row
    # dispute review: an Opus agent decides each dispute and patches the verified files
    just run finish tmp/runs/book-<from>-<to>.args.json --apply --decided   # apply, then the check set

Pass 7 set names with `docs/evidence/A256/20260911-pass7/apply_names.py`;
DECISIONS 152-159 cite it by its old path, tmp/pass7/apply_names.py.

## Run log

One row per run, newest first. Rows before A200 are in
docs/run-log-archive.md. The commit column names the commit that added the
row; its message and diff hold the details, and the cited entry holds the
why.

| run | scope | units | accepted | corrected | disputed | commit |
|---|---|---|---|---|---|---|
| A344 | Player-sex workflow run `ps-p3`, prepared (DECISIONS 388, 390, 393; TOOLING 395; the brief's steps 1-6): 397 lines, 404 female-twin items (380 text, 24 Choice scripts) in 10 chunks, `tmp/batches/ps-p3.000-009.json`, args `tmp/runs/ps-p3.args.json`, male ids `tmp/runs/ps-p3.male-ids.txt`. Scope, in order: the 4 lines `ps-p2` held out, which TOOLING 395 now allows (940215053234113895 in Greeting 9, and 1733911399141146687, 19816109801401511688, 1585629843039518751 in "unirte a la Casa Hlaalu"); the Topic lines, whole topics, most lost links first, then the largest topics (164 topics, 391 lines with the Hlaalu 3); the 5 Persuasion lines. No line is voiced. 1733911399141146687 also sits in "unirte al Gremio de Magos" and is split there too; its two output entries need `meta.topic`, or apply refuses the bare id, so the brief now says so. Held out: 6 lines with six filters, 1 speaker-sex pair (2 lines), and 13 false hits: a third person in "para ser orco/argoniano", "para ser uno de esos magos" and "no es bienvenido" (26624166663096021116); "Mi amigo, Jobasha" four times and "Mi amigo, Senilias"; the noun "Durante eras" with a generic "un líder así" (2454723999293124932); "ser objetivo de ejecución"; the speaker's own "¿Necio?"; and "estúpido" said of a husband. Split and undone again, since the checks or the rules refuse them: Dagoth Gares's sermon 14148643117627102 ("si eres digno"), which `variety-keep.txt` names, so no script edits it, and its twin fails `variety` on "compartisteis"; 1882929519273112565 ("Tú te lo pierdes, amigo"), whose twin copies a vanilla script that writes the undefined journal index mv_slavemule 40, which esm-reverts excuses on the male line only; and 19449303251641231983, an INFO id Bethesda reused in "Artes marciales sanguíneas" and "Custodia sanguínea", where the split makes esm-reverts pair the Custodia line with the other topic's English and report its filter as drift (`player_sex unsplit` refuses an id two rows name, so a scratch script undid both). Each file is back at HEAD; the last two wait for a tool fix. Kept, though their flagged hit is false: 440036312672719594 and 245241511606228428 ("Tú eres ese líder"; `ps-p2` dropped them), 2691292701868521581 (the shared "¿Listos?") and 25957384358973147 (its Choice label; "no es bienvenido" stays). The chunks follow the run order, keep every topic whole and every group of lines with the same English in one chunk, and each has its own journals file. Only 940215053234113895 keeps a marker (`@forastera#`): the draft's other 26 ("@mi amiga#", "@ser curada#", "@eres la Elegida#") name no `link` row and become plain words. No phrase-forms row is seeded, since "forastera" has one. Draft swaps that are not the player are reverted in the twin: the trader's "sea amigo tuyo" (2), Ahnassi's "un amigo", "no es bienvenido", "su hermano Ranus", Nels Llendo's "muy buen amigo", and the speaker's "soy el señor". 36163026617241160F takes the reviewed wording of its twin 1051627123405714789F, "Ahora eres archimagíster de la Casa Telvanni.", so the `twins` gate holds, and is synced. The brief gains the provenance key, the `spell-allow.txt` feminine, the `meta.topic` rule and the editor's rulings of A343. 16689258602436323803F needs no change: two separate "eres" clauses are fine. The twins' text is the unreviewed draft; apply, `unsplit` and `sync` follow the run. After it, the scan lists 1017 lines (Voice 492, Greeting 370, Topic 155). | 169 | 0 | 0 | 0 | this commit |
| A343 | Player-sex workflow run `ps-p2`, applied (DECISIONS 388, 390, 393; the brief's steps 7-9): translate-batches on `docs/briefs/20261021-player-sex-brief.md`, Opus writers and verifiers, the 381 female twins of A341 in 10 chunks. 208 twins changed from the draft and 173 were already right. No note says "unsplit:", so no pair is undone. The run feminized the 127 twins the draft had left equal to their male line ("lista", "preparada", "@asustada#", "@lista para partir#", the Thief barks' "ladrona", the Attack and Flee barks), fixed the draft's half-swaps ("Eres una extranjera", "una @amiga del clan#", "una @forastera#", "la Elegida de Azura y la salvadora", "Tú, mi amiga, estás @infectada#", "hueles a intrusa", "no eres orgullosa") and kept masculine what is not the player ("ese amigo especial de Crassius Curio", "ganarás un amigo", "los dunmer forasteros", the speaker's "Soy viejo"). Rank lines reworded under 393(4): "Ahora eres gran maestro", "Ahora eres archimagíster", "Ahora eres %PCRank", "Eres maestro del Gremio", "eres caballero del Dragón Imperial", "nombrarte %NextPCRank", and 234912026478963047F "Eres de los %PCRanks más prometedores". Disputes (editor): 13745379721786468F keeps "Eres un perro", a fixed insult, since "perra" is a slur; only "extranjera" agrees. 200032101391514425F reads "Como ya eres archimaestro de la Casa Redoran, serás la adalid", with no article before the rank. 302023902120415873F reads "Formas parte del consejo, como yo, y eres amiga de Athyn Sarethi", so "amiga" shares no predicate with the rank. The verifiers' 3 corrections stand. Where the male line says "el elegido", the twin says "la Elegida", the form 388(4) gives. 381 pairs synced, 579 in all. The writers appended three phrase-forms rows (asustada, infectada, lista para partir); all are used, so none is pruned. "grandota" joins `spell-allow.txt`. For the editor: 16689258602436323803F still reads "Eres consejero y eres nuestra adalid", the shape 302023902120415873F was reworded away from. | 61 | 375 | 3 | 3 | this commit |
| A342 | Player-sex tools after the prep of `ps-p2` (TOOLING 389, 394; the three gaps of A341). `player_sex split` and `unsplit` follow the prev_id links, as the engine orders infos (OpenMW f4bec414, `components/esm3/infoorder.hpp#InfoOrder::insertInfo`), not the next record of the file: they repoint only the lines of the male line's own topic file whose prev_id names it, and leave a link to another plugin's line alone (688666531463814199 keeps the Tribunal prev_id 86952829776707818). `split` refuses a male line that a later plugin redefines, or that a later plugin chains a line after while the split would move a line of its own file after the twin; a later master's line that keeps the male line as its prev_id is safe, since the new twin lands right after its male line. The `player-sex` gate's `order` takes the same rules, and esm-reverts checks that every twin follows its male line in the merged order (`.prev_id(split)`). esm-reverts keys a plugin's infos, copies and splits by (topic, id), so a split in a topic whose INFO ids Bethesda reused elsewhere is no drift. In-memory `unsplit` of all 579 pairs gives 75 files whose id order, prev_id, next_id and filters equal 89124233, before any split; no other file changes. In a scratch copy, the 4 lines held out of `ps-p2` (940215053234113895 and the Hlaalu 1733911399141146687, 19816109801401511688, 1585629843039518751) split with 0 gate problems and 0 drift, and Greeting 9 merges as 940215053234113895, its twin, 159632969214530224. No record changes. | 0 | 0 | 0 | 0 | this commit |
| A341 | Player-sex workflow run `ps-p2`, prepared (DECISIONS 388, 390, 393; the brief's steps 1-6): 381 female twins in 10 chunks, `tmp/batches/ps-p2.000-009.json`, args `tmp/runs/ps-p2.args.json`, male ids `tmp/runs/ps-p2.male-ids.txt`. Scope, in order: the "forastero" lost-link lines left in Greeting 9 (66) and Greeting 1 (16, with "eres el elegido", "asustado", "infectado", "listo para partir"); every Topic with a lost link, whole (57 topics); the Voice topics Thief, Attack, Flee and Intruder without a Spanish clip. Added by hand, though the rank rule drops them: 302023902120415873 ("amigo de Athyn Sarethi") and 16689258602436323803 ("nuestro adalid", "el nuevo %NextPCRank", to reword under 393(4)); and the existing twin 234912026478963047F ("una de los %PCRanks"), which 393 leaves to this run. Held out: 9 lines with a Spanish clip (Attack 8, Hit 1), 3 with six filters, 3 speaker-sex pairs, and 9 false hits (a third person in "para ser argoniano/bárbaro/orco", "Mi amigo, Jobasha" twice, the noun "Durante eras" three times, Dagoth Ur's "Eres un testarudo, Nerevar"). Split and undone again, since the checks refuse them: 940215053234113895 (Greeting 9), after which Tribunal chains its own 159632969214530224, so the merged order would put that line between the male line and its twin; and 1733911399141146687, 19816109801401511688 and 1585629843039518751 ("unirte a la Casa Hlaalu"), INFO ids Bethesda reused in another topic, which `check_esm_reverts` keys by id alone and so reads as drift. Both wait for a tool fix. A third tool gap shows there: `player_sex split` takes the next record of the file for the male line's chain partner, so it rewrote the prev_id of 688666531463814199, whose prev_id names the Tribunal line 86952829776707818, and `unsplit` did not restore it; that prev_id is restored by hand, and every other changed file's chain matches HEAD apart from the twins. The chunks keep each group of lines with the same English in one chunk. The draft's markers are trimmed to the line's `link` rows: 13 "@eres la Elegida#" and 6 "@mi amiga#" become plain words, and Ahnassi's two "@mi amiga# MUY especial" become "mi @amiga MUY especial#". phrase-forms rows "amiga MUY especial" and "eres la Elegida". Two draft swaps that are not the player are reverted in the twin and synced: "la cota de malla del señor" (1609492421035532449F, a topic name) and "tu señor" (11947179366161203F, the player's lord). The term exception `recall.legacy` of 20813494252707603 is copied to its twin. The brief gains two editor notes: a rank-like word that addresses her follows her sex, and "miembro" stays. The twins' text is the unreviewed draft; apply, `unsplit` and `sync` follow the run. | 61 | 0 | 0 | 0 | this commit |
| A340 | Player-sex tooling after the pilot `ps-p1` (TOOLING 392; DECISIONS 390(6), 393). `player_sex_scan` reads the rank names from the Faction records and drops a bare predicate that is one ("cuando seas consejero"), drops an article and a noun of one gender ("eres un peligro", "eres el único caso"), and leaves out a line whose `SameSex` filter and known speaker already fix the player's sex, listing the female-only ones to fix in place (19821293371703031681, 23507190521698815597). Full scan 1842 -> 1792 candidates. New `player_sex unsplit` undoes pairs (every current pair round-trips to its pre-split record); `sync` and `unsplit` take `--ids-file`, and `sync` refuses an id no row names. `just run finish` counts chunks and "unsplit:" notes and lists the latter in `tmp/runs/<name>.unsplit.txt`; batch twins keep their stored id ("...F", not "...f"); the workflow's meta no longer says Sonnet writers. Brief: step 4 seeds only the draft's forms, steps 7-9 use `unsplit`, and it points to DECISIONS 393. No record changes. | 0 | 0 | 0 | 0 | this commit |
| A339 | Player-sex workflow pilot `ps-p1`, applied (DECISIONS 388, 390; the brief's steps 7-9): translate-batches on `docs/briefs/20261021-player-sex-brief.md`, Opus writers and verifiers, 5 chunks, 196 female twins. The writers fixed the draft's half-feminized twins ("Bienvenida, hija mía", "Bienvenida, oscura", "la/una @forastera#", "una forajida", "aquejada", "la Nerevarine" per 390(1)) and kept what is not the player masculine ("Mi señor ashkhan", "Soy sanador", "te hayas curado", generic plurals). 94 twins changed from the draft, 102 already right. Seven pairs marked "unsplit:" are undone (twin, PcSex slot, chain, table row): the speaker-sex pair 2332118487701510594, two lines with no gendered word (1437410127118847631, 64112221151328222) and four whose only gendered word is a rank name kept under 390(6) ("archimago", "consejero", "hermano de la Casa", "clérigo"). 189 pairs stand, synced. Disputes (editor): 1856071151271028892F takes "¿cómo puede una @forastera# ser la Nerevarine?", since the question is about the player; the five "Hey! Good-looking... No, chump, not you" barks keep "Guapa... No, boba/tonta, tú no", since the gag needs the player to think the call was for her. Five unused phrase-forms rows pruned (Ser curada, archimaga, Archimaga, Ascendida a operativo, falsa Encarnada). Also fixes `.claude/workflows/translate-batches.js`: backticks inside a template literal ended it early and the script did not parse. | 11 | 189 | 0 | 6 | this commit |
| A338 | Player-sex workflow pilot `ps-p1`, prepared (DECISIONS 388, 390; the brief's steps 1-6): 196 lines of Greeting 2, 4, 6 and 7 (whole), Greeting 5 (its 71 "forastero" lost-link lines), Voice Hit and Idle, and the Topics "tareas", "hermano necesitado", "Maleficio negro" and "n'wah debe morir". Held out: the Spanish clip, the six-filter line and the speaker-sex pairs of those topics; Dagoth Ur's "Eres un testarudo, Nerevar" (Hit) and the two "para ser forastero" lines about sera Synnolian (Greeting 5), which do not describe the player. Each pair is made from the mechanical draft (`player_sex draft`, then `split`), so the twins' text is not reviewed Spanish yet; the draft's `@mi amiga#` in Greeting 2 (no "mi amigo" link) is plain "mi amiga". phrase-forms rows "Forastera" and "ser curada". The chunks are `tmp/batches/ps-p1.000-004.json`, the args `tmp/runs/ps-p1.args.json`; apply, `player_sex sync` and the removal of "unsplit:" pairs follow the run. | 11 | 0 | 0 | 0 | this commit |
| A337 | The unit tests that run git in a throwaway repository (`tests/test_run_loop.py`, `tests/test_rename_topic.py`, and the commit-gate tests) run it with no GIT_* variable and no global or system config (`tests/fixture_layers.py#isolated_git_env`); a regression test runs them with GIT_DIR and GIT_INDEX_FILE aimed at a sentinel repository and requires it untouched. | 0 | 0 | 0 | 0 | this commit |
| A336 | The commit gate orders saved receipts by their mtime, as `--ratchet` does: a run-loop receipt is named after its run, so name order put it first and the gate's refusal cited it as the newest. | 0 | 0 | 0 | 0 | this commit |
| A335 | Spell skips `nix develop` when the current shell's hunspell and DICPATH are the store paths the flake pins (`tools/checks/spell_env.py`, the dev shell's values cached in tmp/ by the sha of flake.nix, flake.lock and nix/); otherwise it enters the dev shell as before. Same report; saves the dev-shell entry, 0.4-1 s per run on a clean tree and up to 7 s on a dirty one, where nix first copies the checkout into the store. | 0 | 0 | 0 | 0 | this commit |
| A334 | The pre-commit hook runs no check (owner ruling): `just check` runs the unit tests and every check and records the tree it verified and the outside inputs (MW_DATA masters, tools, Python and just versions, the OpenMW reference); the hook (`runner --staged`, `tools/checks/runner.py#commit_gate`) passes only when the working tree equals the index with no untracked check input and a passing full receipt verified exactly the index's tree under the same outside inputs, else it refuses and says what differs. The staged check selection is gone. Needs a TOOLING entry, its DIGEST line, and the README and AGENTS.md hook lines updated. | 0 | 0 | 0 | 0 | this commit |
| A333 | Check-set speed, same output: `esm-reverts` skips the tolerant walk for equal values and keeps the dialogue order as a linked list (16.7/16.1 -> 10.1/10.6 CPU-s); it, `linkmap-learnable` (9.8/9.8 -> 5.1/5.9) and `twins` (9.1/9.3 -> 5.4/4.8) read each input once instead of two to five times. Reports byte-identical. | 0 | 0 | 0 | 0 | this commit |
| A332 | Check-set speed: `cell-parity` scores only the renamed Spanish interiors that share a reference with an English interior (an inverted index in `tools/checks/cell_parity.py#pair_cells`), 28.3/30.2 -> 8.2/8.3 CPU-s, same pairs on the real tree. | 0 | 0 | 0 | 0 | this commit |
| A331 | Hook fix: the pre-commit hook runs the unit tests without the GIT_* variables git sets for it (`tools/checks/runner.py#unit_tests`). `tests/test_run_loop.py` runs `git add` in a throwaway repository and, through the inherited GIT_INDEX_FILE, staged its fixture paths in this repository's index. | 0 | 0 | 0 | 0 | this commit |
| A330 | Player-sex brief, lessons of the pilot (A329): the orchestrator seeds phrase-forms rows for both cases of every lost-link topic of a run, not only the forms the draft wrote; a writer checks that a form has no row before appending one, since a phrase twice breaks every dry-run; "la Nerevarine" waits for an owner ruling, so twins keep "el Nerevarine" until then. `player-sex-words.tsv` drafts "amigo del clan" as `@amiga del clan#`. | 0 | 0 | 0 | 0 | this commit |
| A329 | Player-sex split pilot (DECISIONS 388), by hand on the brief's round trip: the ten candidates of the Urshilaku topic "habla conmigo" (none voiced) are split, each male line taking `PcSex` 0 and its twin `<M>F` the feminine: "Bienvenida, @amiga del clan#", "@Amiga del clan#. Bienvenida.", "eres amiga de nuestro clan", "No tienes posición entre nosotros, @forastera#" (2), "Muy extraño, @forastera#", "Eres @forastera#" (2), "Eres educada y cortés, para ser @forastera#", "asesina" (2) and "podrías ser la Nerevarine" (388(4) by analogy; an owner call). The generic "que un forastero hable con un ashkhan" and the plural "los forasteros" stay masculine. Three phrase-forms rows (forastera, amiga del clan, Amiga del clan); `just build` writes them into each plugin's `.top`. | 10 | 10 | 0 | 0 | this commit |
| A328 | Player-sex split pass, its brief and candidate list (DECISIONS 388): `docs/briefs/20261021-player-sex-brief.md` for translate-batches. The batch items are the female twins' text (and Choice scripts), made before the run from the `draft`; each carries `pair`, whose male text is read-only. The brief says which lines qualify, the agreement chain to feminize, what stays (the male line, prophecy verses, rank names, lines with a Spanish clip), the `@word#` rules (only where a `link` topic is lost, only in a twin's Topic, Greeting or Persuasion line, one phrase-forms row per shown form), the verifier's word-by-word check against the male line, and the run by hand (`just run prepare` cannot build these chunks; apply, then `player_sex sync`, then the checks). `tools/checks/player_sex_scan.py` regenerates the candidates (the T58 heuristic on the layer layout; columns for clip, full filters, speaker-sex pairs and lost links) and the twins' batch-extract report: 2041 lines today (Topic 867, Greeting 607, Voice 562, Persuasion 5), 366 with a lost link. Needs a TOOLING entry and DIGEST line. | 0 | 0 | 0 | 0 | this commit |
| A327 | Player-sex split tooling, part 4 (DECISIONS 388(3)): voice_stale skips a female twin, which plays its male line's clip, so its feminine text is not a stale clip; a changed male line still is. Needs a TOOLING entry and DIGEST line. | 0 | 0 | 0 | 0 | this commit |
| A326 | Player-sex split tooling, part 3 (DECISIONS 388(2)): every text tool reads `@form#` through `tools/tree/markers.py`. `protect.hyperlinks` mirrors `parseHyperText`: an explicit link opens the topic phrase-forms.tsv maps its form to, and the keyword walk runs only between markers; topic-graph, linkmap, topic-collisions (which skips explicit links), link_marks and `Vocabulary.topics_in` use it. spell, variety, typography, glyphs and lint read the shown text. ctx prints the other half of a pair and each explicit link with its topic; batch-extract gives a half a `pair` object, and batch-apply refuses a marker outside a female twin's spoken line. rename_topic keeps phrase-forms.tsv in step. Needs a TOOLING entry and DIGEST line. | 0 | 0 | 0 | 0 | this commit |
| A325 | Player-sex split tooling, part 2 (DECISIONS 388(2)): the explicit-link table `layers/core/tables/phrase-forms.tsv` (phrase, topic, note; empty until a twin carries a marker), `python3 -m tools.links.phrase_forms build` writing every row into each plugin's `out/core/<plugin>.top` (Windows-1252, TAB, CRLF, byte-equal to the smoke test's file), and the `phrase-forms` gate in the check set: a marker only in a female twin's Topic, Greeting or Persuasion line, never in Voice, journal, script or book; every marker mapped; every row's topic live, encodable and used. The parser `tools/tree/markers.py` mirrors `parseHyperText`. `just build` and `just release` still need the recipe lines that call the writer and copy the files (an owner edit). The smoke test proved `Espanol - Morrowind.top`; the real name `Morrowind (es).top`, with parentheses, is still unproven in game. Needs a TOOLING entry and DIGEST line. | 0 | 0 | 0 | 0 | this commit |
| A324 | Player-sex split tooling, part 1 (DECISIONS 388): the pair table `layers/core/tables/player-sex-pairs.tsv` (empty: no line is split yet) and its gate `player-sex` in the check set (`tools/checks/player_sex.py`: the twin `<M>F` right after M, `PcSex 0`/`1` in a new last slot within six, the halves equal but text and shown script literals, the prev/next chain, a recorded hash per half so an edit to one half alone fails, an orphaned or unlisted twin), with `sync` to accept a reviewed pair, `split` to make pairs from reviewed text, and `draft` with the substitution table `player-sex-words.tsv`. align.py pairs a female twin with its male line's English (match `player-sex-copy`, also for the four-way speaker-and-player chain) and signs a split male line without its added filter, so the 3070 lines paired by filters keep their English; esm-reverts, dupes, topic-graph, topic-collisions and linkmap accept the split; twin-drift compares female twins only with each other. Needs a TOOLING entry and DIGEST line. | 0 | 0 | 0 | 0 | this commit |
| A323 | DECISIONS 386(2) follow-up: the quest prose that quotes a Sanguine belt (and Linus Iulus's stendarran belt) says "cinturón de ..." like the item name, in 38 dialogue lines across 24 files; none is voiced. A generic "el cinto" that names no item stays. The three belt term rows move "Cinto de ..." from accepted alternatives to `rejected`; `belt.legacy` keeps "Cinto" for the generic prose. Five `_note` lines stop citing the 38-character cap and cite DECISIONS 386 instead (width budget for two weapons and two spells, no list limit for the apparatus). | 43 | 43 | 0 | 0 | this commit |
| A322 | DECISIONS 386(2): names that no clipping list shows regain the full form the 38-character cap had cut. The Sanguine wisdom rings say "Anillo de saber transcendente/transfigurante sanguíneo" (the owner call closes); the ten Sanguine belts say "Cinturón" (their term rows follow and keep the "Cinto" form as an accepted alternative, because the quest lines and journals say "el cinto de ..."); eleven keys regain "de" and their articles ("Llave de celda del Ministerio de la Verdad", "Llave de la torre de vigilancia de Pelagiad", "Llave de celda de la prisión de Buckmoth/Hawkmoth", "Llave de esclavo de la Posada del Portal", ...); the Fighters and Mages Guild supply chests regain "del"; the 141 Fortify, Restore and Resistance potions regain "Poción de" (DECISIONS 225's overflow rule no longer applies), the shock family with "a la electricidad" like its fire, frost and poison siblings. The `_note` lines that defended the cap (supply chest, belts, the implied "Poción") go. | 166 | 166 | 0 | 0 | this commit |
| A321 | Name width gate (DECISIONS 386): `just lint` measures a name that a clipping list shows in pixels in the shipped font and counts one wider than its narrowest list as a name issue (`name-shape.width`; `tools/checks/name_width.py`, budgets 273 px quick-key magic and 277 px repair/recharge, each record classed by spell type, enchantment type and weapon condition); any other name has no length limit, a faction rank keeps 31. The advances come from `layers/core/tables/font-widths.txt`, written by `tools/build/font_widths.py` with FreeType from the shipped .ttf and checked against its sha256 (a stale table stops the lint). `glossary.py fix` refuses by the same test. Unit tests added; the table's rebuild test skips without freetype-py, which the dev shell lacks. Needs a TOOLING entry and DIGEST line. | 0 | 0 | 0 | 0 | this commit |
| A320 | DECISIONS 386(1): the 33 names wider than their list in the shipped font are shortened by the rungs of 377(1), each per name, to about 4 px under budget where a rung allows. Scrolls (273 px): seven take "Pergamino: X" ("Pergamino: burbuja etérea de Daynar", Lord Mhas, Almsivi, Dedres, Ekash, Fader, Tranasa's Spelltrap), eleven "Perg. X" where "Pergamino:" still runs over (Nerusi, Radrene, Ondusi, Radiya, both atronachs, Tousu, Spellmire, Spelltwist, Drathis, Golnara), and "Perg. protección: electricidad" skips "Pergamino:" to avoid two colons. Dark Brotherhood (277 px): the gauntlets drop "de la" ("Guantelete der. Hermandad Oscura"), the pauldrons only the article ("Hombrera der. de Hermandad Oscura"); "Guantelete der. puño de Randagulf" (its left twin fits at 277 and stays). Weapons drop a preposition ("Hacha de guerra mordisco abrasador/eléctrico", "Hacha de batalla mordisco eléctrico", "Martillo de guerra acero de impacto"); "Absorber puntos hechizo [distancia]". No preposition is left to drop in three blunt-weapon skill spells and the Ghostgate blessing, so they take upstream's abbreviation: "Fortalecer hab. arma contundente", "Hab. desatada: arma contundente", "Hab. imperial: arma contundente", "Bend. santuario Puerta Espiritual". The 22 term rows follow: the short name is preferred and the full form stays an accepted alternative for prose (the Pilgrim's Path names the Almsivi scroll in full), 386 cited. | 33 | 33 | 0 | 0 | this commit |
| A319 | DECISIONS 377(2) follow-up: the snow wolf greaves are "Grebas de lobo de las nieves" (28 characters), the shape of the rest of the set ("Botas/Casco/Coraza de lobo de las nieves"); the dropped "de" was made for the old 31 cap. | 1 | 1 | 0 | 0 | this commit |
| A318 | DECISIONS 385(9): the topic "caza-esclavos" (English "slavehunters") becomes "cazaesclavos" through `rename_topic.py` (topics.tsv and 2 links.tsv rows follow; the old id is no English topic, so no stub), and the ten spans in eight lines say "cazaesclavos", so every line that linked the topic still does. One spell-allow row. | 9 | 9 | 0 | 0 | this commit |
| A317 | DECISIONS 385(8): the cell "Plantación Gro-Bagrat" becomes "Plantación gro-Bagrat", the orc particle in lower case as the Npc writes it, so the two prose lines that already say so match it. `rename_cell.py` refuses a case-only rename (it compares names as the engine does, without case), so the three references were edited directly: the Cell name, its path grid and the one door destination in cell 3,-8; the file moves to its new name. | 3 | 3 | 0 | 0 | this commit |
| A316 | DECISIONS 385(5), one place, one name: the topic "mina de huevos Inanius" becomes "Mina de Huevos Inanius", the cell label, by a case-only `rename_topic.py` (topics.tsv and 3 links.tsv rows follow), and its nine lines take the label's capitals. | 10 | 10 | 0 | 0 | this commit |
| A315 | DECISIONS 385(6): "sacerdotes disidentes" stays lower case beside a lower-case head noun (the 39 lower-case spans need no edit; no mixed-case span exists), and the three proper-noun rows "Sacerdotes Disidentes"/"Sacerdote Disidente" now say they protect only the faction name. "planta subterránea", line by line against the English: every line naming one canton's underworks already has the label's capitals ("la Planta Subterránea del Cuartel Extranjero", "del Cantón de San Olms", and the Foreign Quarter rumor lines); Danar Uvelas's "allá abajo, en la Planta Subterránea" names no canton and goes lower case; the lines that name a place only by "near St. Olms" or "of Vivec" stay generic. | 4 | 4 | 0 | 0 | this commit |
| A314 | DECISIONS 385(7), capitals for a unique named thing: the two martial schools read "el Arroz Salado y el Caramillo Dorado" in all eight "artes marciales" lines (undoing A307's lower case), and "Tío Crassius", Curio's byname for himself, takes its capital in the six lines that wrote "tío Crassius". | 14 | 14 | 0 | 0 | this commit |
| A313 | Follow-up to A302, from the same LanguageTool list (`tmp/scans/patterns-data/lt-grammar.txt`, Y_E_O_U): "o" becomes "u" before a word that sounds "o", quotes or not: "exploradores u hostigadores" (Race:Redguard), "la Bal Molagmer, u "Hombres de piedra de fuego"" (2), "Los Betmeri, u "hombres bestia"" (2); and the Shunari button "No, aún no" ("not yet"). The "e Ienas"/"e Iachesis" hits stay: the names may start with a diphthong, a reading no rule settles. | 6 | 6 | 0 | 0 | this commit |
| A312 | Term rows for frequent names that were consistent but unguarded (`tmp/scans/consistent.txt`, `tmp/scans/consistency.md` "Consistent and frequent"): 49 rows so `just lint` keeps each one rendering: the five Great Houses ("Casa X"), "Culto Imperial", "Gremio de Magos" (alias "Guild of Mages"), "Gremio de Luchadores", "Gremio de Ladrones", "Montaña Roja", "Sexta Casa", "Grandes Casas", "Legión Imperial", the five forts ("Fuerte X"), "Templo del Tribunal", the regions and provinces ("Islas Ascadian", "Costa Amarga", "Cuchilla del Oeste", "Costa de Azura", "Pantano Negro", "Roca Alta"), "Roca del Cuervo", "Gran Catedral", "Luna-y-Estrella", "Pabellón del Carcayú", "Ministerio de la Verdad", "Nueve Divinos", "Gran Bazar", "San Olms", "San Delyn", "Plantación Dren", "Sala de la Sabiduría", "Sala de la Justicia", "Palacio Real", "Monte Kand", "Complejo Hlaalu", "Cueva Koal", "Ciudad Imperial", "Intervención divina", "zancador de ciénagas", "ejecución honorable", "troll"/"trolls", "elfos de las nieves", "Eydis Ojo-de-Fuego", "Sjoring Corazón-de-Piedra". Six lines take scoped exceptions with reasons: three English slips the Spanish corrects (HT_DrakePride's title says Redoran for a Telvanni quest, B6_YnglingHort says Redoran for the Hlaalu Hortator, MT_WritBemis's title says Mages Guild for a Morag Tong writ) and three natural renderings ("los consejeros Redoran", "la Tesorería Hlaalu", "como un Indoril"). Left without a row: "East Empire Company" (the ledger's name abbreviates it "CIE" to fit 38, and lint never excuses a name), "South Wall" (the Balmora guide's English "the south wall" is a wall), and the scan's own skips (Foreign Quarter's dialogue/book split, "the Blight", "Tumba Ancestral", "Sacerdotes Disidentes" and "Hermandad Oscura", whose generic or lower-case uses need sense rules). `just term-index` refreshed. | 49 | 49 | 0 | 0 | this commit |
| A311 | Sewers, Wither and two mistranslated topic ids (DECISIONS 384(3), 384(4); `tmp/scans/consistency.md` rows 7, 12; `tmp/scans/sample.md` #19, #59). Sewers are "alcantarillas" in all 42 prose spans that said "cloacas" (every English says "sewer(s)"), "Rata de alcantarilla Telvanni" (2 creatures), "Puerta de la alcantarilla", "en el Alcantarillado del Bazar" for "las Cloacas, bajo el Bazar" (the cell label); the topic "cloacas y ruinas" becomes "alcantarillas y ruinas"; three cells that said "Cloacas" take the Mournhold labels' word through `rename_cell.py` (files moved): "Hlormaren, Alcantarillado", "Falasmaryon, Alcantarillado", "Viejo Mournhold: Alcantarillado Olvidado". The disease topic "Marchitamiento" becomes "Marchitez", the spell's name (DECISIONS 159(4)), with "La marchitez es ..." in its four lines and the six disease lists. Ahnassi's "share a care" (a worry) is "compartir una preocupación": the topic is renamed and all eight spans follow, including "compartir cariño" for "sharing cares" in the same line; "amuleto de padre" becomes "amuleto paterno" in the topic and eleven lines (the Choice and quest-name "de su/tu padre" stay). The Sanguine Transcendence ring is an owner call ("Open owner calls"). | 76 | 76 | 0 | 0 | this commit |
| A310 | Consistency splits (`tmp/scans/consistency.md` rows 3-6, 8, 9, 11, 14, 17, 18, 22): the Solstheim glacier is its cell label "Glaciar Mortrag" (DECISIONS 108) in five lines, and the topic "Glaciar de Mortrag" becomes "Glaciar Mortrag" through `rename_topic.py`; the 16 writ lines say "la ejecución honorable de", the writ books' and 64 other lines' order (the fronted adjective was the calque; no term or entry fixed either, and the book names "Mandato honorable de ejecución" of DECISIONS 157 stay); the Burden and Corpus base rungs join their families (DECISIONS 152): "Sobrecarga de pecado", "Toque de sobrecarga", "Resistir enfermedad de corpus" (as "Resistir enfermedad de corprus"); "Puerta de metal" (door_sotha_mach_door2); "los trolls" in bk_realbarenziah3; "elfos de las nieves" (2, the "oso/lobo de las nieves" shape); "Santuario de la Puerta Espiritual" (33 characters, no width reason to drop the article); "Amuleto de bálsamo reconfortante", the adjective of Balyna's spell; the books "Un folleto" (the topic "folleto") and "Informe de Shishi" (the topic and journal title), plus one journal line. New terms: burden-touch.spell, metal-door.door, soothing-balm-amulet.clothing, leaflet-false.book, shishi-report.book, mortrag-glacier.place. "Burden of Sin", "Resist Corpus Disease" and "Ghostgate Shrine" take no term: lint would match them inside their longer siblings ("Great Burden of Sin", "Ghostgate Shrine Blessing"), the DECISIONS 159 exception. Row 23 ("Antorcha quemada") is left. | 33 | 33 | 0 | 0 | this commit |
| A309 | Women's shops and sign capitals (DECISIONS 333(1); `tmp/scans/consistency.md` rows 1-2): ten shop cells of FEMALE-flagged keepers take the feminine through `rename_cell.py` (doors, path grids and 3 Cell filters follow; the files move to their new names): "Tel Mora, Elegnan: Ropera", "Suran, Verara Rendo: Ropera", "Vivec, Agrippina Herennia: Ropera", "Tel Mora, Radras: Herrera", "Tel Aruhn, Aryne Telnim: Herrera", "Tel Mora, Jolda: Apotecaria", "Vivec, Aurane Frernis: Apotecaria", "Suran, Ranosa Gilvayn: Camisera", and two the scan missed, "Sadrith Mora, Pierlette Rostorard: Apotecaria" and "Ald-ruhn, Tuveso Beleth: Herrera"; their eight banners follow. The Caldera and Dagon Fel signs take their cells' capitals: "Hodlismod: Armero", "Falanaamo: Ropero" (2), "Heifnir: Mercader", "Irgola: Prestamista", and "Verick Gemain: Mercader" (2), the Npc's and cell's spelling, not the English sign's "Germain" (DIGEST "Names"). The five Vivec banners the scan listed (Edryno Arethi, Rolasa Oren, Baissa, Balen Andrano, Savard) match no cell, so DECISIONS 333(1) keeps them as they are, with Nalcarya, Ibarnadad and Tiras Sadus. | 25 | 25 | 0 | 0 | this commit |
| A308 | The case scan's owner calls (`tmp/scans/case.md` D2-D12) that a rule settles: the Skaal village is its cell label "Poblado Skaal" in all 17 lines that named it lower case (one place, one name, as "El asedio del Poblado Skaal" in DECISIONS 333; bk_BM_Aevar by Edit); "Hypha facia" on the ingredient and two containers, a binomial whose topic and prose already write it lower case, with the proper-nouns row "Facia" removed and one "e hypha facia" line; the topic "Mina de Huevos" (English "Eggmine") becomes "Mina de huevos" by a case-only `rename_topic.py` (DECISIONS 185(1)), the proper-nouns row still protecting the "X, Mina de Huevos" labels; the creature "Aparición del Portal" and the book "Escritura del Feudo Rethan" keep the inn's and the place's capitals, with their terms (gateway-haunt.legacy, rethan-manor-land-deed.book) and two `case-exceptions.tsv` rows. D7 needed nothing: the three "mujer sabia" mismatches are a quest title in sentence case and two lines whose English says no "wise woman". D2 (the class "Guía del Gremio") stays. Left for the owner: D4, D6, D8, D12, under "Open owner calls". | 24 | 24 | 0 | 0 | this commit |
| A307 | Prose and name capitals from the case scan (`tmp/scans/case.md` B, C, E): places quoted by their cell label (DECISIONS 333) "Libros Raros de Jobasha" (25), "Ocho Platos" (8), "Seis Peces", "Club Sin Nombre", "La Cabeza del Lagarto", "Mina de Huevos Shurdan-Raplay/Mudan-Mul", "la taberna El Fin del Mundo"; the banners that copy their cell, "Las Flores de Oro", "Club de la Sucia Muriel" (with its 7 prose lines), "El Fin del Mundo", "Sala del Vidriero", and the Sanctus shrine and its spell "Santuario Sagrado"; "Canal Puzle" on the activator, 4 lines and its term row (puzzle-canal.legacy, now citing 333); three `case-exceptions.tsv` name rows where `sentence_case.py` would lower them. Topic and record forms in prose: "Arena robot" (16, DECISIONS 83), "Venta de la propiedad" (10), "anillo de detectar encantamiento" (5), "acechador corprus" mid-sentence (9), "enfermedad de corprus", "cavernas mortuorias Urshilaku", "Hoja de palma-lo" (the term's form). Lower case by rule: "malos daedra" and "buenos daedra" in running prose (about 50 spans; the topic is "Malos daedra"), "la guerra del Primer Consejo" (as "la batalla de la Montaña Roja", DECISIONS 356(6); bk_vivecs_plan by Edit), "Fuerza de voluntad" in five effect descriptions (DECISIONS 186). Capitals by rule: "las Grandes Casas" (5, DECISIONS 49), "fuertes de la Legión" (8), "respaldo en el Consejo" (9) and "unirse al Consejo" (the House councils, DECISIONS 30), "Antiguos Pergaminos" (6), "las Ashlands" (9), the Ghostfence in "comercio de ébano". "Caramillo dorado" in all eight martial-arts lines, as "el Arroz salado" beside it. Left as they are, the English being generic: "una hermandad oscura de magos vampíricos", "tu hermandad oscura", "lámparas gemelas" (the slaves' password and a compliment), "un mar interior" (a sermon image), "su ciudad mecánica y oculta", "el final de los tiempos", the family "vallado espiritual" of the Ancestors books, "las órdenes de los caballeros imperiales", "el maestro del gremio" (a rank, lower case). | 186 | 186 | 0 | 0 | this commit |
| A306 | Case-only topic renames from the 2026-10-20 case scan (`tmp/scans/case.md` A1-A3 and "Malos Daedra"), each by `rename_topic.py` (topics.tsv and links.tsv rows follow; DECISIONS 185(1), 356): 71 ids take sentence case after the English id's first capital, or the item, creature or spell record's own name: the items and diseases ("Acechador corprus", "Brandy añejo", "Cota de malla de ébano", "Espada de hielo del monarca", "Guardia rojo", "corazón de ghoul", ...), the fifteen Sanguine topics ("Saber sublime sanguíneo", "Puño córneo sanguíneo", ...), and the record-less ids ("Falsos dioses", "Dioses vivientes", "Tumba ancestral", "Pandilla del dardo negro", "eres el elegido", "tres señales", "Malos daedra", ...). "Dioses vivientes" was the scan's low-confidence row: the English uses "Living Gods" as a description ("The Tribunal are Living Gods", "three Living Gods"), not a byname, and prose wrote it lower case 16 times. Prose that capitalized inside these names follows: "dardos del juicio" (8, DECISIONS 103), "Maja y mortero" (2), "anillo en la oscuridad" (4), "Pandilla del dardo negro" (5, DECISIONS 78(9)), "de saber sublime sanguíneo" (2), "de puño córneo sanguíneo". The cell labels "Tumba Ancestral X" keep their title case. | 93 | 93 | 0 | 0 | this commit |
| A305 | "Culto Imperial" in capitals wherever it names the organization (DECISIONS 384(1), 26): 377 prose spans in 82 files ("el/del/al Culto Imperial", every one the faction), plus "Gremio de Magos, Culto Imperial o Legión Imperial"; the topics "culto imperial", "doctrina del culto imperial" and "rangos del culto imperial" take the capitals by case-only `rename_topic.py` runs (topics.tsv and 302 links.tsv rows follow). Generic uses stay lower case: "los cultos imperiales" in the books and "¿Será algún nuevo culto imperial ...?" (bookskill_security5, English "some new Imperial Cult"), which loses its capital. No term row owned the lower-case form. | 383 | 383 | 0 | 0 | this commit |
| A304 | Incidental slips from the 2026-10-20 sample audit (`tmp/scans/sample.md`) and their kin: the Romance_Ahnassi journal "Ahnassi es mi amiga" (was "mi amigo/a"); the East Empire Company button "No, lo siento." for "No, sorry." (was "Nada"); the armor-crafter menus in sentence case, sides spelled out (DECISIONS 26, 310): ebony (Tribunal 163711821365414554), Stalhrim and snow wolf ("de lobo de las nieves", the term's lower case); "Pagas las cuotas." / "No pagas.", "Pide aguamiel a Skyrim.", "Hola, Holmar," (vocative comma); the daedric-quest MessageBoxes take the article the English "The Helm" and the possessives "Mehrunes' Razor", "Menta Na's Key" carry, as their sibling "La Estrella de Azura" does: "El Casco de Oreyn Garra-de-Oso", "La Navaja de Mehrunes", "La llave de Menta Na". | 11 | 11 | 0 | 0 | this commit |
| A303 | The 2010 monosyllables (DECISIONS 384(2)): every "rió", "guió", "crió", "crié", "huí"/"Huí" and "fié" left in the text loses its accent, as "se rio" already had it: 7 books (BookSkill_Alchemy3 twice, BookSkill_Long Blade2 twice, BookSkill_Acrobatics5, bk_tiramgadarscredentials, bookskill_hand to hand2, bk_poisonsong5, bk_diary_sailor) and 4 dialogue lines (582296111211724270, 243942581231727101, the two "matarme" lines). The keep-list books BookSkill_Alchemy4, BookSkill_Blunt Weapon5, BookSkill_Mysticism3, bookskill_spear4 and bk_vivec_murders by Edit. A word-bounded search finds none left, nor "fió", "lió" or "guión"; "ríe" keeps its accent (a hiatus, not a monosyllable). | 16 | 16 | 0 | 0 | this commit |
| A302 | Spanish errors from the 2026-10-20 LanguageTool run (`tmp/scans/patterns.md` part B) that A299 had not fixed, each checked against the English: the disease lines in all twelve records agree with the spell names ("Las blanduras son ... Se pueden contraer", "La temblequera es una enfermedad común grave ... de quien la sufre", "Los escalofríos son"); "Los guardias rojos" in the four Guardia Rojo lines that link nothing, they take `guardia` accident rows, as other "guardias" lines do, while the five Hammerfell lines that must link "Guardia Rojo" say "El amor del pueblo guardia rojo por los viajes ... ha dispersado a su gente"; "que ocupa el cargo de gran maestro" for Nevena Ules (the line must link "gran maestro"), "¿El Tenedor de la horripilación?" (the Tenedor is masculine), "mataron a la esclava" (Rabinna); y->e and o->u ("Emul-Ran e Ilabael", "Dorach Gusal e Hilbongard", "e Hircine", "Lorkhan u olvidaré", "u os llevarán"); "cazarrecompensas" and "autocontrolarme" (DECISIONS 331; one spell-allow row); "ir a campo traviesa" (2); "muy seguido" for "often" (DECISIONS 76) in three lines; "dieron por sentadas las Tierras", "el torques", "a sabiendas de que"; GameSetting sQuick_Save and l10n OMWEngine AutoSaveOnResting both "Guardar automáticamente al descansar" (the l10n key copies the GMST, DECISIONS 145). Keep-list books (bk_BM_Aevar, BookSkill_Athletics5, bk_vivec_murders, bookskill_unarmored3) by Edit. No line has a Spanish clip. "caza-esclavos" is a topic id and is left. | 41 | 41 | 0 | 0 | this commit |
| A301 | Twin drift for script literals: `twins` now also groups every MessageBox, Choice and Say literal by its English string, whoever says it, and ratchets the count at 0 (`twins literals` in ratchet.tsv). The first run found 83 groups; each took one wording chosen against the English: "No" and "Yes" without a period as in the English, "Sí, aquí está." / "Sí, aquí están." (no gendered pronoun), "Lo siento, pero no consigo reunir el oro." (the last two "raise the gold" twins), "No, pero estoy en ello.", "Cuentas tu historia y pides que te confirmen como adalid." (no gendered participle), the guard buttons "Vas a la cárcel." / "Pagas el oro." / "Te resistes al arresto." / "Presentas los mandatos." in lower case, "Te quedas con ...", "Lo presionas", "Lo amenazas", "Intentas ganar tiempo.", and "Olvídalo." for every "Nevermind" outside an offer (DECISIONS 339; the three expiar buttons and "estoy enfermo" included). Wraithguard is "Guardamano Espectral" in the 11 Yagrum and CX_BackPath lines that shortened it. Three groups differ on purpose and take `twins-keep.tsv` rows of kind `literal`: "Buy the slave." (the slave's sex) and the two DECISIONS 339 wordings of "Nevermind." and "No, nevermind.". No literal has a Spanish clip ("¿Adónde vas?" already matches `a/m/Flw_AM001.mp3`). Needs a TOOLING line. | 315 | 315 | 0 | 0 | this commit |
| A300 | Leísmo (DECISIONS 47), the real hits of the 2026-10-20 patterns scan (`tmp/scans/patterns.md` A11): the Choice buttons "Los mato", "Los matas", "Lo matas" (Eno Hlaalu; Tongue-Toad twice, with "Lo dejas irse"), "liberarlos", "convencerlo" (Hlaren Ramoran) and the six Ienas Sarandas buttons "lo escuchas"; the Hello bark "los invitaré" (no Spanish clip); DaedraMalacath's "lo sigan"; BookSkill_Light Armor2's "la seguían". The five owner-call hits ("ayudarle, Majestad" and four "esperar" with a thing as subject) stay as they are. | 17 | 17 | 0 | 0 | this commit |
| A299 | Meaning errors in script literals from the 2026-10-20 faithfulness scan (`tmp/scans/faithfulness.md`), each checked against the English: the Choices "raise the gold" (3 of 5 twins; "reunir el oro"), "late wife", "Be sure you tell her" (2), "came upon", "willing" ("dispuesto"), "tip" ("el dato"), "la esclava", "librarte de esas ratas", "Guardamano Espectral" in full (3 records, Yagrum's and both of Vivec's); the MessageBoxes Berwen ("todo un guerrero"), the Sanctus shrine ("peregrinaje silencioso", the quest's title), the fourth Sleepers dream (the prophecy now reads as the journal 165644507137825997), vampdreamScript (larvae, "hacia ti", "padres", and "as you watch" in the wise-woman dream) and VampireCheck; the Say subtitles of Dagoth Ur, Almalexia's end speech (both branches: "la única diosa verdadera", the dropped "divine law" and "lay down his arms"), Mehrunes Dagon, Hircine (2) and almaScript. Dagoth Vemyn's greeting drops the added "Pues habla conmigo": Talk is answered only in the Urshilaku camp, so the link becomes an `en-accident` row. The MV_SlaveMule journal spells Im-Kilaya once. Mechanical slips in the same literal set: "frío", "él" (2), "Aún", "Sí,", "¿Cuáles", "di", "esta área", "Compro a la esclava" (Ciralinde) and "Compro al esclavo" (Jadier Mannick). No line has a Spanish clip. | 49 | 49 | 0 | 0 | this commit |
| A298 | Scripts no Spanish plugin overrode (the 2026-10-20 sample audit, `tmp/scans/sample.md`): nine live ones now have Spanish copies, each the master record with only its literals rewritten (Tribunal bardoor2Script, barAssScript; Bloodmoon ColonyRugTrap, IngmarFollow, Lycanthropycure, SovngardeBook, ThirskRepair, karstaagdoor1Script, ringviewScript). The sample listed 13 MessageBox scripts; it never counted Say, so barAssScript (the assassins' whispers) and IngmarFollow were missing, and it called ringviewScript debug, but its ring bm_ring_view is placed in the Skaal Greathall and enabled after the Wild Hunt. IngmarFollow's subtitle is the text of its Spanish clip `n/m/Flw_NM001.mp3` ("¿Sabes adónde vas?"). Six stay English with `coverage-keep.tsv` rows: weatherScript, MockChangeScript, explosion_pushout and dbattackScriptOLD are attached to nothing and started by nothing; drowned and fluctuateWaterLevel sit on activators no master places or spawns. `coverage` now gates Scripts: an English Script with a MessageBox, Choice or Say literal needs a Spanish copy or a keep row (`tools/tree/align.py#script_coverage`; the literal reader moves to `tools/tree/literals.py`). Needs a TOOLING line. | 9 | 9 | 0 | 0 | this commit |
| A297 | Moon sugar in lower case: the Bloodmoon topic "investigación del Azúcar Lunar" becomes "investigación del azúcar lunar" by `rename_topic.py` (record and file, topics.tsv, 3 links.tsv rows). Term rows moon-sugar.item and skooma.item join the store; every English "moon sugar" field pairs with "azúcar lunar" (the item name "Azúcar lunar"; the ingredient list in the Bartender's Guide books keeps its list capital, DECISIONS 296), and every skooma field keeps "skooma". | 1 | 1 | 0 | 0 | this commit |
| A296 | Editor's review of the sweep: "lord-mago" is lower case again (15667164162493410640, 1066620337269786260) and the `lord` rule flags a "Lord-" compound mid-sentence, undoing A295's revert. DECISIONS 46 already lowers a rank word after a hyphen, and DIGEST "Names" cites "Lord-mago" as the error a hyphen used to cause; the line now says so. Both A295 owner calls close without the owner: the "%faction" Service Refusal lines stay (DECISIONS 347(3); the filter guarantees the faction and its keep rows stand). | 2 | 2 | 0 | 0 | this commit |
| A295 | Two corrections to this sweep. "Lord-mago" goes back to its capital in 15667164162493410640 and 1066620337269786260 and the `lord` rule no longer judges a compound: A290 lowered it after DECISIONS 298(4) ("lord-hechicero"), but DIGEST "Names" gives "Lord-mago" as the form, so the case is an owner call below. A293 said `l10n` needs the references "like `glyphs`"; `glyphs` reads only the shipped font. | 2 | 2 | 0 | 0 | this commit |
| A294 | Release sweep, small fixes: the Nordic Trollbone set says "Coraza nórdica / Casco nórdico / Escudo nórdico de hueso de troll" (31-32 characters), the "troll" the rest of the tree writes ("Sangre de troll", "Medio-Troll"); no term row names the set. The cell "Ald-ruhn, Dravasa Andrethi's House" needs nothing: its file is the DELETED stub of the English cell (DECISIONS 162), and the live clone is already "Ald-ruhn, Casa de Dravasa Andrethi", the door's destination. | 3 | 3 | 0 | 0 | this commit |
| A293 | The l10n hook gap (TOOLING 146, 369): `tools/layout.py#UNCHECKED` no longer holds the l10n files, so a commit staging only l10n runs the full set, `typography` and `glyphs` included, and `Tree.inputs` hashes the YAML, so such an edit stales a receipt; `just l10n` (key parity, order, YAML, ICU placeholders) joins `tools/checks/runner.py#commands_for` as the check `l10n`, gating errors and recording warnings (12 today). It needs the pinned references (`just fetch-references`; corrected in A295). Needs a TOOLING line. | 0 | 0 | 0 | 0 | this commit |
| A292 | Placeholders and book markup at commit time (DECISIONS 86): `typography` gains `placeholders` (the "%" tokens of each field match its English in kind and count, case aside, as OpenMW reads them) and `markup` (<BR>, <P>, <DIV>, <FONT>, <IMG> and closing tags, by kind). `tools/edit/batch.py` now takes its token and tag patterns from the gate, so the apply also counts <P> and </DIV>. `typography` pairs a reused DialogueInfo id (DECISIONS 45) with the English of its own topic, script literals through topics.tsv; before, both copies took one English. Every tag already matches; the ten Service Refusal "Solo para miembros del/de la %faction" lines add a placeholder the English lacks and take keep rows (faction-filtered, DECISIONS 347(3)); owner call below. Line breaks are not gated: 25 books and GameSettings rewrap on purpose. Needs a TOOLING line. | 0 | 0 | 0 | 0 | this commit |
| A291 | Release sweep, rank names in prose (DECISIONS 46, 72): every faction rank name read mid-sentence against the faction records; the one rank left capitalized was the Blades' "Operativo" in the topic "ascendido a Operativo" and its three lines. The topic becomes "ascendido a operativo" by a case-only `rename_topic.py` (topics.tsv and 3 links.tsv rows follow; sentence case, DECISIONS 185(1)) and the lines say "ascendido a operativo". The other capitals are bynames, constellations or organizations ("el Campeón", "el signo del Ladrón", "la Guardia", "Padre de la Montaña") and stay. No gate: those capitals are right and would need about 30 keep rows. | 4 | 4 | 0 | 0 | this commit |
| A290 | Release sweep, months and Lord/Lady (DECISIONS 143; DIGEST "Names", DECISIONS 46, 298, 319, 343): every month name already has the sMonth capitals. Four "Lord" spellings the logs lower: the house ranks "la nueva lord Hlaalu" (1542414802601017586, as its sibling "la lord Hlaalu Raynasa Rethan") and "un lord Redoran" (3041930018228309485), and "lord-mago" in two lines (15667164162493410640, 1066620337269786260; 298(4) lowers "lord-hechicero", and 98124658712627730 already says "el lord-mago"). "Si el lord Molag Bal" (24767148812529226840) stays: the English writes "the lord Molag Bal", a common noun as in the settled "mi lord Molag Bal". `typography` gains `months` and `lord`. Needs a TOOLING line. | 4 | 4 | 0 | 0 | this commit |
| A289 | Release sweep, numbers and gold (DECISIONS 60, 151, 217): no numeral breaks the grouping rule and no digit sum says "monedas/piezas de oro" but the kept Valvius note. Fixed on the way: the TR09 Choice (two Tribunal twins) had dropped "3000 de oro" and said "Fundación" for the "Fondo de Viudas y Huérfanos" formula, and its last option "amenazar de muerte" for "threatening your aged parents"; three lines said "draques" for English "septims" ("500 septims", "1000 septims", "sillas de 1500 septims"). `typography` gains the rules `numbers` and `gold`; one keep row (bk_notetovalvius, DECISIONS 153(4)). Needs a TOOLING line. | 6 | 6 | 0 | 0 | this commit |
| A288 | Version 0.0.4: a tester build with the 38-character names (A281-A284) and the honorifics (A285-A287), for an in-game look at long names in the repair, quick-key magic and magic menus. The honorific gate change of A285 and A287 needs no TOOLING line: DECISIONS 378(3) and 379 record it, and DIGEST's honorific line names the gate. | 0 | 0 | 0 | 0 | this commit |
| A287 | "sedura" lower case before a name mid-sentence (DECISIONS 379): bk_playscript, bookskill_destruction1 ("sedura kena Telvanni Hordalf Xyr", "a sedura Iachilla Xyr"), bookskill_restoration3 ("sedura Indoril Pavflek Mamoona", twice) and the playScript literal; the raya opening "—Sedura, antes" keeps the capital. The `typography` honorific rule covers "Sedura"; tests follow. Needs a TOOLING line for the rule change. | 4 | 4 | 0 | 0 | this commit |
| A286 | Loose ends of A281-A284: denegorScript's MessageBox takes "Hession:" for the English "Hession --" speaker label; the five Real Barenziah title lines repeat the name with its comma, "La auténtica Barenziah, vol. N" (DECISIONS 161, by Edit); the 36 sermon term rows' rationale and rejected reasons drop the old abbreviation argument and cite DECISIONS 377. | 6 | 6 | 0 | 0 | this commit |
| A285 | Honorifics lower case before a name mid-sentence (DECISIONS 378): 11 books, the playScript literal and 11 dialogue lines ("habla con serjo Avon Oran", "kena Gafrisi", "saluda a sera Synnolian", the bylines "por serjo Athyn Sarethi" and "por el serjo Hlaalu Dram Bero", the salutation "Muy estimado serjo Salyn Sarethi:"); sentence starts, raya openings and the Npc name keep the capital. The stacked title "Sedura kena Telvanni Hordalf Xyr" lowers only "kena": "sedura" is outside 378 and still capital before a name, an owner question. The `typography` honorific rule now also fails a capital serjo/kena/muthsera mid-sentence before a name, and "Sera" before a name; tests follow. Needs a TOOLING line for the rule change. | 23 | 23 | 0 | 0 | this commit |
| A284 | Keep-list book names restored by hand under DECISIONS 377 (the family A281 held): "La auténtica Barenziah, vol. N" (5), "Un baile en el fuego, capítulo N" (7), "36 lecciones de Vivec, sermón N" (37), "La historia de Aevar Piedracantor", "El libro del amanecer y el anochecer", "Homilías de la Bendita Almalexia". The 42 term rows' preferred and forward Spanish forms follow; their old rationales are left for a later pass. | 52 | 52 | 0 | 0 | this commit |
| A283 | Names follow-up (DECISIONS 377): where a key's full form passes 38, it now drops only the article, not the first "de la" (A281's rung): "Llave de celda del complejo Hlaalu/Redoran/Telvanni" (the compound cell keys in one shape), "Llave de celda de prisión de Buckmoth/Hawkmoth", "Llave de cárcel de esclavos de Tel Vos", "Llave de caja fuerte dwemer de Mudan", "Llave de prisión del fuerte Pelagiad", "Llave de almacén de la Taberna de Varo", "Llave de esclavo de la plantación Dren". The tables that quoted old names follow (case-exceptions, proper-nouns, a links.tsv note); the unused "adam" spell-allow row goes; 53 term rationales that argued for a short form cite 377. | 10 | 10 | 0 | 0 | this commit |
| A282 | Name shape gate (DECISIONS 377): `just lint` counts as name issues a name over 38 characters, a faction rank over 31 and a one-letter abbreviation the English name lacks ("H.", "F."; "G. Lyngas" passes), beside the "d" for "de" rule (`tools/terms/glossary.py#analyze`); `glossary.py fix` refuses past the same limits; typecheck's comments follow the new cap. Unit tests added. Needs a TOOLING entry and DIGEST line. | 0 | 0 | 0 | 0 | this commit |
| A281 | Names to the 38-character cap (DECISIONS 377): 363 name fields in the three plugins undo an abbreviation or a dropped word the old 31 cap forced ("Hab."/"hab." -> "Habilidad"/"habilidad" in the skill spells, "Perg." and "Pergamino:" -> "Pergamino de", "Guant."/"Hombr." -> "Guantelete"/"Hombrera", the potion grades "aseq."/"excl."/"calid.", "Poción de" back on the fire/frost shield, invisibility and night-eye families, the "vol." series regain their comma, keys and amulets regain "de"); the snow bear/wolf side labels take "izq."/"der." with "de"; defects fixed: "Hacha. batalla", "secrt", "H.", "F.", "Bend. sant.", "tachón", "imp.de", the Smiting warhammer, trailing spaces, Griss "el Amarillo", "Dravasa Andrethi's", the two " -- " book names ("...", their typography-keep rows go), the compound cell keys in one shape. 130 term rows follow (old forms rejected, 377 cited, 6 stale names-only rules removed), the `_note` lines that said "do not expand" are rewritten, the Biography of Barenziah title lines take the comma. Keep-list records (Real Barenziah, "Un baile en el fuego", the 36 sermons, Aevar, Dawn and Dusk, Homilies) are held, whole family, for a hand edit. | 363 | 363 | 0 | 0 | this commit |
| A280 | Bloodmoon topic "Imperial @ley#" (an upstream id with link marks inside: OpenMW's hypertext parser splits on "@...#", so the topic could never be reached and the Skaal guards' line 139249720292006243 was lost) is renamed through `rename_topic.py` to "ley imperial", Morrowind's id for "Imperial law", so the line joins that topic as the English Bloodmoon line does; the topics.tsv row follows the "últimos rumores" precedent and prose-plan.tsv names the new id. | 1 | 1 | 0 | 0 | this commit |
| A279 | Typography hand edits of keep-list records (orchestrator, by Edit): bookskill_unarmored3's curly quotes become straight; bookskill_spear3 loses a double space; bk_RealBarenziah1 and bk_realbarenziah4 lose a soft hyphen ("Symmachus", "Dunroamin"); the drunk mudcrab's song 157416476747921090 closes its "¡" with "...!'". Their five pending `typography-keep.tsv` rows go. | 5 | 5 | 0 | 0 | this commit |
| A278 | The `typography` gate (`tools/checks/typography.py`, `just typography`, in the check set): inverted-mark pairing per sentence, double spaces the English lacks, invisible characters, curly and angle quotes, "--", mid-sentence "Magicka", capitalized muthsera/serjo/kena where DECISIONS 299 and 303 lower them; exceptions in `layers/core/keep/typography-keep.tsv` (17 rows: deliberate cases, plus keep-list and name records pending a hand edit). Needs a TOOLING entry and DIGEST line. | 0 | 0 | 0 | 0 | this commit |
| A277 | Typography sweep fixes (owner and orchestrator rulings 2026-10-20): the six level-up ini texts and denegorScript turn the English " -- " break into "..."; sSpellmakingMenuTitle "Hacer hechizos" as sSpellmaking; two Choice typos ("Me quedo con los objetos.", "No, aún"); "magicka" in stuntedmagicka and bk_vagariesofmagica (DECISIONS 164); playScript's Choice quotes straight single ('torreón' y 'Xen'., 'castillo' y 'Xyr'.: the decoy now says "keep" as the English does); three interrupted questions close with "...?" and fallingScript's scream opens its "¡" (DECISIONS 49, 194); double spaces in tr_weathlev1, stoneTreesScript ("Árboles") and two l10n prompts; a no-break space in "bookskill_medium armor3"; "al lord Redoran Banden Indarys" x2, the house rank (DECISIONS 94, 343). Keep-list, name and voiced items are reported, not touched. | 24 | 24 | 0 | 0 | this commit |
| A276 | Names with "d" for "de" (DECISIONS 25, 225): 15 item, key and door names drop a preposition or article the way their siblings do, or regain the full "de" where it fits ("Anillo de saber rojo sanguíneo"); `just lint` now counts a lone "d" in a name field as a name issue (`tools/terms/glossary.py#ELIDED_DE`), and the case-exceptions row follows the Ministry cell key. | 15 | 15 | 0 | 0 | this commit |
| A275 | Version 0.0.3 (owner 2026-10-20): the build with the project font gets its own number, as TOOLING 367 asks; the owner's installed 0.0.2 lacks the font. DIGEST's gate list names `glyphs`. | 0 | 0 | 0 | 0 | this commit |
| A274 | The project font (owner 2026-10-20): `tools/build/font.py` derives TES3ES Cards from OpenMW's MysticCards with "ª" and "º"; the release ships it in `Fonts/` with its OFL licence and ends the paste block with `fallback=Fonts_Font_0,TES3ES_Cards`; LEEME explains it; `glyphs` joins the check set (TOOLING 374). | 0 | 0 | 0 | 0 | this commit |
| A273 | Snow-wolf term row (owner 2026-10-20): the editor test Npcs BM_snowarmortest and BM_snowarmortest_2 become "Prueba: oso de las nieves" and "Prueba: lobo de las nieves" (31-character limit), their two spell-skip rows are removed, and term snow-wolf.creature joins the store (DECISIONS 372, 373). | 2 | 2 | 0 | 0 | this commit |
| A272 | The items left by DECISIONS 347 (owner 2026-10-20): Dagoth Ur is "el señor despertado de la Sexta Casa" (by hand, variety-keep row; "compartisteis" stays); "soñador(es)" lower case in 7 records ("un soñador y un embustero" in the three twins); Dagoth Gares's "nuestro señor" and "del señor" (a 347(1) miss); Brynjolfr's journal says "lobo de las nieves" and "oso de las nieves" (a 372 miss); term rows hard-labor.crime and frost-giant.creature, and the dreamer row says lower case in prose (DECISIONS 373). No clip touched. | 9 | 9 | 0 | 0 | this commit |
| A271 | Snow wolf (owner 2026-10-20): the topic "lobos de la nieve" becomes "lobos de las nieves" (rename_topic: topics.tsv, 7 links.tsv rows) and 12 Bloodmoon lines take "de las nieves", matching the creature, the armor and "oso de las nieves" (DECISIONS 372). No keep record, no clip touched. | 0 | 0 | 0 | 0 | this commit |
| A270 | Upstream art (owner 2026-10-20): it ships, credited, and replacing it is a far-future goal tied to no version (DECISIONS 371, amends 348(6)). The DIGEST line, this list's art item and README's status line follow; README also drops the plugin rename from the public-release gates, since TOOLING 370 did it. | 0 | 0 | 0 | 0 | this commit |
| A269 | Plugin rename (owner 2026-10-20): the Spanish plugins become `Morrowind (es).esp`, `Tribunal (es).esp` and `Bloodmoon (es).esp`, the layer version 0.0.2 (c7e95d60); TOOLING 370 and its DIGEST line (886cf410). Built .esp files and BSA byte-identical; the release changes only names and version. | 0 | 0 | 0 | 0 | this commit |
| A268 | One list of blocked or deferred work (owner 2026-10-20): "Deferred items", the open owner calls, "Open for the orchestrator", ROADMAP Deferred and TODO "Owner" merge under "Open owner calls", each item with its entry and who unblocks it. TODO and ROADMAP shrink to pointers in the next two commits. | 0 | 0 | 0 | 0 | this commit |
| A267 | Docs trim (owner 2026-10-20): README becomes the front page (cc4e95ea); AGENTS (c2340bec), GUIDELINES (296f57cd), ROADMAP (70875a15), TODO (288f8164) and this file (86ec2e35) tightened. Dropped facts point to the code, the entries or git history. Follow-ups: README's "Workflow" heading and release gates (940a8a72); ROADMAP's Tribunal cite (a1e18297). Review fixes: README's rule-over-exceptions preference (6dd3f142); GUIDELINES' gendered forms in the term store (850a25cb); AGENTS' ctx line-type qualifier (2511ae77); TODO's preamble (21d54a78); ROADMAP's DECISIONS sub-ranges (87afd19a); in this commit, full log prefixes in Current position, sermon 8 closed by DECISIONS 337 (788bf0c3); the apply_run.sh retirement item, dropped there by mistake, restored in the next commit. | 0 | 0 | 0 | 0 | 86ec2e35 |
| A266 | Layout C8: the `just doc-paths` gate; the plan is closed (TOOLING 369). | 0 | 0 | 0 | 0 | c463a3f0 |
| A265 | Layout C7: the logs and docs move to docs/, every tracked scratch file to docs/briefs/, docs/plans/ or docs/evidence/; `just run prepare` refuses an untracked brief. | 0 | 0 | 0 | 0 | 7a3e535c |
| A264 | Layout C6: the record rows of spell-allow.txt move to spell-skip.txt; word lists hold words only. | 0 | 0 | 0 | 0 | 80651439 |
| A263 | Layout C5: the root layer moves into layers/core/; build and release byte-identical. | 0 | 0 | 0 | 0 | 2d6f9500 |
| A262 | Layout C4b: every tool, recipe and check asks tools/layout.py; recipes take a layer; the hook only calls the runner. | 0 | 0 | 0 | 0 | 940fcac2 |
| A261 | Layout C4a: layers/core/layer.toml declares the core layer and tools/layout.py reads it; the root VERSION file is gone. | 0 | 0 | 0 | 0 | 8940e55f |
| A260 | Layout C3: tools/ is one package with a subpackage per concern. | 0 | 0 | 0 | 0 | f1132e78 |
| A259 | Layout C2: scripts/ moves to tools/; scripts/pass6/checks.sh stays as an alias. | 0 | 0 | 0 | 0 | b6d044ee |
| A258 | Layout C1 (docs/plans/impl/261020-0900-layer-first-layout.md): tools/repo.py finds the repository root. | 0 | 0 | 0 | 0 | 77ce7928 |
| A257 | Declutter step 4: 9 uncited tracked scratch files removed. | 0 | 0 | 0 | 0 | 07658328 |
| A256 | Declutter (owner 2026-10-20): ignored caches removed; the 48 cited untracked scratch files force-added. | 0 | 0 | 0 | 0 | d7a3c5fa |
| A255 | AGENTS.md reads DIGEST.md before the logs and keeps it current (TOOLING 368). | 0 | 0 | 0 | 0 | 7f8046ec |
| A254 | The `just digest` gate (TOOLING 368). | 0 | 0 | 0 | 0 | 830aae21 |
| A253 | DIGEST.md, the live rules of both logs by topic (TOOLING 368). | 0 | 0 | 0 | 0 | 2f0d916e |
| A252 | LEEME.txt names OpenMW 0.51 as the minimum. | 0 | 0 | 0 | 0 | 38941398 |
| A251 | README: flakes, more tes3conv normalizations, why the release ships loose files. | 0 | 0 | 0 | 0 | c6cfc5c6 |
| A250 | The dev shell gains git, rsync and zip for `just release`. | 0 | 0 | 0 | 0 | bfa7a47a |
| A249 | The release version is stamped into the release (TOOLING 367; the version now lives in layer.toml, A261). | 0 | 0 | 0 | 0 | a59c9e73 |
| A248 | Four stray upstream files removed from assets/Textures (owner). | 0 | 0 | 0 | 0 | f78ecfe9 |
| A247 | The release ships pegar-en-openmw.cfg and LEEME.txt, not a chained config dir (TOOLING 366). | 0 | 0 | 0 | 0 | 3aaf7325 |
| A246 | The Dispel description says "rasgos" (DECISIONS 365). | 1 | 1 | 0 | 0 | 3dfc62c5 |
| A245 | sEffectLock keeps "Cerradura"; term lock.effect (DECISIONS 365). | 0 | 0 | 0 | 0 | c9d9ca51 |
| A244 | The four "¡Ha!" Attack twins say "¡Ja!"; the High Elf "¡Hah!" stays (DECISIONS 365). | 4 | 4 | 0 | 0 | ffd1397b |
| A243 | The Feather effect is "Levedad"; term feather.effect (DECISIONS 365). | 24 | 24 | 0 | 0 | eabded95 |
| A242 | The ability list is "Rasgos"; term abilities.ui (DECISIONS 365). | 2 | 2 | 0 | 0 | 58d65bd5 |
| A241 | DetectAnimal says "todos los tipos de monstruos" (DECISIONS 364). | 1 | 1 | 0 | 0 | 1a7744e1 |
| A240 | "buscar un sanador" in the find-a-healer lines; one Greeting twin aligned (DECISIONS 364). | 29 | 29 | 0 | 0 | 3583cd3c |
| A239 | DetectAnimal's list restored; the shield descriptions say "clase de armadura" (DECISIONS 364). | 5 | 5 | 0 | 0 | 8c21f001 |
| A238 | Witchhunter is "Cazador de brujas"; term witchhunter.class (DECISIONS 363). | 5 | 5 | 0 | 0 | c55ca5c8 |
| A237 | `just ctx` glosses FactionRankDifference as player rank minus speaker rank (TOOLING 362). | 0 | 0 | 0 | 0 | 20bfd80f |
| A236 | The input verb is "presiona" in the remaining GameSettings and l10n (DECISIONS 135(4)). | 8 | 8 | 0 | 0 | 2a876f88 |
| A235 | Stage directions stay directions, 93 lines (DECISIONS 360, amends 194(1)). | 93 | 93 | 0 | 0 | bad31248 |
| A234 | Targeted review, voice set: 2,857 Voice lines, 783 changed (DECISIONS 359). | 2857 | 2817 | 34 | 6 | 1d88f2af |
| A233 | Targeted review, gmst set: 524 items, 137 changed; sMouse keeps "Ratón" (DECISIONS 359, 361). | 524 | 513 | 7 | 4 | 7677c3f2 |
| A232 | Targeted review, outside set: 78 Topic and Greeting lines, 33 changed (DECISIONS 359). | 78 | 77 | 1 | 0 | d6aec44d |
| A231 | `original/`, `just unpack` and `just check` retired (DECISIONS 348(5), TOOLING 358). | 0 | 0 | 0 | 0 | 41b5d542 |
| A230 | 'Diez-Lenguas' Weerhat keeps its single quotes in two journals (DECISIONS 333). | 2 | 2 | 0 | 0 | 1f7848f5 |
| A229 | J'Zhirr takes the Npc spelling in the key and three lines; the Gnisis names stay (owner). | 4 | 4 | 0 | 0 | 78478f19 |
| A228 | The case-only rename test keeps out of the outer git index. | 0 | 0 | 0 | 0 | 3e82df60 |
| A227 | Twelve topic ids in sentence case by case-only renames (DECISIONS 185(1)). | 12 | 12 | 0 | 0 | 8467255a |
| A226 | `rename_topic.py` renames a topic id by case alone (TOOLING 357). | 0 | 0 | 0 | 0 | 51405f38 |
| A225 | Names beside the titles rule: the battle, Kagrenac's Tools, the Wolf Queen, J'Zhirr (DECISIONS 356). | 39 | 39 | 0 | 0 | 7aff1c46 |
| A224 | Cited work titles in sentence case inside straight double quotes, 120 records (DECISIONS 356). | 120 | 120 | 0 | 0 | 2b6b30a1 |
| A223 | `just esm-reverts` compares every non-text value with the masters (TOOLING 355). | 0 | 0 | 0 | 0 | 0aa18a0c |
| A222 | 'Botas del apóstol': one copy of each re-created info per install (DECISIONS 351). | 4 | 0 | 4 | 0 | 0fc6ec91 |
| A221 | Prophecy verse titles in sentence case, in quotes (DECISIONS 353). | 14 | 0 | 14 | 0 | ba63da34 |
| A220 | 'Tumbas de Skaalara' removed (DECISIONS 352). | 1 | 0 | 1 | 0 | 9ceff10b |
| A219 | The `just cell-stubs` gate (TOOLING 354). | 0 | 0 | 0 | 0 | 15c8fbda |
| A218 | Script logic equals the masters (DECISIONS 348, 351). | 10 | 10 | 0 | 0 | b02d4733 |
| A217 | The LtM_MaduraQuest gates and Kaye's 200 gold removed (DECISIONS 348). | 4 | 4 | 0 | 0 | ddfe1304 |
| A216 | Dialogue info order equals the masters' (DECISIONS 351). | 107 | 107 | 0 | 0 | 1dc63b7f |
| A215 | DialogueInfo non-text fields equal the last master (DECISIONS 351); 'compasión' and 'falso encarnado' held (DECISIONS 350). | 127 | 127 | 0 | 0 | 1ccc9cd8 |
| A214 | Cells, references and path grids equal the merged vanilla values (DECISIONS 351). | 462 | 462 | 0 | 0 | 1c01190a |
| A213 | Non-text record fields equal the last master (DECISIONS 351). | 272 | 272 | 0 | 0 | 0d82af8a |
| A212 | The partial DELETED stubs delete every vanilla reference by RefNum (DECISIONS 349). | 5680 | 5680 | 0 | 0 | 036bd854 |
| A211 | The A1_6 informant lines write journal index 45 again (DECISIONS 351). | 7 | 0 | 7 | 0 | e8ecb71e |
| A210 | The owner's calls on the pre-release evaluation (DECISIONS 347). | 136 | 136 | 0 | 0 | d180f010 |
| A209 | The pre-release evaluation's clear fixes and four topic renames (DECISIONS 346). | 304 | 286 | 18 | 11 | 5a664dcc |
| A208 | The four per-book notes left open in A207, by hand (owner). | 7 | 0 | 7 | 0 | 41efd727 |
| A207 | Pre-release cleanup (owner); run-log rows before A200 moved to docs/run-log-archive.md. | 0 | 0 | 0 | 0 | 97e03663 |
| A206 | The owner's answers of 2026-10-16 recorded under Open owner calls. | 0 | 0 | 0 | 0 | d31e9c3b |
| A205 | `just run`, the one-command run loop (TOOLING 345). | 0 | 0 | 0 | 0 | 5eaab3a8 |
| A204 | The topic-graph and topic-collisions keep files deleted; links.tsv is the one list of link exceptions (TOOLING 344). | 0 | 0 | 0 | 0 | c6bb6c23 |
| A203 | "Lord" before a name keeps its capital in names (DECISIONS 343). | 5 | 0 | 5 | 0 | 9dd934ef |
| A202 | E1 of DECISIONS 341: the Nord bounty greeting; its clip is now stale. | 1 | 0 | 1 | 0 | eabb30d2 |
| A201 | The Temple guard bark keeps one address (DECISIONS 338). | 1 | 0 | 1 | 0 | a435c5ef |
| A200 | Anara greets the serjo with tú (DECISIONS 342). | 1 | 0 | 1 | 0 | 61745d87 |

Runs 1-8 predate the counts in the run headers; their details are in
`docs/evidence/51/20260904-prose-disputes.md`. The unit partition is frozen
in `layers/core/tables/prose-plan.tsv` (written once by `just prose-report
--write-plan`); do not regenerate it mid-pass, or unit membership shifts.

## Queue and recorded completions

### Remaining units

Hand-kept: `layers/core/tables/prose-plan.tsv` minus the runs in the run log
(here and in docs/run-log-archive.md); update it in the same commit as the
run. Required units remaining: 0 (the books finished with run B24).
Optional units remaining: 189. The per-book notes are all done.

| Family | Remaining | Next unit | Priority |
|---|---:|---|---|
| books | 0 | (done) | required |
| mw-voice | 143 | mw-voice-001 | optional |
| tr-voice | 21 | tr-voice-01 | optional |
| bm-voice | 25 | bm-voice-01 | optional |

## Open owner calls

The one list of blocked or deferred work. ROADMAP.md "Deferred" and
TODO.md "Owner" point here. Each item names its owning entry and who can
unblock it. Close an item by doing the work, recording the status in a new
entry (never edit an old one) and moving it to "Resolved".

Ask the owner one call at a time, with a recommendation and the option
rejected (AGENTS.md). Wording and register calls are the editor's;
destructive steps, rows of the two protected lists and reversals of an
earlier owner call go to the owner.

### Waiting on the owner (from 2026-10-15)

- **In-game look at 0.0.4** (DECISIONS 377; owner, deferred 2026-10-20).
  The owner checks the longest names (38 characters) where OpenMW clips
  with no ellipsis: the repair and recharge dialogs, the quick-key magic
  selection and the magic menu (e.g. `steel warhammer of smiting`,
  `shockbite battle axe`, `absorb spell points [ranged]`, `fortify blunt
  weapons skill`), plus the l10n labels "Compartir con el compañero"
  (Share) and "Precio por tu cabeza" (sBounty). A clipped name is
  shortened by the rungs of DECISIONS 377. Since DECISIONS 386, also check
  the 33 names that clipped in 0.0.4 in their new forms (A320) and the
  names within 8 px of their budget, the measurement's margin of error
  (`tmp/width/research.md`; e.g. `gauntlet_fists_l_unique` and
  `adamantium_shortsword_db` at exactly 277 px). Once the first split ships, also
  check that OpenMW loads `Morrowind (es).top` (TOOLING 389): a marked word
  such as "forastera" is a link that opens its topic.
- **Licence and redistribution note** (no entry yet; owner). Settle a
  licence and write a redistribution note before any public release; 0.0.3
  is private, for testers. It must cover the upstream Spanish plugins that
  `layers/core/plugins/` derives from (DECISIONS 348(5)), the upstream art
  in `layers/core/assets/Bookart` and `layers/core/assets/Textures`, the
  ElevenLabs clips in `layers/core/assets/Sound/Vo` (some with voices cloned
  from the English lines), and the Bethesda record data the plugins carry.
- **No-op records** (DECISIONS 204; owner). 4574 records byte-identical to
  their last English master stay in the plugins. Deleting them fails `just
  coverage` (2727 en-only), and a gate that accepts absence would hide
  untranslated names. Owner, 2026-09-11; on 2026-10-16 the owner said keep
  waiting. Revisit at the end of the project.
- **Voice units** (DECISIONS 311; owner). Optional, not planned, outside
  pass 6's done test; the owner declined them on 2026-10-16. Run them with
  the same workflow and brief if a later pass reaches them; "Remaining
  units" counts them.
- **Voice clips** (DECISIONS 341; owner). `just voice-stale` lists 7 clips
  (6 from earlier passes and n/m/Hlo_NM019.mp3 since A202), to regenerate
  together when the owner next runs voice.
- **Editor calls open to veto** (owner). Made while the owner was away (to
  2026-10-16); each is reversible with a new entry:
  - DECISIONS 337, the largest edit to protected text: the 36 Lessons were
    read again sentence by sentence and about 300 meaning errors were fixed
    by hand in 41 keep-listed records, with one word per image across the
    series ("Rostro de Agua", "el simulacro", "tablilla"). Evidence:
    docs/evidence/337/20261016-lessons-review-01-12.md,
    docs/evidence/A189/20261016-lessons-review-13-24.md,
    docs/evidence/A190/20261016-lessons-review-25-36.md,
    docs/evidence/337/20261016-lessons-rulings.md,
    docs/evidence/337/20261016-d337-notes.md. Sermon 15's Vivec now gives
    the Hortator tú (158(1)); its variety-keep row goes stale, and the owner
    kept the row (2026-10-16).
  - DECISIONS 338: the other protected records got the same meaning read
    (13 fixes). 158(1)'s tú/vos/vosotros rule governs the 36 Lessons;
    elsewhere a keep-listed record's archaic vos stays as written
    (bk_LegendaryScourge; the mother and son of BookSkill_Athletics1;
    Nerevar and Dumac in bk_vivec_murders; the frost atronach). The
    alternative is 158(1) on every keep-listed record (spans in
    docs/evidence/338/20261016-protected-review-b.md).
  - DECISIONS 342 reverses one item of 339: Mehrunes Dagon's Say line says
    "digno portador de la Navaja de Mehrunes". 339 had frozen "del Navaja"
    believing the line had a clip; provenance.json has none, so 341's rule
    applies. The other 99 dropped minor items and their reasons are in
    docs/evidence/342/20261016-minor-sweep.md.
  - A201 reverses 338's rejection of D7 for the same reason: the Temple
    guard bark has no clip. It says "Someteos a los Tres, los Espíritus y
    vuestros Señores." The alternative is review B's tú ("Sométete ... y tus
    Señores"), which would leave the record's variety-keep row stale.
  - DECISIONS 317 supersedes 76(3): "Lady Barenziah" and "Lady Almalexia"
    replace "la señora X". 76(3) had declined entry 46's "Lady" licence on
    purpose, so this reverses a considered ruling, not a slip.
  - DECISIONS 316, Pride grace: "y los haré valer, a ellos y a mis antiguos
    derechos" (the researcher's option a) over "y me afirmaré en ellos".
  - DECISIONS 319(1): the witches' "the Lord Hircine" is "Lord Hircine",
    not a devotional "el señor Hircine".
  - DECISIONS 318: the quest names "Templo: La gracia del valor/de la
    audacia" lose their article, like the English and the other five.
  - DECISIONS 329: "master of security" (Hecerinde, the South Wall quest)
    is "maestro de la seguridad" everywhere, as the quest title and journal
    already had it, not "jefe de seguridad".
  - DECISIONS 331: the five Tribunal "Hand X" NPC names are "Mano X";
    "golem" is "gólem" by the DLE spelling; English interjections become
    Spanish only on unvoiced lines, so 11 voiced barks (Hiss, Hah, Oomph,
    Humph) keep their English with their clips.
  - DECISIONS 333, banners: entry 215 is read as covering every shop
    banner, so 55 Activator banners went back to their cells' Title Case,
    reversing the DECISIONS 26/30 sentence case on those records, and
    `sentence_case.py` keeps them. The likeliest veto; the alternative is
    sentence-case banners that differ from their cell only in case.
  - DECISIONS 333, cells: "Balmora, Gremio de la Morag Tong", "Tel Branora,
    Mazmorras de la Torre", "Tel Vos, Mazmorra", "Ebonheart, Misión
    argoniana", and the feminine "Milie Hastien: Ropera Exquisita" for a
    female shopkeeper.
  - DECISIONS 333, "Jon Buhonero": the Choice follows the NPC record and
    its journals; the alternative is the English surname "Hawker"
    everywhere.
  - DECISIONS 335: "Alfhedil Taja-Elfos", "Livia la Roja", "Arroyo-Turbio"
    (Breech-Star kept in English, as 155(9)); the ship "Bella Helas"; "Brea
    de tumba" for Gravetar, a coinage; the engine strings "Preferencias"
    (the widest tab label; unseen in game) and "Habilitar control", LatAm
    "control" over peninsular "mando".
  - DECISIONS 336: meaning fixes in seven keep-listed books (sermons 3, 10,
    17, 19, 26 and 32, and bk_manyfacesmissinggod), by hand after the
    length and negation screens; the sermons keep the register of entry
    158.
  - DECISIONS 330: the Imperial greetings' "Drake" is "Draque" ("Draque y
    Dragón", "Salve bajo el Draque"), the coin's word, itself the dragon;
    and Ennbjof's "old reaver" is "viejo asolador", the reaver.npc word, not
    raider's "saqueador".

### From the release scans (2026-10-21)

None open.

### Open for the orchestrator

- **Player-sex split** (DECISIONS 388; orchestrator). Tooling done
  (TOOLING 389; A324-A327). Brief done (A328). The workflow pilot `ps-p1`
  is applied (A338, A339: 189 pairs), and the tools learned from it
  (A340: rank names, `SameSex`, `unsplit`). The run `ps-p2` is applied
  (A341, A343: 381 pairs). 16689258602436323803F ("Eres consejero y eres
  nuestra adalid") stands: the editor allows two separate "eres" clauses.
  The run `ps-p3` is prepared (A344: 397 lines, the 4 lines `ps-p2` held
  out, Topic and Persuasion) and waits for the workflow. Held for a tool
  fix: 1882929519273112565 (a twin copying a vanilla script with an
  undefined journal index) and 19449303251641231983 (a reused INFO id
  esm-reverts pairs across topics). 14148643117627102 is in
  `variety-keep.txt` and waits for the owner. The rest, topic by topic:
  the Topic lines left, then Voice Hello as its own run. Two lines a `SameSex` filter
  gives to a female player only say "huérfano" and "amigo" and are fixed
  in place, not split: 19821293371703031681 and 23507190521698815597
  (`player_sex_scan` lists them).
- **The PfP pilot layer plan** (no entry yet).
- **FU1**: remove the scripts/pass6/checks.sh stub and `just run-checks`
  after one release (TOOLING 369;
  `docs/plans/impl/261020-0900-layer-first-layout.md`).
- **FU2**: the build-failure test that passes vacuously (TOOLING 369; the
  same plan).
- **Retire `tools/runs/apply_run.sh`** once a real `just run` has gone
  through (TOOLING 345; A205).
- **Replace the upstream art** in `layers/core/assets/` (`Bookart/` maps,
  `Textures/` menu and journal buttons) with the project's own. Long-term,
  tied to no version (DECISIONS 348(6), 371).

### Resolved

- 2026-10-21, Sanguine wisdom rings (consistency scan row 10; DECISIONS 386(2), A322): constant-effect rings appear in no clipping list, so both take the full family form, "Anillo de saber transcendente sanguíneo" and "Anillo de saber transfigurante sanguíneo".
- 2026-10-21, "Plantación gro-Bagrat" (case scan D12; DECISIONS 385(8), A317): the cell takes the orc particle in lower case, as the Npc and two lines write it.
- 2026-10-21, "Mina de Huevos Inanius" (case scan D6; DECISIONS 385(5), A316): the topic and its nine lines take the cell label by a case-only rename.
- 2026-10-21, "planta subterránea" (case scan D4; DECISIONS 385(6), A315): the topic stays; a line naming one canton's underworks takes its label, a generic one stays lower case.
- 2026-10-21, "Tío Crassius" (case scan D8; DECISIONS 385(7), A314): his self-chosen byname keeps its capital in every line.
- 2026-10-20, keep-list book names under DECISIONS 377 (A284): the five
  Real Barenziah volumes take the comma, the seven "Un baile en el fuego"
  chapters say "capítulo", the 37 Vivec sermons take the comma, and Aevar,
  Dawn and Dusk and the Homilies regain their article, all by hand edit
  (Edit, one record at a time). Their term rows follow. Open: the term
  rationales of the sermons still argue for the abbreviated "sermón" form,
  and the Real Barenziah body title lines keep "vol." without the comma
  (the Homilies title line follows its name, as the lint gate requires).
- 2026-10-20, "¿" and "¡" do not show in game (TOOLING 374): the release
  makes the project's own TrueType font, TES3ES Cards (OpenMW's
  MysticCards renamed, with "ª" and "º" added), the default font, and
  `just glyphs` gates every character of the text against it. The owner
  checked 0.0.3 in game: `key_divayth00` reads "637ª llave de Divayth".
  With OpenMW's MysticCards, before the copy, "¿Puedo ayudarte en algo?",
  "¡SEÑOR!" and "¡Solo Él…!" showed; the name keeps TES3ES Cards.
- 2026-10-20, the in-game install test of 0.0.2 (TOOLING 366, 367, 370):
  the owner installed the rebuilt zip with the paste block on OpenMW for
  macOS, and it works. The zip was rebuilt after A273, so it holds every
  fix up to that run.
- 2026-10-20, the snow-wolf term row (DECISIONS 372, 373): the two editor
  test Npcs are translated, their spell-skip rows go, and
  snow-wolf.creature guards "lobo de las nieves".
- 2026-10-20, the items left by DECISIONS 347: "el señor despertado",
  "soñador(es)" lower case, the frost-giant and hard-labor term rows
  (DECISIONS 373); "Durmientes" and the verse titles were already settled
  (356(7), 353).
- 2026-10-20, the snow wolf: "lobo(s) de las nieves" everywhere, the
  topic renamed (DECISIONS 372).
- 2026-10-20, the calls left by the targeted review: its disputes
  (DECISIONS 359), stage directions (360), sMouse (361), the Witchhunter
  class (363), the shield and DetectAnimal descriptions (364), sTypeAbility,
  sEffectFeather, sEffectLock and the "¡Ha!" twins (365); and the install
  method, release version, digest and layout calls (TOOLING 366-369); the
  plugin names, "<master> (es)" (TOOLING 370).
- 36 Lessons address, left from the meaning review (DECISIONS 336): closed
  by DECISIONS 337. Sermon 8's Nerevar keeps vos to Ayem, a mortal to a
  goddess, as DECISIONS 158(1) gives; sermon 30's City-Face keeps tú to
  Vivec (the pair is consistent).
- 2026-10-16, asked interactively: the keep files deleted (A204, TOOLING
  344); the owner's README edit committed (9add51ad) and the pending README
  text applied (2d480a75); "Lord" capitalized in names (A203, DECISIONS
  343); E1 fixed now, its clip regenerated later (A202); no notes on
  accident rows (docs/links.md open question 4 closed); the run loop built
  (A205, TOOLING 345); the voice units not run; sermon 15's stale
  variety-keep row kept; no veto of the editor calls above.
- Stale rows of the two `Type:id` lists (TOOLING 181). These files are also
  the registry of records no script may rewrite, so a row can stop
  excusing a hit and still earn its place. `variety-keep.txt`: closed
  (owner, 2026-09-11); the 14 rows with no peninsular usage left stay as
  protection (11 on 36 Lessons volumes, 3 books P01 reviewed by hand), and
  `ratchet.tsv` row `variety stale` explains each; `just variety` keeps
  printing them. `spell-nofix.txt`: closed. After the allow-list sweep
  (261fcea4) its rows are again the only thing keeping those records quiet,
  so they stayed; owner 2026-09-23 dropped DialogueInfo:32065163782607818
  (no misspelled word) and kept 30296141122756419159; 26 rows (P01,
  12c02d3c, touched it last).

Noted, not a call: nothing in the release sets `preferred locales`, so a
player picks "español" once from the Language dropdown (LEEME.txt says
where). The release folder is a data directory, not a config directory, so
a `settings.cfg` in it would not be read; presetting the locale would mean
one more line for the player to paste into their own settings.cfg. Raise
it only if the dropdown proves too obscure.

## Conventions worth remembering

- A sweep keyed on an English word checks the speaker and the English of
  every hit (DECISIONS 55, the honey lesson). Replacing "el X" inside "del
  X" needs a word-boundary aware pattern (the "dla señora" slip of run 21).
- `--force` on a batch apply is only for links the reviewer listed as
  accidental (DECISIONS 54, 67); a topical link is never forced away.
- Twins: identical English and filters get identical Spanish; a single
  out-of-batch twin is swept to the faithful reading rather than matched.
- Two processes never write `layers/core/plugins/` at once: a review agent
  patches only `tmp/batches/*.verified.json`; sweeps and renames wait for
  the workflow.
- Subagents never edit ROADMAP.md, DECISIONS.md, GUIDELINES.md, README.md
  or justfile, never `git add` or commit, and never run `just lint` or
  `just align` while the orchestrator might. They may and should edit this
  file.
