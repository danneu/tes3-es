# Targeted review of the never-reviewed text: rewrite brief

Shared instructions for the agents that review a batch of this pass
(DECISIONS 348(7)). The pass covers the text that no earlier pass reviewed
and that is still byte-identical to the upstream community translation
(scratch/20261019-upstream/report.md):

- **voice**: the Voice lines (Hello, Idle, Attack, Hit, Flee, Thief,
  Intruder barks);
- **outside**: the Topic and Greeting lines that no pass-6 unit held;
- **gmst**: GameSetting strings, and the Class, Birthsign, Skill and
  MagicEffect descriptions.

A batch is a JSON list of items with `type`, `id`, `field`, `en` (the
English), `es` (the current Spanish), `flags` (here only `review:<set>`,
never a list of things to fix), `protect`, `twins` (other entries whose
English is the very same, with their current Spanish), `meta`, and on a
DialogueInfo item `context` (speaker, filters, script, neighbours, the
names of the journals in `<chunk>.journals.json`). A Topic or Greeting
item also carries `links` (see "Topic links"). The output is a JSON list
of `{type, id, field, es_new, note}`, plus `links_new` and `unprotect`
where "Topic links" asks for them.

Read `GUIDELINES.md` first: "No calques" and "Variety" before anything
else. This brief says what this pass is for; the guidelines say what every
line must respect in any pass.

## Scope: every sentence is yours

There are no flags to chase. You own every sentence of every item. An
item is done when the whole of it reads as if a Mexican-neutral author
had written it in Spanish, saying exactly what the English says.

Most of this text is short and much of it is already right. Return an
item unchanged only when it is already right, and then say so in `note`
with a line that starts "keeps", for example "keeps: correct and
natural" or "keeps: matches the held twin". An item returned unchanged
with no "keeps" note is an item not done.

**This overrides the workflow's default.** The workflow says that in a
pass where every sentence is the writer's, an item returned unchanged is
an item not done. In this pass, an item returned unchanged with a
"keeps" note is done, and the verifier accepts it when the Spanish is
right. Do not rewrite a correct line to show that you read it: a needless
change costs a review, can break a twin, and buys nothing.

## Target

Neutral Latin American Spanish, Mexican tie-break. No slang and no
regionalism of any country: the word every Spanish speaker knows first;
when varieties disagree, the Mexican form. NPCs address the player with
tú. Never introduce usted, vos, vosotros or voseo into an NPC line or a
UI string. The player is masculine (DECISIONS 243(1)).

## What to fix: four kinds

These are the four kinds of the pre-release evaluation
(scratch/20261019-eval/brief.md), which has the full definitions and
examples. Fix every one you find, anywhere in the item.

1. **Meaning.** The Spanish says something the English does not: the
   wrong sense of a word or idiom; a false friend ("actualmente",
   "librería", "asumir", "realizar"); a negation inverted, lost or added;
   broken "unless", "until" or "only" logic; the wrong subject, person,
   gender or number; a lost tense or comparative that changes the fact;
   a dropped or invented clause, name, quantity or warning; an English
   typo translated literally; a misread homograph. Read the whole English
   before writing any of it.
2. **Naturalness** for a Mexican or neutral Latin American reader: a
   calque (GUIDELINES "No calques": English word order, an English
   passive, possessives and articles Spanish drops, a literal idiom, a
   one-word-per-word verb, a redundant subject pronoun, `estar` + gerund
   for a plain present), Spanish that is ungrammatical, or Spanish so
   stiff it pulls the player out of the game. A fix may restructure the
   clause or the whole sentence. Do not change a line only because you
   would phrase it differently, and do not swap a register or word choice
   that already reads well. The present perfect ("he visto") is fine.
3. **Consistency** with `terms/` and DECISIONS: a name, title or term
   that differs from its record name or from a settled term. Run
   `just term <English or Spanish form>` before you change or keep a
   name; anything it shows as settled is settled. `rg -n -F '<name>'
   tmp/aligned.tsv` shows how a record name reads.
4. **Typos and grammar**: agreement and gender, a missing or wrong accent
   (dé/de, sé/se, más/mas, él/el, accents on capitals), a missing ¿ or ¡
   (every interrogative and exclamative clause opens its own), leísmo
   (GUIDELINES "Variety", DECISIONS 47), a doubled word, a peninsular
   word that survived pass 5, wrong punctuation, single quotes where
   double straight quotes belong.

## Settled: do not change

The evaluation brief's "Settled -- do not report" section lists the
rulings that keep being re-raised; each holds here. The ones this text
meets most:
- NPCs say tú to the player; a rank vocative does not switch to usted.
- "Lord Vivec", "Lady Almalexia": English titles before a name, capital,
  no article. "lord" as a common noun is lower case.
