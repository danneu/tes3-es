#!/usr/bin/env python3
"""The lines a player-sex split pass works on: Spanish that genders the player.

Usage:
    python3 -m tools.checks.player_sex_scan [--layer <id>] [--out <tsv>]
            [--topics <topic>[,<topic>...]] [--report <tsv>]
            [--unreviewed-out <jsonl>]

DECISIONS 388 splits a Topic, Greeting, Persuasion or Voice line that
genders the player into a male line and a female twin. This scan finds the
lines still to split. It is the T58 heuristic
(docs/evidence/243/20260923-t58-candidates.py, its method in
docs/evidence/243/20260923-t58-gender-research.md section 3) ported to the
layer layout; the hit rules are the same:
  cop2    a second-person copula or perception verb, optional degree
          words, then a word in -o/-os ("estás herido", "eres un
          forastero", "procura ser curado"); the verbs include a third
          person who takes the player for something ("te considerará un
          enemigo"), a copula joined to its modal by another infinitive
          ("Debes prepararte y estar listo"), "resultar" and an impersonal
          "se te ve", which also take a word in -dor ("No me estás
          resultando muy encantador", "Se te ve indispuesto"; RESULT);
  usted   the same with "usted";
  voc     a masculine vocative set off by punctuation (", amigo.",
          "¡Bienvenido", "Sí, señor"), race and status nouns with a
          feminine among them ("¿Qué pasa, orco?", "Saludos, ciudadano";
          ADDRESS_NOUNS); a race word followed by a comma and another race
          word is a list item, not an address;
  mismo   "tú mismo", "ti mismo", "tú solo";
  solo    "solo" for "alone" closing a clause after a verb the player
          does: an enclitic "te" ("sabes cuidarte solo.") or a
          second-person modal and an infinitive ("puedes aprender solo.",
          "vas a morir solo.");
  title   a title the game gives the player, wherever the line names it
          ("campeón de los cacharros", PLAYER_TITLES): it is said of the
          player in the third person as often as to her;
  prophecy a prophecy title said of the player, which keeps its word and
          changes its article ("eres el Nerevarine", "afirmas ser el
          Encarnado", "te consideren el Nerevarine"; PROPHECY_RE);
  third   the player in the third person as an outlander ("este forastero
          que afirma ser el Nerevarine", "el Forastero"; THIRD_RE);
  relative the player as the one who did something ("¿Eres el que bajó
          de ese barco?", "Eres al que llaman"; RELATIVE_RE);
  blessed a blessing on the player ("Bendito seas", "Tú, bendecido por
          Azura"; BLESSED_RE);
  pcrace  a determiner or adjective on %PCRace said of the player ("eres
          un %PCRace decente", "Sí, tú, %PCRace feo."; PCRACE_RE), which
          DECISIONS 398(1) rewords in her twin;
  pc1     the player's first person in a Choice label ("Sí, soy digno",
          "Soy el Nerevarine");
  audit   a line the layer's `player-sex-reviewed` table holds as a twin
          and no rule above flags, as "audit:<words> [<shape>]" (a Choice
          label's in the choices). The table keeps one verdict per line a
          sweep judged (tools/checks/player_sex_review.py), so a line a
          reader found stays a candidate until it is split; the rules
          above stay as a guard until the table covers every line.
The solo and title rules are this scan's, not T58's: the ps-p3 writers
found their lines unflagged (STATUS A348); so are the prophecy and third
rules, and a copula's demonstrative ("¿Eres tú ese forastero?"; STATUS
A378), and the relative, blessed and pcrace rules (STATUS A379).
Two refinements over T58 drop hits that do not gender the player:
  - a bare predicate that is a whole faction rank name ("cuando seas
    consejero", "para ser hermano de la Casa"): the rank record serves
    both sexes and keeps its form (DECISIONS 390(6)). The names come from
    the Faction records of the layer's ancestry. A vocative and a
    predicate with an article ("eres el archimago", which 393(4) rewords)
    still hit;
  - after an article, a noun of one gender only ("eres un peligro"), or a
    word agreeing with such a noun right after it ("eres el único caso"):
    FIXED_NOUNS.
A line is left out when it already tests PcSex (a split male line and its
twin included), when its English is the unfiltered half of a vanilla pair
split by PcSex (a female-player line under exactly its conditions comes
first, `sex_paired`), or when a `SameSex` filter and the speaker's known sex fix
the player's sex (fixed_player_sex). A line that fires for a female player
only is fixed in place, not split; the summary lists those ids. Last, a
line the layer's `player-sex-keep` list (id, note; tools/tree/keeps.py)
names is left out: a false hit or a twin a run undid as "unsplit:", which
would otherwise come back in every scan. On a scan of every topic, a row
that names no line the rules above still flag is stale: the scan prints it
and exits 1. A female twin (`PcSex Equal 1`) whose Choice label still
hits `pc1` fails the scan too: `split` copies the male line's result
script, so a label nobody reworded keeps "Soy el Nerevarine" (STATUS
A379); fix the twin's script, or give a false hit a keep row under the
twin's id. The
heuristic is about 99% precise and misses about a
tenth of the lines (third-person mentions, verbless "¿Listo?"), so a writer
changes every word that genders the player, flagged or not.

The output is a TSV whose first three columns are what
`python3 -m tools.checks.player_sex draft` reads:
  plugin      the plugin directory
  male_id     the line
  dialogue    its topic, only for an INFO id reused in two topics
  topic       the topic it sits in
  kind        Topic, Greeting, Persuasion or Voice
  filters     how many filter slots it uses; 6 leaves no room for PcSex
  sound       "voiced" when it has a sound file
  clip        "es" when that sound file has a Spanish clip
              (the layer's voice provenance): its text waits for the clip
  speaker_sex "pair" when the line is a half of a speaker-sex pair
              (DECISIONS 274; aligned.tsv matches the copy `sex-copy`),
              which a split turns into a chain of four (DECISIONS 390(3))
  protected   the record lists that name the line (spell-nofix,
              variety-keep): `split` refuses it unless the owner approves
              it with `--allow-protected <id>` (DECISIONS 413)
  lost_links  the topics the line links (links.tsv `link` rows) through a
              gendered hit word: the feminine word loses them, so the twin
              needs an explicit link `@form#` and a phrase-forms row
  hits        the heuristic's hits, "; "-separated
  choices     the Choice labels of the result script, " | "-separated
  english     the aligned English
  spanish     the current Spanish
`--topics` keeps only the lines of those topics (case-insensitive).
`--report` also writes the twins' ids (`<male_id>F`, `<male_id>F@<topic>`
for an INFO id reused in two topics, which batch-extract reads as that
topic's line only) as a batch-extract report (type, id, field, category
player_sex.REPORT_CATEGORY, match, snippet), for after the split: one row
per text hit, and one per script_text when a Choice label hits. A line
whose only hit is a Choice label still gets text rows when its text holds a
word the layer's player-sex-words table drafts ("word:amigo" for "gran
amigo", which no rule takes), so the writer sees the twin's text too.

A spoken line no rule flags whose table row is missing, or whose row's
hash is for another text, is unreviewed, unless it is split, fixed to a
male player by `SameSex`, the English half of a vanilla pair or kept; the
scan prints their count ("N unreviewed lines"), names them as
plugin|id|topic (the first few, `unreviewed_lines`) and how to judge them,
and `--unreviewed-out` writes them as JSON Lines, the next sweep's input.
The scan still exits 0 for them, since a sweep runs it to list them, but
the check set fails on any (tools/checks/runner.py#metrics; STATUS A385:
a ratchet let the count rise to 4 and hid a wrong hand-typed row). A table row that names no line fails the scan, as a stale
keep row does; a row whose line is split stays.

Needs `just align` (the English dumps and the aligned table). Prints the
counts by kind, voiced, clip, full filters, speaker-sex pairs and lost links,
and the protected lines.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tools.layout import tree
from tools.checks import player_sex, player_sex_review as review
from tools.tree import align, keeps, markers
from tools.voice.voice_stale import clip_key
from tools.tree.english import load as load_english

Record = dict[str, Any]

SPLIT_KINDS: frozenset[str] = frozenset({"Topic", "Greeting", "Persuasion", "Voice"})
MAX_FILTERS = 6

# --- the T58 heuristic, unchanged -------------------------------------------

W = r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ']"
DEGREE = (r"(?:(?:muy|tan|bastante|más|menos|demasiado|algo|un\s+poco|realmente|"
          r"verdaderamente|ya|aún|todavía|no|nada|lo\s+suficientemente|suficientemente|"
          # "Quizá no seas lo bastante devoto" (313982951892930909).
          r"lo\s+bastante|"
          r"tan\s+solo|sumamente|bien|mal|casi|siempre|nunca|también|tampoco|"
          r"completamente|totalmente|muy\s+bien)\s+){0,2}")
# The "resultar" and "se te ve" forms of COP2; with these a word in -dor
# (-tor, -sor) agrees too ("resultando muy encantador"), RESULT_RE.
RESULT = (r"result(?:as|aste|arás|arías|abas)|est(?:ás|abas|arás|arías)\s+resultando|"
          r"has\s+resultado|se\s+te\s+(?:ve|veía|verá|nota|notaba)")
COP2 = (  # "resultar" said of the player, and an impersonal "se te ve": "No me
        # estás resultando muy simpático", "Se te ve indispuesto" (STATUS
        # A367). First, so a plain "estás" does not take "resultando" and
        # end the match; a bare "resulta" or "te ve" takes other subjects.
        rf"{RESULT}|"
        r"eres|estás|estas|seas|estés|fuiste|fueras|fueses|eras|estabas|estuviste|"
        r"serás|estarás|serías|estarías|has\s+sido|has\s+estado|hayas\s+sido|"
        r"hayas\s+estado|habrás\s+sido|habías\s+sido|pareces|parecías|pareciste|"
        r"te\s+ves|te\s+veías|te\s+verás|quedas|quedaste|te\s+quedes|te\s+quedas|"
        r"te\s+quedaste|te\s+sientes|te\s+sentirás|te\s+has\s+vuelto|te\s+volviste|"
        r"te\s+hiciste|te\s+has\s+hecho|te\s+consideras|"
        r"te\s+crees|te\s+consider(?:a|an|ará|arán|aría|arían|aba|aban)|"
        r"luces|andas|vas|vienes|llegaste|regresaste|vuelves|volviste|"
        r"sigues|seguirás|te\s+mantienes|te\s+encuentras|te\s+hallas|"
        r"mantente|quédate|estate|sé|te\s+veo|te\s+vi|te\s+noto|te\s+encuentro|"
        r"te\s+quiero|te\s+queremos|te\s+dejo|te\s+dejaré|te\s+considero|"
        r"te\s+creía|te\s+creo|te\s+tenía\s+por|te\s+hacía|te\s+imaginaba|"
        r"te\s+declaro|te\s+nombro|te\s+mantendré|te\s+tengo|"
        r"(?:puedes|podrías|podrás|debes|deberías|procura|quieres|querrás|vas\s+a|"
        r"tienes\s+que|tendrás\s+que|necesitas|intenta|trata\s+de|para|antes\s+de)\s+"
        # A copula joined to the modal by another infinitive: "Debes
        # prepararte y estar listo" (1561421557898423058).
        r"(?:[a-záéíóúñ]+?[aeií]r(?:te)?\s+y\s+)?"
        r"(?:ser|estar|quedar|parecer|sentirte|verte|mostrarte|quedarte|mantenerte)")
STOP: frozenset[str] = frozenset({
    'todo', 'todos', 'mucho', 'muchos', 'poco', 'pocos', 'algo', 'como', 'cuando',
    'pero', 'luego', 'pronto', 'tanto', 'cuanto', 'demasiado', 'dentro', 'bajo',
    'junto', 'lejos', 'caso', 'modo', 'tiempo', 'medio', 'cierto', 'claro',
    'rato', 'seguido', 'otro', 'otros', 'nosotros', 'vosotros', 'ellos', 'esto',
    'eso', 'aquello', 'mismo', 'solo', 'sólo', 'nuestro', 'nuestros', 'vuestro',
    'suyo', 'tuyo', 'mío', 'tuyos', 'suyos', 'míos', 'nuevo', 'largo', 'fuego',
    'cuidado', 'pago', 'trato', 'acuerdo', 'algún', 'dos', 'cinco', 'cuatro',
    'ocho', 'año', 'años', 'momento', 'mundo', 'camino', 'trabajo', 'pueblo',
    'rumbo', 'barco', 'suelo', 'paso', 'lado', 'bando', 'culto', 'templo',
    'afuera', 'adentro', 'abajo', 'arriba', 'derecho', 'directo', 'primero',
    'después', 'atrás', 'tampoco', 'también', 'apenas', 'mejor', 'menos',
    'cómo', 'cuánto', 'cuántos', 'dónde', 'miembro', 'miembros', 'testigo',
    'ustedes',
    # "Estoy contigo": a pronoun, not an agreeing word (STATUS A379).
    'contigo', 'conmigo',
})
# Words the copula rule takes even though they are on STOP.
KEEP_AFTER_COP: frozenset[str] = frozenset({'nuevo', 'solo', 'mismo', 'seguro', 'cuidado'})
# Masculine nouns with no feminine for a person: after an article they name a
# thing ("eres un peligro", "sigues el río"), and an adjective before one
# agrees with it, not with the player ("eres el único caso").
FIXED_NOUNS: frozenset[str] = frozenset({
    'poco', 'rato', 'momento', 'tanto', 'caso', 'modo', 'tiempo', 'mundo', 'camino',
    'trabajo', 'pueblo', 'rumbo', 'barco', 'suelo', 'paso', 'lado', 'bando', 'culto',
    'templo', 'acuerdo', 'trato', 'pago', 'fuego', 'año', 'años', 'miembro', 'miembros',
    'peligro', 'fastidio', 'misterio', 'orgullo', 'rostro', 'tipo', 'modelo', 'libro',
    'pergamino', 'río', 'ejemplo', 'estorbo', 'fracaso', 'milagro', 'regalo', 'tesoro',
    'insulto', 'desastre', 'gusanillo',
})
NEXT_WORD = re.compile(rf"\s+({W}+)")
# The article of a copula's noun; a demonstrative and a "tú" before it
# count too: "¿Eres tú ese forastero?" (STATUS A378).
COP2_RE = re.compile(
    rf"(?<!{W})(?P<verb>{COP2})\s+{DEGREE}"
    rf"(?P<art>(?:tú\s+)?(?:un|el|ese|este|aquel)\s+|uno\s+de\s+los\s+)?"
    rf"(?P<w>{W}+?(?:o|os))(?!{W})", re.IGNORECASE)
# A prophecy title the player bears or claims: "la Nerevarine" (DECISIONS
# 390(1)) and "la Encarnada" (388(4)) for her. "Nerevarine" does not end in
# -o, so COP2_RE misses it, and so does a verb outside COP2 that names her
# by the title: "afirmas ser", "¿Eres tú quien afirma ser", "te consideren",
# "te acepten como", "te ha declarado", "convertirte en", "Llámate" and
# "%PCName es". A short aside may sit between the verb and the title
# ("Eres, en efecto, el Encarnado"). A third person's claim ("Elvil Vidron
# afirma ser el Nerevarine") and a generic "para ser" do not hit.
PROPHECY_TITLES = r"Nerevarine|Encarnado"
TITLE_VERBS = (r"(?:afirmas|dices|aseguras|pretendes|reclamas|crees|optas\s+por|debes\s+de|"
               r"debas|tú\s+quien\s+afirma)\s+ser|"
               r"te\s+(?:hace|hará|haría|consideren|considere|considerarán|considerarían|"
               r"acept(?:en|e|arán|arían)\s+como|ha\s+declarado|declaró|declarará|"
               r"ha\s+reconocido\s+como|reconoció\s+como|reconoce\s+como)|"
               r"considerarte|aceptarte\s+como|convertirte\s+en|llámate|%PCName\s+(?:es|era|será|sea)")
PROPHECY_RE = re.compile(
    rf"(?<!{W})(?P<verb>{COP2}|{TITLE_VERBS})(?:\s*,[^,.;:!?]{{1,20}},)?\s+{DEGREE}"
    rf"(?:tú\s+)?(?:el|un)\s+(?P<w>{PROPHECY_TITLES})(?!{W})", re.IGNORECASE)
# COP2 verbs that take a generic subject or an aside, not the player.
NOT_PROPHECY_VERBS: tuple[str, ...] = ('para', 'antes de', 'sé')
# The player in the third person, as the speaker calls her an outlander
# (DECISIONS 393(2)): "este forastero que afirma ser el Nerevarine", "un
# forastero que busca cumplir las profecías", "el Nerevarine es un
# forastero", and the Ashlanders' name for her, "el Forastero", capitalized
# (CAPITAL_OUTLANDER_RE). A generic outlander ("Ningún forastero puede",
# "un forastero puede") does not hit.
THIRD_RE = re.compile(
    rf"(?<!{W})(?P<w>(?:este|ese|aquel)\s+forastero|"
    rf"(?:un|el)\s+forastero\s+(?:que|quien)\s+(?:afirma|busca|viene|reclama|dice|pretende|asegura)|"
    rf"(?:el|un)\s+(?:{PROPHECY_TITLES})\s+(?:es|era|fue)\s+un\s+forastero)(?!{W})",
    re.IGNORECASE)
CAPITAL_OUTLANDER_RE = re.compile(rf"(?<!{W})(?P<w>(?:[Ee]l|del|al)\s+Forastero)(?!{W})")
# The player as the one who did something: "¿Eres el que bajó de ese
# barco?", "Eres al que llaman el Nerevarine" (STATUS A379). Only "ser":
# "vas al que" and "vienes al que" name a place.
RELATIVE_RE = re.compile(
    rf"(?<!{W})(?P<w>(?:eres|eras|fuiste|fueras|seas|serás|serías|has\s+sido)(?:\s+tú)?"
    rf"\s+(?:el|al|el\s+mismo)\s+(?:que|quien))(?!{W})", re.IGNORECASE)
# A blessing on the player, which agrees with her: "Bendito seas", "Tú,
# bendecido por Azura", "¿Héroe bendecido por las estrellas?" (STATUS
# A379). A perfect ("te ha bendecido") never agrees, and a third party's
# ("Airan, bendecido por Azura", "Bendita sea su alma") is not the player.
BLESSED_RE = re.compile(
    rf"(?<!{W})(?P<w>bendito\s+seas|tú,\s+bendecido|héroe\s+bendecido)(?!{W})", re.IGNORECASE)
# A determiner or adjective on %PCRace said of the player, which DECISIONS
# 398(1) rewords in her twin, since the race prints one masculine name:
# after her copula or claim ("eres un %PCRace decente", "Debes de ser el
# %PCRace más rico", "no eras más que un %PCRace"), or in an address set
# off by punctuation ("Sí, tú, %PCRace feo.", "amiguito %PCRace.";
# player_sex.race_agreement decides the agreeing word). A generic or third
# party ("cómo piensa un %PCRace", "cada %PCRace por su cuenta", "tu amigo
# %PCRace") does not hit.
RACE_VERBS = rf"{COP2}|debes\s+de\s+ser|has\s+demostrado\s+ser|demostraste\s+ser"
PCRACE_RE = re.compile(
    rf"(?<!{W})(?P<verb>{RACE_VERBS})\s+{DEGREE}(?:que\s+)?"
    rf"(?P<w>(?:un|el|uno\s+de\s+los)\s+%PCRace)(?!{W})", re.IGNORECASE)
PCRACE_ADDRESS_RE = re.compile(
    rf"(?:^|[,;:¡¿.!?…—-]\s*)(?:tú,?\s+)?"
    rf"(?P<w>(?:{W}+\s+)?%PCRace(?:\s+{W}+(?:\s+y\s+{W}+)?)?)(?=\s*[,.!?;:…])", re.IGNORECASE)
RESULT_RE = re.compile(
    rf"(?<!{W})(?P<verb>{RESULT})\s+{DEGREE}(?P<art>un\s+|el\s+)?"
    rf"(?P<w>{W}+?[dts]or(?:es)?)(?!{W})", re.IGNORECASE)
USTED_RE = re.compile(
    rf"(?<!{W})(?:usted\s+(?:es|está|estaba|era|fue|ha\s+sido|parece|será|sea|esté)|"
    rf"(?:es|está|estaba|era|fue|ha\s+sido|parece|será|sea|esté)\s+usted)\s+{DEGREE}"
    rf"(?:un\s+|el\s+)?(?P<w>{W}+?(?:o|os))(?!{W})", re.IGNORECASE)
VOC_WORDS = (r"amigo(?:\s+mío)?|mi\s+(?:buen\s+|querido\s+|joven\s+)?amigo|extranjero|forastero|"
             r"muchacho|muchachito|chico|chiquillo|hijo(?:\s+mío)?|hermano|viajero|"
             r"querido|mi\s+querido|señor|mi\s+señor|caballero|compañero|mozo|niño|"
             r"jovencito|pequeño|buen\s+hombre|bienvenido|maldito|bastardo|"
             r"estúpido|tonto|necio|desgraciado|mentiroso|asqueroso|sucio|loco|"
             r"ladrón|asesino|traidor|villano|bribón|forajido|intruso|"
             r"sirviente|esclavo|mortal\s+estúpido|infiel|impuro|hereje|"
             rf"cabrón|canalla\s+maldito|perro|gusano|maldito\s+{W}+|"
             r"querido\s+amigo|héroe|campeón|señoría|guapo|valiente|"
             # A taunt for a Nord, which no agreeing word flags: "Eres torpe,
             # muñeco de nieve." (DECISIONS 418).
             r"muñeco\s+de\s+nieve")
# Race words with a feminine, said to the player ("¿Qué pasa, orco?"). The
# invariable ones ("imperial", "dunmer", "khajiita") are not hits, but they
# end a list: a race word followed by a comma and another race word is an
# item of a list ("guardia rojo, bretón, nórdico, altmer"), not an address.
RACE_ADDRESS: tuple[str, ...] = (
    "bretón", "guardia rojo", "nórdico", "orco", "argoniano", "cyrodílico", "alto elfo")
RACE_INVARIABLE: tuple[str, ...] = (
    "altmer", "dunmer", "bosmer", "khajiita", "khajiit", "imperial")
# Status nouns with a feminine, said to the player ("Saludos, ciudadano").
# Left out: words with one form ("idiota"), the adjective "extraño"
# ("Extraño."), and faction ranks ("iniciado"), which keep the rank record's
# form (DECISIONS 390(6)).
STATUS_ADDRESS: tuple[str, ...] = (
    "ciudadano", "vampiro", "desconocido", "recadero", "peregrino", "amo",
    "campesino", "novato", "plebeyo")
# The address nouns, which gender the player only as an address: `draft`
# swaps them only there (tools/checks/player_sex.py#address_only).
ADDRESS_NOUNS: tuple[str, ...] = RACE_ADDRESS + STATUS_ADDRESS


def phrase(word: str) -> str:
    """A table word as a pattern: its spaces match any run of spaces."""
    return r"\s+".join(re.escape(part) for part in word.split())


LIST_NEXT = rf"(?!\s*,\s*(?:{'|'.join(phrase(w) for w in RACE_ADDRESS + RACE_INVARIABLE)})(?!{W}))"
VOC_WORDS += ("|(?:" + "|".join(phrase(w) for w in RACE_ADDRESS) + ")" + LIST_NEXT
              + "|" + "|".join(phrase(w) for w in STATUS_ADDRESS))
VOC_RE = re.compile(
    rf"(?:^|[,;:¡¿.!?…—-]\s*|\bOh\s+|\bAh\s+|\bHola\s+|\bSaludos\s+|\bAdiós\s+)"
    rf"(?P<w>{VOC_WORDS})(?=\s*(?:[,.!?…;:]|%PCName|%PCRace|$))",
    re.IGNORECASE)
BIENV_RE = re.compile(rf"(?<!{W})(?P<w>bienvenido)(?!{W})", re.IGNORECASE)
MISMO_RE = re.compile(
    rf"(?<!{W})(?P<w>(?:tú|ti|usted)\s+mismo|contigo\s+mismo|tú\s+solo(?=\s*[,.!?;]))(?!{W})",
    re.IGNORECASE)
# "solo" for "alone" agreeing with the player, closing a clause: after an
# enclitic second-person "te" ("cuidarte solo"), or after a second-person
# modal and an infinitive ("puedes aprender solo", "vas a morir solo").
# "solo" for "only" never closes a clause, so the punctuation keeps it out.
SOLO_MODALS = (r"puedes|podrás|podrías|sabes|sabrás|vas\s+a|irás\s+a|tienes\s+que|"
               r"tendrás\s+que|tendrías\s+que|debes|deberás|deberías|quieres|querrás|"
               r"intenta|trata\s+de|aprende\s+a|aprenderás\s+a")
INFINITIVE = r"[aeiáéí]r"
CLITICS = r"(?:te|me|nos|l[aeo]s?|se)?(?:l[aeo]s?)?"
SOLO_RE = re.compile(
    rf"(?<!{W})(?P<w>(?:(?:{SOLO_MODALS})\s+{W}*?{INFINITIVE}{CLITICS}|{W}*?{INFINITIVE}te(?:l[aeo]s?)?)"
    rf"\s+solos?)(?=\s*[,.!?;…])", re.IGNORECASE)
# The titles the game gives the player. Each names her wherever it occurs,
# in the third person too ("es impropio del campeón de los cacharros"),
# but not after "propio": the giver keeps it himself ("seguir siendo mi
# propio campeón de los cacharros").
PLAYER_TITLES: tuple[str, ...] = ("campeón de los cacharros",)
TITLE_RE = re.compile(
    r"(?<!" + W + r")(?<!propio )(?P<w>" + "|".join(re.escape(t) for t in PLAYER_TITLES)
    + r")(?!" + W + r")", re.IGNORECASE)
PC1 = (r"soy|estoy|estaba|estuve|fui|he\s+sido|he\s+estado|seré|estaré|sería|"
       r"me\s+siento|me\s+sentí|me\s+he\s+vuelto|me\s+quedo|me\s+quedé|quedé|"
       r"me\s+encuentro|me\s+encontré|me\s+vi|me\s+veo|parezco|sigo|llegué|"
       r"regresé|volví|me\s+consideran|me\s+consideraron|me\s+declaró|"
       r"me\s+declararon|me\s+nombró|me\s+nombraron|me\s+han\s+nombrado|me\s+dejó|me\s+dejaron|"
       r"me\s+quieren|me\s+creen|me\s+creían")
PC1_RE = re.compile(
    rf"(?<!{W})(?P<verb>{PC1})\s+{DEGREE}(?P<art>un\s+|el\s+|uno\s+de\s+los\s+)?"
    rf"(?P<w>{W}+?(?:o|os))(?!{W})", re.IGNORECASE)
# The player's own claim to a prophecy title: "Soy el Nerevarine".
PC1_PROPHECY_RE = re.compile(
    rf"(?<!{W})(?P<verb>{PC1})\s+{DEGREE}(?:el|un)\s+(?P<w>Nerevarine)(?!{W})", re.IGNORECASE)
GERUND = re.compile(r"(?:ando|iendo|endo|yendo)$", re.IGNORECASE)
CHOICE_RE = re.compile(r'"([^"]*)"')
SPACES = re.compile(r"\s+")


def ok_word(word: str, art: str | None, after_cop: bool) -> bool:
    w = word.lower()
    if len(w) < 3 or GERUND.search(w):
        return False
    if art:  # "eres un X": the article alone genders the player
        return w not in FIXED_NOUNS
    if w in STOP and not (after_cop and w in KEEP_AFTER_COP):
        return False
    return True


def is_rank(text: str, at: int, ranks: frozenset[str]) -> bool:
    """Whether a whole rank name (lowercased in `ranks`) starts at `at`."""
    rest = text[at:].lower()
    return any(rest.startswith(rank) and not re.match(W, rest[len(rank):len(rank) + 1])
               for rank in ranks)


def predicate(m: re.Match[str], text: str, ranks: frozenset[str], after_cop: bool) -> bool:
    """Whether a copula hit genders the player: its word passes ok_word, an
    article's noun is not one of FIXED_NOUNS, and a bare word is not a rank."""
    art = m.groupdict().get('art')
    if not ok_word(m.group('w'), art, after_cop):
        return False
    if art:
        after = NEXT_WORD.match(text, m.end())
        return not (after and after.group(1).lower() in FIXED_NOUNS)
    return not is_rank(text, m.start('w'), ranks)


