# Topic-id stray-link recount (2026-09-23, after the T7 fix of topic_collisions.py)

Tool: scripts/topic_collisions.py as fixed in this run -- every live topic id
is a candidate (not only hunspell words), and a line counts only when its
speaker filters, cell included (prefix, filter.cpp:196-203, openmw f4bec414),
are compatible with a response of the topic. Whole run: 1949 hits on 226
topics (was 1551 on 95 with the word-only candidates).

Columns: raw = spoken lines where the engine walk links the id at all;
compatible = of those, lines some responder of the topic can say; reported =
compatible lines whose English does not already link the English topic
whole-word (the tool's report). "EN parity" = reported lines whose English
also links the English id as an engine prefix.

| id | EN topic | responses | raw | compatible | reported | EN parity | Spanish-only |
|---|---|---|---|---|---|---|---|
| Mara | Mara | 6 | 145 | 125 | 91 | 5 | 86 |
| guar | guar | 5 | 444 | 180 | 129 | 37 | 92 |
| nada más | nothing left | 1 | 159 | 3 | 1 | 0 | 1 |
| hacer por ti | do you for | 5 | 95 | 3 | 0 | 0 | 0 |

Notes:
- The cell filter changed nothing for guar (180 either way): its camp
  responses are faction-filtered (Ashlanders) as well, and the non-camp
  responders (Gudling, Briring...) are unfiltered by cell. The audit's 380 came
  from a forced run of its own script (tc_forced.py), not this tool; not
  reconciled.
- nada más: the only reported line is Umbra's own response in the topic
  (self-echo, 31736211981826415121), so there is no stray link a player can
  get. Its one responder confines it.
- hacer por ti: only Balur Salvu answers it; of the 95 lines that say the
  phrase, 3 are his, and all 3 English lines say "do you for" too. Nothing
  strays.

Recommendation: Mara and guar are real; nada más and hacer por ti need no
rename on link grounds (the T33 learnability question is separate).

## Mara (EN Mara): 91 hits, 5 where EN also engine-links (prefix), 86 Spanish-only
words: [('maravilla', 31), ('maravilloso', 29), ('maravillosa', 10), ('maravillosas', 9), ('maravillas', 3), ('maravillosos', 3), ('maran', 2), ('marayn', 2), ('maravi', 1), ('marandus', 1)]
- 10970149772467328546 [tripulación me ha fallado; louis beauchamp] ES: ...ayudarme? ¡Pero eso es... es... esplén... quiero decir... maravilloso! Como dije, el barco volador va... iba... hacia el... || EN: Oh...well...that's fine.  I understand...I....  Wait.  %PCName, did you say you would help me?  Why that's...that's...splen...I mean...oh, wonderful!  As I said
- 1122615968128723072 [Suldreni Salandas; dovor oren] ES: Entonces ya te encargaste de Suldreni, ¿no? Maravilloso. ¿Tienes los objetos? || EN: So, you've dealt with Suldreni, have you?  Wonderful.  Do you have the items?
- 114081229067071273 [coleccionista; geon auline] ES: ...to con el Museo de los Artefactos de Mournhold. Son todas maravillosas, ¿verdad? || EN: Well, now that I have the full collection of daggers, I may contact the Mournhold Artifact Museum.  They're all so wonderful, aren't they?
- 11890323041436530010 [nada podría ir mejor; gadayn andarys] ES: Ha sido sencillamente maravilloso, mi amigo. Glathel y yo estamos hechos el uno para... || EN: It's been simply wonderful, my friend. Glathel and I are perfectly suited for one another. Here, please take this as a token of our gratitude.
- 121019393920518024 [Oreyn Garra-de-Oso; gnaar mok] ES: ¡El maravilloso Oreyn Garra-de-Oso! ¡Y cómo pervive su legado en F... || EN: Oh, wondrous Oreyn Bearclaw! And how his legacy lives on in Farvyn Oreyn!

## guar (EN guar): 129 hits, 37 where EN also engine-links (prefix), 92 Spanish-only
words: [('guarnición', 47), ('guarniciones', 17), ('guarda', 16), ('guars', 9), ('guarida', 7), ('guardan', 7), ('guarnecen', 5), ('guardo', 3), ('guardián', 3), ('guardia', 3), ('guardaespaldas', 2), ('guarden', 2)]
- 1020133381555830647 [brandy cyrodílico; publican] ES: ...oluntad y la resistencia. Yo, la verdad, no sé... Esto lo guardo para los clientes que pagan. || EN: Cyrodiilic brandy, an invigorating and stimulating alcoholic beverage, is imported and expensive in Morrowind, but it is claimed to have none of the unpleasant 
- 10287422524627363 [Greeting 2; tumba ancestral ginith] ES: ... especie del maestro. Bienvenido, oscuro. Bienvenido a la guarida de Lord Irarak. || EN: You are another of the master's kind. Welcome, dark one. Welcome to the lair of Lord Irarak.
- 105063252452481482 [unirte a la Legión Imperial; imperial legion;gnisis] ES: Nos vendrían bien unos cuantos reclutas aquí en la guarnición de la Legión Calavera. Ve a ver al general Darius. || EN: We could use a few recruits here in the Deathshead Legion garrison. See General Darius.
- 106481331445629057 [alguien en particular; ebonheart, cámaras del gran consejo] ES: ...ballero novel de la Legión Imperial, está al frente de la Guarnición de la Legión Hawkmoth. Lalatia Varian es la sacerdo... || EN: The Duke and the Grand Council members are here. Rufinus Alleius is the Imperial magistrate. Cavortius Albuttian is the head of the Imperial Guard, Duke Dren's 
- 10882169222542728361 [Hello; redguard;male] ES: ¡He visto guars con mejor sentido de la moda que tú! || EN: I've seen guars with better fashion sense than you!

## nada más (EN nothing left): 1 hits, 0 where EN also engine-links (prefix), 1 Spanish-only
words: [('nada más', 1)]
- 31736211981826415121 [nada más; umbra] ES: No tengo nada más que hacer en esta vida. He salvado pueblos enteros de m... || EN: I have no more to do in this life. I have saved whole towns from packs of daedra, and I have slaughtered men for the glory of countless nobles. All that is left

## hacer por ti (EN ): 0 hits, 0 where EN also engine-links (prefix), 0 Spanish-only
words: []

