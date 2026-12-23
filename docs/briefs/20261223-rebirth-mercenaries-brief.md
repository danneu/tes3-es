# Rebirth's Mercenaries add-on: brief (2026-12-23)

The strings of the `rebirth-mercenaries` layer: ten mercenaries the player
hires, one at a time, who follow, guard, heal, comment on where they stand
and leave when told.

Read `docs/briefs/20261223-rebirth-prose-brief.md` first, with what it names,
and read `--layer rebirth-mercenaries` where it says `rebirth`. For a name or
spell read `docs/briefs/20261222-rebirth-names-brief.md`. This brief adds only
what is this plugin's own; where they differ, this one wins.

## The speakers

`just ctx DialogueInfo <id> --layer rebirth-mercenaries` gives the speaker's
race, class and sex. Read it before writing: the ids `MR_Merc_01` to
`MR_Merc_10` each have their own voice, as core gives their race.

- Skeeme (01) is an Argonian who hisses ("Yesss") and drops words; Adhara
  (06) speaks of herself by name; Bogdub Snagra (08) is an orc woman with
  broken grammar ("Me like fight"). Keep each manner in Spanish that reads as
  that manner, not as a mistake.
- Mabrel (02), Adhara, Bogdub and Suleen (09) are women: any word a speaker
  says of themselves agrees with them.
- A line with no speaker filter is said by any of the ten: mark no sex of the
  speaker there.

## One English line, many speakers

Most service lines repeat word for word for all ten. Give them one Spanish
wherever the text is the same, so the player learns one set of commands.
Change a repeated line only where the speaker's sex or manner needs it, and
say so in `note`. The variety rule does not ask for ten wordings here.

These repeats fall in more than one batch, so their Spanish is fixed here.
A verifier who finds one wrong logs a dispute and leaves it.

- "You really want me to leave your service %PCName?": "¿De verdad quieres
  que deje tu servicio, %PCName?" Buttons: "Sí. No te aguanto más." and "No.
  Era broma."
- "You want me to want outside and guard or come in with you?": "¿Quieres que
  espere fuera y monte guardia o que entre contigo?" Buttons: "Espera fuera."
  and "Entra conmigo."
- "Yes. I can water walk. ...": "Sí, puedo caminar sobre el agua. También me
  lo enseñó Marayn Dren. Lanzaré el hechizo si veo que tú lo usas."
- "Right behind you %PCName.": "Voy justo detrás de ti, %PCName."

## Topics

The ids are in `layers/rebirth-mercenaries/topics.tsv`. The hiring line and
the "what would you like me to do" greetings are the only places that teach
the player the commands, so those lines must link every topic their English
links, in natural sentences built around the ids.

## The player

- A mercenary says tú to the player. "%PCRace" and "%PCName" stay; "Hello
  %PCRace" must read well for either sex of the player.
- Prefer a wording that marks no sex of the player. Where none is natural,
  the prose brief's "Gender" applies.
- The Choice buttons are the player's words to the mercenary: tú, and no sex
  of either marked if it can be helped.

## Quotations and slips

- Several greetings quote or echo a known saying (a sword and kindness, magic
  and believing, "Winter is coming", "Are we there yet?"). Write the saying as
  Spanish knows it where it has a known form.
- The English is careless ("to" for "too", "want outside" for "wait outside",
  "gaurd", "Ald-Ruhn temple", "the Mages guild" for one place or the guild).
  Translate the meaning and name the slip in `note` (DEC-0058).

## Names

- "Hjornskar Long-Tooth" is "Hjornskar Diente-Largo", as core's "Hamlof
  Diente-Rojo" is. The other nine names stay.
- A spell's name follows core's name for the same effect.

## Script text

The readouts of `RM_armour` list skill and attribute values: core's skill and
attribute names, every `%` code kept in its order. The mercenary speaks two
of its lines to the player.

## What the verifier checks

As the prose brief says, and: that identical English has identical Spanish
across the ten but for a stated reason, that the speaker's sex and manner are
right, and that every command topic is linked where the English links it.