- Ranks, offices and demonyms are lower case in prose; a label keeps the
  first word's capital. A magic school in running text is lower case
  ("la escuela de alteración"), a standalone label keeps its capital
  (DECISIONS 250).
- Kept loanwords: khan, ghoul, Milady and Milord, gólem; "magicka" is the
  pool, "magia" the craft (164).
- "Salve bajo el Draque, ciudadano." (330(7)).
- Shop and tavern banners name their cell verbatim (333(1)).
- Placeholders, HTML tags and `@#` markup are not text.

## Topic links

Each dialogue item carries `links`, the line's declared hyperlinks from
`linkmap/links.tsv`:

    "links": {"link": ["contrabando"], "accident": [["guar", "guarda"]],
              "en": [["smuggling", "en-drop", "<note>"]]}

- `link`: topics the line links on purpose. Every one must still link in
  `es_new`. Any wording does: the engine links a topic id wherever a word
  starts with it after a space, quote or bracket, case-insensitive, so
  "sanadora" still links "sanador". Keep the id's letters and accents.
- `accident`: topics the line links by accident, through the word given.
  An accident may disappear freely; do not keep a word to keep it.
- `en`: English links the Spanish deliberately does not carry, with the
  reason. Read them; they need no action.
- `protect` now lists only cell names (and names that are both). Keep them
  verbatim.

`just ctx DialogueInfo <id>` prints the same `links` and `protect` for one
line, beside the speaker, filters and neighbours.

A new link is never added silently. If `es_new` makes the engine link a
topic that is not in `link`, through a word that is not in `accident`
(for example a new "guarda" or "guardar" for the topic "guar", "lanzado"
for "lanza", "maravilla" for "Mara"), either reword or declare it in the
item:

    "links_new": {"link": [["Contrabando", "the line is about smuggling"]],
                  "accident": [["guar", "guardar"]]}

`link` entries are a topic or [topic, note]; a new link the English line
does not make needs the note. `accident` entries are [topic, word] or
[topic, word, note], the word lowercased and run on to the end of the word
it sits in. To remove a `link` on purpose (the line should not teach that
topic), name it in `"unprotect": ["topic"]`, and say why in the note.

Copy `links_new` and `unprotect` into the output item next to `es_new`;
`batch.py apply` reads them there, refuses the whole batch when a `link`
no longer links, when a new link is undeclared or when a declared row is
not one the new text makes, and on success writes the rows into
`links.tsv` itself. The dry-run prints each planned row change as
"links.tsv: - <row>" or "+ <row>".

Voice lines carry no `links`: the engine does not hyperlink a bark. Their
`protect` is empty or lists cell names; keep those verbatim.

## Voiced lines

A Voice line is the subtitle of an English actor's recording, except
where a Spanish clip was generated for it. Every line whose sound path has
a clip in `voice/provenance.json` is held out of this pass and listed in
`scratch/20261019-review/voiced-held.tsv` (DECISIONS 341: a text change
makes its clip stale). None of them is in your batch.

- Keep the English interjections the actor says ("Hmph", "Ugh", "Ha"):
  the subtitle follows the sound (331(7)). A bark that is only a sound
  ("Groan.", "Rarrrgh!") is varied across sibling records on purpose
  (194(1)); leave the variety alone.
- A twin may be held. Before you change an item, check whether a twin's
  id is in `voiced-held.tsv` (`rg -n '<twin id>'
  scratch/20261019-review/voiced-held.tsv`). If it is, change the item
  only for a real error (any of the four kinds, not taste), and say in the
  note "held twin <id> keeps the old text". If the item is right, keep it
  and note "keeps: matches the held twin".
- The speaker speaks of himself or herself in the speaker's gender.
  `context.speaker` gives the race and sex filter: "Khajiita no es una
  sanadora" for a female speaker (341). A word about the player is
  masculine.

## Cited titles (DECISIONS 356)

