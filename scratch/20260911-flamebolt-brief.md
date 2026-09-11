# Flamebolt family sweep (DECISIONS 183)

Owner decision 2026-09-11: the flame ammunition family uses "de llamas" on
every rung. The base rungs still say "de fuego" (left by DECISIONS 161).

## Records to rename (src/Espanol - Morrowind/14_Weapon.json)

| id | English | now | new |
|---|---|---|---|
| flame_bolt | Flame Bolt | Virote de fuego | Virote de llamas |
| flame arrow | Flame Arrow | Flecha de fuego | Flecha de llamas |
| flamestar | Flamestar | Estrella de fuego | Estrella de llamas |

Not in scope: `fireblade` "Cuchilla de fuego" (English is Fire, not Flame);
the Spell `flamebolt` "Llamarada" and the three `* flamebolt ring` records
(they follow the spell); "Espada de vidrio de fuego".

## Terms

`terms/core/collection.json` lists "Virote de fuego" and friends under the
`flamebolt.legacy` term and possibly others (rg for "de fuego" near
flame/Flame). Move the old form to `rejected` and put the new form in the
accepted forms, same shape as the `dire-flamebolt.weapon` entry. Run
`just lint` after; name rows must be 0. If lint needs a `.weapon` term for
the base items, add it on the dire-flamebolt model.

## Prose

The only prose hit is 28_Book.json "hechizos de flecha de fuego de
Barenziah": a spell in a story, not the ammunition. Leave it.
Check `ini/` and the Correccion plugin too (`rg -i "virote de fuego|flecha de
fuego|estrella de fuego" src ini`); anything referring to the ammo follows.

## STATUS.md

Add a run-log row (id `N-01` style is not used; look at the last rows and
follow their shape) with commit `(next commit fills)`, and remove the
"Flamebolt family" bullet from Deferred items.

## Checks

`sh scripts/pass6/checks.sh` must pass. Do not commit; report the diff
summary and the exact changed names.