def overlaps(span: tuple[int, int], spans: list[tuple[int, int]]) -> bool:
    return any(span[0] < end and start < span[1] for start, end in spans)


def hits_2p(text: str, ranks: frozenset[str] = frozenset()) -> list[str]:
    """The hits of a line said to the player; `ranks` are the lowercased
    faction rank names."""
    out: list[str] = []
    spans: list[tuple[int, int]] = []
    for m in COP2_RE.finditer(text):
        verb = SPACES.sub(' ', m.group('verb').lower())
        word = m.group('w').lower()
        if verb == 'sé' and word in {'mucho', 'poco', 'todo', 'algo', 'nada'}:
            continue
        if word == 'solo' and not re.match(r'\s*[,.!?;]', text[m.end():]):
            continue  # "vienes solo a charlar": only, not alone
        if verb.startswith('para') and word in {
                'honesto', 'sincero', 'franco', 'preciso', 'justo', 'exacto', 'buenos'}:
            continue  # "para ser honesto": the speaker's aside
        if predicate(m, text, ranks, True):
            out.append('cop2:' + SPACES.sub(' ', m.group(0)))
            spans.append(m.span())
    low = text.lower()
    # A substring test first, as below; a span a copula hit took ("eres el
    # Encarnado", "eres tú ese forastero") is not counted twice.
    if 'nerevarine' in low or 'encarnado' in low:
        for m in PROPHECY_RE.finditer(text):
            verb = SPACES.sub(' ', m.group('verb').lower())
            if not verb.startswith(NOT_PROPHECY_VERBS) and not overlaps(m.span(), spans):
                out.append('prophecy:' + SPACES.sub(' ', m.group(0)))
                spans.append(m.span())
    if 'forastero' in low:
        for m in [*THIRD_RE.finditer(text), *CAPITAL_OUTLANDER_RE.finditer(text)]:
            if not overlaps(m.span(), spans):
                out.append('third:' + SPACES.sub(' ', m.group(0)))
                spans.append(m.span())
    if 'l que' in low or 'l quien' in low or 'mismo que' in low or 'mismo quien' in low:
        for m in RELATIVE_RE.finditer(text):
            out.append('relative:' + SPACES.sub(' ', m.group('w')))
    if 'bendecido' in low or 'bendito' in low:
        for m in BLESSED_RE.finditer(text):
            out.append('blessed:' + SPACES.sub(' ', m.group('w')))
    if '%pcrace' in low:
        for m in PCRACE_RE.finditer(text):
            verb = SPACES.sub(' ', m.group('verb').lower())
            if not verb.startswith(NOT_PROPHECY_VERBS):
                out.append('pcrace:' + SPACES.sub(' ', m.group(0)))
                spans.append(m.span())
        for m in PCRACE_ADDRESS_RE.finditer(text):
            if (player_sex.race_agreement(m.group('w'))
                    and not overlaps(m.span('w'), spans)):
                out.append('pcrace:' + SPACES.sub(' ', m.group('w')))
    # A substring test first, as below: few lines hold either.
    if 'result' in low or 'se te ' in low:
        for m in RESULT_RE.finditer(text):
            if predicate(m, text, ranks, True):
                out.append('cop2:' + SPACES.sub(' ', m.group(0)))
    for m in USTED_RE.finditer(text):
        if predicate(m, text, ranks, True):
            out.append('usted:' + SPACES.sub(' ', m.group(0)))
    for m in VOC_RE.finditer(text):
        out.append('voc:' + m.group('w'))
    for m in BIENV_RE.finditer(text):
        if not any(h.startswith('voc:') and 'bienvenido' in h.lower() for h in out):
            out.append('voc:' + m.group('w'))
    for m in MISMO_RE.finditer(text):
        out.append('mismo:' + m.group('w'))
    # A substring test first: most lines hold neither, and the scan runs
    # the rules over every line.
    if 'solo' in low:
        for m in SOLO_RE.finditer(text):
            out.append('solo:' + SPACES.sub(' ', m.group('w')))
    if any(title in low for title in PLAYER_TITLES):
        for m in TITLE_RE.finditer(text):
            out.append('title:' + m.group('w'))
    return out


