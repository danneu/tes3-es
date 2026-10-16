## Chunk 05: read 80 of 80 items; 1 errors, 0 unclear

### ERROR
- item n=450; refs: DialogueInfo:16481230832111917664#s1@0, DialogueInfo:25900322532069326821#s4@0, DialogueInfo:13995396844620528#s3@0, DialogueInfo:2598230672421517515#s3@0, DialogueInfo:2537347112881121228#s2@0; cues: Nevermind
  - English: "Nevermind." (Choice button: the player drops the question. Legion: "Would you care to explain yourself?" -> "I see." -5 disposition. Orvas Dren: "Why do you want to be Hortator?" -> "Well, then what do you want?")
  - Current Spanish span: "\"No te importa.\""  (files: src/Espanol - Morrowind/31_Dialogue/0711_unirte_a_la_Legión_Imperial.json, rg -c 1; src/Espanol - Morrowind/31_Dialogue/2440_adalid_Hlaalu.json, rg -c 4, all four are the Orvas Dren choice records listed above)
  - Proposed span: "\"No importa.\""
  - Why: "No te importa" means "it's none of your business", a rude retort the English does not have. It is a calque gone wrong of "no importa". Elsewhere in src, "Nevermind" choices are "No importa." or "Olvídalo."
  - Twins: none

### UNCLEAR

### Notes
- n=421 (DialogueInfo:147793207175513376#s1): "Nevermind." -> "No haces caso." OK. It is a narrative choice beside "Le das la Chrysamere.", and Varus answers "I will ask one more time".
- n=476: "Nevermind." -> "No es nada." OK in context (Rovone Arvel, sealed orders).
- n=459 (DialogueInfo:1690193581709411949): "little %PCName" is now "nada menos que %PCName". The Santa-style condescending "little" is lost, probably to avoid a gendered diminutive. A tone loss, not a meaning error.
- n=435 (topic+filters): "a few of the supplies survived" -> "no se hayan perdido todos". Same sense. OK.
