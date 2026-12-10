"""Verb forms with attached pronouns, for `spell` and `spell-batch` (TOOL-0782).

hunspell es_ES knows the attached forms of only some verbs: it takes
"dámelo" but rejects "Entrégamelo" and "vigilarla". A word the dictionary
rejects passes here when it splits into a verb form es_ES knows and one or
two pronouns in the order Spanish puts them (`PAIRS`), and its written
accent obeys the stress rules:

- the word carries an accent on the verb's stressed vowel exactly when that
  vowel now falls on the third syllable from the end or earlier
  ("entrégamelo", "vigilarla"), or when it is a weak vowel beside a strong
  one, a hiatus the verb's own spelling marks ("oírlo", "vestíos");
- the first-person plural drops its final -s before "nos" and "se"
  ("vámonos", "digámoselo"), and a vosotros imperative drops its -d before
  "os" ("sentaos"), except "idos". The forms that keep the letter fail.

A verb form is one `hunspell -m` derives with a conjugation flag (`VERB`)
but no past form (`past`),
an infinitive whose "-se" form it derives or knows ("vigilarse", "darse"),
an irregular form the dictionary lists bare (`IRREGULAR`), or a tú
imperative of a compound of poner, tener, venir or hacer ("mantén").

Left out as uncertain: pronoun pairs ending in "le" or "les" after "me",
"te", "nos" or "os" (leísmo), "os" before "nos", archaic "he" ("heme"),
the archaic pronouns after a preterite or future and the other forms
`fits` names, and diminutives, which stay word-list rows.
"""

from collections.abc import Callable, Iterable
import re
import subprocess

# Pronouns a verb may carry, and the pairs in the order Spanish writes them.
SINGLE: tuple[str, ...] = ('me', 'te', 'se', 'lo', 'la', 'le', 'nos', 'os', 'los', 'las', 'les')
THIRD: tuple[str, ...] = ('lo', 'la', 'los', 'las')
PAIRS: tuple[tuple[str, str], ...] = (
    *(('se', p) for p in ('me', 'te', 'nos', 'os', 'le', 'les', *THIRD)),
    *((first, p) for first in ('te', 'os') for p in ('me', 'nos', *THIRD)
      if (first, p) != ('os', 'nos')),
    *((first, p) for first in ('me', 'nos') for p in THIRD))
CLITICS: tuple[tuple[str, ...], ...] = tuple((p,) for p in SINGLE) + PAIRS

# hunspell es_ES's conjugation flags (its es_ES.aff, SFX R, E, I and X); D,
# the participle, takes no pronoun.
VERB = frozenset('REIX')
# Forms the dictionary lists bare, with no flag to say they are verbs.
IRREGULAR = frozenset({'di', 'haz', 'pon', 'sal', 'ten', 'ven', 've', 'da', 'dé', 'den',
                       'demos', 'dad', 'id', 'vamos', 'vaya', 'vayan', 'vayamos', 'yendo',
                       'está', 'esté', 'estén', 'estemos'})
# The one-syllable tú imperatives.
TU = frozenset({'di', 'haz', 'pon', 'sal', 'ten', 'ven', 've', 'da'})
# The endings `past` reads after an infinitive's root.
PAST: tuple[str, ...] = ('aste', 'iste', 'aba', 'abas', 'aban', 'ábamos', 'ía', 'ías', 'ían',
                         'íamos')
# A tú imperative of a compound ("mantén"), by its ending and infinitive.
COMPOUNDS: dict[str, str] = {'pón': 'poner', 'tén': 'tener', 'vén': 'venir', 'haz': 'hacer'}

STRONG = frozenset('aeoáéó')
VOWELS = frozenset('aeiouüáéíóú')
PLAIN = str.maketrans('áéíóú', 'aeiou')
ACUTE = str.maketrans('aeiou', 'áéíóú')

# `hunspell -m` answers every input with one block; these must come back
# with the analysis shown, first and last, or nothing is accepted.
CANARY_FIRST = ('hablando', 'hablar')
CANARY_LAST = ('comiendo', 'comer')
ANALYSIS_RE = re.compile(r'st:(\S+)(?:\s+fl:(\S+))?')

Analyses = dict[str, list[tuple[str, str | None]]]


def plain(word: str) -> str:
    """`word` without its acute accents; "ü" and "ñ" stay."""
    return word.translate(PLAIN)


def nuclei(word: str, hiatus: int | None = None) -> list[list[int]]:
    """The indexes of `word`'s vowels, one list per syllable. Two strong
    vowels, a written í or ú, and the vowel at `hiatus` beside a strong one
    each split; "h" between vowels splits nothing ("prohíbe")."""
    groups: list[list[int]] = []
    previous: int | None = None
    for i, c in enumerate(word):
        if c not in VOWELS:
            if c != 'h':
                previous = None
            continue
        if previous is not None and joined(word, previous, i, hiatus):
            groups[-1].append(i)
        else:
            groups.append([i])
        previous = i
    return groups


