## NNN. Every DELETED stub deletes every vanilla reference, matched by RefNum (2026-10-19)

Context: entry 203 made each DELETED interior carry the vanilla reference
list. The drift review of 347(9) recounted by RefNum and found 43 stubs
still short by 5674 references. The verifier had matched on refr_index
alone, and indices from different masters collide. 127 of the missing
references were persistent (NPCs such as `hecerinde`, `nine_toes` and
`Golena Sadri_a`, Imperial guards, doors, `key_nuncius2`,
`bk_BMtrial_unique`, `active_BM_karstaag`). OpenMW resolves a script's
`"id"->` by walking every interior, ghosts included
(apps/openmw/mwworld/worldmodel.cpp#getPtrByRefId), so a ghost copy
could answer a script instead of the clone's. Four references were owned
by an expansion master that the stub's plugin does not master
(`asciene rane`, the two `teleport_enabler`, ToddTest's three crates).

Decision: (1) A reference is identified by its RefNum, (owner file,
refr_index). A master's own references have `mast_index` 0; a plugin's
`mast_index` is 1-based into its own `masters` list. (2) For each
renamed interior, the union of every plugin's deleted RefNums covers
every live vanilla RefNum of the English cell. (3) A reference owned by
a master the stub's plugin lacks is deleted by a new DELETED stub of the
English name in the plugin that masters it: Tribunal "Ebonheart, Grand
Council Chambers" and "Dagoth Ur, Facility Cavern", Bloodmoon "Dagoth
Ur, Facility Cavern" and "ToddTest". OpenMW merges every file's record
of an interior name (apps/openmw/mwworld/store.cpp#Store<ESM::Cell>::load),
so the deletions add up. (4) The same plugin re-declares the Spanish
clone with the reference vanilla adds there, as a new reference of its
own, and the clone takes that master's cell data: `teleport_enabler` in
"Dagoth Ur, Complejo Caverna" (Tribunal and Bloodmoon), the three test
crates in "Prueba de Todd" (Bloodmoon). The Morrowind plugin puts
`exquisite_amulet_hlervu1` back in the Venim Manor clone. (5)
`just cell-stubs` is the gate.

Rejected: matching on refr_index alone (collides across masters);
deleting expansion references from the Morrowind plugin (it cannot name
a master it does not list).

Consequences: 5674 deleted references appended to 43 stubs, 4 new
stubs, 3 clone re-declarations; 0 stubs short of vanilla. Extends 203.
