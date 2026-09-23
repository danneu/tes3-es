#!/usr/bin/env python3
"""T58: Spanish text that genders the player, and could be split by PC sex.

Reproducible, read-only. Usage (repo root, after `just align` has written
tmp/en/*.json and tmp/aligned.tsv):

    python3 scratch/20260923-t58-candidates.py

Writes
    scratch/20260923-t58-candidates.tsv   splittable DialogueInfo lines
                                          (Topic, Greeting, Persuasion, Voice)
    scratch/20260923-t58-unsplittable.tsv Journal, GameSetting, Script
                                          MessageBox/Say, Book hits
and prints the counts.

Heuristic. A hit is a gendered (masculine) word that refers to the player:
  cop2   2nd-person copula/perception verb + optional degree words + a word
         ending in -o/-os (not a gerund, not a stop word), e.g. "estás
         curado", "eres un extranjero", "sigues vivo", "te veo cansado"
  usted  the same with an explicit "usted"
  voc    a masculine vocative set off by punctuation: ", amigo.",
         "¡Bienvenido", "Sí, señor", "¡Muere, maldito!"
  mismo  "tú mismo", "ti mismo", "usted mismo", "tú solo"
  pc1    1st person in a line the player says (Choice labels in the result
         script; Journal text): "soy digno", "estoy listo", "fui ascendido"
An info is excluded when it already carries a PcSex filter, or when its
English is the unfiltered half of a vanilla sex pair (an English info in the
same topic with a PcSex filter and otherwise identical conditions).
"""
from __future__ import annotations

import csv
import glob
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MASTERS: list[str] = ['Morrowind', 'Tribunal', 'Bloodmoon']
PLUGINS: list[str] = ['Espanol - Morrowind', 'Espanol - Tribunal', 'Espanol - Bloodmoon']
SPLITTABLE: set[str] = {'Topic', 'Greeting', 'Persuasion', 'Voice'}

W = r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ']"
DEGREE = (r"(?:(?:muy|tan|bastante|más|menos|demasiado|algo|un\s+poco|realmente|"
          r"verdaderamente|ya|aún|todavía|no|nada|lo\s+suficientemente|suficientemente|"
          r"tan\s+solo|sumamente|bien|mal|casi|siempre|nunca|también|tampoco|"
          r"completamente|totalmente|muy\s+bien)\s+){0,2}")
COP2 = (r"eres|estás|estas|seas|estés|fuiste|fueras|fueses|eras|estabas|estuviste|"
        r"serás|estarás|serías|estarías|has\s+sido|has\s+estado|hayas\s+sido|"
        r"hayas\s+estado|habrás\s+sido|habías\s+sido|pareces|parecías|pareciste|"
        r"te\s+ves|te\s+veías|te\s+verás|quedas|quedaste|te\s+quedes|te\s+quedas|"
        r"te\s+quedaste|te\s+sientes|te\s+sentirás|te\s+has\s+vuelto|te\s+volviste|"
        r"te\s+hiciste|te\s+has\s+hecho|resultas|resultaste|te\s+consideras|"
        r"te\s+crees|luces|andas|vas|vienes|llegaste|regresaste|vuelves|volviste|"
        r"sigues|seguirás|te\s+mantienes|te\s+encuentras|te\s+hallas|"
        r"mantente|quédate|estate|sé|te\s+veo|te\s+vi|te\s+noto|te\s+encuentro|"
        r"te\s+quiero|te\s+queremos|te\s+dejo|te\s+dejaré|te\s+considero|"
        r"te\s+creía|te\s+creo|te\s+tenía\s+por|te\s+hacía|te\s+imaginaba|"
        r"te\s+declaro|te\s+nombro|te\s+mantendré|te\s+tengo|"
        r"(?:puedes|podrías|podrás|debes|deberías|procura|quieres|querrás|vas\s+a|"
        r"tienes\s+que|tendrás\s+que|necesitas|intenta|trata\s+de|para|antes\s+de)\s+"
        r"(?:ser|estar|quedar|parecer|sentirte|verte|mostrarte|quedarte|mantenerte)")