def joined(word: str, a: int, b: int, hiatus: int | None) -> bool:
    first, second = word[a], word[b]
    if first in STRONG and second in STRONG:
        return False
    if first in 'íú' or second in 'íú':
        return False
    return not (hiatus in (a, b) and (first in STRONG or second in STRONG))


def stressed(form: str) -> int | None:
    """The index of the vowel a dictionary form stresses: its written
    accent, else the stress rules (the second-to-last syllable when the word
    ends in a vowel, "n" or "s", else the last), the strong vowel of a
    diphthong or the second of two weak ones."""
    for i, c in enumerate(form):
        if c in 'áéíóú':
            return i
    groups = nuclei(form)
    if not groups:
        return None
    group = groups[-2] if len(groups) > 1 and form[-1] in 'aeiouns' else groups[-1]
    return next((i for i in group if form[i] in STRONG), group[-1])


def spelled(attached: str, form: str) -> str | None:
    """How `attached` (lower case, its verb `form`'s letters first) must be
    written: accent-free but for the verb's stressed vowel, accented when it
    is the third syllable from the end or earlier, or a marked hiatus."""
    at = stressed(form)
    if at is None or at >= len(attached):
        return None
    letters = plain(attached)
    hiatus = letters[at] in 'iu' and any(c in STRONG for c in beside(letters, at))
    groups = nuclei(letters, at if hiatus else None)
    index = next(k for k, group in enumerate(groups) if at in group)
    if hiatus or len(groups) - index - 1 >= 2:
        return letters[:at] + letters[at].translate(ACUTE) + letters[at + 1:]
    return letters


def beside(letters: str, at: int) -> list[str]:
    """The letters on each side of index `at`, past one "h"."""
    out: list[str] = []
    for step in (-1, 1):
        j = at + step
        if 0 <= j < len(letters) and letters[j] == 'h':
            j += step
        if 0 <= j < len(letters):
            out.append(letters[j])
    return out


def splits(word: str) -> list[tuple[str, tuple[str, ...]]]:
    """(verb's bare form, pronouns) for each way `word` (lower case)
    splits into a verb and pronouns, its dropped -s or -d put back. A form
    that kept the letter it drops yields nothing."""
    out: list[tuple[str, tuple[str, ...]]] = []
    for clitics in CLITICS:
        tail = ''.join(clitics)
        if not word.endswith(tail) or len(word) == len(tail):
            continue
        stem = plain(word[:-len(tail)])
        if not any(c in VOWELS for c in stem):
            continue
        first = clitics[0]
        if first in ('nos', 'se') and stem.endswith('mos'):
            continue
        if first == 'os' and stem.endswith('d') and stem != 'id':
            continue
        out.append((stem, clitics))
        if first in ('nos', 'se') and stem.endswith('mo'):
            out.append((stem + 's', clitics))
        if first == 'os' and stem[-1] in 'aei':
            out.append((stem + 'd', clitics))
    return out


def forms(bare: str) -> list[str]:
    """`bare` and each way to write it with one acute accent: a dictionary
    form carries at most one."""
    return [bare] + [bare[:i] + c.translate(ACUTE) + bare[i + 1:]
                     for i, c in enumerate(bare) if c in 'aeiou']


def fits(form: str, clitics: tuple[str, ...]) -> bool:
    """Whether `form` takes `clitics`, by the forms modern Spanish attaches
    pronouns to. Left out:

    - a form accented on its last syllable: a preterite, a future or "sé"
      ("Tirele", "Verelas", "Selos"), save "dé", an infinitive ("oír") and
      a tú imperative ("mantén");
    - "te" after a form ending in "n", a third-person plural ("zumbante");
    - "os" after anything but an infinitive, a gerund or a vosotros
      imperative ("Tenos", "siseos");
    - a lone "se" after a one-syllable tú imperative ("Salse");
    - a form ending in "s" but not "-mos", a present tú ("cántastelo");
    - any pronoun but "os" after "id" ("Idle")."""
    first = clitics[0]
    tu = form in TU or form[-3:] in COMPOUNDS
    if form == 'id':
        return first == 'os'
    if first == 'os' and not (infinitive(form) or plain(form).endswith(('ndo', 'd'))):
        return False
    if form in TU and clitics == ('se',):
        return False
    if plain(form).endswith('s') and not plain(form).endswith('mos'):
        return False
    groups = nuclei(form)
    last = groups[-1] if groups else []
    if any(form[i] in 'áéíóú' for i in last) and not (
            tu or form in IRREGULAR or infinitive(form)):
        return False
    return not (form.endswith('n') and first == 'te') or tu


