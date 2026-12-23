"""Copies of one English line that a mod layer's batches word apart.

A batch run gives each chunk to its own writer and verifier, who see only
that chunk (docs/DEVELOPMENT.md#a-batch-run). One English line said by one
speaker in several quests, a button shown in several scripts, a quest title
two journals share, then gets a Spanish text per chunk. The `twins` check
finds them, but only after `just run finish --apply` has written them, and
a reviewer had to find them by hand before (TOOL-0733).

`Copies` holds the layer's strings as the batches would leave them: each
string's current Spanish (tools/mods/generate.py#Resolved), with the
`es_new` of every pending item over it. `batch apply-each` hands it every
file of the call, so a dry run of a whole run (`just run finish`) holds
each chunk against all the others and against the layer's own records; a
lone `batch apply` holds its file against the layer. `problems` gives the
groups that hold one of a file's items and whose copies differ.

The groups are the `twins` check's (tools/checks/twin_drift.py), built
from the same rules and excused by the same `twins-keep` rows and
`twins-sex-words` list, the layer's and its ancestors': a speaker's
lines by speaker id, the lines with no speaker id by Spanish topic, a
female twin apart from its male line, a script literal by its English
alone, gender agreement and a speaker-sex split's word pairs aside. A
group of journal entries or quest names is one English text, whatever
the journal, or one sentence two entries of a journal share after the same
sentence (`twin_drift.journal_groups`), and so is a group of book
texts, whatever the book (`twin_drift.book_groups`, TOOL-0758). Only the layer's own strings are
compared here; a copy of a parent's line is the `twins` check's to judge
after the apply.

Two kinds only this gate makes, both by character, not speaker id
(TOOL-0735): `character`, one English line said under several speaker ids
of one character (`characters`), or lines whose English differs only in
format (TOOL-0739), and `sentence`, one English sentence one
character says inside lines whose English differs, a button of the line
counting as the speaker's (`sentence_pairs` says which lines pair their
sentences safely). Different characters may word one line apart: each
voice is its own. A literal that quotes someone ("Simine says, '...'",
`quote_body`) is not its speaker's: each quoted sentence must read as one
of the characters who say it (`sentence_groups`, TOOL-0736).
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from tools.checks import twin_drift
from tools.layout import Tree
from tools.mods import store as mod_store
from tools.tree import align, keeps, markers
from tools.tree.aligned import AlignedRow
from tools.tree.fold import engine_fold

# What tells a string apart, as tools/mods/batch.py#Loaded.current keys it:
# (the emitted key, engine_fold; the field; the mod's English).
Key = tuple[str, str, str]
LITERAL = mod_store.LITERAL


def key_of(item: Mapping[str, Any]) -> Key | None:
    """The `Key` of a batch item, from its `meta` as apply finds it; None
    for an item that names no string (a `names` or `cells` item)."""
    meta = item.get('meta')
    if not isinstance(meta, dict) or not meta.get('key'):
        return None
    return (engine_fold(str(meta['key'])), str(item.get('field') or ''),
            str(meta.get('english') or ''))


@dataclass(frozen=True)
class Pending:
    """An item's proposed text and the file it comes from."""
    es: str
    path: str


def pending_of(files: Iterable[tuple[str, Sequence[Any]]]) -> dict[Key, Pending]:
    """The proposed texts of the files' items, a later file's winning."""
    out: dict[Key, Pending] = {}
    for path, items in files:
        for item in items:
            if not isinstance(item, dict) or not isinstance(item.get('es_new'), str):
                continue
            key = key_of(item)
            if key is not None:
                out[key] = Pending(item['es_new'], path)
    return out


# A sentence ends in a run of . ! or ?, with any closing quote or bracket,
# then space. It breaks there only before what opens a sentence: a
# capital, a digit or a %placeholder, and in Spanish an opening ¿ or ¡ or
# a @marker#. An ellipsis never breaks: "Wait... you met him?" is one
# sentence in English, while its Spanish opens a question after the dots.
_END = r'([.!?…]+)["”»\')\]]*\s+'
EN_BREAK = re.compile(_END + r'(?=["“\'(]?[A-Z0-9%])')
ES_BREAK = re.compile(_END + r'(?=["“«\'(]?[¿¡A-ZÁÉÍÓÚÑÜ0-9%@])')
CLOSERS = '"”»\')] '


