"""Typography gates over the Spanish text a player reads.

Reads what `tools/checks/spell.py#record_texts` reads (every translatable
field, topic ids, the player-visible script literals) from the layer's own
plugin and ini JSON, plus the Spanish cell names of its cell-names table
(tools/tree/cell_table.py#texts), every value of the layer's l10n files
and the Spanish of its `voice-unscripted` table (tools/voice/unscripted.py)
and of its video lines (tools/video/table.py), located as
`Unscripted:<clip path>` and `Video:<video stem>/<line>`.
Translator notes (keys starting with "_") are never read. One line per
problem, `typography: <rule> <Type:id> <field>: <snippet>`, then
`typography: N problems, K stale (J kept)`. The rules:

  marks      every "?" and "!" closes a "¿" or "¡" opened in the same
             sentence, and every opener is closed before the sentence ends
             (DEC-0049). A run of one mark counts once
             ("¡¡¡AAAH!!!"); "..." does not end a sentence, so an
             interrupted question still needs its "?" ("¿Puedes...?").
  spaces     a run of two or more spaces between two words where the
             English of the same field has none (books copy the English
             sentence spacing), and any run after a letter or digit where
             the English has none there either; text with no English pairs
             against nothing, so any inner double space counts.
  invisible  a soft hyphen, a no-break space or a zero-width character
             (DEC-0217 forbids U+00A0 in numbers; elsewhere it is a
             paste accident).
  quotes     curly or angle quotes; quotes are straight, single inside a
             script literal (DEC-0144, DEC-0333, DEC-0356; DIGEST "Typography").
  single-quotes  a single-quoted span of four or more words in a Book's
             or a line's text: speech in a book takes the raya, and a
             quote in a line straight double quotes (DEC-0049,
             DEC-0144). Script literals take single quotes and are not
             read; a span nested in a double quote passes; an apostrophe
             inside a word ("Ald'ruhn") opens none, and a shorter span is
             a nickname ("'Diez-Lenguas'", DEC-0356).
  dashes     "--": the raya is "—" (DEC-0049, DEC-0313(4)) and an unpaired
             English " -- " break is "..." (owner, 2026-10-20). A run of
             three or more hyphens (a separator) is not "--".
  signature  a single hyphen before a signature or a quote's source, as
             the English writes it ("-K", "- Shenk", '..." - Grugbob G.'):
             a signature is "—Name" (DEC-0313(4)). A signature is a line of
             one to four capitalized words after "-"; a line next to
             another line that starts with "-" is a list item and passes
             ("-Gemas variadas" under "-350 de oro"). A quote's source is a
             closing quote, a spaced hyphen and a capital.
  magicka    "Magicka" with a capital where no sentence starts
             (term magicka.attribute).
  member     "Nigromante" or "Nigromantes" with a capital where no sentence
             starts: a member noun is lower case (DEC-0296).
  breed      a Khajiit breed ("Cathay-raht", "Alfiq", "Senche") with a
             capital where no sentence starts, and a "-Raht" half with a
             capital anywhere: breeds are common nouns (DEC-0030; owner,
             2026-12-11). A quote starts a sentence only after a start,
             so 'como "Alfiq"' is caught.
  daedra     "Daedra", "Aedra" or an adjective of theirs ("Daédrico",
             "Aédrica") with a capital where no sentence starts: they
             are class words, lower case in prose and names (DEC-0030,
             DEC-0862, DEC-0046: "los príncipes daedra"). A quote starts a
             sentence, so a quoted title or word keeps its capital ('el
             libro "Aedra y daedra"'). A name that holds the word passes
             when `KEPT_CLASS_NAMES` lists it ("Posada del Daedra
             Muerto"); a capitalized epithet or a poem's named thing takes
             a keep row.
  honorific  "Muthsera", "Serjo", "Kena" or "Sedura" with a capital where
             no sentence starts, alone or before a name, "Sera" so before
             a name, and "Ser" before a name or a %PC tag (DEC-0299, DEC-0378:
             titles of address are lower case; a bare "Sera" may be another
             word, and a lower-case "ser" is also the verb, so only the
             capital title is found). A line start, so a signature, keeps
             the capital.
  numbers    a numeral outside the tags written "1.000" or "1,000", five or
             more digits with no grouping, or four digits split by a space
             (DEC-0217: up to four digits bare, five or more in groups
             of three with a plain space).
  gold       a digit sum of "monedas de oro" or "piezas de oro": a sum of
             gold is "N de oro" (DEC-0060); a sum written in words
             is narrative and passes. The Spanish sum is not paired with
             the English one: good Spanish drops the unit ("otras 5000 de
             recompensa").
  lake-river  a place's generic word ("Lago", "Río", "Monte", "Isla" and
             the rest of `LAKE_RIVER`, or a plural) before a capitalized
             name where no sentence starts: the generic word before a name
             that stands alone is lower case ("el lago Andaram", "el monte
             Kand", DEC-0840). A name field, a topic id and a cell name are
             labels and are not read, nor a name after "de" ("Río de la
             Plata"). A generic that is part of the name passes when
             `KEPT_PLACES` lists it: a describing name ("Montaña Roja",
             "Río Avaro"), a province ("Isla Summerset"), a larger name
             ("la Compañía del Río Bjoulsae") or no place at all. Another
             such case takes a keep row.
  ah-question  "¿Ah," opening a question: the interjection stays outside
             the marks ("Ah, ¿sí?", DEC-0841).
  conjunction  "y" before an i sound or "o" before an o sound: the word goes
             by sound, "e hijos", "u hoja" (DEC-0384), across a quote mark
             too. A question's opening "¿Y" stays ("¿Y Inés?"), as do a
             diphthong ("y hielo") and a Roman numeral ("II y III").
  glued-ellipsis  an ellipsis with a letter on both sides ("Ah...hola"):
             Spanish puts a space after it.
  signed     "Firmado," before a line break: a Spanish signature line
             takes a colon ("Firmado:<BR>"), not the English comma of
             "Signed,". "Firmado, sellado y lacrado" runs on and passes.
  calque     a fixed English phrase copied word for word ("otra noche o
             dos", "manos equivocadas"): a row of the layer's
             `calque-lexicon` table, read along its ancestry, whose
             pattern matches the text with its link markers dropped and,
             where the row names an English pattern, whose English matches
             it ("por el día" only for "for the day"). A text with no
             English never meets a row that names one. The finding names
             the row's id. A new fixed calque is a row, not code
             (GUIDELINES "No calques").
  choice-infinitive  a dialogue Choice that opens with an infinitive
             ("Unirme al Templo", "No pagar", "(Mentir) ..."): it is what
             the player says or does ("Quiero unirme al Templo", "Pagas",
             DEC-0888, DEC-0894). The arrest, shackle and spell menus are
             labels (`MENU_LABELS`, DEC-0926). A sentence whose subject is
             an infinitive ("Liberar a una vampira es mala idea") is told
             by its English, which does not open with a bare verb
             (`NOT_AN_ORDER`).
  months     a month name in other capitals than the sMonth GameSettings
             ("Caída de la escarcha"), where the English of the field names
             a month, or is unknown (DEC-0143). The English decides
             because "lucero del alba" is also the weapon "morningstar".
  lord       a "Lord" or "Lady" the logs lower: after an article ("el Lord
             Brinne", DIGEST "Names": titles take no article), before a
             bare Great House name (the house rank "un lord Redoran"), or
             in a compound ("lord-mago", DEC-0046) where no sentence
             starts (DEC-0046, DEC-0317). The bynames of the
             proper-noun table ("el Lord Loco", "el Lord y el Mago") pass;
             a possessive keeps the title ("mi Lord Dagoth"). A lower-case
             "lord" is never a problem: house ranks and "mi lord Molag
             Bal" are lower case by rule.
  placeholders  the placeholder tokens ("%PCName", "%s", "%.0f") differ
             from the English of the field in kind or count, case aside
             (DEC-0086: a dropped placeholder is restored, never
             forced). Text with no English (l10n, whose ICU placeholders
             `just l10n` checks) is not compared. The engine reads a
             built-in name and prints any letters after it as text, so the
             English "%PCRaces" is %PCRace (`#token_parts`).
  glued      letters glued after a built-in placeholder ("%PCRaces"): the
             engine prints them as they stand, so a Spanish line that
             keeps the English plural shows "Elfo oscuros". Reword, or make
             the token a form of address (DEC-0398).
  markup     the book tags (<BR>, <P>, <DIV ...>, <FONT ...>, <IMG ...> and
             their closing tags) differ from the English of the field in
             count of a kind. Line breaks are not counted: books and
             GameSettings rewrap lines on purpose.
  name-form, name-s, placeholder-case, name-capital, series
             a known name spelled two ways, a saint's "s" lost to an
             English possessive, a placeholder in odd case, a record
             name in lower case and a Book series numbered unlike its
             English or its other volumes (`tools/checks/name_forms.py` defines
             them, TOOL-0500). They print apart, as `typography names: N
             problems`: core's count is ratcheted, a mod layer's fails.

A web address ("https://..." up to a space) is no prose: the rules that
read words, digits and punctuation (marks, dashes, the capitals, numbers,
gold, months, lord) skip it (`#unlinked`, TOOL-0772). Invisible characters
and quotes are still found in it, and the rules paired with the English
read the field whole.

Not rules: a capital after a comma (nearly every hit is a list or a
byname), and the sentence-case fixer as a gate (its proper-noun table
would lower real names).

The English pairing comes from the layer's aligned table (`just align`) and,
for script literals, from the English masters' scripts by literal index.
Deliberate cases (drunk speech, the Esperanto book, developer notes) are
rows of the layer's `typography-keep` file (rule, record, note); a row that
excuses nothing is stale and fails, as in every keep file (TOOL-0181).

Faction ranks in prose have no gate: one would need far more keep rows
than the errors it finds.

Usage: python3 -m tools.checks.typography [--layer ID]
"""
from __future__ import annotations

