# Mod-layer link calls: rewrite brief (2026-11-26)

plan/261126-1044/C11, owner ruling C. The layers are pfp, masterindex,
entertainers, firemoth and ebqartifact. `python3 -m tools.links.linkmap
check --layer <layer>` (TOOL-0652) reports 105 findings on 102 lines that
no row alone can settle. The rows that could settle a finding are already in
each layer's `links.tsv`. Each line left here needs one judgment.

Read `docs/GUIDELINES.md` first ("No calques" and "Variety" above all) and
`docs/DIGEST.md`. Then read "Topic links" in
`docs/briefs/20261016-links-brief-paragraph.md`, which this brief builds on.
Run `just term <word>` before you use a topic's Spanish name in a new way.

## The input

Each item is a spoken line that the mod layer owns. `meta.layer` names the
layer. Items have the usual shape, plus `link_findings`: the check's findings
on that line, each {problem, topic, detail}.

- `en` is the mod's English, which the Spanish must follow.
- Where the mod changed core's line, `meta.core_en` and `meta.core_es` show
  core's version.
- `links` shows the rows the line has now: the parent's and the layer's own.
- `just ctx DialogueInfo <id> --layer <layer>` prints the same, with the
  speaker, filters and neighbours.

## What each finding asks, and the two allowed outcomes

**not-carried**, and **unreachable** where the detail says "the keyword walk
does not find it": the English links `topic`, and the Spanish does not. For
not-carried, `topic` is the English topic, and the detail names its Spanish
name.

1. Reword so the Spanish links the topic's Spanish name naturally.
   - Change only the clause that has to change.
   - Declare the new link in `links_new.link`.
   - This is the usual answer when the English names the thing outright and
     Spanish can name it the same way. The player should be able to follow
     the same topic in both languages.
2. Keep the wording when linking would be a calque, would change the
   meaning, or would force the topic's exact form where Spanish needs
   another (gender, number, a verb for a noun).
   - Set `es_new` to `es`, unchanged.
   - Declare the row:

         "links_new": {"en": [["<English topic>", "en-drop", "<why>"]]}

   - Use `en-accident` when the English link is itself an accident: the word
     is the ordinary word, not the topic's subject. That note starts
     "keeps: English accident, ".
   - A note gives the evidence (what the topic is about, what this line
     means), not the rule.

**unnoted** (pfp only): the Spanish links a parent's `link` topic that the
mod's English no longer makes. These are mostly lines where PfP fixes core's
English: another place, another person, a corrected fact.

1. When the Spanish should follow the mod's English, reword it to say what
   the English says now.
   - If the link goes, name it in
     `"unprotect": [["<Spanish topic>", "<the mod's change>"]]`.
   - The note names what PfP changes, for example "PfP's English names
     Mournhold, not Almalexia".
2. When the link still fits the new English (the same subject in other
   words), keep `es` and give the link its note:

       "links_new": {"link": [["<Spanish topic>", "<why the link stays>"]]}

**unreachable** with "the speaker has no response on this topic": in this
mod the speaker answers nothing on the topic, though both languages link it.
Remove the link with `unprotect` and a note naming who answers the topic in
the mod. Then either reword so the Spanish does not name it, or keep the text
and add the `en-drop` row for the English topic, with the same note.

## Special cases

- `1475766503070330006F`, the pfp female copy of `1475766503070330006`:
  - The copy shares its male line's `link` row "infectado", but its Spanish
    says "infectada".
  - The copy cannot drop a row it shares: apply refuses that.
  - So reword it so the engine finds "infectado", in a form that does not
    depend on the player's sex. The perfect "te has infectado" is one such
    form, if it reads naturally.
- `2390217901252541`, pfp, "asuntos": see the speaker case above.

## Output

- Write `es_new` and `note` for every item. Add `rationale`, `links_new` and
  `unprotect` where needed.
- An item that keeps its text still declares its rows; apply judges them with
  the batch in place (TOOL-0653):
  - an en-* row needs an English topic that topics.tsv pairs;
  - no `link` of the line may already carry it.
- A rewrite keeps every other `link` in `links` and adds no undeclared link.
  It touches nothing outside the clause the finding is about.

The run ends with `just run finish ... --apply`, whose closing check runs
`linkmap check --layer <layer>`. It must report 0 problems.