def sentences(text: str, breaks: re.Pattern[str]) -> list[str]:
    """`text`, its spaces collapsed, cut at each of `breaks` but an
    ellipsis."""
    text = ' '.join(text.split())
    out: list[str] = []
    start = 0
    for found in breaks.finditer(text):
        if '..' in found.group(1) or '…' in found.group(1):
            continue
        out.append(text[start:found.end()].strip())
        start = found.end()
    out.append(text[start:].strip())
    return [s for s in out if s]


def closing(sentence: str) -> str:
    """How a sentence closes: '?', '!' or '.' (a stop, an ellipsis or no
    mark at all)."""
    last = sentence.rstrip(CLOSERS)[-1:]
    return last if last in '?!' else '.'


def sentence_pairs(en: str, es: str) -> list[tuple[str, str]] | None:
    """Each English sentence of a line with the Spanish one in its place,
    or None when position cannot pair them: the two sides split into
    different counts, or a pair closes apart (a question against a
    statement), the sign that a writer merged one sentence and split
    another. The gate then leaves the line out rather than guess."""
    english, spanish = sentences(en, EN_BREAK), sentences(es, ES_BREAK)
    if len(english) != len(spanish) or any(closing(a) != closing(b)
                                           for a, b in zip(english, spanish)):
        return None
    return list(zip(english, spanish))


# A name borne by more actor records than this is a role ("Guard",
# "Guard Captain"), not one character, so each of its ids stays apart. TR's
# largest cast of one person is four records, a base and its quest stages
# (Antio Florane); its smallest role over that is five (TOOL-0739). A role
# at or under it groups too: its records share the name the player sees.
SHARED_NAME = 4


def characters(actors: Iterable[Mapping[str, Any]]) -> dict[str, str]:
    """Each NPC's or creature's id (engine_fold) -> its character: the
    folded name, when at most `SHARED_NAME` records bear it, for a
    character the mod spreads over several ids (one per quest stage or
    place); else its own id. A later record of an id wins, as in the
    game."""
    names: dict[str, str] = {}
    for rec in actors:
        if rec.get('type') in ('Npc', 'Creature'):
            names[engine_fold(str(rec.get('id') or ''))] = engine_fold(
                str(rec.get('name') or '').strip())
    bearers = Counter(names.values())
    return {rid: name if name and bearers[name] <= SHARED_NAME else rid
            for rid, name in names.items()}


# What a line with no speaker id is filtered on, as `voice_of` prints it.
SPEAKER_FIELDS = ('speaker_race', 'speaker_class', 'speaker_faction', 'speaker_cell',
                  'player_faction')
DATA_FIELDS = ('speaker_rank', 'speaker_sex', 'player_rank', 'disposition')
COMPARISONS = {'Equal': '=', 'NotEqual': '!=', 'Greater': '>', 'GreaterEqual': '>=',
               'Less': '<', 'LessEqual': '<='}
# A data field at this value filters nothing.
UNSET: dict[str, object] = {'speaker_rank': -1, 'speaker_sex': 'Any', 'player_rank': -1,
                            'disposition': 0}


def voice_of(rec: Mapping[str, Any]) -> str:
    """The voice of a line with no speaker id: its filters as one text,
    slots and case aside, or '' when no filter picks who says it (a race,
    class, faction or cell, or a Local variable, which names the speakers'
    script). Lines of one voice are said by the same NPCs under the same
    conditions, so identical English reads one way across topics, as the
    twins rule has it within one (TOOL-0741)."""
    parts: list[str] = []
    picks = False
    for name in SPEAKER_FIELDS:
        value = engine_fold(str(rec.get(name) or '').strip())
        if value:
            parts.append(f'{name.removeprefix("speaker_")} {value}')
            picks = picks or name.startswith('speaker_')
    data = rec.get('data') or {}
    for name in DATA_FIELDS:
        value = data.get(name, UNSET[name])
        if value is not None and value != UNSET[name]:
            parts.append(f'{name.removeprefix("speaker_")} {engine_fold(str(value))}')
    for found in rec.get('filters') or ():
        kind = str(found.get('filter_type') or '')
        picks = picks or kind == 'Local'
        value = found.get('value')
        value = value.get('data') if isinstance(value, dict) else value
        comparison = str(found.get('comparison') or '')
        parts.append(engine_fold(' '.join(str(p) for p in (
            kind, found.get('id') or found.get('function') or '',
            COMPARISONS.get(comparison, comparison), value) if p != '')))
    return '; '.join(sorted(parts)) if picks else ''


