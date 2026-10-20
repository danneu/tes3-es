## NNN. "Cazador de brujas" for the Witchhunter class (2026-10-20)

Context: the targeted review (348(7), 359) left the class name open. The
gmst verifier noted that "Cazador de brujos" (Class Witchhunter,
sWitchhunter) clashes with the settled words: witch is "bruja"
(witch.legacy, 155(4)) and warlock is "brujo" (warlock.legacy, 13). So
"Cazador de brujos" reads as a hunter of warlocks only. The English names
the trade one way everywhere ("Witchhunter", "witchhunter's trade", "I am a
witchhunter", "Fodder for the witchhunters"). The class description lists
the prey separately: "vampires, witches, warlocks, and necromancers".
The book bk_ArkayTheEnemy already said "Pasto de los cazadores de brujas". No term
or entry settled the class name.

Decision: the class is "Cazador de brujas" (owner). This is the set Spanish
phrase for the trade. A woman of the class says "Soy cazadora de brujas"
(274). The class description keeps "brujas, brujos y nigromantes" for the
English list, because there "brujos" is the warlocks. The term
witchhunter.class records the form.

Rejected: "Cazador de brujos". It names only the warlocks, it is not the
set phrase, and it disagreed with the book that already named the trade.

Consequences: 5 records changed by script with an expected-before check:
Class Witchhunter (name and the description's opening "Los cazadores de
brujas"), sWitchhunter, and the dialogue lines 27418283354703857 and
2856837943004247143 ("mi oficio", Male and Female) and 260773163107962111
("pequeño consejo"; Tribunal's copy of the English has no Spanish copy of
its own). sWitchhunter has no data/l10n copy. None of the lines is voiced.
terms/core/collection.json gains witchhunter.class. Its provenance is
"partial", and its limitation names this draft until the entry has a
number. Then decision_refs takes that number, provenance becomes
"documented", and `just term-index` regenerates terms/decisions.md.