def hits_1p(text: str, ranks: frozenset[str] = frozenset()) -> list[str]:
    """The hits of a line the player says (a Choice label)."""
    out: list[str] = []
    for m in PC1_RE.finditer(text):
        if predicate(m, text, ranks, True):
            out.append('pc1:' + SPACES.sub(' ', m.group(0)))
    if 'nerevarine' in text.lower():
        for m in PC1_PROPHECY_RE.finditer(text):
            out.append('pc1:' + SPACES.sub(' ', m.group(0)))
    return out


def choices(script: str) -> list[str]:
    """The Choice labels of a result script."""
    if not re.search(r'(?i)\bchoice\b', script):
        return []
    return CHOICE_RE.findall(script)


# --- exclusions ----------------------------------------------------------------

def tests_pc_sex(rec: Record) -> bool:
    return any(f.get('function') == align.PC_SEX for f in rec.get('filters') or [])


def for_female_player(rec: Record) -> bool:
    """Whether a line fires for a female player only: `PcSex Equal 1`, as a
    female twin tests it (align.PC_SEX)."""
    return any(f.get('function') == align.PC_SEX and f.get('comparison') == 'Equal'
               and (f.get('value') or {}).get('data') == 1 for f in rec.get('filters') or [])


SAME_SEX = 'SameSex'


