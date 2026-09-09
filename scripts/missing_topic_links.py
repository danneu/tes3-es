"""Advisory English-to-Spanish topic-link candidates; stdout only, no approvals."""
import sys

sys.dont_write_bytecode = True

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import align
import cell_pairing
import reviewed_pairing
from aligned import AlignedRow, read_aligned
import topic_collisions as tc

ROOT = Path(__file__).resolve().parents[1]
JsonObject = dict[str, Any]

NPC_FIELDS = {'speaker_race': 'race', 'speaker_class': 'class',
              'speaker_faction': 'faction'}


def actor_profiles(sources: list[Path]) -> dict[str, JsonObject]:
    """Use only attributes agreed by every source copy; no load-order guesses."""
    copies: dict[str, list[JsonObject]] = {}
    for records in align.src_files([str(path) for path in sources]):
        for record in records:
            if record.get('type') in ('Npc', 'Creature') and isinstance(record.get('id'), str):
                copies.setdefault(record['id'].lower(), []).append(record)
    result: dict[str, JsonObject] = {}
    for identifier, records in copies.items():
        known: dict[str, str] = {}
        kinds: set[str] = {record['type'] for record in records}
        kind = (next(iter(kinds)) if len(kinds) == 1
                and not any(align.deleted(record) for record in records) else 'unknown')
        if kind == 'Npc':
            for field, source_field in NPC_FIELDS.items():
                values = [record.get(source_field) for record in records]
                if all(isinstance(value, str) for value in values):
                    normalized = {value.strip().lower() for value in values}
                    if len(normalized) == 1:
                        value = normalized.pop()
                        # Empty faction is known non-membership; empty race/class is unknown.
                        if value or field == 'speaker_faction':
                            known[field] = value
        result[identifier] = dict(kind=kind, known=known,
            unknown=[field for field in NPC_FIELDS if field not in known],
            copies=len(records))
    return result


def filter_compatible(line: dict[str, str], response: dict[str, str],
                      profiles: dict[str, JsonObject]) -> bool:
    """Creature actors ignore NPC filters, but explicit IDs must still agree."""
    identifier = line['speaker_id'] or response['speaker_id']
    if profiles.get(identifier, {}).get('kind') == 'Creature':
        return (not line['speaker_id'] or not response['speaker_id']
                or line['speaker_id'] == response['speaker_id'])
    return tc.compatible(line, response)


def compatible(line: dict[str, str], response: dict[str, str],
               profiles: dict[str, JsonObject]) -> bool:
    """Retain uncertain matches; reject only explicit or known actor conflicts."""
    if not filter_compatible(line, response, profiles):
        return False
    identifier = line['speaker_id'] or response['speaker_id']
    if profiles.get(identifier, {}).get('kind') == 'Creature':
        return bool(line['speaker_id'] and response['speaker_id'])
    known = profiles.get(identifier, {}).get('known', {})
    return all(not filters[field] or field not in known or filters[field] == known[field]
               for filters in (line, response) for field in NPC_FIELDS)