@dataclass(frozen=True)
class Copy:
    """One group whose copies differ: its kind (a twins-keep kind), who
    says it, its English, and each Spanish wording, as the player sees it,
    with its members' records (`Type:id`, or a DialogueInfo's bare id), the
    files they come from ('' for a record already in the layer) and each
    member's text as stored, markers and all, by (member, wording): one
    record holds several literals."""
    kind: str
    who: str
    en: str
    variants: dict[str, list[str]]
    files: dict[str, str]
    texts: dict[tuple[str, str], str]

    def message(self) -> str:
        shown = ' || '.join(self.wording(es, ids) for es, ids in sorted(self.variants.items()))
        return (f'copies: {self.kind} {self.who}: "{self.en}" reads '
                f'{len(self.variants)} ways: {shown}; give every copy one text, or accept '
                f'the group with a twins-keep row (kind {self.kind}, who {self.who}; '
                f'TOOL-0733, TOOL-0735)')

    def wording(self, es: str, ids: list[str]) -> str:
        """One wording as its members store it: a fixer copies the text
        shown, so it keeps every @form# marker; members that store the
        wording apart (a marker in one) show each stored text."""
        stored: dict[str, list[str]] = {}
        for member in ids:
            stored.setdefault(self.texts.get((member, es), es), []).append(member)
        return ' | '.join(f'"{text}" ({", ".join(self.where(i) for i in members)})'
                          for text, members in stored.items())

    def where(self, member: str) -> str:
        path = self.files.get(member, '')
        return f'{member} in {path}' if path else f'{member} in the layer'


# A sentence shorter than this many English words ("Oh.", "Fine.",
# "Let's go.") answers what comes before it, and its Spanish follows
# that context ("Ah." or "Vaya.", one listener or several), so it is no
# sentence group; a whole line that short is still a line group.
SENTENCE_WORDS = 3


@dataclass(frozen=True)
class Said:
    """A line or a button for the sentence groups: its member name, who
    says it (a character, a female twin's marked), its English and stored
    Spanish, whether it is a button, and whether it plays only in a Voice
    topic."""
    member: str
    who: str
    en: str
    es: str
    button: bool
    voice: bool


@dataclass(frozen=True)
class Quote:
    """A literal that quotes someone, its attribution cut off both sides
    (`quote_body`): its member name, whether it is a female twin's, and the
    quoted English and Spanish."""
    member: str
    twin: bool
    en: str
    es: str


# "Alvu says, '...'", "Verendes then turns to you: '...'", "Alvu dice:
# '...'": a short attribution with no sentence end, a comma or colon, and
# a quote that runs to the end of the text.
_QUOTE = re.compile(r'''([^'"“«.!?]{1,60}?)[,:]\s*(['"“«])(.+)''', re.DOTALL)
_CLOSES = {"'": "'", '"': '"', '“': '”', '«': '»'}


def placed_sexes(placed: Iterable[Mapping[str, Any]]) -> dict[str, str]:
    """Line id (engine_fold) -> the speaker sex, lower case, of each line the
    build places with one."""
    out: dict[str, str] = {}
    for rec in placed:
        said = str((rec.get('data') or {}).get('speaker_sex') or 'Any') \
            if rec.get('type') == 'DialogueInfo' else 'Any'
        if said != 'Any':
            out[engine_fold(str(rec.get('id')))] = said.lower()
    return out


def quote_body(text: str) -> str | None:
    """The quoted words of a literal shaped as an attributed quote, or None
    for any other literal (a button, a narration)."""
    found = _QUOTE.fullmatch(text.strip())
    if found is None:
        return None
    body = found.group(3).rstrip()
    close = _CLOSES[found.group(2)]
    return body[:-len(close)].strip() if body.endswith(close) else None