import argparse
import csv
import functools
import re
import sys
from collections import Counter
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tools.checks import name_forms, spell
from tools.links import topics
from tools.layout import tree
from tools.tree import cell_table, keeps, shared
from tools.tree.fold import engine_fold
from tools.tree.english import load as load_english
from tools.video import table as video_table
from tools.voice import unscripted

KEEP_COLUMNS: tuple[str, ...] = ('rule', 'record', 'note')
# The name rules (`tools/checks/name_forms.py`) are counted apart: core's
# count is ratcheted while its open findings wait for the owner.
NAME_RULES: tuple[str, ...] = ('name-form', 'name-s', 'placeholder-case', 'name-capital',
                               'series')
RULES: tuple[str, ...] = ('marks', 'spaces', 'invisible', 'quotes', 'single-quotes', 'dashes',
                          'signature',
                          'magicka', 'member', 'breed', 'daedra', 'honorific', 'lake-river',
                          'ah-question', 'conjunction', 'glued-ellipsis', 'signed', 'calque', 'choice-infinitive',
                          'numbers', 'gold', 'months', 'lord',
                          'placeholders', 'glued', 'markup', *NAME_RULES)


@dataclass(frozen=True)
class Text:
    """One string a player reads, with the English of the same field if known."""
    record: str         # Type:id
    field: str
    es: str
    en: str | None


@dataclass(frozen=True)
class Problem:
    rule: str
    record: str
    field: str
    snippet: str

    def line(self) -> str:
        return f'typography: {self.rule} {self.record} {self.field}: {self.snippet}'


# --- the rules ---------------------------------------------------------------

# A line-break tag with the line break that usually follows it, then any
# other line break, real or escaped as tes3conv writes script literals.
LINE_TAG = re.compile(r'<\s*(?:br|p)\b[^>]*>[ \t]*(?:\r?\n|\\r\\n|\\n)?', re.IGNORECASE)
LINE_BREAK = re.compile(r'\r?\n|\\r\\n|\\n')
# Either kind of break, for reading a text line by line (`signature_hyphens`).
LINE_ANY = re.compile(f'{LINE_TAG.pattern}|{LINE_BREAK.pattern}', re.IGNORECASE)
PARAGRAPH = re.compile(r'\n\s*\n')
TAG = re.compile(r'<[^>]*>')
# `%.0f` in a script literal and `%PCName` in dialogue: the period of a
# format is no sentence end.
PLACEHOLDER = re.compile(r'%[.\d]*\w+')
RUN = re.compile(r'([¿?¡!])\1+')
OPENS = {'¿': '?', '¡': '!'}
CLOSES = {'?': '¿', '!': '¡'}