def fixed_player_sex(rec: Record, female_npcs: set[str], npcs: set[str]) -> int | None:
    """The player sex a line fires for, 0 male or 1 female, when a `SameSex`
    filter and the speaker's known sex fix it; None otherwise.

    The speaker's sex is the line's speaker_sex condition, or the FEMALE
    flag of its speaker NPC (`npcs` and `female_npcs`, lowercased ids).
    """
    same = None
    for f in rec.get('filters') or []:
        value = f.get('value') or {}
        if f.get('function') != SAME_SEX or value.get('type') != 'Integer':
            continue
        if f.get('comparison') == 'Equal':
            same = value.get('data') == 1
        elif f.get('comparison') == 'NotEqual':
            same = value.get('data') != 1
    if same is None:
        return None
    sex = str((rec.get('data') or {}).get('speaker_sex') or '')
    speaker = str(rec.get('speaker_id') or '').lower()
    if sex in align.SEXES:
        female = sex == 'Female'
    elif speaker in npcs:
        female = speaker in female_npcs
    else:
        return None
    return int(female == same)


def read_npcs(dirs: list[Path]) -> tuple[set[str], set[str]]:
    """(every NPC id, the female ones), lowercased, from the plugin dirs."""
    npcs: set[str] = set()
    female: set[str] = set()
    for directory in dirs:
        for path in sorted(directory.glob('*_Npc.json')):
            for rec in align.read_json(str(path)):
                if rec.get('type') == 'Npc':
                    iid = str(rec.get('id') or '').lower()
                    npcs.add(iid)
                    female.discard(iid)
                    if 'FEMALE' in str(rec.get('npc_flags') or ''):
                        female.add(iid)
    return npcs, female


