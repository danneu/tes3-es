# Brief: the game opening (batch tmp/batches/opening.000.json)

Read `scratch/20260904-prose-brief.md` first; every rule there applies. This
file adds what is special about this batch: the first five minutes of the
game, from Jiub waking the player on the prison ship to Sellus Gravius handing
over the package. It is the first Spanish every player hears and reads, so the
whole batch must share one voice: spoken, direct, Latin American, no stiffness.

## What is in the batch

- 18 `Script` records (`CharGen*`). Their `es` is the WHOLE script. Edit only
  the string literals of `Say`/`say` (the subtitle, third argument) and of
  `MessageBox` (the message; leave button labels like "Aceptar" alone). Every
  other byte of the script -- commands, variables, sound paths, `^Action...`
  tokens, comments, line order, line endings, indentation -- stays identical.
  Return the whole script as `es_new`.
- 20 `DialogueInfo` records: Sellus Gravius ("chargen captain"), Socucius
  Ergalla ("chargen class"), the dock guard greeting.

## Voice

- Jiub (CharGenNameNPC) is a fellow prisoner, a Dunmer, tired and friendly:
  short, plain sentences. Something like "Levántate... eso es. Estabas
  soñando. ¿Cómo te llamas?" / "Pues ni siquiera la tormenta de anoche pudo
  despertarte. Les oí decir que llegamos a Morrowind. Seguro nos dejarán salir."
  / "Silencio, ahí viene el guardia." / "Más te vale hacer lo que te digan."
  These are the owner's own sketches of the register; use them as the pitch,
  not as text to copy blindly.
- Guards and the boat crew (CharGenWalkNPC, CharGenBoatNPC, CharGenBoatWomen,
  CharGenDoorGuardTalker, CharGenRaceNPC) are curt Imperials doing a job:
  imperatives, no politeness padding ("A cubierta, prisionero." is right).
- Socucius Ergalla (CharGenClassNPC and his dialogue) is a bored clerk: dry,
  bureaucratic, correct.
- Sellus Gravius is a career officer: formal but not stiff, addresses the
  player as an equal he does not trust yet.

## Specific traps

- "Yes, confused? We're all waiting." must not gender the player: no
  "confundido/a". Find a construction that asks the same thing without an
  adjective agreeing with the addressee.
- The player is addressed with tú throughout; never vos, never usted, except
  where the English itself is markedly formal (Gravius's "Your papers,
  please" may stay "Tus papeles, por favor").
- Latin American Spanish: "presiona" not "pulsa", "haz clic" not "haz click",
  "gatillo" not "trigger" where the English says TRIGGER, "palanca izquierda /
  derecha" for THUMBSTICK, "botón derecho del ratón" -> "clic derecho".
  Keyboard/controller MessageBox variants are two records of the same script;
  keep both, translate each on its own terms.
- Cell and NPC names the player sees stay as the corpus has them: "Oficina
  del Censo e Impuestos", "Sellus Gravius", "capitán Gravius", "Caius
  Cosades", "Balmora", "Seyda Neen", "Club del Sur". Topic ids listed in
  `protect` must survive verbatim.
- The Say subtitles are what the player reads while the English audio plays;
  keep them close to the English rhythm and length (one sentence per sentence)
  so subtitle and voice line end together.
- "release fee" is the money the player receives on release, not a fee they
  pay; "recorded" in "You'll have to be recorded" is being entered in the
  census register.
