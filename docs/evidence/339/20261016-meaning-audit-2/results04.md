## Chunk 04: read 80 of 80 items; 2 errors, 0 unclear

### ERROR
- item n=355; refs: DialogueInfo:1107454491077912844#s1@0, DialogueInfo:15582267831029918182#s1@0, DialogueInfo:2547910443323663622#s1@0; cues: Nevermind
  - English: "Nevermind" (Choice button: "Give her the land deed" / "Nevermind"; "Pay it" / "Nevermind")
  - Current Spanish span (1): "escritura.\" 3 \"No me importa.\""  (file: src/Espanol - Morrowind/31_Dialogue/1064_escritura_falsificada.json; rg -c: 1)
  - Proposed span (1): "escritura.\" 3 \"No importa.\""
  - Current Spanish span (2): "pago.\" 1 \"No me importa.\""  (file: src/Espanol - Morrowind/31_Dialogue/3527_expiar.json; rg -c: 2, the two refs 15582267831029918182 and 2547910443323663622, "Lo pago." / "Los pago.")
  - Proposed span (2): "pago.\" 1 \"No importa.\""
  - Why: "Nevermind" is the player backing out of the offer ("never mind", "forget it"). "No me importa" means "I don't care", a rude and different answer (to the deed's owner, to the person asking for the fine). The project's usual rendering of this button is "No importa." (about 30 Choice strings).
  - Twins: none. Same error outside this chunk: 3527_expiar.json "Siento lo que hice...\" 1 \"No me importa.\"" (English "I am sorry for what I did..." / "Nevermind.") and 2108_Beden_Giladren.json twice ("Choice \"No me importa.\" 2 ..."; English "Nevermind." 2). The editor should fix all six.
- item n=334; refs: DialogueInfo:1005153272593428750#text@2; cues: but, priceless, unexpectedly
  - English: "These creatures are priceless... but since I find myself unexpectedly short of cash, I'm reduced to selling off my superbly trained scribs and rats as pets."
  - Current Spanish span: "pero ando corto de dinero, así que tengo que poner en liquidación mis scribs y ratas entrenadas como mascotas."  (file: src/Espanol - Tribunal/22_Dialogue/0639_scribs_y_ratas_entrenadas.json; rg -c: 1)
  - Proposed span: "pero como de pronto me encuentro corto de dinero, me veo obligado a poner en liquidación mis scribs y ratas entrenadas a la perfección como mascotas."
  - Why: two qualifiers are dropped: "unexpectedly" (the shortage came by surprise) and "superbly" (his boast, which sets up the joke after "limited capacities"). "reduced to" (the humbling) also flattens to "tengo que". The topic words "scribs y ratas entrenadas" and "liquidación" stay intact. The match was topic+filters, but ctx shows the Spanish is this English's translation.
  - Twins: none

### UNCLEAR

### Notes
- n=380 (DialogueInfo:1281821504188985983): "You'll find the door over there unlocked" -> "Vas a encontrar la puerta cerrada sin llave": "over there" is dropped. This is minor; it could be "la puerta de allí cerrada sin llave".
- n=377: "casa no llorada" for "unmourned house" is a calque, but the sense is kept.
- n=360 and n=324: "little wonder" and "have little taste for" are rendered well, as "no es de extrañar" and "no es de tu gusto".
- No Say strings in this chunk. No item is ruled in DECISIONS 336-338.