def read_ranks(dirs: list[Path]) -> frozenset[str]:
    """The lowercased rank names of the Faction records in the plugin dirs."""
    ranks: set[str] = set()
    for directory in dirs:
        for path in sorted(directory.glob('*_Faction.json')):
            for rec in align.read_json(str(path)):
                if rec.get('type') == 'Faction':
                    ranks.update(str(n).lower() for n in rec.get('rank_names') or [] if n)
    return frozenset(ranks)


def conditions(rec: Record, drop_sex: bool) -> str:
    """When an English line fires, with or without its PcSex filter."""
    kept = [f for f in rec.get('filters') or []
            if not (drop_sex and f.get('function') == align.PC_SEX)]
    keyed = sorted(str((f.get('filter_type'), f.get('function'), f.get('comparison'),
                        f.get('id'), json.dumps(f.get('value'), sort_keys=True)))
                   for f in kept)
    data = rec.get('data') or {}
    return json.dumps([[rec.get(k, '') for k in align.SIG_FIELDS],
                       data.get('speaker_rank'), data.get('player_rank'), keyed])


@dataclass
class English:
    """The English DialogueInfos by id, and the halves of vanilla sex pairs."""
    by_id: dict[str, list[tuple[str, Record]]]
    paired: set[tuple[str, str]]

    def is_paired(self, iid: str, aligned_en: str) -> bool:
        """Whether the English of `iid` is a half of a vanilla PcSex pair."""
        found = self.by_id.get(iid, [])
        match = next(((t, r) for t, r in found
                      if aligned_en and str(r.get('text') or '').strip() == aligned_en.strip()),
                     found[-1] if found else None)
        return match is not None and (match[0], iid) in self.paired


