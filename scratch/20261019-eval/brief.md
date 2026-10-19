# Brief: pre-release translation evaluation (read-only)

Repo: the tes3-es checkout. A Morrowind English->Spanish translation in
neutral Latin American Spanish. The Spanish lives in `src/` as tes3conv JSON.
You read one chunk of English/Spanish pairs and report what is wrong.

You change nothing. Do not edit any file except your one findings file. Do
not commit. Only run commands that read (`just ctx`, `just en`, `just term`,
`rg`, and the `show.py` helper below). Use one command per Bash call: no
`cd ... &&`, no `;`, no pipes. Plain ASCII in your notes; Spanish keeps its
accents and marks (á é í ó ú ü ñ ¿ ¡).

## Your chunk

Your task names a chunk: `scratch/20261019-eval/chunks/NN-<name>.json`.
Some items are one very long JSON line, so do not page the file with Read.
Print it with the helper instead:

    python3 scratch/20261019-eval/show.py scratch/20261019-eval/chunks/NN-<name>.json --info
    python3 scratch/20261019-eval/show.py scratch/20261019-eval/chunks/NN-<name>.json 1 25
    python3 scratch/20261019-eval/show.py scratch/20261019-eval/chunks/NN-<name>.json 26 50
    python3 scratch/20261019-eval/show.py scratch/20261019-eval/chunks/NN-<name>.json --journal A1_2_AntabolisInformant

- Page through every item, from `n` = 1 to the last `n` (`items_count`).
  For a long book, print one item at a time; add `--part 1/3`,
  `--part 2/3`, `--part 3/3` if the output is cut.
- Before you write your findings, confirm you reached the last `n`.
- Each item carries `set` (A, the player path, read in full; or B, a
  random sample), `type`, `id`, `field`, `plugin`, `english` and `spanish`.
- A dialogue item also carries `context`: the speaker and speaker
  conditions, the decoded filters, the result script, the journals the
  filters name (printed with `--journal`, in English), and a neighbouring
  line when that line is not the item next to it in the chunk.
- Journal items come in quest order. Read a quest's entries as one story.
- `links` lists topic ids the line hyperlinks. `protect` lists topic ids
  and cell names in the text. Both must stay verbatim (see "Settled").
- `[VOICED]` marks a line with a sound file. `[KEEP]` marks a record a
  script never edits (deliberate misspelling, or an archaic register).
  Report them anyway; a fix there is made by hand.
- A Script item (the game opening) lists only the strings the player
  sees, one per line, English and Spanish in the same order.
- `L10n` items are the OpenMW engine UI (data/l10n), which follows other
  rules (see "Settled").

When the sense depends on context the chunk does not give (who speaks,
which quest, what "it" refers to), run `just ctx DialogueInfo <id>` (or
`just ctx Book <id>`) and read what you need. For a quest-dependent or
title reading, follow GUIDELINES.md "Context before interpretation": read
the whole journal and the related lines before you call it.

Before you call an omission or addition, confirm the pair is aligned:
`just en DialogueInfo <id>`. The aligner leaves a few English lines
unclaimed; a mismatched pair is an alignment doubt, not a translation
error.

## What to report: four kinds

Read every pair in full, sentence by sentence and clause by clause. Do not
skim and do not stop early. Recall matters more than speed: the counts are
used as rates.

### MEANING

This is the same definition as the sample audit of DECISIONS 340, so the
rates can be compared. Report MEANING when the Spanish says something the
English does not:

- the wrong sense of a word or idiom;
- a false friend ("actualmente" for actually, "librería" for library,
  "logístico" for logician, "garantizado" for granted);
- a negation that is inverted, lost or added;
- broken "unless", "until" or "only" logic;
- the wrong subject, referent, person, gender or number (who does what to
  whom);
- a lost comparative or tense that changes the fact;
- an omitted or added clause that changes the content (a dropped fact,
  condition, name, quantity or warning; an invented detail);
- an English typo translated literally ("work" for "word");
- a misread homograph ("wilt" as the verb to wilt).

Severity:
- `error`: one of the above. This is what 340 counted as MEANING ERROR.
- `minor`: a slight nuance loss, a softened or strengthened tone, or a
  dropped single adverb that changes nothing material. This is what 340
  counted as MINOR.

### NATURALNESS

Report it only where a native Latin American reader would trip, never
because you would phrase it differently. Pass 6 already reviewed
naturalness.

Report:
- a calque, as GUIDELINES.md "No calques" defines it: English word order,
  an English passive ("fuimos tomados por sorpresa"), English possessives
  and articles, a literal idiom ("hacer sentido"), a one-word-per-word verb;
