# Pass 6 disputes: decisions

Disputes between the Sonnet writer and the Opus verifier in the prose
batches (ROADMAP pass 6, brief `scratch/20260904-prose-brief.md`), decided
by the session model with the English and `just ctx`. W = writer, V =
verifier, T = a third rendering. Rules that changed because of a dispute
are noted at the end of each run.

## Run 1: Morrowind main quest, units mw-mq-01 to mw-mq-14

Totals: 201 accepted, 175 corrected, 10 disputed. Writer 2, verifier 7,
third 1.

1. 29116247291092121384 "What is your business with me?": T "¿Qué negocio
   te trae conmigo?". One faithful question; keeps the word the topic
   "negocio" links on. W split it into two questions and invented one.
2. 24744151842199510013 "getting old before his time": V "se está haciendo
   viejo". A gradual process is native estar + gerundio; rule 2 targets
   the English present, not duratives.
3. 2064717508185713751 "por libre": V "por su cuenta". "por libre" is
   peninsular; it goes to the lexicon, and the topic "trabajo por libre"
   is renamed with `rename_topic.py` so the cover-identity phrase stays
   one phrase across the quest chain.
4. 6355199152927027935 Morag Tong "ejecutores y asesinos": W. The corpus
   uses "ejecutores" for the Morag Tong throughout; "verdugo" is the Dark
   Brotherhood rank in the glossary. Not a batch's call to split.
5. 2665428651765232348 "rarely visited": V "que pocos visitan", the same
   relative clause the quest journal uses.
6. 5620221702201717473 "the blessed mothers": V "las benditas madres". A
   reverential formula fronts its epithet.
7. 645884282651816915 Dagoth Ur topic: V. "fiery caverns" is "cavernas
   ardientes", not "volcánicas"; "servido por" becomes "donde lo sirven".
8. 25347227832063325204 and three twins, Addhiranirr's refusal: V "no
   hablará de esto contigo". A refusal takes the future.
9. 6007273451569331766 "And you were responsible!": W "¡Y tú fuiste el
   responsable!", matching its twin and two sibling lines; the fronted
   pronoun is the accusation's stress.
10. 54798713897229548 "Nerevar's coming rebirth": V "del renacimiento
    venidero de Nerevar"; W read it as the arrival of the reborn Nerevar.

Rules learned: "por libre" joins `variety-lexicon.tsv`. The workflow's
writer prompt still said "every flagged usage rewritten, nothing else
changed", the pass 5 scope; 175 corrections, most of them "item left
untouched", came from that. The prompt now defers scope to the brief.