def read_english(masters: list[Path]) -> English:
    by_id: dict[str, list[tuple[str, Record]]] = defaultdict(list)
    by_topic: dict[str, list[Record]] = defaultdict(list)
    for path in masters:
        topic = ''
        for rec in load_english(path):
            if rec.get('type') == 'Dialogue':
                topic = str(rec.get('id') or '').lower()
            elif rec.get('type') == 'DialogueInfo':
                by_id[str(rec.get('id'))].append((topic, rec))
                by_topic[topic].append(rec)
    paired: set[tuple[str, str]] = set()
    for topic, recs in by_topic.items():
        paired.update((topic, str(r.get('id'))) for r in sex_paired(recs))
    return English(dict(by_id), paired)


def fires_when(rec: Record, drop_sex: bool) -> str:
    """Every condition of an English line, its speaker's sex and the
    disposition it needs included (`conditions` leaves those out)."""
    data = rec.get('data') or {}
    return json.dumps([conditions(rec, drop_sex), data.get('speaker_sex'),
                       data.get('disposition')])


def sex_paired(recs: list[Record]) -> list[Record]:
    """The lines of one English topic, in file order, that are a half of a
    vanilla PcSex pair: each line that tests PcSex, and each line after a
    female-player line that fires under exactly its other conditions. The
    engine takes the first line that fires, so a woman hears the earlier
    line and only a man reaches the later one. A female line at another
    disposition or for the other speaker sex covers nobody: "What is it,
    lass?" at 50 does not keep a woman from the Nord's "Get out of here,
    before you get hurt!" at 0 (STATUS A386)."""
    out: list[Record] = []
    female: set[str] = set()
    for r in recs:
        if tests_pc_sex(r):
            out.append(r)
            if for_female_player(r):
                female.add(fires_when(r, True))
        elif female and fires_when(r, False) in female:
            out.append(r)
    return out


def read_aligned(path: Path) -> tuple[dict[tuple[str, str], str], set[tuple[str, str]]]:
    """(lowercased id, lowercased Spanish topic) -> the English text, and the
    keys aligned as speaker-sex copies (`align.MATCH_SEX_COPY`)."""
    out: dict[tuple[str, str], str] = {}
    sex_copies: set[tuple[str, str]] = set()
    csv.field_size_limit(sys.maxsize)
    with path.open(encoding='utf-8', newline='') as stream:
        for row in csv.DictReader(stream, delimiter='\t', quoting=csv.QUOTE_NONE):
            if row['type'] == 'DialogueInfo' and row['field'] == 'text':
                key = (row['id'].lower(), (row.get('topic') or '').lower())
                out[key] = row['en']
                if row.get('match') == align.MATCH_SEX_COPY:
                    sex_copies.add(key)
    return out, sex_copies


def speaker_sex_pair(records: list[Record], pos: int, topic: str,
                     sex_copies: set[tuple[str, str]]) -> bool:
    """True when the line at `pos` is a half of a speaker-sex pair
    (DECISIONS 274): it, or the line right after it, is aligned as a
    speaker-sex copy and copies the line before it by place and filters
    (`align.speaker_sex_copy_of`). Place and filters alone are not enough:
    two vanilla lines that differ only by speaker sex, each with its own
    English, match them too, and are no copy (Regression, STATUS A376:
    5856306951826118985 and four more were held as pairs)."""
    rec = records[pos]
    prev = records[pos - 1] if pos else None
    nxt = records[pos + 1] if pos + 1 < len(records) else None

    def copied(copy: Record, of: Record | None) -> bool:
        return ((str(copy.get('id') or '').lower(), topic.lower()) in sex_copies
                and align.speaker_sex_copy_of(copy, of) is not None)
    return copied(rec, prev) or (nxt is not None and copied(nxt, rec))


def read_links(path: Path) -> dict[tuple[str, str], list[str]]:
    """(lowercased id, lowercased dialogue or "") -> the `link` topics."""
    out: dict[tuple[str, str], list[str]] = defaultdict(list)
    with path.open(encoding='utf-8') as stream:
        for raw in stream:
            if raw.startswith('#') or not raw.strip():
                continue
            parts = raw.rstrip('\n').split('\t')
            if len(parts) >= 4 and parts[0] == 'link':
                out[(parts[1].lower(), parts[2].lower())].append(parts[3])
    return out


def read_clips(path: Path) -> set[str]:
    """The lowercased clip keys that have a Spanish clip."""
    if not path.is_file():
        return set()
    with path.open(encoding='utf-8') as stream:
        data: dict[str, dict[str, object]] = json.load(stream)
    return {key.lower() for key, entry in data.items() if 'text' in entry}


GENDERED = re.compile(rf"(?<!{W})({W}+?(?:o|os))(?!{W})", re.IGNORECASE)


def lost_links(links: list[str], hits: list[str], drafted: set[str]) -> list[str]:
    """The `link` topics that hold a gendered word (-o, -os) of a hit or
    one the layer's player-sex-words table drafts (`drafted`, lowercased).

    The feminine of such a word ends in -a, so it no longer contains the
    id; a masculine id that is a prefix of the feminine ("sanador",
    "señor") keeps linking and is not counted. The table's words catch an
    address the hits miss ("Bienvenido, amigo del clan"). An upper bound:
    the word may also sit in a topic the line links about someone else.
    """
    words = {w.lower() for hit in hits
             for w in GENDERED.findall(hit.split(':', 1)[1].split(' [', 1)[0])}
    return [topic for topic in links
            if (words | drafted) & {w.lower() for w in GENDERED.findall(topic)}]


def layer_swaps(layer: str) -> list[player_sex.Swap]:
    """The player-sex-words rows along the layer's ancestry."""
    layout = tree()
    paths = [layout.place(item.id, 'player-sex-words') for item in layout.ancestry(layer)
             if layout.has(item.id, 'player-sex-words')]
    return player_sex.read_words(paths)


def drafted_words(layer: str) -> set[str]:
    """The masculine words in -o/-os the player-sex-words table changes."""
    return changed_words(layer_swaps(layer))


def changed_words(swaps: list[player_sex.Swap]) -> set[str]:
    """The words in -o/-os of each row's masculine that its feminine does not
    keep: "campeón de los cacharros" changes no -o word, so "los" and
    "cacharros", which stay, lose no link."""
    out: set[str] = set()
    for swap in swaps:
        kept = {w.lower() for w in GENDERED.findall(markers.shown(swap.feminine))}
        out |= {w.lower() for w in GENDERED.findall(swap.masculine)} - kept
    return out


def clean(text: str) -> str:
    return re.sub(r'[\t\r\n]+', ' ', text or '')


COLUMNS: tuple[str, ...] = (
    'plugin', 'male_id', 'dialogue', 'topic', 'kind', 'filters', 'sound', 'clip',
    'speaker_sex', 'protected', 'lost_links', 'hits', 'choices', 'english', 'spanish')


@dataclass
class Candidate:
    plugin: str
    male_id: str
    dialogue: str
    topic: str
    kind: str
    filters: int
    sound: str
    clip: str
    speaker_sex: str
    lost_links: list[str]
    hits: list[str]
    choices: list[str]
    choice_hits: list[str]
    english: str
    spanish: str
    protected: str = ''

    def row(self) -> list[str]:
        return [self.plugin, self.male_id, self.dialogue, self.topic, self.kind,
                str(self.filters), self.sound, self.clip, self.speaker_sex, self.protected,
                ', '.join(self.lost_links), '; '.join(self.hits + self.choice_hits),
                ' | '.join(self.choices), clean(self.english), clean(self.spanish)]


KEEP_COLUMNS: tuple[str, ...] = ('id', 'note')
KEPT = 'ruled unsplit (player-sex-keep)'
# The layer's lists of records no script rewrites, as `split` reads them
# (tools/checks/variety.py#protected_lists).
PROTECTED_LISTS: tuple[str, ...] = ('spell-nofix', 'variety-keep')