def snippet(text: str, at: int, width: int = 30) -> str:
    out = text[max(0, at - width):at + width]
    return out.replace('\r', '').replace('\n', '⏎')


def plain(text: str) -> str:
    """The text as lines: one "\\n" per line break, tags and placeholders gone."""
    text = LINE_TAG.sub('\n', text)
    text = LINE_BREAK.sub('\n', text)
    text = TAG.sub('', text)
    return PLACEHOLDER.sub('X', text)


# A web address: the scheme up to a space, a quote, a tag, an escaped
# break or the end, less the punctuation that closes the sentence after it.
URL = re.compile(r'https?://[^\s<>"\'\\“”«»]*[^\s<>"\'\\“”«».,;:!?)\]]', re.IGNORECASE)


def unlinked(text: str) -> str:
    """The text with every web address blanked to letters, offsets kept: its
    digits, points, "?" and "--" are no prose (TOOL-0772)."""
    return URL.sub(lambda m: 'x' * len(m.group(0)), text)


def marks(text: str) -> list[tuple[str, str]]:
    """(what, snippet) for each unpaired inverted mark.

    A sentence ends at a period that is not part of an ellipsis and at a
    blank line; a single line break does not end one (verse, headings).
    """
    if '?' not in text and '!' not in text and '¿' not in text and '¡' not in text:
        return []
    found: list[tuple[str, str]] = []
    # Addresses are blanked while their tags still bound them.
    for paragraph in PARAGRAPH.split(plain(unlinked(text))):
        flat = RUN.sub(lambda m: m.group(1) + ' ' * (len(m.group(0)) - 1), paragraph)
        stack: list[tuple[str, int]] = []

        def close(mark: str, where: int) -> None:
            found.append((f'{mark} not closed', snippet(paragraph, where)))

        for at, char in enumerate(flat):
            if char in OPENS:
                if any(mark == char for mark, _ in stack):
                    where = next(i for mark, i in reversed(stack) if mark == char)
                    close(char, where)
                    stack = [(m, i) for m, i in stack if i != where]
                stack.append((char, at))
            elif char in CLOSES:
                opener = CLOSES[char]
                if any(mark == opener for mark, _ in stack):
                    where = next(i for mark, i in reversed(stack) if mark == opener)
                    stack = [(m, i) for m, i in stack if i != where]
                else:
                    found.append((f'{char} not opened', snippet(paragraph, at)))
            elif char == '.' and '.' not in (flat[at + 1:at + 2], flat[at - 1:at]):
                for mark, where in stack:
                    close(mark, where)
                stack = []
        for mark, where in stack:
            close(mark, where)
    return found


INNER_SPACES = re.compile(r'(?<=\S) {2,}(?=\S)')
WORD_SPACES = re.compile(r'(?<=[^\W_]) {2,}(?=\S)')


def spaces(es: str, en: str | None) -> list[int]:
    """Offsets of double spaces the English does not explain. `en` None
    means the English is unknown: only a run after a word counts."""
    if '  ' not in es:
        return []
    if en is not None and not INNER_SPACES.search(en):
        return [m.start() for m in INNER_SPACES.finditer(es)]
    if en is None or not WORD_SPACES.search(en):
        return [m.start() for m in WORD_SPACES.finditer(es)]
    return []


INVISIBLE = re.compile('[­ ​‌‍⁠﻿ ]')
QUOTES = re.compile('[“”„‟‘‚‛«»‹›]')
DASHES = re.compile(r'(?<!-)--(?!-)')
# A signature line with the English hyphen: "-K", "- Shenk", "-LD".
CAPITALIZED = r"[A-ZÁÉÍÓÚÑ][\w.']*"
SIGNATURE_LINE = re.compile(rf'\s*(-)(?!-)[ \t]?{CAPITALIZED}(?:[ \t]+{CAPITALIZED}){{0,3}}\s*')
# A quote's source after a spaced hyphen: '..." - Grugbob G.'.
QUOTE_SOURCE = re.compile(r'" (-)(?!-) ?[A-ZÁÉÍÓÚÑ]')
# What may stand before a word that starts a sentence: nothing, a sentence
# end, an opening mark, quote, raya or bracket, a colon, a tag or a break.
STARTS = re.compile(r'(?:^|[.?!¿¡:"\'(\[—>*]|\\n|\n)\s*$')
MAGICKA = re.compile(r'\bMagicka\b')
MEMBER = re.compile(r'\bNigromantes?\b')
# The Khajiit breeds are common nouns (DEC-0030): a breed word with a
# capital where no sentence starts, and the "-raht" half with a capital
# anywhere ("—Cathay-raht", never "Cathay-Raht").
BREEDS = r'(?:Cathay|Suthay|Ohmes|Dagi|Alfiq|Senche|Pahmar|Tojay)'
BREED = re.compile(rf'\b{BREEDS}(?:-[Rr]aht)?\b')
RAHT = re.compile(rf'(?i:\b{BREEDS}-)Raht\b')
# The class words of DEC-0030 and DEC-0862 and their adjectives; a name
# that holds one keeps its capital ("the Dead Daedra Inn").
CLASS_WORD = re.compile(r'\b(?:Daedras?|Aedras?|Da[eé]dric[oa]s?|A[eé]dric[oa]s?)\b')
KEPT_CLASS_NAMES: tuple[str, ...] = (
    r'Posada del Daedra Muerto',
)
KEPT_CLASS = re.compile(r'\b(?:' + '|'.join(KEPT_CLASS_NAMES) + r')\b')
# STARTS with no quote: a quote starts a sentence only where a start
# stands before it, so 'como "Alfiq"' is mid-sentence (`quoted_start`).
QUOTE_BEFORE = re.compile(r'["\']\s*$')
STARTS_UNQUOTED = re.compile(r'(?:^|[.?!¿¡:(\[—>*]|\\n|\n)\s*$')
# A single-quoted span: no apostrophe inside a word opens or closes it
# ("Ald'ruhn", "M'aiq"), though one may stand inside the span, and it
# stays on one line, outside the tags.
SINGLE_QUOTED = re.compile(r"(?<![\w'])'(?=\S)((?:[^'\r\n<>]|(?<=\w)'(?=\w))+?)(?<=\S)'(?!\w)")
# Below this many words a single-quoted span is a nickname ("'Diez-Lenguas'",
# DEC-0356) or a quoted word, not speech.
SINGLE_QUOTED_WORDS = 4
SINGLE_QUOTED_TYPES = frozenset({'Book', 'DialogueInfo'})
# A place's generic word before a name that stands alone (DEC-0840); a
# name after "de" is a larger name ("Río de la Plata").
LAKE_RIVER = re.compile(r'\b(?:Lagos?|Ríos?|Montes?|Montañas?|Islas?|Bahías?|Mar(?:es)?|Cabos?'
                        r'|Cuevas?|Bosques?|Valles?|Costas?|Pantanos?) (?=[A-ZÁÉÍÓÚÑ])')