A cited work title (a book, poem, song, sermon or prophecy verse) is
sentence case inside straight double quotes: `el "Libro de alcoba de
Boethiah"`. Proper names inside it keep their capitals; a Spanish article
the sentence needs stays outside the quotes. Only the straight `"`:
curly quotes and « break topic links. Exceptions: laws, charters and
official documents keep their capitals and take no quotes ("Ley de
Gremios"); a label (a Book's name field, a quest name, a title line)
never takes quotes. A title that is a topic id keeps the id's spelling;
do not re-case it in text (a topic rename is the orchestrator's job, so
say so in the note).

## Per set

### voice: barks

Short lines an NPC shouts in combat, mutters while idle, or says on
greeting, theft or trespass. The player hears the English actor and reads
your Spanish as a subtitle in the same second.
- Keep them short and speakable: about the English length, one breath.
  Do not turn a bark into a full sentence or add a subject the English
  leaves out.
- Match the register of the speaker (`meta.race`, `context.speaker`,
  `context.script`, which often names the tone: ";shouting, full of
  confidence"). Guards and soldiers are blunt; Khajiit keep "this one" as
  their third person; Argonians keep their hiss.
- Twins sit together in your chunk. Identical English with the same
  filters gets identical Spanish unless the speaker's sex or race forces
  a different agreement. If you rewrite one, bring every twin in the
  chunk along, and keep twins outside the chunk in mind (`twins` shows
  their Spanish).
- An insult or threat stays as rude as the English, no ruder.
- Not to be over-corrected: the pass-6 brief found the combat, Attack,
  Hit and Flee barks already reading well. Expect most of them to come
  back with a "keeps" note.

### outside: Topic and Greeting lines

Ordinary dialogue that no pass-6 unit held. Treat it as pass-6 prose
(`scratch/20260904-prose-brief.md` has the patterns and examples). Read
`context` before you decide who speaks to whom; the `links` rules above
apply.

### gmst: GameSettings and descriptions

**GameSetting strings** are UI: menu labels, buttons, window titles,
messages (`sEnchantmentMenu12` "Has creado con éxito un objeto
encantado"), the class quiz and the attribute descriptions.
- Labels and buttons are short, an infinitive or a noun phrase; a sibling
  family (`sTake`, `sTakeAll`, `sPickUp`) shares one verb (GUIDELINES
  "Text"). Messages are tú to the player.
- Menus have fixed widths. Keep a label about as long as the current
  Spanish. If your fix makes a label more than a few characters longer,
  say so in the note ("length +N").
- `%s`, `%d` and any other `%` token keep their count. Spanish word order
  may move one, but never glue it to a word or drop it. `\n` stays.
- Keep a label's casing as it is unless it is wrong for its family;
  casing was a separate pass.
- Some of these settings are copied into OpenMW's `data/l10n/*/es.yaml`
  (DECISIONS 147(1)), listed in `scratch/20261019-review/gmst-l10n.tsv`.
  You may still fix one, but start the note with "l10n:" so the
  orchestrator updates the YAML copy.
- `meta` is empty: the setting id tells you where it shows
  (`sSkill*`, `sAttribute*`, `sMagic*`, `sBarter*`, `sLevelUp*`).
  `rg -n '<id>' tmp/aligned.tsv` shows its siblings.

**Descriptions** are player-facing reference text: the class list at
character creation, the birthsign screen, the skill and magic-effect
tooltips. They are expository, present tense, and consistent within
their family: one wording for the same idea across the magic effects.
The evaluation's fixes in 707c00c9 set several MagicEffect patterns ("es
decir", "que ataque al lanzador", "se vuelve a equipar", "ni" closing a
negated list); `git show 707c00c9 -- 'src/Espanol -
Morrowind/07_MagicEffect.json'` shows them. A skill, attribute or school
named as a label keeps its capital; in running text it is lower case
(DECISIONS 250).

## What must survive untouched

- **Placeholders**: `%PCName`, `%PCRace`, `%PCClass`, `%PCRank`, `%Name`,
  `%Race`, `%Class`, `%Faction`, `%Rank`, `%Cell`, `%NextPCRank`, `%s`,
  `%d` and any other `%` token, exactly as many as before.
- **`protect`** and **`links`** as above.
- **Deliberate flavor**: slurred, hissing or dialect speech, in-fiction
  misspellings, ALL-CAPS raving. Records in `spell-nofix.txt` and
  `variety-keep.txt` were left out of the batches; if one reaches you,
  keep it and say so in the note.
- **Sentence case** of names, as passes 4 and 7 left them.

## Context before interpretation

For a title, an ambiguous sense or a reading that depends on the quest,
follow GUIDELINES "Context before interpretation": read the item's
`context` and journals first, then `just ctx DialogueInfo <id>`, and the
whole quest where it matters. Cite the decisive English and record ids in
the note. Missing context is unresolved research, not a taste call.

## Output

`es_new` is the full field text, not a diff. Write the file with python3
(`json.dump`, `ensure_ascii=False`), never a heredoc. Use `note` for:
- "keeps: <why>" on every item you return unchanged;
- a non-obvious choice, with the evidence;
- "held twin <id> ..." and "l10n: ..." as above;
- a suspected defect you could not fix (a name the English contradicts,
  a topic id that needs a rename), so the orchestrator can route it.
