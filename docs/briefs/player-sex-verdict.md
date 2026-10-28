# Player-sex verdict: what genders the player

One rule set for every agent that judges whether a spoken line genders the
player: the readers and refuters of `.claude/workflows/sweep-player-sex.js`
and the verifiers of `.claude/workflows/translate-batches.js`. The verdict
goes into `layers/core/tables/player-sex-reviewed.tsv`
(`tools/checks/player_sex_review.py`), and the scan reads only that table
(`tools/checks/player_sex_scan.py#classify`).

## The rule

The player-sex split gives a female twin to every dialogue line whose
Spanish genders the player. `docs/briefs/20261021-player-sex-brief.md`
says what to split and how Voice lines work; the player-sex lines of
`docs/DIGEST.md` hold the settled cases.

In short: anything said TO or ABOUT the player that takes a gender in
Spanish must agree with a female player. That covers:

- adjectives and participles about her ("estás herido", "pareces cansado");
- address nouns ("forastero", "orco", "ciudadano");
- titles ("el Nerevarine", "el Encarnado");
- third-person mentions of her, even in a remark that sounds general
  ("Venim nunca nombrará adalid a un forastero", said of her own bid);
- relatives ("eres el que");
- comparisons or groups that count her: a plural with "como tú" said
  to her ("las forasteras como tú", insult or not), and a group she is
  placed in ("eres de esas...", "de las nuestras") (DEC-0443);
- advice to the listener with an adjective on "te" ("te hace sentir
  fuertísima");
- "juntos", "nosotros", "ambos" from a female speaker when the group is
  just her and the player ("pronto estaremos juntos", "entre nosotros");
- an adjective or article about her before %PCRank or %PCClass ("un buen
  %PCRank", "el primer %PCRank", "un futuro %PCRank"): the rank keeps its
  form, but the words around it describe her (DEC-0393(4)), and so
  does "un %PCRank" in a remark that means her ("No tengo tareas para un
  %PCRank");
- a rank name written out in the line about her, with its article: "Una
  conjuradora del Gremio", "eres gran maestra", "maestra del Gremio"; a
  rank with no settled feminine ("factor") is reworded (DEC-0444);
- Choice labels she picks ("Soy el Nerevarine").

NOT counted:

- words about the speaker or a third party;
- generic statements;
- groups that do not include her, and the speaker's mixed following she
  joins ("te cuento entre los míos");
- a male speaker's "juntos";
- the rank the %PCRank tag prints (DEC-0390(6)), and remarks about
  other holders of a rank ("A diferencia de un %PCRank de verdad");
- words with one form for both sexes;
- a task noun after "de" (DEC-0408);
- set cries ("¡Al ladrón!").

Read the English to judge who is meant, and the line's context (speaker,
filters, neighbours) when the addressee is unclear.

Who hears the line is its context's `audience`, not its filters alone: a
mod or the errata can flip a `SameSex` or `PcSex` filter on the same text
(TOOL-0548). Where `audience` says the builds differ, both sexes hear the
line: a word that names or genders the player ("hombre", "mujer",
"señora") is wrong for one of them. Reword it to name neither sex; never
swap it for the other sex's word.

## The verdict

A verdict judges the whole line: its Spanish text and the Choice labels of
its result script.

- `none`: nothing in the line genders the player.
- `twin`: the line genders the player and wants a female twin. Give:
  - `words`: the Spanish words that change for a female player, pieces
    separated by commas or semicolons, "(x2)" after a piece said twice;
  - `shape`: a short grammatical label ("address noun", "predicate adj",
    "third person", "participle", "title", "choice label");
  - `why`: one sentence on who is meant and why the word changes.

A twin verdict splits nothing by itself: the scan lists the line as a
candidate, and a later player-sex run writes its twin.
