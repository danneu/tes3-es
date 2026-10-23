"""The object records a correction may change: Npc, Creature and Spell.

DEC-0475(1) lets a corrections row change a few leaf fields of these
records; every other field is tuning or waits. `FIELDS` lists them per type
as tes3conv paths; it is the one list the generator, its check and the
Patch for Purists leads (tools/pfp/leads.py) read.

Two kinds of row:

- A leaf row (`class`, `data.rank`, `effects[0].attribute`) takes the
  master's value as was and a value of the same JSON type as now.
- A bit row (`flags.PERSISTENT`, `ai_data.services.OFFERS_SPELLS`) names
  one bit of a flags string, with booleans for was and now. It sets or
  clears that bit only, so every other bit, an unknown hex one included,
  stays as core has it: correct by construction, where a whole-string row
  could drop a bit by mistake. tes3conv reads a flags string in any order
  and writes it in bit order with unknown bits last as hex, so `with_bit`
  writes that order too.

The engine facts behind the checks (references/openmw f4bec414):

- A later plugin replaces the whole record
  (apps/openmw/mwworld/store.cpp#TypedDynamicStore::load), so the plugin
  carries core's record, Spanish name included, changed only in the
  logged fields. Order inside the file is free.
- `ESMStore::validate` (apps/openmw/mwworld/esmstore.cpp) silently clears
  an NPC's unknown faction or class and a creature's unknown script, and
  drops an effect's attribute or skill the effect does not take. So an id
  a row brings in must exist in the masters (`ref_problem`).
- Some changes do nothing (`inert`): an NPC with AUTO_CALCULATE takes its
  services from its class (apps/openmw/mwclass/npc.cpp#Npc::getServices);
  a spell with AUTO_CALCULATE has its cost computed
  (apps/openmw/mwmechanics/spellutil.cpp#calcSpellCost); a creature
  without sound generators of its own borrows those of the first creature
  with its mesh (apps/openmw/mwclass/creature.cpp#Creature::getSoundIdFromSndGen).
  DEC-0475(2): a change the engine ignores is no fix.

This module reads no file: the check and the leads tool pass it the
masters' records (`Masters`), so `just build` still reads no English dump.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
import re
from typing import Any

Record = dict[str, Any]
Step = str | int

# Any list position in a `FIELDS` path.
INDEX = -1
# The record flags a bit row may set or clear, and the bit order tes3conv
# writes them in (components/esm3: DELETED 0x20, PERSISTENT 0x400,
# IGNORED 0x1000, BLOCKED 0x2000).
RECORD_FLAGS: tuple[str, ...] = ('DELETED', 'PERSISTENT', 'IGNORED', 'BLOCKED')
# The AI services bits in bit order (components/esm3/loadnpc.hpp, Weapon
# 0x1 to Repair 0x20000), as tes3conv names them.
SERVICES: tuple[str, ...] = (
    'BARTERS_WEAPONS', 'BARTERS_ARMOR', 'BARTERS_CLOTHING', 'BARTERS_BOOKS',
    'BARTERS_INGREDIENTS', 'BARTERS_LOCKPICKS', 'BARTERS_PROBES', 'BARTERS_LIGHTS',
    'BARTERS_APPARATUS', 'BARTERS_REPAIR_ITEMS', 'BARTERS_MISC_ITEMS', 'OFFERS_SPELLS',
    'BARTERS_ENCHANTED_ITEMS', 'BARTERS_ALCHEMY', 'OFFERS_TRAINING', 'OFFERS_SPELLMAKING',
    'OFFERS_ENCHANTING', 'OFFERS_REPAIRS')
# A flags string's path, the bits a row may change and every bit tes3conv
# names there, in bit order.
BITS: dict[str, dict[tuple[Step, ...], tuple[tuple[str, ...], tuple[str, ...]]]] = {
    'Npc': {('flags',): (('PERSISTENT',), RECORD_FLAGS),
            ('ai_data', 'services'): (SERVICES, SERVICES)},
}
EFFECT_KEYS: tuple[str, ...] = ('magic_effect', 'skill', 'attribute', 'range', 'area',
                                'duration', 'min_magnitude', 'max_magnitude')
# The leaf fields a row may change, per type (DEC-0475(1)); the bit rows of
# `BITS` come on top.
LEAVES: dict[str, tuple[tuple[Step, ...], ...]] = {
    'Npc': (('class',), ('faction',), ('data', 'rank'), ('script',), ('head',)),
    'Creature': (('sound',), ('data', 'soul'), ('blood_type',), ('data', 'creature_type'),
                 ('script',)),
    'Spell': (('data', 'cost'),) + tuple(('effects', INDEX, k) for k in EFFECT_KEYS),
}
TYPES: frozenset[str] = frozenset(LEAVES)
# The record type an id-valued field names (`ref_problem`).
REFS: dict[tuple[str, tuple[Step, ...]], str] = {
    ('Npc', ('class',)): 'Class', ('Npc', ('faction',)): 'Faction',
    ('Npc', ('script',)): 'Script', ('Npc', ('head',)): 'Bodypart',
    ('Creature', ('script',)): 'Script', ('Creature', ('sound',)): 'Creature',
}
# The fields whose value is one of a fixed list: now must be a value the
# masters hold there.
ENUMS: frozenset[tuple[str, tuple[Step, ...]]] = frozenset(
    {('Creature', ('data', 'creature_type')), ('Creature', ('blood_type',))}
    | {('Spell', ('effects', INDEX, k)) for k in ('magic_effect', 'skill', 'attribute', 'range')})
# Fields a row may leave empty: no id is brought in.
OPTIONAL: frozenset[tuple[Step, ...]] = frozenset({('faction',), ('script',), ('sound',)})
HEX = re.compile(r'0x[0-9a-fA-F]+')


class Missing:
    """No value at a path."""

    def __repr__(self) -> str:
        return 'nothing'


MISSING = Missing()


def get_at(value: Any, path: tuple[Step, ...]) -> Any:
    """The value at `path`, or MISSING."""
    for step in path:
        if isinstance(step, int):
            if not isinstance(value, list) or not 0 <= step < len(value):
                return MISSING
        elif not isinstance(value, dict) or step not in value:
            return MISSING
        value = value[step]
    return value


def set_at(value: Any, path: tuple[Step, ...], new: Any) -> None:
    """Replace the existing value at `path`, or append it when `path` names
    the next index of a list (the caller checked one of them holds)."""
    for step in path[:-1]:
        value = value[step]
    if isinstance(value, list) and path[-1] == len(value):
        value.append(copy.deepcopy(new))
    else:
        value[path[-1]] = copy.deepcopy(new)


def path_text(path: tuple[Step, ...]) -> str:
    """('filters', 0, 'value') -> 'filters[0].value'."""
    out = ''
    for step in path:
        out += f'[{step}]' if isinstance(step, int) else ('.' if out else '') + step
    return out


def pattern(path: tuple[Step, ...]) -> tuple[Step, ...]:
    """`path` with each list position as `INDEX`."""
    return tuple(INDEX if isinstance(step, int) else step for step in path)


def bit_of(kind: str, path: tuple[Step, ...]) -> tuple[tuple[Step, ...], str] | None:
    """(the flags string's path, the bit's name) when `path` names a bit a
    row of `kind` may change, else None."""
    if len(path) < 2 or not isinstance(path[-1], str):
        return None
    allowed = BITS.get(kind, {}).get(path[:-1])
    return (path[:-1], path[-1]) if allowed and path[-1] in allowed[0] else None


def allowed(kind: str, path: tuple[Step, ...]) -> bool:
    return pattern(path) in LEAVES.get(kind, ()) or bit_of(kind, path) is not None


def fields_text(kind: str) -> str:
    """The fields a row of `kind` may change, for a problem line."""
    out = [path_text(p).replace(f'[{INDEX}]', '[N]') for p in LEAVES[kind]]
    out += [f'{path_text(p)}.<{"|".join(bits) if len(bits) < 4 else "bit"}>'
            for p, (bits, _order) in BITS.get(kind, {}).items()]
    return ', '.join(out)


def tokens(flags: Any) -> list[str]:
    """The names and hex parts of a tes3conv flags string."""
    return [t for t in (s.strip() for s in str(flags or '').split('|')) if t]


def with_bit(flags: str, name: str, on: bool, order: tuple[str, ...]) -> str:
    """`flags` with bit `name` set or cleared and every other part kept, in
    tes3conv's order: named bits in bit order, hex parts last."""
    parts = [t for t in tokens(flags) if t != name] + ([name] if on else [])
    rank = {n: i for i, n in enumerate(order)}
    return ' | '.join(sorted(parts, key=lambda t: (t not in rank, rank.get(t, 0))))