# The names whose generic keeps its capital (DEC-0840). Most are
# describing names: the word after the generic describes and never stands
# alone, so the generic is part of the name ("Montaña Roja", "Mar
# Interior", "Islas Ascadian", the Telvanni isles named for their House).
# "Isla(s) Summerset" names the province, as against the island "la isla
# de Summerset". The rest are larger names ("Compañía de la Bahía
# Zafirbel") and no places at all: a man called "Monte Vhokken", the
# author "Mar Bekorithi", the monster "Montaña Horda".
KEPT_PLACE_NAMES: tuple[str, ...] = (
    r'Montañas? (?:Roja|Velothianas|Wrothgarianas|Claenianas|Cola de Dragón|Dientes de Dragón'
    r'|Horda)',
    r'Mar(?:es)? (?:Interior|Occidental|Bekorithi)',
    r'Islas? (?:Ascadian|Negra|Temblorosas|Benditas|Imperial|Padomaicas|Evanescente|Telvanni'
    r'|Summerset|Sumurset)',
    r'Costas? (?:Amarga|Estridente|Occidental|Dorada|Marítima)',
    r'Pantanos? (?:Negro|Salados)',
    r'Bosques? (?:Antiguo|Araña|Paternos|Ravennian)',
    r'Valles? Ascadian',
    r'Cabos? Quebrado',
    r'Montes? (?:Garganta|Audaz|Vhokken)',
    r'Río Avaro',
    r'Compañía del Río Bjoulsae',
    r'Compañía de la Bahía Zafirbel',
)
KEPT_PLACES = re.compile(r'\b(?:' + '|'.join(KEPT_PLACE_NAMES) + r')\b')
# Labels keep their capitals: a record's name, a topic id, a cell name.
LABEL_FIELDS = frozenset({'name', 'id'})
# An interjection opening a question stays outside its marks (DEC-0841).
AH_QUESTION = re.compile(r'¿[Aa]h,')
CONJUNCTION = re.compile(
    r"""(?<!¿)\b[Yy] ["'(]*[Hh]?[IiÍí](?![aeouáéóú])(?<![IVXLC](?=[IVXLC]*\b))"""
    r"""|\b[Oo] ["'(]*[Hh]?[OoÓó](?=\w)""")
GLUED_ELLIPSIS = re.compile(r'(?<=[^\W\d_])(?:\.\.\.|…)(?=[^\W\d_])')
# A word start, also after a script literal's escaped break ("\\nFirmado"),
# and a line break as a book or a script literal writes it (`LINE_TAG`,
# `LINE_BREAK`).
WORD_START = r'(?:\b|(?<=\\n))'
SIGNED = re.compile(WORD_START + r'Firmado,[ \t]*(?=<\s*(?:br|p)\b|\r?\n|\\r\\n|\\n)', re.IGNORECASE)
HONORIFIC = re.compile(r'\b(?:Muthsera|Serjo|Kena|Sedura)\b|\bSera\b(?= [A-ZÁÉÍÓÚÑ])|\bSer\b(?= [A-ZÁÉÍÓÚÑ%])')


@dataclass(frozen=True)
class Calque:
    """One row of a `calque-lexicon` table: a fixed English phrase copied
    word for word, and the English it is a calque of, if only of one."""
    id: str
    pattern: re.Pattern[str]
    english: re.Pattern[str] | None
    note: str


CALQUE_COLUMNS: tuple[str, ...] = ('id', 'pattern', 'english', 'note')


def read_calques(path: Path) -> list[Calque]:
    """A `calque-lexicon` file's rows; a bad header, regex or row fails
    with its line and id."""
    rows: list[Calque] = []
    header = False
    for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip() or line.startswith('#'):
            continue
        cells = line.split('\t')
        where = f'{path}:{number}'
        if not header:
            if tuple(cells) != CALQUE_COLUMNS:
                raise ValueError(f'{where}: the header must be {" ".join(CALQUE_COLUMNS)}')
            header = True
            continue
        if len(cells) != len(CALQUE_COLUMNS) or not cells[0] or not cells[1] or not cells[3]:
            raise ValueError(f'{where}: a row needs an id, a pattern, an English column '
                             '(may be empty) and a note')
        name, pattern, english, note = cells
        try:
            rows.append(Calque(name, re.compile(pattern),
                               re.compile(english) if english else None, note))
        except re.error as error:
            raise ValueError(f'{where}: row {name}: {error}') from error
    return rows


@functools.lru_cache(maxsize=None)
def _calques(files: tuple[tuple[Path, shared.Signature | None], ...]) -> tuple[Calque, ...]:
    rows = [row for path, _stamp in files for row in read_calques(path)]
    twice = sorted(name for name, n in Counter(row.id for row in rows).items() if n > 1)
    if twice:
        raise ValueError(f'calque-lexicon: an id names two rows: {", ".join(twice)}')
    return tuple(rows)


def calque_rows(layer: str | None = None) -> tuple[Calque, ...]:
    """The `calque-lexicon` rows along the layer's ancestry, parents first,
    read once per file version; a tree with no table has none."""
    layout = tree()
    paths = [layout.place(one.id, 'calque-lexicon') for one in layout.ancestry(layer)
             if layout.has(one.id, 'calque-lexicon')]
    return _calques(tuple((path, shared.signature(str(path))) for path in paths))


