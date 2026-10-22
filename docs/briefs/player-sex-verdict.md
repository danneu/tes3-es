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
- third-person mentions of her ("ese forastero que dice ser...");
- relatives ("eres el que");
- comparisons or groups that count her;
- "juntos" from a female speaker;
- Choice labels she picks ("Soy el Nerevarine").

NOT counted:

- words about the speaker or a third party;
- generic statements;
- groups that do not include her;
- a male speaker's "juntos";
- faction rank names (DECISIONS 390(6));
- words with one form for both sexes;
- a task noun after "de" (DECISIONS 408);
- set cries ("¡Al ladrón!").

Read the English to judge who is meant, and the line's context (speaker,
filters, neighbours) when the addressee is unclear.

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