def flag_problem(flags: Any, order: tuple[str, ...]) -> str:
    """Why a flags string holds a part tes3conv does not name, or ""."""
    bad = [t for t in tokens(flags) if t not in order and not HEX.fullmatch(t)]
    return f'{" | ".join(bad)} is not a flag here' if bad else ''


def read(kind: str, rec: Record, path: tuple[Step, ...]) -> Any:
    """The value at `path`: a bit row's boolean, or the leaf; MISSING when
    the record has no such field."""
    bit = bit_of(kind, path)
    if bit is None:
        return get_at(rec, path)
    flags = get_at(rec, bit[0])
    return MISSING if not isinstance(flags, str) else bit[1] in tokens(flags)


def write(kind: str, rec: Record, path: tuple[Step, ...], value: Any) -> None:
    bit = bit_of(kind, path)
    if bit is None:
        set_at(rec, path, value)
        return
    flags_path, name = bit
    set_at(rec, flags_path, with_bit(str(get_at(rec, flags_path)), name, bool(value),
                                     BITS[kind][flags_path][1]))


def value_problem(kind: str, path: tuple[Step, ...], was: Any, now: Any) -> str:
    """Why was and now do not fit the field, or "": booleans on a bit row;
    elsewhere neither null, now of was's JSON type, a count not below 0."""
    if bit_of(kind, path) is not None:
        if not isinstance(was, bool) or not isinstance(now, bool):
            return 'a flag bit row holds true or false in was and now'
        return ''
    if was is None or now is None:
        return 'an object row changes a value: was and now are not null'
    if type(was) is not type(now):
        return f'now {now!r} is not a {type(was).__name__} like was'
    if isinstance(now, int) and now < 0:
        return f'now {now} is below 0'
    return ''


