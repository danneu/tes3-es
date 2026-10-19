# Leísmo -- decision brief (pass 6)

ROADMAP pass 6: "Leísmo: 'matarle' 49x vs 'matarlo' 25x; Latin American
Spanish uses lo/la for a direct object. Decide whether pass 6 normalizes it
(DECISIONS 39 left it alone as understood everywhere)."

Corpus scanned: every field `align.FIELDS` knows (DialogueInfo `text`, Book
`text`, MagicEffect/Skill/Race/Class/Birthsign descriptions, GameSetting
string values) plus the player-visible literals of Script `text` and
DialogueInfo `script_text` (MessageBox, Choice, Say subtitles) -- 51592
fields in 57610 records. Records in `spell-nofix.txt` and `variety-keep.txt`
are skipped (82 records).

Tool: `scripts/leismo.py`, modelled on `ranks.py` and `demonyms.py`.

## 1. Inventory

5389 `le`/`les` occurrences, proclitic and enclitic, each attached to the
verb it belongs to (the head of the chain, so "le voy a matar" counts as
matar, not as ir).

    class                                              n     share
    (a) dative, genuine indirect object              2944     54.6%
    (b) leísmo, masculine singular person             677     12.6%
    (c) leísmo, feminine or plural referent           502      9.3%
        of which: le + feminine                        54
                  les (plural)                        214
                  le with no gender evidence          234
    (d) ambiguous verb, the English decides           929     17.2%
    unclassified (verb outside the table)             337      6.3%

(b) and (c) together are the 1179 `trans` rows: a verb whose direct object
is the person. (c) counts the rows the tolerated masculine-singular reading
does not cover, and the 234 rows where nothing in the record settles the
gender are counted there because they are not demonstrably (b).

Per record type:

    type            dative   trans   ambig   unknown
    DialogueInfo      2182     911     686       168
    Book               749     240     237       166
    Script               6       9       2         1
    MagicEffect          0      17       1         0
    Race                 2       2       2         1
    GameSetting          5       0       0         0
    Skill / Class        0       0       1         1
    TOTAL             2944    1179     929       337

1484 records carry at least one `trans` or `ambig` row.

Top `trans` verbs (occurrences of le/les):

    encontrar 175, ver 156, matar 151, convencer 42, buscar 42, conocer 38,
    persuadir 37, atacar 35, salvar 33, proteger 19, rechazar 19, evitar 16,
    escoltar 14, perseguir 14, mirar 14, ofender 13, golpear 12, esperar 12

Top `ambig` verbs:

    hacer 211, llevar 200, ayudar 97, llamar 73, dejar 51, traer 49,
    servir 29, seguir 25, recordar 21, escuchar 21, molestar 20

## 2. The corpus already prefers lo/la

The decisive number. Counting the same verbs (the `trans` class) with both
clitic sets, over the same fields:

    le / les    1223        lo / la / los / las    2315

That is 65% etymological, 35% leísta. The corpus is not castellano-leísta
with a few lo's; it is a majority lo/la text with a leísta minority, and the
minority is concentrated in a handful of verbs.

Per verb (le/les vs lo/la/los/las):

    verb          le/les   lo/la      verb          le/les   lo/la
    matar            153     140      encontrar        180     363
    ver              157     459      conocer           40      92
    buscar            42     115      esperar           12      64
    atacar            37      54      detener            6      10
    convencer         42      10      persuadir         37       3
    salvar            35       5

The ROADMAP's "matarle 49 vs matarlo 25" is the infinitive alone; over every
form of matar the split is 153/140, near even. Only convencer, persuadir and
salvar are leísta majorities, and salvar's 35 are almost all "salvarle la
vida" (32 of 33 have a direct object right after the verb), which is a
correct dative, not leísmo.

The same split runs through the ambiguous verbs:

    creer  5 / 134      oír  10 / 129      hacer  219 / 965
    llamar 77 / 106     llevar 205 / 228   dejar  52 / 77
    recordar 23 / 44    seguir 26 / 30     ayudar 101 / 96
    escuchar 22 / 14    servir 30 / 8

