## NNN. Stage directions stay directions, as in vanilla (2026-10-20; amends 194(1))

Context: 194(1) read Bethesda's subtitle directions for the actor
("Groan.", "Grunt.", "Cough.", "Whistle.", "Sniff.", "Clears throat.") as
sounds. The Spanish was to carry the sound the clip makes, varied across
siblings. By the targeted review (348(7)) the corpus held both rules at
once. "Groan." read "Gemido." in 41 lines and a sound in 12. "Grunt."
read "Gruñido." in 42 lines and one of nine sounds in 13. The review
writers split on which rule to follow, and the verifier disputed the
35 "Gemido." items.

Decision: (1) Follow vanilla. Where the English subtitle is a direction,
the Spanish is the same direction, one form per English form:

| English | Spanish |
|---|---|
| Groan. / Groan! | Gemido. / ¡Gemido! |
| Grunt. / Grunt! | Gruñido. / ¡Gruñido! |
| Growl. / Growl! / Growls | Gruñido. / ¡Gruñido! / Gruñe |
| Cough(.) | Tos(.) |
| Whistle(.) / Whistles. / Whistling. | Silbido. / Silbido. / Silbando. |
| Sniff. / Sniff, sniff. | Olfateo. / Olfateo, olfateo. |
| Clears throat. / Clearing throat. | Se aclara la garganta. |
| Gasp. | Jadeo. |
| Sigh. | Suspiro. |
| Scream. | Grito. |
| Humm. / Humming. / Humms. | Canturreo. |
| Hiss / Hiss. / Hiss! / Hisses | Siseo / Siseo. / ¡Siseo! / Sisea |
| Roar! | ¡Rugido! |
| Wheeze! | ¡Resuello! |
| Purr. / Purrs. | Ronroneo. / Ronronea. |
| Squeak! / Squeak? | ¡Chillido! / ¿Chillido? |

(2) 194(2) stands. An English subtitle that writes a sound ("Ungh!",
"Oof!", "Hissss!", "Rarrrgh!") keeps the sound, and a voiced subtitle
keeps the actor's interjection (331(7)).

(3) A line with a real Spanish clip is never changed for this rule. It
is listed instead. In this sweep none needed a change.

Rejected: keeping the sounds and varying them across siblings (194(1)).
A subtitle can only guess at the sound. Vanilla's direction is what
English players read. The varied sounds also broke identical twins
("Groan." as "Gemido." beside "¡Nnngh!" for one speaker).

Consequences: commit bad31248, STATUS A235. 93 lines in every plugin
changed by script with an expected-before check and the clip gate. The
writers' sound rewrites in the voice review were left out of that apply
for this rule. spell-allow drops the 23 sound rows that only the
replaced lines used (331(8)). The directions Hiss, Growl, Roar and
Wheeze were not named by the owner; they follow (1) as "any other
direction of that kind".