# --- the masters -------------------------------------------------------------------

# The record types `Masters` reads.
INDEXED: frozenset[str] = TYPES | {'Class', 'Faction', 'Script', 'Bodypart', 'SoundGen',
                                   'Enchanting'}


@dataclass
class Masters:
    """What the checks need from the English masters, the last master's
    record of each id; ids lower case, as the engine compares them."""
    records: dict[tuple[str, str], Record] = field(default_factory=dict)  # TYPES only
    master: dict[tuple[str, str], str] = field(default_factory=dict)  # which master
    ids: dict[str, set[str]] = field(default_factory=dict)  # by type
    ranks: dict[str, int] = field(default_factory=dict)  # faction -> rank count
    heads: dict[str, tuple[str, bool]] = field(default_factory=dict)  # head -> race, female
    creatures: list[str] = field(default_factory=list)  # in load order
    sound_gens: set[str] = field(default_factory=set)  # creatures with sound generators
    values: dict[tuple[str, tuple[Step, ...]], set[Any]] = field(default_factory=dict)
    takes: dict[str, set[str]] = field(default_factory=dict)  # attribute/skill -> effects

    def add(self, rec: Record, name: str = '') -> None:
        """Index one master record; a later master's record replaces it."""
        kind = str(rec.get('type'))
        iid = str(rec.get('id') or '').lower()
        self.ids.setdefault(kind, set()).add(iid)
        if kind == 'Faction':
            names = rec.get('rank_names') or []
            self.ranks[iid] = max((n + 1 for n, r in enumerate(names) if r), default=0)
        elif kind == 'Bodypart':
            data = rec.get('data') or {}
            if data.get('part') == 'Head' and data.get('bodypart_type') == 'Skin':
                self.heads[iid] = (str(rec.get('race') or '').lower(),
                                   'FEMALE' in tokens(data.get('flags')))
            else:
                self.heads.pop(iid, None)
        elif kind == 'SoundGen' and rec.get('creature'):
            self.sound_gens.add(str(rec['creature']).lower())
        if kind in ('Spell', 'Enchanting'):
            for effect in rec.get('effects') or []:
                for key in ('magic_effect', 'skill', 'attribute', 'range'):
                    self.values.setdefault(('Spell', ('effects', INDEX, key)), set()).add(
                        effect.get(key))
                for key in ('attribute', 'skill'):
                    if effect.get(key) not in (None, 'None'):
                        self.takes.setdefault(key, set()).add(str(effect.get('magic_effect')))
        if kind not in TYPES:
            return
        if kind == 'Creature':
            if (kind, iid) not in self.records:
                self.creatures.append(iid)
            self.values.setdefault(('Creature', ('data', 'creature_type')), set()).add(
                (rec.get('data') or {}).get('creature_type'))
            self.values.setdefault(('Creature', ('blood_type',)), set()).add(
                rec.get('blood_type'))
        self.records[(kind, iid)] = rec
        self.master[(kind, iid)] = name

    def record(self, kind: str, iid: str) -> Record | None:
        return self.records.get((kind, iid.lower()))

    def has(self, kind: str, iid: str) -> bool:
        return iid.lower() in self.ids.get(kind, set())


def build(masters: list[tuple[str, list[Record]]]) -> Masters:
    """The index of the masters' records, given as (name, records) in load
    order."""
    out = Masters()
    for name, records in masters:
        for rec in records:
            if rec.get('type') in INDEXED:
                out.add(rec, name)
    return out