STOP: set[str] = {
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
    'nosotros', 'ustedes',
}
# words the COP2 rule may take even though they are on STOP
KEEP_AFTER_COP: set[str] = {'nuevo', 'solo', 'mismo', 'seguro', 'cuidado'}
COP2_RE = re.compile(
    rf"(?<!{W})(?P<verb>{COP2})\s+{DEGREE}(?P<art>un\s+|el\s+|uno\s+de\s+los\s+)?(?P<w>{W}+?(?:o|os))(?!{W})",
    re.IGNORECASE)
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
             r"cabrón|canalla\s+maldito|perro|gusano|maldito\s+{W}+|"
             r"querido\s+amigo|héroe|campeón|señoría|guapo|valiente")
VOC_RE = re.compile(
    rf"(?:^|[,;:¡¿.!?…—-]\s*|\bOh\s+|\bAh\s+|\bHola\s+|\bSaludos\s+|\bAdiós\s+)"
    rf"(?P<w>{VOC_WORDS})(?=\s*(?:[,.!?…;:]|%PCName|%PCRace|$))",
    re.IGNORECASE)
BIENV_RE = re.compile(rf"(?<!{W})(?P<w>bienvenido)(?!{W})", re.IGNORECASE)
MISMO_RE = re.compile(rf"(?<!{W})(?P<w>(?:tú|ti|usted)\s+mismo|contigo\s+mismo|tú\s+solo(?=\s*[,.!?;]))(?!{W})",
                      re.IGNORECASE)
PC1 = (r"soy|estoy|estaba|estuve|fui|he\s+sido|he\s+estado|seré|estaré|sería|"
       r"me\s+siento|me\s+sentí|me\s+he\s+vuelto|me\s+quedo|me\s+quedé|quedé|"
       r"me\s+encuentro|me\s+encontré|me\s+vi|me\s+veo|parezco|sigo|llegué|"
       r"regresé|volví|me\s+siento|me\s+consideran|me\s+consideraron|me\s+declaró|"
       r"me\s+declararon|me\s+nombró|me\s+nombraron|me\s+han\s+nombrado|me\s+dejó|me\s+dejaron|"
       r"me\s+quieren|me\s+creen|me\s+creían")
PC1_RE = re.compile(
    rf"(?<!{W})(?P<verb>{PC1})\s+{DEGREE}(?P<art>un\s+|el\s+|uno\s+de\s+los\s+)?(?P<w>{W}+?(?:o|os))(?!{W})",
    re.IGNORECASE)
GERUND = re.compile(r"(?:ando|iendo|endo|yendo)$", re.IGNORECASE)
CHOICE_RE = re.compile(r'"([^"]*)"')


def ok_word(word: str, art: str | None, after_cop: bool) -> bool:
    w = word.lower()
    if len(w) < 3 or GERUND.search(w):
        return False
    if art:  # "eres un X": the article alone genders the player
        return w not in {'poco', 'rato', 'momento', 'tanto'}
    if w in STOP and not (after_cop and w in KEEP_AFTER_COP):
        return False
    return True


def hits_2p(text: str) -> list[str]:
    out: list[str] = []
    for m in COP2_RE.finditer(text):
        verb = re.sub(r'\s+', ' ', m.group('verb').lower())
        if verb == 'sé' and m.group('w').lower() in {'mucho', 'poco', 'todo', 'algo', 'nada'}:
            continue
        if m.group('w').lower() == 'solo' and not re.match(r'\s*[,.!?;]', text[m.end():]):
            continue  # "vienes solo a charlar": only, not alone
        if verb.startswith('para') and m.group('w').lower() in {
                'honesto', 'sincero', 'franco', 'preciso', 'justo', 'exacto', 'buenos'}:
            continue  # "para ser honesto": the speaker's aside
        if ok_word(m.group('w'), m.group('art'), True):
            out.append('cop2:' + re.sub(r'\s+', ' ', m.group(0)))
    for m in USTED_RE.finditer(text):
        if ok_word(m.group('w'), None, True):
            out.append('usted:' + re.sub(r'\s+', ' ', m.group(0)))
    for m in VOC_RE.finditer(text):
        out.append('voc:' + m.group('w'))
    for m in BIENV_RE.finditer(text):
        if not any(h.startswith('voc:') and 'bienvenido' in h.lower() for h in out):
            out.append('voc:' + m.group('w'))
    for m in MISMO_RE.finditer(text):
        out.append('mismo:' + m.group('w'))
    return out