## 3. Recommendation

**Normalize: lo/la/los/las for every direct object, le/les for the indirect
object only.** Three reasons, in order of weight:

1. The corpus is already 65% etymological for exactly these verbs, so the
   change is a consistency fix inside the text, not an imported preference.
   Leaving it alone means shipping a text that writes "matarlo" and
   "matarle" in adjacent lines of the same quest, which is the same defect
   pass 4 fixed for casing and pass 5 for vosotros.
2. The target is neutral Latin American Spanish with a Mexican tie-break
   (DECISIONS 39). Leísmo is a peninsular feature; Mexican Spanish is
   etymological to the point that "voy a matarle" reads as bookish or
   Iberian, the same register signal that "coge el dinero, vale" carried.
   Every other peninsular marker in DECISIONS 39's list has been migrated;
   this is the last one that a Mexican reader notices in ordinary NPC lines.
3. It removes a real ambiguity the game text creates. "Le mataron" does not
   say whether the victim is male or female; "lo mataron" / "la mataron"
   does, and Morrowind's quest text is full of third parties whose gender
   the player is meant to track.

Rejected alternative: **keep DECISIONS 39's "do not migrate leísmo globally;
change a line only when it sounds off."** That rule was written when no pass
had counted the corpus, and it was reasonable then: leísmo is understood
everywhere and a blanket rewrite risked breaking real datives. What the
count shows is that the risk is the other way round. Under the "only when it
sounds off" rule the 1179 leísta rows would be touched line by line across
the remaining prose batches, by different agents, against no written rule,
in a corpus that is already two-thirds etymological, so the result would be
a text that is inconsistent by construction and impossible to check. A
mechanical class with an explicit exception list is cheaper and auditable.

The decision does not go the other way for a further reason: rewriting the
2315 lo/la occurrences into le would be a much larger diff, would contradict
the variety target, and would introduce the ambiguity of point 3.

## 4. Exceptions: where le stays

These are not leísmo and the script never proposes a change for them.

1. **Genuine datives** (2944 rows, class (a)): dar, decir, contar, pedir,
   preguntar, gustar, encantar, importar, interesar, faltar, doler, pasar,
   ocurrir, parecer, quedar, costar, convenir, pertenecer, and every
   "something to someone" verb (entregar, enviar, mostrar, enseñar,
   explicar, prestar, pagar, ofrecer, proporcionar). Also the verbs whose
   object taken is the thing, not the person: robarle la bolsa, quitarle el
   anillo, sacarle el tema, cortarle la mano.

2. **The dative of possession and any verb with its own direct object
   following** (345 rows): "le salvó la vida", "le rebanan la garganta",
   "llevarle el anillo a Kjolver", "le siguen la pista". The verb may be in
   the transitive list and the clitic still be the indirect object, so the
   script downgrades every row where a determiner follows the verb.

3. **Impersonal "se le / se les"** (82 rows): "se le acusa", "se le conocía
   por ser un hombre honrado", "se les ha visto cerca del lago Fjalding",
   "al hielo se le llama Stalhrim". With impersonal `se` the RAE admits and
   prefers le/les for a person object in every variety, because "se lo
   acusa" reads as a passive reflexive. These stay as they are.

4. **Fixed dative expressions with an auxiliary**: "le va bien", "le tengo
   miedo", "le hace falta", "le da igual". The head of the chain is the
   auxiliary and the clitic is an experiencer, not an object.

5. **The archaic and sacred register**: the 82 records of
   `variety-keep.txt` and `spell-nofix.txt` are skipped by the script, as in
   every other pass. Leísmo is not the register marker there (vos and
   vosotros are), so those records are reviewed by hand only if a line
   already reads wrong.

Not an exception: **leísmo de cortesía with usted**. NPCs speak tú to the
player (DECISIONS 39, GUIDELINES "Variety"), and the handful of usted lines
are inside books between characters, where the same etymological rule
applies. No row is kept for this reason.

## 5. What the owner has to decide