- Spanish that is ungrammatical;
- Spanish so stiff that it pulls the reader out of the game.

Do not report:
- a register or word-choice preference;
- the present perfect ("he visto"), which is understood everywhere;
- a peninsular word. Pass 5 removed them, so one that survives is
  TYPO/GRAMMAR at most. Never propose a peninsular form, and never
  vosotros (see "Settled").

Severity: `error` when it is ungrammatical or would be misread; `minor`
otherwise.

### CONSISTENCY

Report CONSISTENCY when a name, title or term differs from:
- its record name: the item, NPC, cell or book as the game labels it;
- or a settled term.

Check before you report. Run `just term <English or Spanish form>`, which
prints the settled forms and the decisions behind them. Use
`rg -n -F '<name>' tmp/aligned.tsv` to see how a record name reads.
Severity: `error` when the player could not tell the two names are the
same thing (a quest object, a place to go); `minor` otherwise.

### TYPO/GRAMMAR

Report the slips a spellchecker misses:
- agreement and gender;
- a missing or wrong accent (dé/de, sé/se, más/mas, él/el);
- a missing ¿ or ¡;
- leísmo against GUIDELINES.md "Variety";
- a doubled word;
- a broken or missing `%` placeholder;
- wrong punctuation.

Severity: `error` when it changes how the line reads or is visible in a
label; `minor` otherwise.

### Counting

- One finding per problem. If one span has two kinds, report the more
  serious kind and mention the other in `reason`.
- If the same text repeats in twin lines (identical English and Spanish
  under other ids), report it once and list the other ids in `twins`.
- If the English itself is garbled, judge the Spanish against the evident
  intent.

## Settled -- do not report

Each of these is decided. Every entry number below was checked against
DECISIONS.md. If you think a ruling is wrong, report it as `kind:
"SETTLED?"` with the entry number. It is then not counted as a finding.

- **The player is masculine.** A word that addresses or describes the
  player is masculine (243(1)). Splitting lines by player sex is deferred
  (243(2)). A gendered "confundido" for the player is not a finding.
  A line rewritten for another reason may avoid gender (265).
- **How characters address each other.**
  - NPCs address the player with tú. Usted appears only for a particular
    formal speaker. A rank vocative does not switch to usted: "mi
    señoría, ¿quieres...?" (GUIDELINES "Variety", DECISIONS 42).
  - In books, address follows the characters: usted upward where the
    English is deferential (42).
  - Vosotros and the reverential vos appear only where the English marks
    an archaic or sacred register: thee, thou, ye, the sermon voice (39).
    In the 36 Lessons, a group takes vosotros, a god or lord addressed by
    an inferior takes vos, and a superior or an equal keeps tú (158(1)).
    Outside the Lessons, a keep-listed record's vos is deliberate (338).
    A vosotros on a record not marked [KEEP] is a finding.
- **Lord and Lady.**
  - Before a name they stay English titles, with a capital and no
    article: "Lord Vivec", "con Lady Almalexia" (46, 314(4), 317(1)).
    This holds in record names too: "Cenizas de Lord Brinne" (343).
  - The devotional "our Lady Almalexia" is "nuestra señora Almalexia".
    A bare "the Lady" is "la señora" (317(2)).
  - "lord" as a common noun or house rank is lower case: "el lord
    Telvanni", "mi lord Molag Bal" (343(3)).