def read_list(path: Path) -> set[str]:
    """The lower-cased `Type:id` keys of a record list, as
    tools/checks/variety.py#read_skip reads it (not imported: it would load
    the spelling module into every scan)."""
    if not path.is_file():
        return set()
    with path.open(encoding='utf-8') as stream:
        return {line.split('#', 1)[0].strip().lower() for line in stream} - {''}


def protected_by(iid: str, lists: dict[str, set[str]]) -> str:
    """The record lists that name a line, comma-separated: `split` refuses
    it without the owner's `--allow-protected`. A twin counts under its
    male line's row (align.listed_key)."""
    key = f'dialogueinfo:{iid}'.lower()
    return ', '.join(name for name, listed in lists.items()
                     if align.listed_key(key, listed) is not None)


def keep_out(kept: keeps.Keeps, used: set[keeps.Key], iid: str) -> bool:
    """Whether the `player-sex-keep` list names line `iid`; marks its row
    used, so the rows no line used are stale (`Keeps.stale`)."""
    key = (iid.lower(),)
    if key not in kept:
        return False
    used.add(key)
    return True


@dataclass
class Unreviewed:
    """A spoken line no verdict covers, as the next sweep reads it."""
    plugin: str
    topic: str
    kind: str
    rec: Record
    english: str
    labels: list[str]
    notes: list[str]


@dataclass
class Scan:
    """What one scan found: the candidates, the counts of lines left out,
    the ids of the lines that fire for a female player only, the
    player-sex-keep rows no line used (only on a scan of every topic), the
    female twins whose Choice label still genders the player, the lines no
    verdict of the reviewed table covers, and that table's rows naming no
    line (only on a scan of every topic).
    """
    candidates: list[Candidate]
    skipped: Counter[str]
    female_only: list[str]
    stale: list[keeps.Row]
    twin_choices: list[str] = field(default_factory=list)
    unreviewed: list[Unreviewed] = field(default_factory=list)
    stale_reviewed: list[review.Row] = field(default_factory=list)


def scan(layer: str, topics: set[str]) -> Scan:
    """The lines still to split, and what the scan left out.

    A line the layer's `player-sex-keep` list names is left out last, after
    every other rule, so a row whose line no rule flags any more (split
    meanwhile, or reworded) is stale."""
    layout = tree()
    kept = keeps.read(str(layout.place(layer, 'player-sex-keep')), KEEP_COLUMNS)
    used: set[keeps.Key] = set()
    lists = {name: read_list(layout.place(layer, name)) for name in PROTECTED_LISTS
             if layout.has(layer, name)}
    ancestry = [d for item in layout.ancestry(layer) for d in layout.plugin_dirs(item.id)]
    ranks = read_ranks(ancestry)
    npcs, female_npcs = read_npcs(ancestry)
    female_only: list[str] = []
    twin_choices: list[str] = []
    english = read_english([layout.english(m) for m in layout.layer(layer).masters])
    aligned, sex_copies = read_aligned(layout.aligned(layer))
    links = read_links(layout.place(layer, 'links'))
    clips = read_clips(layout.place(layer, 'voice-provenance'))
    drafted = drafted_words(layer)
    reviewed = review.read(str(layout.place(layer, 'player-sex-reviewed')))
    unreviewed: list[Unreviewed] = []
    out: list[Candidate] = []
    skipped: Counter[str] = Counter()

    def to_review(plugin: str, topic: str, kind: str, rec: Record, text: str,
                  labels: list[str], row: review.Row | None) -> None:
        """Count a line no rule flags as unreviewed unless a current verdict
        covers it, or it is split, fixed to a male player, the English half
        of a vanilla pair or kept."""
        if row is not None and row.hash == review.review_hash(text, labels):
            return
        iid = str(rec.get('id') or '')
        if tests_pc_sex(rec) or (iid.lower(),) in kept:
            return
        fixed = fixed_player_sex(rec, female_npcs, npcs)
        en = aligned.get((iid.lower(), topic.lower()), '')
        if fixed == 0 or english.is_paired(iid, en):
            return
        notes = ['SameSex fixes player sex: female'] if fixed == 1 else []
        if row is not None:
            notes.append(f'its {row.verdict} verdict was for another text')
        unreviewed.append(Unreviewed(plugin, topic, kind, rec, en, labels, notes))
    for directory in layout.plugin_dirs(layer):
        plugin = directory.name
        lines: list[tuple[str, list[Record], int]] = []
        seen: Counter[str] = Counter()
        for path in sorted(directory.glob('*_Dialogue/*.json')):
            records: list[Record] = align.read_json(str(path))
            topic = ''
            for pos, rec in enumerate(records):
                if rec.get('type') == 'Dialogue':
                    topic = str(rec.get('id') or '')
                elif rec.get('type') == 'DialogueInfo' and not align.deleted(rec):
                    lines.append((topic, records, pos))
                    seen[str(rec.get('id') or '').lower()] += 1
        for topic, records, pos in lines:
            rec = records[pos]
            kind = str((rec.get('data') or {}).get('dialogue_type') or '')
            if kind not in SPLIT_KINDS or (topics and topic.lower() not in topics):
                continue
            text = str(rec.get('text') or '')
            labels = choices(str(rec.get('script_text') or ''))
            iid = str(rec.get('id') or '')
            reused = seen[iid.lower()] > 1
            row = reviewed.find(plugin, iid, topic, reused)
            twin = row is not None and row.verdict == review.TWIN
            # The rank names only drop hits, so a line with no hit without
            # them has none with them: most lines are settled by one pass.
            raw_2p, raw_1p = hits_2p(text), hits_1p(' | '.join(labels))
            if not raw_2p and not raw_1p and not twin:
                to_review(plugin, topic, kind, rec, text, labels, row)
                continue
            hits = hits_2p(text, ranks) if raw_2p else []
            choice_hits = [h + ' [choice]' for h in hits_1p(' | '.join(labels), ranks)]
            if twin and row is not None and not hits and not choice_hits:
                # A verdict of the reviewed table: the words that change.
                hit = f'audit:{row.words} [{row.shape}]'
                if row.shape == review.CHOICE_SHAPE:
                    choice_hits.append(hit)
                else:
                    hits.append(hit)
            if tests_pc_sex(rec):
                skipped['already tests PcSex'] += 1
                # A female twin copies its male line's result script, so a
                # Choice label `split` did not reword still genders her
                # ("Soy el Nerevarine", STATUS A379).
                if choice_hits and for_female_player(rec) and not keep_out(kept, used, iid):
                    twin_choices.append(f'{plugin} {iid}: ' + '; '.join(choice_hits))
                continue
            fixed = fixed_player_sex(rec, female_npcs, npcs)
            if fixed == 0:
                skipped['male player only (SameSex)'] += 1
                continue
            if not hits and not choice_hits:
                skipped['only a rank name'] += 1
                to_review(plugin, topic, kind, rec, text, labels, row)
                continue
            if fixed == 1:
                skipped['female player only (SameSex), fix in place'] += 1
                female_only.append(f'{plugin} {iid}')
                continue
            en = aligned.get((iid.lower(), topic.lower()), '')
            if english.is_paired(iid, en):
                skipped['English half of a vanilla PcSex pair'] += 1
                continue
            if keep_out(kept, used, iid):
                skipped[KEPT] += 1
                continue
            speaker_pair = speaker_sex_pair(records, pos, topic, sex_copies)
            line_links = links.get((iid.lower(), topic.lower() if reused else ''), [])
            sound = str(rec.get('sound_path') or '')
            out.append(Candidate(
                plugin, iid, topic if reused else '', topic, kind,
                len(rec.get('filters') or []), 'voiced' if sound else '',
                'es' if sound and clip_key(sound).lower() in clips else '',
                'pair' if speaker_pair else '',
                lost_links(line_links, hits, drafted) if kind != 'Voice' else [],
                hits, labels if choice_hits else [], choice_hits, en, text,
                protected_by(iid, lists)))
    return Scan(out, skipped, female_only, [] if topics else kept.stale(used), twin_choices,
                unreviewed, [] if topics else reviewed.stale())