**ayudar, seguir, obedecer, creer, escuchar, oír: one rule or line by
line?** These are the verbs the RAE accepts with both objects, and the
corpus is split on the first two (ayudar 101/96, seguir 26/30) while already
etymological on the rest (creer 5/134, oír 10/129, escuchar 22/14). Neutral
Latin American usage is "ayudarlo", "seguirlo", "obedecerlo", but "ayudarle"
is common in Mexico too and is not a peninsular marker. The 929 `ambig` rows
all go to the check file either way; the question is whether the batch brief
tells the writers to convert them by default (and only keep le where the
English shows an indirect object) or to leave them alone unless the line
reads wrong. Recommendation: convert by default, since a text that writes
"lo ayudé" in one line and "le ayudé" in the next has the same defect the
decision is meant to remove.

## 6. The script

`scripts/leismo.py <src_dir>... [--apply]`. Dry run by default, like
`ranks.py`. Reads `tmp/aligned.tsv` and never writes it.

    --report <tsv>   full candidate report (default tmp/leismo.tsv)
    --check <tsv>    the "check" rows only (default tmp/leismo-check.tsv)
    --all            include the dative and unclassified rows, for measuring
    --verbs          print the verb table
    --skip <file>    default spell-nofix.txt and variety-keep.txt

Columns: type, id, field, position, clitic, verb, lemma, class, gender,
proposed, confidence, reason, before, after, english.

### Classification rules

1. **Find the clitic.** Proclitic `le`/`les` as a whole word; enclitic
   `le`/`les` only when the host word is an infinitive, a gerund or an
   affirmative imperative of a known verb. The host restriction is what
   keeps "viles" from parsing as "vi" + "les" and "sale" as "sa" + "le".