# A numeral standing alone (no letter, digit, point or comma touching it):
# thousands marked by a point or comma, five or more ungrouped digits, or
# four digits split by a space ("1 000", but not the grouped "1 000 000").
NUMBERS = re.compile(r'(?<![\w.,])(?:\d{1,3}(?:[.,]\d{3})+|\d{5,}|\d \d{3}(?! \d))(?![\w]|[.,]\d)')
GOLD = re.compile(r'(?<![\w.,])\d[\d ]*\s(?:monedas|piezas) de oro\b', re.IGNORECASE)


# The month names as the sMonth GameSettings write them (DEC-0143), and
# the English months that make a case variant a month and not a word.
MONTHS: tuple[str, ...] = (
    'Lucero del Alba', 'Aurora del Sol', 'Primera Semilla', 'Mano de la Lluvia',
    'Segunda Semilla', 'Año Medio', 'Apogeo del Sol', 'Última Semilla', 'Fuego del Hogar',
    'Caída de la Escarcha', 'Ocaso del Sol', 'Estrella Vespertina')
MONTH = re.compile(r'\b(?:' + '|'.join(re.escape(m) for m in MONTHS) + r')\b', re.IGNORECASE)
ENGLISH_MONTH = re.compile(r"\b(?:Morning Star|Sun's Dawn|First Seed|Rain's Hand|Second Seed|"
                           r"Mid ?Year|Sun's Height|Last Seed|Hearth ?[Ff]ire|Frost ?[Ff]all|"
                           r"Sun's Dusk|Evening Star)\b")
# Bynames of the proper-nouns table that put an article before "Lord",
# copied by hand: a new such row needs its pattern here.
LORD_BYNAMES = re.compile(r'\b(?:[Ee]l|al|del) Lord(?: Loco\b|,? y el Mago\b)')
LORD = re.compile(r'\b(?:el|la|los|las|al|del|un|una)\s+(?:nuev[oa]\s+)?(?:Lord|Lady)\b'
                  r'|\b(?:Lord|Lady)\s+(?:Hlaalu|Redoran|Telvanni|Indoril|Dres)\b(?!\s+[A-ZÁÉÍÓÚ])'
                  r'|\b(?:Lord|Lady)-[a-záéíóúñ]')


# The engine's tokens, shared with the batch apply (tools/edit/batch.py): a
# placeholder is "%" and a name or a printf format ("%PCName", "%s",
# "%.0f"); OpenMW matches the name without case (components/interpreter/
# defines.cpp, f4bec41), so tokens compare in lower case. The book tags are
# counted by kind, a tag's attributes aside.
TOKEN = re.compile(r'%[-+#0]*\d*(?:\.\d+)?[A-Za-z]+')
MARKUP: dict[str, re.Pattern[str]] = {
    '<BR>': re.compile(r'<BR\s*/?>', re.IGNORECASE),
    '<P>': re.compile(r'<P\b[^>]*>', re.IGNORECASE),
    '</P>': re.compile(r'</P\s*>', re.IGNORECASE),
    '<DIV>': re.compile(r'<DIV\b[^>]*>', re.IGNORECASE),
    '</DIV>': re.compile(r'</DIV\s*>', re.IGNORECASE),
    '<FONT>': re.compile(r'<FONT\b[^>]*>', re.IGNORECASE),
    '</FONT>': re.compile(r'</FONT\s*>', re.IGNORECASE),
    '<IMG>': re.compile(r'<IMG\b[^>]*>', re.IGNORECASE),
}


# The engine's built-in names, in the order it tries them: it takes the
# first one the text after "%" starts with, case aside, and prints the rest
# as plain text, so "%PCRaces" is %PCRace and a letter "s"
# (references/openmw f4bec41, components/interpreter/defines.cpp,
# sActionBindings, "pccrimelevel", sContextMethods). A name no built-in
# starts is a global variable or a printf format and is read whole.
ENGINE_NAMES: tuple[str, ...] = (
    'actionslideright', 'actionreadymagic', 'actionprevweapon', 'actionnextweapon',
    'actiontogglerun', 'actionslideleft', 'actionreadyitem', 'actionprevspell',
    'actionnextspell', 'actionrestmenu', 'actionmenumode', 'actionactivate',
    'actionjournal', 'actionforward', 'actioncrouch', 'actionjump', 'actionback',
    'actionuse', 'actionrun', 'pccrimelevel', 'nextpcrank', 'pcnextrank', 'faction',
    'pcclass', 'pcname', 'pcrace', 'pcrank', 'class', 'cell', 'race', 'rank', 'name')


def token_parts(token: str) -> tuple[str, str]:
    """A placeholder token as the engine reads it: (the token, lower case,
    the letters glued after it). "%PCRaces" -> ("%pcrace", "s")."""
    body = token[1:].lower()
    for name in ENGINE_NAMES:
        if body.startswith(name):
            return '%' + name, token[1 + len(name):]
    return token.lower(), ''


def placeholders(text: str) -> Counter[str]:
    """The text's placeholder tokens as the engine reads them, lower case,
    with their counts; letters glued after a built-in name are no part of it."""
    return Counter(token_parts(token)[0] for token in TOKEN.findall(text))


def glued(text: str) -> list[tuple[int, str]]:
    """(offset, token) of each built-in placeholder with letters glued after
    it ("%PCRaces"): the engine prints them as they stand, so a Spanish
    plural or ending glued there is wrong ("Elfo oscuros")."""
    return [(m.start(), m.group(0)) for m in TOKEN.finditer(text)
            if token_parts(m.group(0))[1]]


def markup(text: str, patterns: dict[str, re.Pattern[str]] = MARKUP) -> dict[str, int]:
    """How many tags of each kind the text holds."""
    return {kind: len(rx.findall(text)) for kind, rx in patterns.items()}


def untagged(text: str) -> str:
    """The text with every tag blanked, offsets kept (colour codes are no numbers)."""
    return TAG.sub(lambda m: ' ' * len(m.group(0)), text)


def sentence_start(text: str, at: int) -> bool:
    return STARTS.search(text[:at]) is not None


def mid_sentence(rx: re.Pattern[str], text: str) -> list[int]:
    return [m.start() for m in rx.finditer(text) if not sentence_start(text, m.start())]