def report_rows(cands: list[Candidate], swaps: list[player_sex.Swap]) -> list[list[str]]:
    """The twins' batch-extract report: one row per hit, on the twin's id,
    with its topic for an INFO id reused in two topics. A line whose only
    hits are Choice labels gets a text row per `swaps` row its text drafts
    (Regression, STATUS A358: 30831231841368617250's "gran amigo" had none)."""
    rows: list[list[str]] = []
    category = player_sex.REPORT_CATEGORY
    for c in cands:
        twin = align.twin_id(c.male_id) + (f'@{c.topic}' if c.dialogue else '')
        text_hits = c.hits
        if not text_hits and c.choice_hits:
            _draft, used = player_sex.draft(c.spanish, swaps, linked=False)
            text_hits = ['word:' + rule.split('>', 1)[0] for rule in used]
        for hit in text_hits:
            rows.append(['DialogueInfo', twin, 'text', category, hit, clean(c.spanish)[:120]])
        for hit in c.choice_hits:
            rows.append(['DialogueInfo', twin, 'script_text', category, hit,
                         ' | '.join(c.choices)[:120]])
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--layer', default='', help='the layer (default: the root layer)')
    parser.add_argument('--out', type=Path, help='the TSV (default: the layer tmp folder, '
                                                 'player-sex-candidates.tsv)')
    parser.add_argument('--topics', default='', help='only these topics, comma-separated')
    parser.add_argument('--report', type=Path, help="also write the twins' batch-extract report")
    parser.add_argument('--unreviewed-out', type=Path,
                        help='also write the unreviewed lines as JSON Lines, the next '
                             "sweep's input (tools/checks/player_sex_review.py#sweep_item)")
    args = parser.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    topics = {t.strip().lower() for t in args.topics.split(',') if t.strip()}
    found = scan(layer, topics)
    cands, skipped, female_only = found.candidates, found.skipped, found.female_only
    out = args.out or layout.tmp(layer) / 'player-sex-candidates.tsv'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text('# ' + '\t'.join(COLUMNS) + '\n'
                   + ''.join('\t'.join(c.row()) + '\n' for c in cands), encoding='utf-8')
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text('type\tid\tfield\tcategory\tmatch\tsnippet\n'
                               + ''.join('\t'.join(r) + '\n'
                                         for r in report_rows(cands, layer_swaps(layer))),
                               encoding='utf-8')
    if args.unreviewed_out:
        write_unreviewed(args.unreviewed_out, found.unreviewed, layer)
    kinds = Counter(c.kind for c in cands)
    print(f"player-sex-scan: {len(cands)} candidates in "
          f"{len({(c.plugin, c.topic.lower()) for c in cands})} topics -> {out}")
    print('  by kind: ' + ', '.join(f'{k} {n}' for k, n in kinds.most_common()))
    print('  by plugin: ' + ', '.join(f'{k} {n}' for k, n in
                                      Counter(c.plugin for c in cands).most_common()))
    print(f"  voiced {sum(1 for c in cands if c.sound)}, Spanish clip "
          f"{sum(1 for c in cands if c.clip)}, six filters "
          f"{sum(1 for c in cands if c.filters >= MAX_FILTERS)}, speaker-sex pair "
          f"{sum(1 for c in cands if c.speaker_sex)}, Choice label "
          f"{sum(1 for c in cands if c.choice_hits)}")
    lost = [c for c in cands if c.lost_links]
    print(f"  lost links: {len(lost)} lines ("
          + ', '.join(f'{k} {n}' for k, n in Counter(c.kind for c in lost).most_common())
          + '); topics: '
          + ', '.join(f'{t} {n}' for t, n in
                      Counter(t for c in lost for t in c.lost_links).most_common()))
    print('  left out: ' + (', '.join(f'{k} {n}' for k, n in skipped.items()) or 'none'))
    if female_only:
        print('  female player only, to fix in place: ' + ', '.join(female_only))
    protected = [c for c in cands if c.protected]
    if protected:
        print('  protected (split needs --allow-protected): '
              + ', '.join(f'{c.male_id} ({c.protected})' for c in protected))
    for row in found.stale:
        print(row.stale_line('player-sex-scan'))
    for line in found.twin_choices:
        print(f"player-sex-scan: a female twin's Choice label genders the player: {line}")
    audit = sum(1 for c in cands if any(h.startswith('audit:') for h in c.hits + c.choice_hits))
    print(f"  from the reviewed table: {audit} candidates no rule flags")
    print(f"player-sex-scan: {len(found.unreviewed)} unreviewed lines ("
          + ', '.join(f'{k} {n}' for k, n in
                      Counter(u.kind for u in found.unreviewed).most_common())
          + ')' + (f' -> {args.unreviewed_out}' if args.unreviewed_out else ''))
    for line in unreviewed_lines(found.unreviewed):
        print(line)
    for stale in found.stale_reviewed:
        print(stale.stale_line('player-sex-scan'))
    return 1 if found.stale or found.twin_choices or found.stale_reviewed else 0


# How many unreviewed lines `unreviewed_lines` names one by one.
SHOWN_UNREVIEWED = 20
SWEEP_HINT = ("  judge them: many with the saved workflow .claude/workflows/sweep-player-sex.js; "
              "a one-off with `python3 -m tools.checks.player_sex_review none --ids "
              "'<id>@<topic>' --source <name> --note <why>` (a line that genders the player "
              "wants a twin row: run the sweep)")


def in_order(lines: list[Unreviewed]) -> list[Unreviewed]:
    """The unreviewed lines by kind, topic and file order."""
    order = {'Topic': 0, 'Greeting': 1, 'Persuasion': 2, 'Voice': 3}
    return [u for _, u in sorted(enumerate(lines), key=lambda p: (
        order.get(p[1].kind, 9), p[1].topic.lower(), p[0]))]


def unreviewed_lines(lines: list[Unreviewed]) -> list[str]:
    """What to print about the unreviewed lines: each line's plugin, id and
    topic, the first SHOWN_UNREVIEWED of them, and how to judge them. The
    check set fails on any (tools/checks/runner.py#metrics, STATUS A385)."""
    if not lines:
        return []
    ordered = in_order(lines)
    out = [f"player-sex-scan: unreviewed {u.plugin}|{u.rec.get('id')}|{u.topic} ({u.kind})"
           for u in ordered[:SHOWN_UNREVIEWED]]
    if len(ordered) > SHOWN_UNREVIEWED:
        out.append(f"  ... and {len(ordered) - SHOWN_UNREVIEWED} more (--unreviewed-out "
                   "writes them all)")
    return out + [SWEEP_HINT]


def write_unreviewed(path: Path, lines: list[Unreviewed], layer: str) -> None:
    """The unreviewed lines as JSON Lines in the sweep's input format,
    sorted by kind, topic and file order."""
    layout = tree()
    ancestry = [d for item in layout.ancestry(layer) for d in layout.plugin_dirs(item.id)]
    npc_info = review.read_npc_info(ancestry)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8') as out:
        for u in in_order(lines):
            item = review.sweep_item(u.plugin, u.rec, u.topic, u.kind, u.english, u.labels,
                                     npc_info, u.notes)
            out.write(json.dumps(item, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    sys.exit(main())
