# Mining Patch for Purists' object changes: brief (2026-10-23)

Patch for Purists 5.0.7 (PfP, `references/pfp/`) changes NPC, creature
and spell records. DEC-0475(1) lets a corrections row change a few fields
of them; `python3 -m tools.pfp.leads diff --object-chunks <dir>` writes one
item per record whose PfP change touches those fields. Each item is a lead.
Decide for each one whether the game's own data proves a slip our log
(`layers/core/tables/corrections.tsv`) should correct, and if so, write
the rows. PfP's change and its notes are never evidence; they tell you
where to look. Copy nothing from PfP but the facts the game's data
confirms; PfP's licence forbids reusing its work.

## The item

Each chunk holds up to 15 items, Creatures, then Npcs, then Spells:

- `type`, `id`: the record, its id as the masters spell it.
- `master`: the last English master that defines it. Its values are the
  vanilla ones, and core keeps them (DEC-0348(3)).
- `english_name`, `core_name`, `core_plugin`: the English name, core's
  Spanish name and the core plugin that holds the record.
- `changed`: PfP's changes to the fields a row may change, one per field
  or flag bit, with the vanilla and PfP values. Judge these only.
- `unknown_ids`: ids PfP brings in that no master holds, such as a
  `PfP_*` script.
- `record`: the vanilla fields that give context (race, class, faction,
  rank, flags, script, head, services, mesh; for a creature its sound,
  type, soul and blood; for a spell its type, flags, cost and effects).
- `other_pfp_changes`: PfP's other changes to the record, for context
  only: stats, AI values, inventory, spells and the like are tuning or
  wait (DEC-0475(1)). A list shows the entries only one side has.