def inspect(aligned: Path, sources: list[Path], english: list[Path],
            batches: list[Path], reviewed_pairs: Path | None = None) -> JsonObject:
    """Compare live dialogue or explicit proposals with a supplied alignment snapshot."""
    def inventory() -> list[Path]:
        return sorted({*([reviewed_pairs.resolve()] if reviewed_pairs is not None else []),
                       aligned.resolve(), *(p.resolve() for p in english + batches),
                       *(p.resolve() for directory in sources
                         for p in directory.rglob('*.json'))})

    paths = inventory()
    hashes: dict[Path, str] = {
        path: hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
    by_key: dict[tuple[str, str], list[AlignedRow]] = {}
    for row in read_aligned(aligned, core_only=True):
        if row['type'] == 'DialogueInfo' and row['field'] == 'text':
            by_key.setdefault((row['id'].lower(), row['topic'].lower()), []).append(row)
    topics, lines, signatures = tc.scan_src([str(path) for path in sources])
    profiles = actor_profiles(sources)
    pairing_failures: list[JsonObject] = []
    origins = tc.english_ids([str(path) for path in english], signatures, pairing_failures)
    cell_suggestions = cell_pairing.suggestions(english,
        sorted(path for directory in sources for path in directory.rglob('*.json')),
        signatures, set(topics), origins)
    recovery = cell_pairing.recover(english,
        sorted(path for directory in sources for path in directory.rglob('*.json')),
        cell_suggestions, origins)
    reviewed = (reviewed_pairing.inspect(reviewed_pairs, recovery,
                cell_suggestions['correspondences'], ROOT) if reviewed_pairs is not None
                else dict(accepted={}, rejected={}))
    diagnostic_origins = {**origins,
                          **{name: [value['topic_en']] for name, value in reviewed['accepted'].items()}, **{name: [value['topic_en']]
                          for name, value in recovery['recovered'].items()}}
    proposals: dict[tuple[str, str], str] = {}
    skipped_books = 0
    for path in batches:
        items = json.loads(path.read_bytes())
        if not isinstance(items, list):
            raise ValueError(f'{path}: expected batch array')
        for item in items:
            if not isinstance(item, dict) or not isinstance(item.get('meta', {}), dict):
                raise ValueError(f'{path}: invalid batch item')
            meta = item.get('meta', {})
            if item.get('scope', 'core') != 'core' or meta.get('scope', 'core') != 'core':
                raise ValueError('only core batches are supported')
            if item.get('field') != 'text' or not isinstance(item.get('es_new'), str):
                raise ValueError('batch requires text field and es_new string')
            if item.get('type') == 'Book':
                skipped_books += 1
                continue
            topic = meta.get('topic', item.get('topic'))
            if (item.get('type') != 'DialogueInfo' or not isinstance(topic, str)
                    or not topic.strip() or not isinstance(item.get('id'), str)
                    or not item['id'].strip()):
                raise ValueError('dialogue proposal requires exact id and topic')
            if 'topic' in item and item['topic'] != topic:
                raise ValueError('conflicting batch topics')
            key = (item['id'].lower(), topic.lower())
            if key in proposals:
                raise ValueError(f'duplicate proposed target: {key}')
            proposals[key] = item['es_new']

    # Test each topic separately: overlapping names remain visible to reviewers.
    candidates = [(topic, name, tc.word_re(name), tc.word_re(topic), responses)
                  for topic, responses in sorted(topics.items())
                  for name in diagnostic_origins.get(topic.lower(), [])]
    findings: list[JsonObject] = []
    skipped: list[JsonObject] = []
    suppressed: list[JsonObject] = []
    considered_actors: set[str] = set()
    seen: set[tuple[str, str, str, tuple[str, ...]]] = set()
    located: set[tuple[str, str]] = set()
    checked = 0
    for identifier, topic, who, current in lines:
        key = (identifier.lower(), topic.lower())
        if batches and key not in proposals:
            continue
        located.add(key)
        copy = (*key, current, tuple(who[field] for field in tc.SPEAKER_FIELDS))
        if copy in seen:
            continue
        seen.add(copy)
        target = dict(type='DialogueInfo', id=identifier, field='text', topic=topic)
        matches = by_key.get(key, [])
        if not matches or not any(row['en'] for row in matches):
            skipped.append(dict(target=target, reason='missing aligned English'))
            continue
        matches = [row for row in matches if row['es'] == align.esc(current)]
        if not matches:
            raise ValueError(f'stale Spanish alignment for {key}; run just align separately')
        if len({row['en'] for row in matches}) != 1:
            skipped.append(dict(target=target, reason='ambiguous aligned English'))
            continue
        row = matches[0]
        text = proposals.get(key, current)
        checked += 1
        for topic_es, topic_en, en_pattern, es_pattern, responses in candidates:
            if not en_pattern.search(row['en'].replace('\\n', ' ').replace('\\r', ' ')):
                continue
            if es_pattern.search(text):
                continue
            approximate = [response for response in responses if filter_compatible(who, response, profiles)]
            considered_actors.update(filters['speaker_id'] for filters in [who, *approximate]
                                   if filters['speaker_id'])
            eligible = [response for response in approximate if compatible(who, response, profiles)]
            if not eligible:
                if approximate:
                    suppressed.append(dict(target=target, topic_en=topic_en, topic_es=topic_es,
                        speaker=who, response_filters=approximate, reason='known actor eligibility conflict'))
                continue
            findings.append(dict(
                target=target, topic_en=topic_en, topic_es=topic_es,
                en=row['en'], es=text, speaker=who,
                compatible_response_filters=eligible,
                already_missing=not bool(es_pattern.search(current)),
                alignment_match=row['match'], en_sources=row['en_sources'],
                es_sources=row['es_sources']))
    if batches and set(proposals) - located:
        raise ValueError(f'proposal targets absent from live dialogue: {sorted(set(proposals) - located)}')
    if paths != inventory() or any(hashlib.sha256(path.read_bytes()).hexdigest() != digest
                                   for path, digest in hashes.items()):
        raise ValueError('diagnostic inputs changed during inspection')
    return dict(version=2, advisory=True, checked=checked, skipped=skipped,
                cell_pairing=cell_suggestions, cell_recovery=recovery, reviewed_pairing=reviewed,
                diagnostic_unmapped_topics=sorted(topic for topic in topics
                    if not diagnostic_origins.get(topic.lower())),
                suppressed=suppressed, actor_profiles={identifier: profiles.get(identifier,
                    dict(kind='unknown', known={}, unknown=list(NPC_FIELDS), copies=0))
                    for identifier in sorted(considered_actors)},
                skipped_books=skipped_books, count=len(findings), findings=findings,
                unmapped_topics=sorted(topic for topic in topics if not origins.get(topic.lower())),
                pairing_failures=[failure for failure in pairing_failures
                    if failure['topic_es'] in topics and not origins.get(failure['topic_es'].lower())],
                inputs={str(path): digest for path, digest in hashes.items()},
                limitations=[
                    'Supplied alignment is a snapshot; English master freshness is not certified.',
                    'Speaker compatibility ignores quest state, cell, rank, disposition and scripts.',
                    'NPC race/class/faction require source-copy agreement; missing/conflicting attributes remain unknown.',
                    'Known creatures require explicit speaker IDs on both lines and responses; NPC filters are ignored for them.',
                    'NPC sex is not inferred; explicit NPC dialogue sex filters are still compared.',
                    'All overlapping topic names are reported; engine link selection is not simulated.',
                    'Deleted records are skipped per source copy; plugin overrides are not resolved.',
                    'A mention does not prove an intended link. Review full context before editing.'])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--aligned', type=Path, default=ROOT / 'tmp/aligned.tsv')
    parser.add_argument('--src', nargs='+', type=Path)
    parser.add_argument('--en', nargs='+', type=Path)
    parser.add_argument('--batch', nargs='+', type=Path, default=[])
    parser.add_argument('--reviewed-pairs', type=Path, default=ROOT / 'topic-pairings.json')
    args = parser.parse_args(argv)
    try:
        result = inspect(args.aligned, args.src or sorted(p for p in (ROOT / 'src').iterdir() if p.is_dir()),
                         args.en or [ROOT / f'tmp/en/{name}.json'
                                     for name in ('Morrowind', 'Tribunal', 'Bloodmoon')],
                         args.batch, args.reviewed_pairs)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(f'missing-topic-links: {error}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