def sound_source(rec: Record, masters: Masters) -> str:
    """The creature whose sound generators the engine plays for `rec`, or
    "" for the generic ones: its own (its `sound` creature, else itself)
    when it has any, else those of the first creature in load order with
    its mesh (apps/openmw/mwclass/creature.cpp#Creature::getSoundIdFromSndGen)."""
    own = str(rec.get('sound') or rec.get('id') or '').lower()
    if own in masters.sound_gens:
        return own
    mesh = str(rec.get('mesh') or '').lower()
    if not mesh:
        return ''
    for iid in masters.creatures:
        other = masters.records[('Creature', iid)]
        if iid == own or str(other.get('sound') or '').lower() == own:
            continue
        if str(other.get('mesh') or '').lower() == mesh:
            source = str(other.get('sound') or iid).lower()
            return source if source in masters.sound_gens else ''
    return ''


def inert(kind: str, before: Record, after: Record, path: tuple[Step, ...],
          masters: Masters | None) -> str:
    """Why the engine ignores a change of `path` from `before` to `after`
    (one record), or "". Without the masters, the sound rule is not tried."""
    if kind == 'Npc' and path[:2] == ('ai_data', 'services') \
            and 'AUTO_CALCULATE' in tokens(before.get('npc_flags')):
        return ('the NPC has AUTO_CALCULATE, so the engine takes its services from its class '
                '(apps/openmw/mwclass/npc.cpp#Npc::getServices)')
    if kind == 'Spell' and path == ('data', 'cost') \
            and 'AUTO_CALCULATE' in tokens((before.get('data') or {}).get('flags')):
        return ('the spell has AUTO_CALCULATE, so the engine computes its cost '
                '(apps/openmw/mwmechanics/spellutil.cpp#calcSpellCost)')
    if kind == 'Creature' and path == ('sound',) and masters is not None \
            and sound_source(before, masters) == sound_source(after, masters):
        return (f'the engine already plays the sounds of '
                f'{sound_source(before, masters) or "the generic generators"} '
                '(apps/openmw/mwclass/creature.cpp#Creature::getSoundIdFromSndGen)')
    return ''


def ref_problems(kind: str, rec: Record, paths: list[tuple[Step, ...]],
                 masters: Masters) -> list[str]:
    """Why the record as the rows leave it names something the masters do
    not hold, for the fields at `paths` (the rows'), or nothing: an id the
    engine would clear (`REFS`), a head of another race or sex, a rank the
    faction lacks, an enum value no master uses, an effect argument the
    effect does not take."""
    out: list[str] = []
    for path in paths:
        key = (kind, pattern(path))
        value = get_at(rec, path)
        target = REFS.get(key)
        if target is not None and not (value == '' and path in OPTIONAL):
            if not isinstance(value, str) or not masters.has(target, value):
                out.append(f'{path_text(path)} {value!r} is no {target} of the masters')
            elif target == 'Bodypart':
                head = masters.heads.get(value.lower())
                race = str(rec.get('race') or '').lower()
                female = 'FEMALE' in tokens(rec.get('npc_flags'))
                if head is None:
                    out.append(f'head {value!r} is no head body part of the masters')
                elif head != (race, female):
                    out.append(f'head {value!r} is a {"female" if head[1] else "male"} '
                               f'{head[0]} head, not a {"female" if female else "male"} {race} one')
        if key in ENUMS and value not in masters.values.get(key, set()):
            out.append(f'{path_text(path)} {value!r} is a value no master uses there')
    if kind == 'Npc' and any(p in (('faction',), ('data', 'rank')) for p in paths):
        faction = str(rec.get('faction') or '').lower()
        rank = (rec.get('data') or {}).get('rank')
        if masters.has('Faction', faction) and isinstance(rank, int) \
                and not 0 <= rank < masters.ranks.get(faction, 0):
            out.append(f'rank {rank} is not a rank of faction {rec.get("faction")}')
    if kind == 'Spell':
        for n in sorted({p[1] for p in paths if p[0] == 'effects' and isinstance(p[1], int)}):
            effects = rec.get('effects') or []
            if n >= len(effects):
                continue
            effect = effects[n]
            for key in ('attribute', 'skill'):
                takes = str(effect.get('magic_effect')) in masters.takes.get(key, set())
                if takes != (effect.get(key) not in (None, 'None')):
                    out.append(f'effects[{n}]: {effect.get("magic_effect")} '
                               f'{"takes" if takes else "takes no"} {key}, but the {key} is '
                               f'{effect.get(key)!r}')
    return out