def lake_river(text: str) -> list[int]:
    """Where a place's generic word takes a capital it should not: before
    a name that stands alone, where no sentence starts, outside a kept
    name (`KEPT_PLACES`)."""
    return mid_sentence(LAKE_RIVER, KEPT_PLACES.sub(lambda m: ' ' * len(m.group(0)), text))


def class_words(text: str) -> list[int]:
    """Where a daedra or aedra class word takes a capital it should not
    (`CLASS_WORD`), outside a kept name (`KEPT_CLASS`)."""
    return mid_sentence(CLASS_WORD, KEPT_CLASS.sub(lambda m: ' ' * len(m.group(0)), text))


def quoted_start(text: str, at: int) -> bool:
    """A sentence starts at `at`, reading a quote before it as part of
    whatever stands before the quote."""
    before = text[:at]
    while (found := QUOTE_BEFORE.search(before)) is not None:
        before = before[:found.start()]
    return STARTS_UNQUOTED.search(before) is not None


def single_quoted(text: Text) -> list[int]:
    """Where speech or a long quote takes single quotes in a Book or a
    line's text: books take the raya and lines straight double quotes
    (DEC-0049, DEC-0144). A script literal's field is `text:script[N]`,
    whose titles take single quotes, so it is never read; nor a span
    inside an open double quote, where single quotes nest."""
    if text.field != 'text' or text.record.split(':', 1)[0] not in SINGLE_QUOTED_TYPES:
        return []
    return [m.start() for m in SINGLE_QUOTED.finditer(text.es)
            if len(m.group(1).split()) >= SINGLE_QUOTED_WORDS
            and text.es.count('"', 0, m.start()) % 2 == 0]


def signature_hyphens(text: str) -> list[int]:
    """Where a signature or a quote's source takes the English hyphen
    (`SIGNATURE_LINE`, `QUOTE_SOURCE`); Spanish signs "—Name"
    (DEC-0313(4)). A signature line next to another line that starts with
    "-" is a list item."""
    if '-' not in text:
        return []
    lines: list[tuple[int, str]] = []
    start = 0
    for m in [*LINE_ANY.finditer(text), None]:
        end = len(text) if m is None else m.start()
        bare = untagged(text[start:end])
        if bare.strip():
            lines.append((start, bare))
        if m is not None:
            start = m.end()
    found: list[int] = []
    for i, (at, line) in enumerate(lines):
        signed = SIGNATURE_LINE.fullmatch(line)
        if signed is None:
            continue
        neighbours = [lines[j][1] for j in (i - 1, i + 1) if 0 <= j < len(lines)]
        if not any(n.lstrip().startswith('-') for n in neighbours):
            found.append(at + signed.start(1))
    for m in QUOTE_SOURCE.finditer(text):
        if text.count('"', 0, m.start() + 1) % 2 == 0:
            found.append(m.start(1))
    return sorted(found)


def breeds(text: str) -> list[int]:
    """Where a Khajiit breed word takes a capital it should not (`BREED`, `RAHT`)."""
    found = {m.start() for m in BREED.finditer(text) if not quoted_start(text, m.start())}
    for m in RAHT.finditer(text):
        if not any(m.start() <= at < m.end() for at in found):
            found.add(m.start())
    return sorted(found)


# A Choice that opens with an infinitive, a pronoun joined or not; no
# infinitive ends in "-ier" or "-uer" ("Advierte", "Suerte"), and a question
# ("¿Compartir cama?") echoes.
CHOICE_INFINITIVE = re.compile(
    r'(?!¿)\W*(?:No )?([^\W\d_]*(?:[ai]r|(?<![iu])er|ír)(?:l[aeo]s?|se|te|me|nos)?)(?=\W|$)', re.IGNORECASE)
# The menus that stay labels (DEC-0926).
MENU_LABELS = re.compile(
    r'(?:Resistirse al arresto|Pagar (?:el oro|la multa|la indemnización)|Ir a la cárcel'
    r'|Entregar el Armisticio e ir a la cárcel|Presentar los mandatos|Rendirse|Pelear'
    r'|Abrir(?:le)? las? esposas?(?: .+)?|Liberarla con la llave de esclavos'
    r'|Poner en libertad a .+|Restaurar .+, por favor'
    # "[Dialogar]" names the skill the player uses; the names answer who.
    r'|\[Dialogar\].*|(?:Afer|Holmar|Variner)\b.*)\.?')
# Openings of an English sentence that is no bare order: "Freeing her is",
# "It is", a name or a question.
NOT_AN_ORDER = re.compile(r"\W*(?:\w+ing|It|It's|The|To)\b|.*\?$")


def infinitive_choice(text: Text) -> bool:
    """Whether a Choice of a line's result script opens with an infinitive
    that no kept menu holds."""
    if not (text.record.startswith('DialogueInfo:') and text.field.startswith('script_text')):
        return False
    opening = CHOICE_INFINITIVE.match(text.es)
    return (opening is not None
            # A name reads the same in both ("Nerevar sigue fuerte").
            and not (text.en or '').lstrip('[¡').startswith(opening.group(1))
            and MENU_LABELS.fullmatch(text.es) is None
            and not (text.en and NOT_AN_ORDER.match(text.en)))


