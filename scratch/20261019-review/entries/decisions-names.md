## NNN. Effect and label names left by the review: Rasgos, Levedad, Cerradura, ¡Ja! (2026-10-20)

Context: entry 359 left four names open for the owner.
- sTypeAbility and sBirthsignmenu1 said "Habilidades" for the ability
  list. The skills are "Habilidad" (sSkill), and both lists appear on the
  same screens: the character sheet (references/openmw f4bec414,
  apps/openmw/mwgui/review.cpp), the birthsign menu (birth.cpp) and its
  tooltips (tooltips.cpp).
- sEffectFeather said "Emplumar", a verb, where the English has a noun.
  The verb reads as covering something with feathers.
- sEffectLock "Cerradura" names the device, while Open is "Apertura", the
  act.
- Twelve "Ha!" Attack lines were split: eight said "¡Ja!" and four said
  "¡Ha!".

Decision: (1) The ability list is "Rasgos" (owner): sTypeAbility
"Rasgos", sBirthsignmenu1 "Rasgos:". No data/l10n copy names the list.
sTraits already says "Rasgos", but OpenMW never reads it (at f4bec414
it appears only in apps/opencs/model/world/defaultgmsts.cpp). A search
of every text found no other line that names the list's header. Prose that says
a race, sign or god "has abilities" keeps "habilidades".
(2) The Feather effect is "Levedad" (owner), a noun beside "Sobrecarga"
for Burden. Everything named for the effect follows: the GameSetting, the
Spells on the 152 rungs ("Levedad", "Levedad mayor", "Levedad
superior"), the potions with their quality words ("Poción de levedad de
calidad"), the Ahnassi journal line, the alteration lists in dialogue,
and bk_alchemistsformulary ("La levedad aligera la carga ..."). The
Feather Shield, Feather Belt and Feather Ring carry the Feather
enchantment (feather_en) on plain Imperial-shield, belt and ring meshes,
so they are named for the effect, not for feathers: "Escudo de levedad",
"Cinturón de levedad", "Anillo de levedad". Real feathers stay "pluma":
the Juicedaw ring and spell, the Ulm Juiceda scroll, Tern-Feather, the
cliff racer plumes, the feathered serpents.
(3) Lock stays "Cerradura" (owner). The effect is plainly about locks:
its magnitude is the lock level (sLockLevel "Nivel de cerradura"). Object
nouns already name effects, as "Escudo" does.
(4) Laughter is "ja" (194(2)). The four "¡Ha!" Attack lines
1100350952746527226, 53783046152005794, 2056722926397718930 and
25898138414280219 are "¡Ja!" like their eight siblings. The split was a
leftover, not variety. The High Elf "Hah!" 28931117591670927209 keeps
"¡Hah!" (owner).
(5) 817021084126393453 needs no change. Entry 359 said its wav says
"Tidings, citizen.", but the record plays Hlo_IF144, not Hlo_IF146, the
clip with those words. The note was stale.

Rejected: "Habilidades" for the ability list, which named two lists with
one word. "Emplumar", a verb that reads as covering with feathers.
"Cierre" for Lock, which reads as closing and as the Mexican word for a
zipper. "Cerrojo", a bolt, not the lock the effect sets. Keeping "¡Ha!"
as variety, because in Spanish the h is silent and the line stops reading
as a laugh.

Consequences: four commits, all by script with an expected-before check
and the clip gate. None of the lines is voiced or keep-listed.
- 58d65bd5 (STATUS A242): 2 GameSettings.
- eabded95 (STATUS A243): 24 records. These are 1 GameSetting, 3 Spells,
  4 potions, 3 enchanted items, 1 journal line, 11 dialogue lines (4 + 7
  twins) and 1 book.
- ffd1397b (STATUS A244): 4 Attack lines.
- c9d9ca51 (STATUS A245): no text.

No spell-allow row used only these words (331(8)). terms/core gains
abilities.ui, feather.effect and lock.effect. Each matches only
English forms that cannot catch a kept name, because lint never excuses
a name:
- abilities.ui matches "Abilities:". A bare "Abilities" would catch the
  Spell names Gaenor's Abilities and Divine Abilities.
- feather.effect matches the potion, spell and item forms and "burden,
  feather". A bare "Feather" would catch the Juicedaw names and
  Tern-Feather.
- lock.effect matches "Lock Level". A bare "Lock" would catch "Perg.
  rompecerrojos de Ekash" and the Num Lock and Scroll Lock keys.

Their provenance is "partial", and their limitation names this draft
until the entry has a number. Then decision_refs takes that number,
provenance becomes "documented", and `just term-index` regenerates
terms/decisions.md.

Left for the owner, unchanged:
- The Dispel description's "No afecta a habilidades, enfermedad,
  maldiciones ...", where "abilities" is the Ability spell type.
- The ability Spell names "Habilidades de Gaenor", "Habilidades
  divinas" and "Habilidad fantasmal".