def hits_1p(text: str, journal: bool = False) -> list[str]:
    out: list[str] = []
    for m in PC1_RE.finditer(text):
        verb = re.sub(r'\s+', ' ', m.group('verb').lower())
        if journal and verb in {'estaba', 'sería', 'sigo'}:
            continue  # also 3rd person / "sigo el sendero": not the player's gender
        if ok_word(m.group('w'), m.group('art'), True):
            out.append('pc1:' + re.sub(r'\s+', ' ', m.group(0)))
    return out


def conds(rec: dict[str, Any], drop_sex: bool) -> str:
    fl = [f for f in rec.get('filters', []) if not (drop_sex and f.get('function') == 'PcSex')]
    keyf = [(f.get('filter_type'), f.get('function'), f.get('comparison'), f.get('id'),
             json.dumps(f.get('value'), sort_keys=True)) for f in fl]
    spk = tuple(rec.get(k, '') for k in ('speaker_id', 'speaker_race', 'speaker_class',
                                          'speaker_faction', 'speaker_cell', 'player_faction'))
    return json.dumps([spk, rec.get('data', {}).get('speaker_rank'),
                       rec.get('data', {}).get('player_rank'), sorted(map(str, keyf))])


def has_sex(rec: dict[str, Any]) -> bool:
    return any(f.get('function') == 'PcSex' for f in rec.get('filters', []))


def load_english() -> tuple[dict[str, list[tuple[str, dict[str, Any]]]], set[tuple[str, str]]]:
    by_id: dict[str, list[tuple[str, dict[str, Any]]]] = defaultdict(list)
    topic_recs: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for m in MASTERS:
        topic = ''
        for rec in json.loads((ROOT / 'tmp' / 'en' / f'{m}.json').read_text()):
            if rec.get('type') == 'Dialogue':
                topic = rec['id'].lower()
            elif rec.get('type') == 'DialogueInfo':
                by_id[rec['id']].append((topic, rec))
                topic_recs[topic].append(rec)
    paired: set[tuple[str, str]] = set()
    for topic, recs in topic_recs.items():
        female = {conds(r, True) for r in recs if has_sex(r)}
        for r in recs:
            if has_sex(r) or conds(r, False) in female:
                paired.add((topic, r['id']))
    return by_id, paired


def english_of(by_id: dict[str, list[tuple[str, dict[str, Any]]]], iid: str,
               aligned_en: str) -> tuple[str, dict[str, Any]] | None:
    cands = by_id.get(iid, [])
    for t, r in cands:
        if aligned_en and r.get('text', '').strip() == aligned_en.strip():
            return t, r
    return cands[-1] if cands else None


def load_aligned() -> dict[tuple[str, str], str]:
    out: dict[tuple[str, str], str] = {}
    csv.field_size_limit(sys.maxsize)
    with open(ROOT / 'tmp' / 'aligned.tsv', encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE):
            if row['type'] == 'DialogueInfo' and row['field'] == 'text':
                out[(row['id'].lower(), (row.get('topic') or '').lower())] = row['en']
    return out


def speaker(rec: dict[str, Any]) -> str:
    for k in ('speaker_id', 'speaker_faction', 'speaker_class', 'speaker_race', 'speaker_cell'):
        if rec.get(k):
            return f"{k.split('_')[1]}={rec[k]}"
    return 'any'


def clean(s: str) -> str:
    return re.sub(r'[\t\r\n]+', ' ', s or '')