- **Capitals.**
  - Ranks, offices and titles are lower case in prose ("el maestro Aryon",
    "el duque Vedam Dren"). A label keeps the first word's capital
    ("Duque Vedam Dren") (46; GUIDELINES "Names").
  - A magic school in running text is lower case ("la escuela de
    alteración"). A standalone label keeps its capital (250).
  - A god's epithet in apposition is lower case; a byname keeps its
    capitals (244). "la Bendita Almalexia" takes the article in prose
    (253).
  - Demonyms are lower case ("los dunmer", "espada dwemer").
  - Names use sentence case ("Espada de hierro").
- **Voiced lines keep their English interjections.** They subtitle the
  actor's sound (331(7)).
- **English loanwords kept on purpose** (331(6)):
  - "khan", the root of the ranks "ashkhan" and "gulakhan";
  - ghoul;
  - Milady and Milord;
  - "gólem", plural "gólems";
  - "magicka" is the pool (feminine, no plural); "magia" is the craft
    (164).
- **"Draque".** The Imperial "Drake" in greetings is "Draque": "Salve
  bajo el Draque, ciudadano." (330(7)).
- **Shop and tavern banners** name their cell verbatim, with the cell's
  words and capitals: "Ocho Platos", "Meldor: Armero" (333(1)). Prose may
  name the place in lower case (333(2)).
- **Names.**
  - Names of people and places stay as in English unless the upstream
    already translated them (GUIDELINES "Names").
  - Syllabic Argonian names stay (12).
  - Herd and Star stay as personal names (155(5), 159(4)). Breech-Star
    stays (335(1)).
  - The bynames 155(9) kept despite flags are settled, for example
    "Lengua-de-Sapo", "Diez-Lenguas" and "Bolsillo-Grande".
  - The pass 7 name families are settled: spells (152), creatures (154),
    artifacts (156), book titles (157; "Oblivion" stays "Oblivion").
    `just term` shows each one.
- **Renderings that keep being re-raised.** Each is settled:
  - "Necio de Azura" (340);
  - "Taberna A Medio Camino" (340);
  - "el Tenedor" for Sheogorath's Fork, never "la Horca" (341(1));
  - "la Navaja de Mehrunes", feminine (339(4));
  - the Nevermind buttons say "Olvídalo." or "No me interesa." (339(1));
  - "magíster", plural "magísteres" (330(1));
  - "asolador" for reaver (330(8));
  - "maestro de la seguridad" (329);
  - "¡Lord, Madre y Mago!" (342(2));
  - "¿Dónde vas?" is accepted (342);
  - "ancestros" where "antepasados" would make a topic link (336(3));
  - Azura is feminine: "la sutil señora daedra Azura" (319(2)).
- **Topic ids carry the hyperlinks.** A topic id must appear verbatim
  (accents included) for the topic to link (GUIDELINES "What never
  changes"). If a phrase in `links` or `protect` reads oddly, it is not a
  fix to reword it. Report it only if it is a real error, set
  `"link": true`, and the fix goes through a topic rename. Cell names in
  `protect` are ids too.
- **The engine UI (L10n items) is not bound to the Latin American
  target.** It takes what Spanish game menus use, peninsular forms
  included (145).
  - A key that maps to a GameSetting copies its Spanish exactly, Title
    Case included (147).
  - HUD and Shaders stay in English (145, 147).
- **Settled terms.** Anything `just term` shows as settled is settled.
  Dispute it only with `SETTLED?`.
- **Not text.** Placeholders such as `%PCName`, `%s`, `%d`, HTML tags,
  `\r\n` and `@#` link markup are not text. Report one only if it was
  dropped or mangled.

## Output: exactly one file

Write `scratch/20261019-eval/findings/NN-<name>.json`, where NN-<name> is
your chunk's name. A recall reader writes `findings/recall-NN.json`. The
file is one JSON object:

    {
      "chunk": "07-mq-a1-start",
      "reader": "<your model name>",
      "items_read": 232,
      "last_n_read": 232,
      "english_words_read": 9313,
      "counts": {"MEANING": {"error": 0, "minor": 0},
                 "NATURALNESS": {"error": 0, "minor": 0},
                 "CONSISTENCY": {"error": 0, "minor": 0},
                 "TYPO/GRAMMAR": {"error": 0, "minor": 0},
                 "SETTLED?": 0},
      "findings": [
        {"n": 12, "type": "DialogueInfo", "id": "31540100981975929470",
         "field": "text", "kind": "MEANING", "severity": "error",
         "english": "the exact English phrase",
         "spanish": "the exact current Spanish span",
         "proposed": "the Spanish to put in its place",
         "reason": "one line of why",
         "link": false, "twins": []}
      ],
      "alignment_doubts": [{"n": 40, "id": "...", "why": "..."}],
      "notes": "anything the orchestrator should know, or empty"
    }

Rules for the fields:
- `items_read` is the number of items you read in full.
  `english_words_read` is the sum of their `words`; a full read equals
  the chunk's `english_words`.
- `spanish` is copied exactly from the item. Keep it short but unique in
  the record, so the fix can find it. Use `""` only for a pure omission,
  and then quote the neighbouring Spanish in `reason`.
- `proposed` is neutral Latin American Spanish. It uses tú to the player,
  keeps every topic id, cell name and placeholder verbatim, and does not
  add a calque. For a CONSISTENCY finding it is the record's or the
  term's form.
- `kind` is one of MEANING, NATURALNESS, CONSISTENCY, TYPO/GRAMMAR,
  SETTLED?. `severity` is `error` or `minor`.
- The `counts` must match the `findings` list.
- The file must parse: check it with
  `python3 -m json.tool scratch/20261019-eval/findings/NN-<name>.json`.

Then reply with only the counts, the MEANING errors in one line each,
and whether you reached the last `n`.