def sentence_groups(said: Iterable[Said], quotes: Iterable[Quote], sex_copies: set[str],
                    faction: dict[str, str], sex: dict[str, str],
                    words: twin_drift.SexWords
                    ) -> tuple[list[twin_drift.Group], dict[tuple[str, str, str, str], str]]:
    """The drifting groups of one character's English sentence, and each
    member's stored Spanish sentence by (who, English, member, wording). A
    group whose lines all say one English line whole is left to the line
    groups, which already hold it.

    A quote does not say who it quotes reliably (a first name, a role), so
    each quoted sentence joins the group of every character who says it,
    unless it reads as one of them already: two characters may word one
    sentence apart, and a quote cannot match both.

    The English alone finds the shared sentences first, so only the lines
    that hold one have their Spanish split: most sentences are said once."""
    lines = [(line, sentences(line.en, EN_BREAK)) for line in said]
    whole: dict[tuple[str, str], set[tuple[bool, str]]] = defaultdict(set)
    sayers: dict[str, set[str]] = defaultdict(set)
    for line, english in lines:
        said_whole = (line.button, ' '.join(line.en.split()))
        for en in english:
            whole[(line.who, en)].add(said_whole)
            sayers[en].add(line.who)
    quoted: list[tuple[Quote, str, str, list[str]]] = []
    for quote in quotes:
        if not any(en in sayers for en in sentences(quote.en, EN_BREAK)):
            continue
        for en, es in sentence_pairs(quote.en, quote.es) or ():
            who = [w for w in sorted(sayers.get(en, ()))
                   if w.endswith(twin_drift.FEMALE_PLAYER) == quote.twin]
            if not who or len(en.split()) < SENTENCE_WORDS:
                continue
            quoted.append((quote, en, es, who))
            for character in who:
                whole[(character, en)].add((True, ' '.join(quote.en.split())))
    table: twin_drift.Table = defaultdict(lambda: defaultdict(list))
    spoken: set[tuple[str, str]] = set()
    stored: dict[tuple[str, str, str, str], str] = {}
    paired: dict[tuple[str, str], set[tuple[bool, str]]] = defaultdict(set)

    def add(key: tuple[str, str], member: str, es: str, said_whole: tuple[bool, str],
            voice: bool) -> None:
        shown = markers.shown(es) if '@' in es else es
        ids = table[key][shown]
        if member not in ids:
            ids.append(member)
        stored.setdefault((*key, member, shown), es)
        paired[key].add(said_whole)
        if not voice:
            spoken.add(key)

    for line, english in lines:
        if not any(len(whole[(line.who, en)]) > 1 for en in english):
            continue
        pairs = sentence_pairs(line.en, line.es)
        for en, es in pairs or ():
            key = (line.who, en)
            if len(whole[key]) < 2 or len(en.split()) < SENTENCE_WORDS:
                continue
            add(key, line.member, es, (line.button, ' '.join(line.en.split())), line.voice)
    for quote, en, es, who in quoted:
        shown = markers.shown(es) if '@' in es else es
        if any(shown in table.get((character, en), {}) for character in who):
            continue
        for character in who:
            add((character, en), quote.member, es, (True, ' '.join(quote.en.split())), False)
    shared = {key: variants for key, variants in table.items() if len(paired[key]) > 1}
    found, voiced = twin_drift.drifting(shared, spoken, sex_copies, faction, sex, words)
    return found + voiced, stored


def keep_files(layout: Tree, layer: str) -> list[keeps.ShownKeeps]:
    """The twins-keep rows of the layer and each ancestor."""
    return [twin_drift.read_keep(str(layout.place(item.id, 'twins-keep')))
            for item in layout.ancestry(layer)]