The tool already leaves out what the engine ignores
(`tools/build/objects.py#inert`): services of an NPC with AUTO_CALCULATE
(the engine takes its class's), the cost of a spell with AUTO_CALCULATE
(the engine computes it), and a creature sound the engine already borrows
from the first creature with the same mesh. It also leaves out fields no
row may change, such as creature services and the BLOCKED flag.

## Research

- The masters: `tmp/en/{Morrowind,Tribunal,Bloodmoon}.json` (large; use
  `rg` or a short Python read with `tools.tree.english.load`). The last
  master that defines the id decides.
- Core: `rg -l '"id": "<id>"' layers/core/plugins/*/*_Npc.json` (and
  `*_Creature.json`, `*_Spell.json`). A base-game record lives only in
  `Morrowind (es)`, in its last-expansion shape; an expansion's own
  record lives in that expansion's plugin (DEC-0200, DEC-0202). Names
  are Spanish; every other value equals the master.
- Siblings: records with the same mesh (`"mesh": "<mesh>"` in the
  Creature records), the same family of ids (`kagouti_*`,
  `centurion_spider_*`, `absorb * [ranged]`), or for an NPC the same
  class, faction and role. A value the siblings all share and this record
  lacks is evidence; a spread of values is design.
- Dialogue, scripts and quests naming the record: `rg -n -i '<id>'` in the
  masters finds its scripts, the lines it speaks (`speaker_id`) and the
  filters that test it. `just ctx DialogueInfo <info id>` prints a line
  with its filters, neighbours and quest journals. A line that names the
  NPC's trade, rank or race is evidence.
- Who else is affected: a class, faction or rank change also changes
  which lines the NPC says, since lines filter on `speaker_class`,
  `speaker_faction` and rank. List those lines and check none becomes
  unreachable or starts to fire wrongly (DEC-0433(3)).
- The engine: `references/openmw/` (commit f4bec41). Cite the source
  file and function, such as
  `apps/openmw/mwclass/npc.cpp#Npc::getServices` (services),
  `apps/openmw/mwclass/creature.cpp#Creature::getSoundIdFromSndGen` (sound
  generators), `apps/openmw/mwmechanics/spellutil.cpp#calcSpellCost`
  (spell cost), `apps/openmw/mwworld/esmstore.cpp#ESMStore::validate`
  (unknown ids and effect arguments are dropped) or
  `apps/openmw/mwworld/cellstore.cpp` (a PERSISTENT actor's corpse stays).
- PfP's intent: search `references/pfp/Docs/` for the id or name. Read
  the claim, then check it against the game's data; the notes and the
  data sometimes disagree.

## The bar (DEC-0475(2))

An object's slip is proven by the game's own data:

- its own id, name or mesh (a spell named "Absorb Luck" that absorbs
  Agility);
- its siblings of the same mesh or family;
- a dialogue line, script or quest naming it (a quest that needs the
  corpse's loot, a line that names the NPC's trade);
- an engine rule cited from OpenMW's source.

A change the engine ignores is no fix: `out`, reason `not-a-bug`.
DEC-0433(3) and (4) hold: a fix that makes another line unreachable goes
to the owner, and so does a pattern repeated across many records.

Out of scope:

- stats, AI values, autocalc, meshes, icons, prices, speeds and weights
  (tuning), and item lists, spell lists, enchantments and travel (they
  wait, DEC-0475(1));
- a fix that needs a record only PfP adds, such as a `PfP_*` script or
  faction (`pfp-only`, DEC-0470(3));
- a name change: that is text (DEC-0431(6)).

## Known patterns

The survey of PfP's object changes found these repeated patterns. Give
each item of one the same `group` label and the verdict `owner`, reason
`pattern`, unless the item has its own evidence beyond the pattern:

- "services vs class trade line": Mage and Healer Service NPCs that gain
  or lose spell, training or spellmaking services to match their class's
  "my trade" line.
- "creature sound generator": a creature with a blank or other sound
  generator that the engine does not fill from a same-mesh sibling (the
  tool already left out those it does fill).
- "creature disease script": a diseased creature gaining a disease script
  like its siblings'.
- "nolore script": Dreamers and worshippers gaining the `nolore` script.
- "class swap": Witchhunters made Ordinators or Necromancers, and similar
  class changes across a group of generic NPCs.

Two survey patterns never reach these chunks, since DEC-0475(1) leaves
their fields out: weapons with a silver mesh but no SILVER flag (weapon
flags) and the ash vampires' service mask (creature services). If a
reviewer meets either, it is `out`, reason `other`, note "outside
DEC-0475(1)".

## Verdicts

One per item:

- `log`: the data proves a slip and a row shape below fixes it. Give the
  rows.
- `owner`: the data proves a slip, but the fix makes another line
  unreachable (DEC-0433(3)) or the slip is a repeated pattern
  (DEC-0433(4)). Say which in `owner_why`, give the `group`, and give the
  rows you'd log.
- `out`: give the reason, one of `design`, `tuning`, `text`, `pfp-only`,
  `no-evidence`, `not-a-bug`, or `other` with a note.

A verified item keeps `type` and `id` from the chunk and adds `verdict`,
`reason`, `owner_why`, `group`, `note` and `rows`; `leads.py import`
reads them. An object item has no `topic` and no `core_id`: ids are never
renamed.

## Rows

A row has the log's columns: `field`, `was`, `now`, `wrong`, `evidence`
(see the header of `layers/core/tables/corrections.tsv`). Also give
`shape`:

- `leaf`: one value. Npc: `class`, `faction`, `data.rank`, `script`,
  `head`. Creature: `sound`, `data.soul`, `blood_type`,
  `data.creature_type`, `script`. Spell: `data.cost`, or one key of one
  effect, such as `effects[0].attribute`. `was` is the master's value as
  JSON and `now` a value of the same JSON type; `""` clears a faction,
  script or sound.
- `flag-bit`: one bit of a flags string, `flags.PERSISTENT` or
  `ai_data.services.<NAME>` (the names are
  `tools/build/objects.py#SERVICES`), with `was` and `now` true or false.
  One row per bit; every other bit, an unknown hex one included, stays.
- `other`: no supported shape (an effect added or removed, a creature's
  services). Log it anyway, with the shape named; the orchestrator weighs
  extending the tool.

Rules:

- `id` is spelled as the masters and core spell it.
- The `corrections` check refuses an id the masters lack (the engine
  would clear it without a word), a head of another race or sex, a rank
  the faction lacks, a value no master uses in that field, an effect
  argument the effect does not take, and a change the engine ignores.
  Check these before you log.
- `wrong` and `evidence` are plain ASCII English. Cite record ids, script
  names, lines and OpenMW source paths. Never name PfP in them.