def main() -> None:
    by_id, paired = load_english()
    aligned = load_aligned()
    cand_rows: list[list[str]] = []
    other_rows: list[list[str]] = []
    excluded_sex = excluded_pair = 0
    for plugin in PLUGINS:
        for path in sorted(glob.glob(str(ROOT / 'src' / plugin / '*_Dialogue' / '*.json'))):
            topic = ''
            for rec in json.loads(Path(path).read_text()):
                if rec.get('type') == 'Dialogue':
                    topic = rec['id']
                    continue
                if rec.get('type') != 'DialogueInfo' or 'DELETED' in str(rec.get('flags', '')):
                    continue
                dtype = rec.get('data', {}).get('dialogue_type', '')
                text = rec.get('text', '') or ''
                choices = ' | '.join(CHOICE_RE.findall(rec.get('script_text', '') or '')
                                     if re.search(r'(?i)\bchoice\b', rec.get('script_text', '') or '') else [])
                en_al = aligned.get((rec['id'].lower(), topic.lower()), '')
                if dtype == 'Journal':
                    words = hits_1p(text, journal=True)
                    if words:
                        other_rows.append(['Journal', plugin, rec['id'], topic, clean(en_al),
                                           clean(text), '; '.join(words)])
                    continue
                if dtype not in SPLITTABLE:
                    continue
                words = hits_2p(text) + [w + ' [choice]' for w in hits_1p(choices)]
                if not words:
                    continue
                if has_sex(rec):
                    excluded_sex += 1
                    continue
                eng = english_of(by_id, rec['id'], en_al)
                if eng and (eng[0], rec['id']) in paired:
                    excluded_pair += 1
                    continue
                en_text = en_al or (eng[1].get('text', '') if eng else '')
                cand_rows.append([rec['id'], topic, dtype, speaker(rec),
                                  'voiced' if rec.get('sound_path') else '',
                                  plugin.replace('Espanol - ', ''),
                                  clean(en_text), clean(text), clean(choices), '; '.join(words)])
        # other player-facing types
        for path in glob.glob(str(ROOT / 'src' / plugin / '*_GameSetting.json')):
            for rec in json.loads(Path(path).read_text()):
                v = rec.get('value', {})
                if v.get('type') == 'String':
                    words = hits_2p(v.get('data', ''))
                    if words:
                        other_rows.append(['GameSetting', plugin, rec['id'], '', '',
                                           clean(v['data']), '; '.join(words)])
        for path in glob.glob(str(ROOT / 'src' / plugin / '*_Script.json')):
            for rec in json.loads(Path(path).read_text()):
                src = rec.get('text', '') or ''
                lits = re.findall(r'(?i)(?:messagebox|say\s+"[^"]*"\s*,?)\s*,?\s*"([^"]*)"', src)
                lits += re.findall(r'(?i)messagebox\s*,?\s*"([^"]*)"', src)
                words = sorted({w for lit in set(lits) for w in hits_2p(lit)})
                if words:
                    other_rows.append(['Script', plugin, rec['id'], '', '',
                                       clean(' | '.join(sorted(set(lits)))[:300]), '; '.join(words)])
        for path in glob.glob(str(ROOT / 'src' / plugin / '*_Book.json')):
            for rec in json.loads(Path(path).read_text()):
                words = hits_2p(re.sub(r'<[^>]+>', ' ', rec.get('text', '') or ''))
                if words:
                    other_rows.append(['Book', plugin, rec['id'], rec.get('name', ''), '',
                                       '', '; '.join(words)])
    head = ['id', 'topic', 'type', 'speaker', 'voiced', 'plugin', 'english', 'spanish',
            'choices', 'gendered']
    with open(ROOT / 'scratch' / '20260923-t58-candidates.tsv', 'w', encoding='utf-8') as f:
        f.write('\t'.join(head) + '\n')
        for r in cand_rows:
            f.write('\t'.join(r) + '\n')
    with open(ROOT / 'scratch' / '20260923-t58-unsplittable.tsv', 'w', encoding='utf-8') as f:
        f.write('\t'.join(['type', 'plugin', 'id', 'topic_or_name', 'english', 'spanish',
                           'gendered']) + '\n')
        for r in other_rows:
            f.write('\t'.join(r) + '\n')
    by_type = Counter(r[2] for r in cand_rows)
    voiced = sum(1 for r in cand_rows if r[4])
    cats = Counter(w.split(':')[0] for r in cand_rows for w in r[9].split('; '))
    print(f'candidates {len(cand_rows)} by type {dict(by_type)} voiced {voiced}')
    print(f'hit categories {dict(cats)}')
    print(f'excluded: already PcSex {excluded_sex}, English sex pair {excluded_pair}')
    print('unsplittable', dict(Counter(r[0] for r in other_rows)))


if __name__ == '__main__':
    main()