def problems_of(text: Text, lexicon: Sequence[Calque] | None = None) -> list[Problem]:
    """The text's problems; the `calque` rule reads `lexicon`, by default
    the root layer's table (`calque_rows`)."""
    found: list[Problem] = []

    def add(rule: str, at: int, note: str = '') -> None:
        found.append(Problem(rule, text.record, text.field,
                             (note + ' ' if note else '') + repr(snippet(text.es, at))))

    for what, shown in marks(text.es):
        found.append(Problem('marks', text.record, text.field, f'{what} {shown!r}'))
    for at in spaces(text.es, text.en):
        add('spaces', at)
    for m in INVISIBLE.finditer(text.es):
        add('invisible', m.start(), f'U+{ord(m.group(0)):04X}')
    for m in QUOTES.finditer(text.es):
        add('quotes', m.start(), m.group(0))
    for at in single_quoted(text):
        add('single-quotes', at)
    prose = unlinked(text.es)
    for m in DASHES.finditer(prose):
        add('dashes', m.start())
    for at in signature_hyphens(prose):
        add('signature', at)
    for at in mid_sentence(MAGICKA, prose):
        add('magicka', at)
    for at in mid_sentence(MEMBER, prose):
        add('member', at)
    for at in breeds(prose):
        add('breed', at)
    for at in class_words(prose):
        add('daedra', at)
    for at in mid_sentence(HONORIFIC, prose):
        add('honorific', at)
    if text.field not in LABEL_FIELDS and not text.record.startswith('Cell:'):
        for at in lake_river(prose):
            add('lake-river', at)
    for m in AH_QUESTION.finditer(prose):
        add('ah-question', m.start())
    for m in GLUED_ELLIPSIS.finditer(prose):
        add('glued-ellipsis', m.start())
    for m in SIGNED.finditer(prose):
        add('signed', m.start())
    bare_links = prose.replace('@', '').replace('#', '')
    for m in CONJUNCTION.finditer(bare_links):
        found.append(Problem('conjunction', text.record, text.field,
                             repr(snippet(bare_links, m.start()))))
    for row in calque_rows() if lexicon is None else lexicon:
        if row.english is not None and (not text.en or row.english.search(text.en) is None):
            continue
        for m in row.pattern.finditer(bare_links):
            found.append(Problem('calque', text.record, text.field,
                                 f'{row.id} {snippet(bare_links, m.start())!r}'))
    if infinitive_choice(text):
        add('choice-infinitive', 0)
    bare = untagged(prose)
    for m in NUMBERS.finditer(bare):
        add('numbers', m.start())
    for m in GOLD.finditer(bare):
        add('gold', m.start())
    if text.en is None or ENGLISH_MONTH.search(text.en):
        for m in MONTH.finditer(bare):
            if m.group(0) not in MONTHS:
                add('months', m.start())
    lords = LORD_BYNAMES.sub(lambda m: ' ' * len(m.group(0)), bare)
    for at in mid_sentence(LORD, lords):
        add('lord', at)
    for at, token in glued(text.es):
        add('glued', at, token)
    if text.en and ('%' in text.en or '%' in text.es):
        old, new = placeholders(text.en), placeholders(text.es)
        if old != new:
            lost = ' '.join(sorted((old - new).elements()))
            added = ' '.join(sorted((new - old).elements()))
            found.append(Problem('placeholders', text.record, text.field,
                                 (f'lost {lost}' if lost else '')
                                 + ('; ' if lost and added else '')
                                 + (f'added {added}' if added else '')))
    if text.en and ('<' in text.en or '<' in text.es):
        en_tags, es_tags = markup(text.en), markup(text.es)
        changed = [f'{kind} {en_tags[kind]}->{es_tags[kind]}' for kind in MARKUP
                   if en_tags[kind] != es_tags[kind]]
        if changed:
            found.append(Problem('markup', text.record, text.field, ', '.join(changed)))
    return found


# --- reading the layer -------------------------------------------------------

def unescape(value: str) -> str:
    """Undo tools/tree/align.py#esc."""
    return re.sub(r'\\(.)', lambda m: {'t': '\t', 'r': '\r', 'n': '\n'}.get(m.group(1), m.group(1)),
                  value)


def english_fields(aligned: Path) -> dict[tuple[str, str, str, str], str]:
    """(type, id, field, topic) -> English text, from the aligned table.

    A DialogueInfo id can recur under another topic (DEC-0045), so a line
    is keyed by its Spanish topic too, the table's `topic` column; the key
    with an empty topic is the fallback for a table without one."""
    out: dict[tuple[str, str, str, str], str] = {}
    if not aligned.is_file():
        return out
    csv.field_size_limit(sys.maxsize)
    with aligned.open(encoding='utf-8', newline='') as stream:
        for row in csv.DictReader(stream, delimiter='\t', quoting=csv.QUOTE_NONE):
            if row.get('en'):
                key = (row['type'], engine_fold(row['id']), row['field'])
                # A line's English is what its recording says (tools/tree/said.py).
                en = unescape(row.get('said') or row['en'])
                out[(*key, engine_fold(row.get('topic') or ''))] = en
                out.setdefault((*key, ''), en)
    return out


def english_literals(masters: list[Path]) -> dict[tuple[str, str, str], list[str]]:
    """(type, id, English topic) -> the player-visible literals of an English
    script; a Script, and the fallback of a DialogueInfo, has the topic ""."""
    out: dict[tuple[str, str, str], list[str]] = {}
    for path in masters:
        if not path.is_file():
            continue
        topic = ''
        for rec in load_english(path):
            kind = rec.get('type')
            if kind == 'Dialogue':
                topic = engine_fold(str(rec.get('id', '')))
            field = 'text' if kind == 'Script' else 'script_text' if kind == 'DialogueInfo' else ''
            if field and isinstance(rec.get(field), str):
                found = spell.script_literals(rec[field])
                rid = engine_fold(str(rec['id']))
                if kind == 'DialogueInfo':
                    out[(kind, rid, topic)] = found
                out.setdefault((kind, rid, ''), found)
    return out


def english_topics(registry: Path) -> dict[str, str]:
    """Spanish topic id -> English topic id, lower case, from the layer's
    topics.tsv; a topic it does not name kept its English id."""
    out: dict[str, str] = {}
    if registry.is_file():
        for row in topics.read_registry(registry).rows:
            if row.topic_en and row.topic_es:
                out[engine_fold(row.topic_es)] = engine_fold(row.topic_en)
    return out


def json_records(path: Path) -> list[dict[str, Any]]:
    data = shared.parsed(path)  # the loader's parse in a forked check
    return [r for r in (data if isinstance(data, list) else [data]) if isinstance(r, dict)]


def mod_texts(layer: str) -> Iterator[Text]:
    """A mod layer's own Spanish: its cell-names rows and its store's owned
    strings (tools/mods/store.py), each string with the English of its
    source string from the build's strings report; a string taken from core
    is checked there."""
    from tools.mods import store
    layout = tree()
    # The layer's own Spanish cell names, which its `.cel` shows (TOOL-0635);
    # no aligned pair holds their English.
    for record, name in cell_table.texts(layer):
        yield Text(record, 'name', name, None)
    # A string reads as the game draws it, as core's lines read
    # (tools/checks/spell.py#record_texts); a script literal or a book
    # draws its marks.
    found = store.read(layout, layer)
    shown = store.Shown(layout, layer, found)
    own = store.own_texts(layout, layer, found)
    for item, english in store.own_english(layout, layer, own):
        yield Text(item.location, item.field, shown(item), english)