def sex_words(layout: Tree, layer: str) -> twin_drift.SexWords:
    """The ancestry's one twins-sex-words list (twin_drift.py#mod_main);
    none excuses no word pair."""
    parent = layout.layer(layer).parent or layer
    lists = [layout.place(item.id, 'twins-sex-words') for item in layout.ancestry(parent)
             if layout.has(item.id, 'twins-sex-words')]
    if not lists:
        return twin_drift.no_sex_words()
    if len(lists) > 1:
        raise ValueError('one sex-word list per run: the stale rule cannot yet '
                         "merge an ancestry's lists")
    return twin_drift.read_sex_words(str(lists[0]))


class Copies:
    """The layer's strings with the pending texts over them (module doc).
    `cast` maps a speaker id (engine_fold) to its character (`characters`);
    an id it lacks is its own character. `halves` maps a line id
    (engine_fold) to the speaker sex the build places it with
    (`placed_sexes`): the halves of a line the parent splits have one the
    mod's own record does not (TOOL-0901)."""

    def __init__(self, strings: Iterable[Any], source: Mapping[str, Mapping[str, Any]],
                 pending: Mapping[Key, Pending], kept: Sequence[keeps.ShownKeeps],
                 words: twin_drift.SexWords, cast: Mapping[str, str] | None = None,
                 halves: Mapping[str, str] | None = None) -> None:
        cast = cast or {}
        halves = halves or {}
        rows: list[AlignedRow] = []
        journal_rows: list[AlignedRow] = []
        pairs: list[tuple[str, str, str]] = []
        said: list[Said] = []
        quotes: list[Quote] = []
        who: dict[str, str] = {}
        character: dict[str, str] = {}
        # A line with no speaker id: its voice (`voice_of`), when its filters
        # pick its speakers, and every line's topic.
        filtered: dict[str, str] = {}
        topic: dict[str, str] = {}
        faction: dict[str, str] = {}
        sex: dict[str, str] = {}
        voices: set[str] = set()
        twins: set[str] = set()
        files: dict[str, str] = {}
        stored: dict[str, str] = {}
        books: list[twin_drift.BookText] = []
        for found in strings:
            where = found.where
            if where.type not in ('DialogueInfo', 'Book') or (
                    where.type == 'Book' and found.field != 'text'):
                continue
            key = (engine_fold(mod_store.show_key(where.key)), found.field, found.english)
            hit = pending.get(key)
            es = hit.es if hit is not None else ('' if found.refused else found.spanish)
            if not es.strip() or not found.english.strip():
                continue
            if where.type == 'Book':
                member = f'Book:{where.id}'
                books.append((member, found.english, es))
                if hit is not None:
                    files[member] = hit.path
                continue
            rid = str(where.id)
            twin = bool(where.player_twin_of)
            rec = source.get(where.record) or {}
            speaker = engine_fold(str(rec.get('speaker_id') or ''))
            voice = where.dialogue_type == 'Voice'
            if voice:
                voices.add(engine_fold(where.topic))
            # Who says a line, for the character and sentence kinds; a
            # female twin is compared only with female twins, as `collect`
            # does.
            cast_as = (cast.get(speaker, speaker)
                       + (twin_drift.FEMALE_PLAYER if twin else '')) if speaker else ''
            if found.field.endswith(LITERAL):
                member = f'DialogueInfo:{rid}'
                pairs.append((found.english.strip(), es.strip(), member))
                if twin:
                    twins.add(engine_fold(member))
                if hit is not None:
                    files[member] = hit.path
                quoted_en = quote_body(found.english)
                if quoted_en is not None:
                    quoted_es = quote_body(es)
                    if quoted_es is not None:
                        quotes.append(Quote(member, twin, quoted_en, quoted_es))
                elif cast_as:
                    said.append(Said(member, cast_as, found.english, es, True, False))
                continue
            if found.field != 'text':
                continue
            row: AlignedRow = {  # type: ignore[typeddict-item]
                'type': 'DialogueInfo', 'id': rid, 'field': 'text', 'topic': where.topic,
                'en': found.english, 'es': es,
                'match': (align.MATCH_PLAYER_SEX_COPY if twin else
                          align.MATCH_SEX_COPY if where.twin_of else '')}
            stored[rid] = es.strip()
            if hit is not None:
                files[rid] = hit.path
            if where.dialogue_type == 'Journal':
                journal_rows.append(row)
                continue
            rows.append(row)
            lower = engine_fold(rid)
            topic[lower] = engine_fold(where.topic)
            if speaker:
                who[lower] = speaker
                character[lower] = cast.get(speaker, speaker)
                said.append(Said(rid, cast_as, found.english, es, False, voice))
            elif rec and (heard := voice_of(rec)):
                filtered[lower] = heard
            faction[lower] = engine_fold(str(rec.get('speaker_faction') or '').strip())
            sex[lower] = halves.get(
                lower, str((rec.get('data') or {}).get('speaker_sex') or 'Any').lower())
        self.files = files
        found_groups: list[tuple[str, twin_drift.Group]] = []
        # A copy left whole beside the halves of a sex split is read as the
        # twins check reads it (TOOL-0786).
        splits = twin_drift.read_splits(rows)
        table, spoken, sex_copies = twin_drift.collect(rows, who, voices, False)
        said_groups, voiced = twin_drift.drifting(table, spoken, sex_copies, faction, sex, words,
                                                  splits)
        found_groups += [('speaker', g) for g in said_groups + voiced]
        said_groups, voiced = twin_drift.drifting(
            *twin_drift.collect(rows, who, voices, True), faction, sex, words, splits)
        found_groups += [('topic', g) for g in said_groups + voiced]
        found_groups += [('literal', g) for g in twin_drift.literal_groups(pairs, twins)]
        found_groups += [('journal', g) for g in twin_drift.journal_groups(journal_rows)]
        found_groups += [('book', g) for g in twin_drift.book_groups(books)]
        # One character over several speaker ids: a group inside one id is
        # the speaker kind's, so only the lines of such a character count.
        ids_of: dict[str, set[str]] = defaultdict(set)
        for lower, speaker in who.items():
            ids_of[character[lower]].add(speaker)
        cast_rows = [row for row in rows
                     if len(ids_of.get(character.get(engine_fold(row['id']), ''), ())) > 1]
        said_groups, voiced = twin_drift.drifting(
            *twin_drift.collect(cast_rows, character, voices, False), faction, sex, words,
            splits)
        found_groups += [('character', g) for g in said_groups + voiced
                         if len({who[engine_fold(i)] for ids in g[2].values() for i in ids}) > 1]
        # ... and its lines whose English differs only in format, as the
        # twins check's format groups hold one speaker id's (TOOL-0739).
        found_groups += [('character', g) for _kind, g in twin_drift.format_groups(
                             cast_rows, character, voices, faction, sex, words,
                             speakerless=False, splits=splits)
                         if len({who[engine_fold(i)] for ids in g[2].values() for i in ids}) > 1]
        # One voice of lines with no speaker id over several topics: a
        # group inside one topic is the topic kind's (TOOL-0741).
        said_groups, voiced = twin_drift.drifting(
            *twin_drift.collect([row for row in rows if engine_fold(row['id']) in filtered],
                                filtered, voices, False), faction, sex, words, splits)
        found_groups += [('filter', g) for g in said_groups + voiced
                         if len({topic[engine_fold(i)] for ids in g[2].values()
                                 for i in ids}) > 1]
        sentence, sentence_texts = sentence_groups(said, quotes, sex_copies, faction, sex,
                                                   words)
        self.groups: list[Copy] = []
        for kind, group in found_groups + [('sentence', g) for g in sentence]:
            rest = [group]
            for keep in kept:
                rest, _excused = twin_drift.excuse(rest, kind, keep, set(),
                                                   kind not in ('literal', 'book'))
            for who_key, en, variants in rest:
                held = [(m, es) for es, ids in variants.items() for m in ids]
                # A literal group's wording is its text as stored.
                texts = ({(m, es): sentence_texts[(who_key, en, m, es)] for m, es in held}
                         if kind == 'sentence' else
                         {(m, es): es for m, es in held} if kind in ('literal', 'book') else
                         {(m, es): stored[m] for m, es in held if m in stored})
                self.groups.append(Copy(kind, who_key, en, variants,
                                        {m: files[m] for m, _es in held if m in files}, texts))

    def problems(self, path: str) -> list[Copy]:
        """The groups that hold an item of the file `path`."""
        return [group for group in self.groups if path in group.files.values()]