def infinitive(form: str) -> bool:
    return len(form) > 2 and form[-2:] in ('ar', 'er', 'ir', 'ír')


def past(form: str, stem: str) -> bool:
    """Whether `form` is the preterite tú, the imperfect or the conditional
    of the infinitive `stem` ("cantaste", "cantaba", "cantaría"): forms
    that took attached pronouns only in old prose ("cantástelo")."""
    if not infinitive(stem):
        return False
    root = stem[:-2]
    return (any(form == root + end for end in PAST)
            or any(form == stem + end for end in ('ía', 'ías', 'ían', 'íamos')))


def verb(form: str, analyses: Analyses) -> bool:
    """Whether es_ES knows `form` as a verb form (the module doc)."""
    found = analyses.get(form, [])
    if not found:
        return False
    if any(flag in VERB and not past(form, stem) for stem, flag in found if flag):
        return True
    if infinitive(form):
        for stem, flag in analyses.get(form + 'se', []):
            # "vigilarse" st:vigilar fl:R, or "darse" known whole.
            if (stem == form and flag is not None and flag in VERB) or \
                    (stem == form + 'se' and flag is None):
                return True
    if form in IRREGULAR:
        return True
    ending = form[-3:]
    return (ending in COMPOUNDS and len(form) > 3
            and verb(form[:-3] + COMPOUNDS[ending], analyses))


def queries(form: str) -> list[str]:
    """What `verb` asks `hunspell -m` about `form`."""
    asked = [form]
    if infinitive(form):
        asked.append(form + 'se')
    ending = form[-3:]
    if ending in COMPOUNDS and len(form) > 3:
        whole = form[:-3] + COMPOUNDS[ending]
        asked += [whole, whole + 'se']
    return asked


def analyse(words: list[str]) -> Analyses:
    """{word: [(stem, flag)]} from `hunspell -m`; a word es_ES does not know
    has none. Raises ValueError unless the canaries come back analysed."""
    if not words:
        return {}
    probe = [CANARY_FIRST[0], *words, CANARY_LAST[0]]
    p = subprocess.run(['hunspell', '-d', 'es_ES', '-m', '-i', 'UTF-8'],
                       input='\n'.join(probe) + '\n', capture_output=True, text=True, check=True)
    blocks: list[list[str]] = [[]]
    for line in p.stdout.splitlines():
        if line.strip():
            blocks[-1].append(line)
        elif blocks[-1]:
            blocks.append([])
    blocks = [b for b in blocks if b]
    found: list[list[tuple[str, str | None]]] = [
        [(m.group(1), m.group(2)) for line in block for m in ANALYSIS_RE.finditer(line)]
        for block in blocks]
    if (len(found) != len(probe) or (CANARY_FIRST[1], 'R') not in found[0]
            or (CANARY_LAST[1], 'R') not in found[-1]):
        raise ValueError('invalid hunspell -m response: the canary words came back wrong '
                         f'({len(found)} blocks for {len(probe)} words; '
                         f'stderr: {p.stderr.strip()!r})')
    out: Analyses = {}
    for word, analyses in zip(words, found[1:-1]):
        out.setdefault(word, []).extend(analyses)
    return out


def check(words: Iterable[str], ask: Callable[[list[str]], set[str]]) -> tuple[
        set[str], dict[str, list[str]]]:
    """(the `words` that are attached forms spelled right, {word: how it must
    be written} for those whose accent is wrong). `ask` returns the words
    es_ES rejects (tools/checks/spell.py#ask)."""
    cases: dict[str, list[tuple[str, tuple[str, ...]]]] = {}
    for word in words:
        lower = word.lower()
        # A word with an apostrophe is two words to hunspell -m.
        if not lower.isalpha() or word not in (lower, lower[:1].upper() + lower[1:]):
            continue
        cases[word] = splits(lower)
    candidates = sorted({form for found in cases.values() for bare, _clitics in found
                         for form in forms(bare)})
    known = set(candidates) - ask(candidates)
    analyses = analyse(sorted({q for form in known for q in queries(form)}))
    accepted: set[str] = set()
    fixes: dict[str, list[str]] = {}
    for word, found in cases.items():
        lower = word.lower()
        right: list[str] = []
        for bare, clitics in found:
            for form in forms(bare):
                if form in known and fits(form, clitics) and verb(form, analyses):
                    written = spelled(lower, form)
                    if written is not None and written not in right:
                        right.append(written)
        if lower in right:
            accepted.add(word)
        elif right:
            fixes[word] = [w if word == lower else w[:1].upper() + w[1:] for w in right]
    return accepted, fixes