def texts(layer: str, with_english: bool = True) -> Iterator[Text]:
    """The layer's texts; without English (`en` None) they skip reading
    the aligned table and the English scripts."""
    layout = tree()
    if layout.layer(layer).mod is not None:
        yield from mod_texts(layer)
        return
    english = english_fields(layout.aligned(layer)) if with_english else {}
    literals = (english_literals([layout.english(m) for m in layout.masters(layer)])
                if with_english else {})
    to_english = english_topics(layout.place(layer, 'topics')) if with_english else {}
    files: list[Path] = []
    for directory in layout.plugin_dirs(layer):
        files += sorted(directory.rglob('*.json'))
    if layout.has(layer, 'ini-source'):
        files.append(layout.path(layer, 'ini-source'))
    for path in files:
        topic = ''
        for rec in json_records(path):
            kind = str(rec.get('type'))
            if kind == 'Dialogue':
                topic = engine_fold(str(rec.get('id', '')))
            record = spell.location(rec)
            rid = engine_fold(record.split(':', 1)[1])
            here = topic if kind == 'DialogueInfo' else ''
            index: dict[str, int] = {}
            for field, value in spell.record_texts(rec):
                if not isinstance(value, str):
                    continue
                en: str | None
                if field.endswith(':script'):
                    number = index[field] = index.get(field, -1) + 1
                    found = literals.get((kind, rid, to_english.get(here, here)),
                                         literals.get((kind, rid, '')))
                    en = found[number] if found is not None and number < len(found) else None
                    field = f'{field}[{number}]'
                else:
                    en = english.get((kind, rid, field, here),
                                     english.get((kind, rid, field, '')))
                yield Text(record, field, value, en)
    # The Spanish cell names come from the cell-names table, not from Cell
    # records (tools/tree/cell_table.py#texts, plan/261112-1915/D3); the
    # aligned table pairs no cell name, so none has its English here.
    for record, name in cell_table.texts(layer):
        yield Text(record, 'name', name, None)
    if layout.has(layer, 'l10n'):
        root = layout.path(layer, 'l10n')
        # The Spanish alone: a mod layer's own context holds its English
        # beside it (tools/mods/catalogs.py#own).
        for path in sorted(p for p in root.glob('*/es.yaml') if p.is_file()):
            context = path.parent.name
            for line in path.read_text(encoding='utf-8').splitlines():
                found_key = re.match(r'^([A-Za-z0-9_]+):\s*(.*)$', line)
                if found_key and not line.lstrip().startswith('#'):
                    value = found_key.group(2).strip()
                    if len(value) >= 2 and value[0] == value[-1] and value[0] in '"\'':
                        value = value[1:-1]
                    # No English at hand, but no UI string spaces its
                    # sentences twice: pair it with English that has none.
                    yield Text(f'l10n:{context}/{found_key.group(1)}', 'value', value, '')
    for row in unscripted.read(layout.place(layer, 'voice-unscripted')):
        yield Text(f'Unscripted:{row.path}', 'spanish', row.spanish,
                   row.english if with_english else None)
    for line in video_table.read_lines(layout.place(layer, 'video')):
        yield Text(f'Video:{line.stem}/{line.line}', 'spanish', line.spanish,
                   line.english if with_english else None)


def name_problems(layer: str, own: list[Text]) -> list[Problem]:
    """The name rules (`name_forms.problems`): a mod layer's own strings
    against every ancestor's texts and its own, a mod parent's and its own
    parent's alike (plan/261126-1044/D2)."""
    layout = tree()
    item = layout.layer(layer)
    corpus = [name_forms.Text(t.record, t.field, t.es, t.en or '') for t in own]
    ancestors = [a.id for a in layout.ancestry(item.id)[:-1]] if item.mod is not None else []
    skip: set[str] = set()
    for one in (item.id, *ancestors):
        if layout.has(one, 'spell-nofix'):
            skip |= spell.parse_skip(layout.path(one, 'spell-nofix').read_text(encoding='utf-8'))
    for one in ancestors:
        corpus += [name_forms.Text(t.record, t.field, t.es, own=False)
                   for t in texts(one, with_english=False)]
    return [Problem(found.rule, found.record, found.field, found.snippet)
            for found in name_forms.problems(corpus, skip)]


def keep_rows(layer: str) -> keeps.Keeps:
    """The layer's own `typography-keep` rows; a mod layer's batch apply
    reads them too (tools/mods/batch.py#typography_problems)."""
    return keeps.read(str(tree().place(layer, 'typography-keep')), KEEP_COLUMNS,
                      choices={'rule': RULES})


def unkept(found: list[Problem], kept: keeps.Keeps,
           used: set[keeps.Key] | None = None) -> list[Problem]:
    """The problems no keep row excuses; the rows that excuse one go into
    `used`. One row excuses every finding of its rule in its record."""
    left: list[Problem] = []
    for problem in found:
        key = kept.match(kept.key(problem.rule, problem.record))
        if key is None:
            left.append(problem)
        elif used is not None:
            used.add(key)
    return left


def check(layer: str) -> tuple[list[Problem], list[keeps.Row], int]:
    """(problems left, stale keep rows, kept rows)."""
    kept = keep_rows(layer)
    used: set[keeps.Key] = set()
    own = list(texts(layer))
    lexicon = calque_rows(layer)
    found = [problem for text in own for problem in problems_of(text, lexicon)]
    left = unkept(found + name_problems(layer, own), kept, used)
    return left, kept.stale(used), len(kept)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--layer', default='', help='the layer (default: the root layer)')
    args = parser.parse_args(argv)
    layer = tree().layer(args.layer)
    left, stale, kept = check(layer.id)
    for problem in left:
        print(problem.line())
    for row in stale:
        print(row.stale_line('typography'))
    names = sum(problem.rule in NAME_RULES for problem in left)
    print(f'typography: {len(left) - names} problems, {keeps.summary(len(stale), kept)}')
    # Core's count is held by the ratchet (tools/checks/runner.py#metrics);
    # a mod layer has none, so its name problems fail here.
    print(f'typography names: {names} problems')
    failed = len(left) > names or bool(stale) or (names > 0 and layer.mod is not None)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
