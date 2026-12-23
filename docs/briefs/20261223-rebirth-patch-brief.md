# Rebirth's patch plugin: brief (2026-12-23)

The strings of the `rebirth-patch` layer: the Morrowind Patch Project as
Morrowind Rebirth 7.2 ships it. The plugin mends vanilla's text, filters and
quests; it tells no new story. Core and the `pfp` layer have given most of
its Spanish already. What reaches a batch is what neither has.

Read `docs/briefs/20261223-rebirth-prose-brief.md` first, with what it names,
and read `--layer rebirth-patch` where it says `rebirth`. This brief adds
only what is this plugin's own; where they differ, this one wins.

## A line copied from vanilla

The patch often turns off one vanilla line and writes it again for other
speakers, under a new id. Such an item's `en` is vanilla's English word for
word, and core has its Spanish.

- When the item comes prewritten, its answer is core's Spanish of that
  vanilla line. Check it against the new speaker, not against your taste:
  the speaker's sex and register, a "we" that is now a "they", the player's
  sex, the topic it stands under and the links it makes there.
- Where it fits, accept it as it is. Do not polish core's prose.
- Where core says one English line several ways, take the wording of the
  nearest speaker (same topic, then same class or faction).

## A changed text

- Keep core's Spanish wherever the patch kept vanilla's English, and change
  only what it changed.
- Many changes only mend English grammar or spelling. Return core's Spanish
  as it is when it reads right already.
- A changed place, direction, number, name or pronoun is the point of the
  change: carry it. "East of Red Mountain" for "west" is such a one.
- `pfp` mends many of the same lines in other words. Its Spanish is a
  precedent worth reading (`just ctx <type> <id> --layer pfp`), never a text
  to copy where the English differs.
- The patch's English has slips of its own ("Thankyou", "mix-hounds", "She
  is can be found"). Translate the meaning and name the slip in `note`
  (DEC-0058).

## A format item

A read of every format-only difference (2026-12-23) left the few that
matter. Such an item takes core's Spanish with that one change carried:

- a Choice button that gains a final period gains it in Spanish (DEC-0454);
- an aside the patch puts in brackets (`*burp!*` to `[Burp.]`) takes
  brackets, in the words and form core uses for a bracketed sound;
- a statement that is now a question, a shout, a name or a common noun
  reads as one, by Spanish's own punctuation and case. "South Wall
  Cornerclub" is the place's name as core's cell gives it.
- a voice line on a Spanish clip keeps the clip's text.

## Topics

The patch's own topics are in `layers/rebirth-patch/topics.tsv`. A player
who has the patch also has Rebirth's main plugin, which loads later, but no
line here may count on a topic only that plugin has.

## Names and settings

- A door or container whose name the patch shortens ("Old Metal Door" to
  "Old Door") loses the same word in Spanish: "Puerta vieja" keeps core's
  order for that kind of door.
- A setting is interface text: keep its `%` and `^` codes and stay near the
  length of core's.
- The scripts of the sealed scroll and of the vampire and werewolf diseases
  speak to the player: tú, no sex marked.

## What the verifier checks

As the prose brief says, and for a copied line: that the Spanish is core's
own, that it fits the new speaker, and that nothing was reworded without a
reason in `note`.