2. **Attach it to a verb.** A proclitic climbs over auxiliaries and chain
   fillers ("le voy a matar", "le he visto", "le puede ver", "no le quiso
   matar") to the head verb. Verb forms are recognized from a generated
   regular paradigm per lemma plus an irregular table, with the
   orthographic changes (buscar/busque, pagar/pague, proteger/proteja).

3. **The verb decides the class.** `dative` (the le is an indirect object;
   never a candidate), `trans` (the direct object is the person, so le is
   leísmo), `ambig` (both, the English decides), `unknown` (verb outside the
   table). The three lists are at the top of the script.

4. **Guards downgrade to "check".** A determiner right after the verb
   ("le salvó la vida") means the direct object is already there; a `se`
   right before the clitic means the impersonal construction.

5. **Gender and number.** `le` -> `lo` when the English of the aligned field
   contains him/he/himself and no female word; `les` -> `los` when it
   contains them/they/their and no female word or female plural noun.
   Everything else -- "her" and "his", which are possessives as well as
   objects, a female group, or no aligned English -- yields an advisory
   gender from the Spanish cue words and sends the row to the check file.
   This asymmetry is deliberate: "los" is also correct for a mixed group, so
   the only wrong plural reading is an all-female one, while "la" from an
   English "her" is wrong whenever the "her" is a possessive about someone
   else ("her friend comes to see him").

6. **Confidence.** `auto` = `trans` + English-settled gender + no guard;
   `--apply` rewrites only these. `check` = everything else, written to
   `tmp/leismo-check.tsv` for a reviewed batch through
   `.claude/workflows/translate-batches.js`.

### Dry-run result

    5389 le/les occurrences, 2108 reported, 1484 records, 82 skipped
      2944 dative   (kept, not reported)
      1179 trans
       929 ambig
       337 unknown  (kept, not reported)

      678 auto      552 le -> lo, 126 les -> los
     1430 check     1003 no guard, 345 object-ahead, 82 se-impersonal

An `--apply` trial on a copy of `src/Espanol - Bloodmoon` produced only the
intended one-word diffs in `text` fields and left the file format alone.

## 7. Twenty representative rows

Auto (the script rewrites these):

1.  DialogueInfo 292571872914728085 -- matar, le -> lo
    EN: "Ingmar has already tried to kill the draugr once, and nearly got
    himself killed."
    ES: "...casi consigue que **le** mate a él." -> "que **lo** mate a él"
2.  DialogueInfo 2916823553148989909 -- encontrar, le -> lo
    EN: "I should be able to find him on the north shore of the lake."
    ES: "Debería ser capaz de encontrar**le** en la orilla norte del lago."
3.  DialogueInfo 14875178267042785 -- matar, le -> lo
    EN: "I should find Aesliip, a powerful Draugr Lord, and kill him."
    ES: "...un poderoso señor Draugr, y matar**le**."
4.  DialogueInfo 22710265872270420142 -- matar, les -> los
    EN: "I'm to kill all of them, and retrieve the axe."
    ES: "Debo matar**les** a todos, y recuperar el hacha."
5.  DialogueInfo 74862126147607070 -- conocer, le -> lo
    EN: "...since Baro seems to know him."
    ES: "...ya que Baro parece conocer**le**."
6.  DialogueInfo 15097224222691819418 -- matar, le -> lo
    EN: "Seler Favelnim challenged me to kill him before he kills me."
    ES: "...me retó a que **le** matase antes de que me matase él."
7.  DialogueInfo 138282586133313863 -- proteger, les -> los
    EN: "...their fur protects them from freezing and cold."
    ES: "...que su piel **les** protege contra la congelación y el frío."
8.  DialogueInfo 2776324218122586917 -- proteger, les -> los
    The snow wolf twin of the line above; the pair shows the whole-corpus
    consistency argument in two adjacent records.

Check, gender not settled by the English:

9.  Book bk_ThirskHistory -- despertar, le -> ?
    ES: "...destrozó con venganza al objeto que **le** había despertado de
    su sueño." The referent is the beast, named earlier in the paragraph;
    the aligned English is the whole book, so the pronoun test cannot fire.
    Same line in bk_ThirskHistory_revised_f and _m (rows 10 and 11).
12. DialogueInfo 2412517613305753680 -- seguir, le -> ?
    EN: "...kill the Skaal while they track the Bear."
    ES: "...matar a los skaal mientras **le** siguen la pista al Oso."
    A dative of the "seguir la pista a alguien" idiom, correctly guarded.

Check, a direct object already follows the verb (not leísmo):

13. Book bk_carniusnote -- matar, object-ahead
    ES: "...no sabe que espero que **le** mates." The guard fired on the
    following clause; a reviewer confirms and converts to "lo mates".
14. DialogueInfo 344379691661317375 -- abandonar, object-ahead
    EN: "I've accepted Gualtierus Spurius' offer, and will allow him to
    leave the island."
    ES: "**le** dejaré abandonar la isla." Causative dejar with an
    infinitive: "lo dejaré abandonar" is the etymological reading, but
    "le dejaré" is defensible, so the row is reviewed.
15. DialogueInfo 16110723433019153 -- llevar, object-ahead
    ES: "...tengo que llevar**le** el anillo de Erna a Kjolver." A real
    dative. It stays.

Check, impersonal se (le stays):

16. Book sc_fjaldingnote -- ver, se-impersonal
    ES: "Se **les** ha visto cerca del lago Fjalding."
17. DialogueInfo 21361145392432823191 -- conocer, se-impersonal
    EN: "He was a respected warrior, and was known to be an honorable man."
    ES: "...y se **le** conocía por ser un hombre honrado."

Check, ambiguous verb (section 5's question):

18. DialogueInfo 2798126725583812494 -- ayudar, le -> ?
    EN: "The widow Kolfinna wants my help..."
    ES: "La viuda Kolfinna quiere que **le** ayude a extraer wergild."
    Female referent; under the recommendation this becomes "la ayude".
19. DialogueInfo 12503177702101228792 -- seguir, le -> lo
    EN: "I have found the Swimmer, a black horker. I believe I should
    follow it."
    ES: "Creo que debería seguir**le**." The English "it" settles it:
    "seguirlo".
20. Book bk_snowprince -- llamar, le -> ?
    ES: "**Le** llamamos elfo, ya que eso era." The naming sense of
    llamar, where le is standard in every variety. Kept.
