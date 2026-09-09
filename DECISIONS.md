# Decisions

Append-only log of choices that shape the translation, one entry per
decision, newest last. Record a decision here when it affects more than one
record or will come up again; a choice local to one record goes in that
record's `"_note"`. Terms themselves live in `glossary.tsv` (this log says
why and when they were settled); standing rules live in `GUIDELINES.md`
(this log is their history). Never edit an old entry: add a new one and set
the old entry's Status to "superseded by N".

Template:

    ## N. Title (YYYY-MM-DD)
    Context: what came up, with numbers if they mattered.
    Decision: what we chose.
    Consequences: tooling, files, follow-ups the choice created.
    Status: proposed | applied (commit) | superseded by N.

## 1. Keep Spain Spanish and tú (2026-09-03)
Context: upstream uses vosotros (421), coger (343), "vale" (70); tú 766 vs usted 6.
Decision: keep castellano and tú; do not introduce usted or Latin American forms.
Consequences: GUIDELINES "Variety" section.
Status: superseded by 39.

## 2. Keep upstream Title Case in names until a dedicated pass (2026-09-03)
Context: 94% of multiword names are Title Case ("Cofre de Madera"); standard Spanish and Bethesda's official localizations use sentence case. Switching touches 4812 name rows and needs a proper-noun table.
Decision: match the upstream for now; sentence case is ROADMAP pass 6, one mechanical commit.
Consequences: case-only fixes in earlier passes normalize toward Title Case, not away from it.
Status: superseded by 26.

## 3. Deliberate misspellings are protected by a list, not by judgment per run (2026-09-03)
Context: illiterate letters, drunk slurring, hissing daedra and seseo dialect would be "corrected" by any scripted pass.
Decision: `spell-nofix.txt` names the records; every scripted pass skips them; they are edited by hand only, and each carries a `_note`.
Consequences: 27 records; hand review done against the English (ee14d04).
Status: applied (d9fcd0e).

## 4. Topic ids are renamed only through a tool (2026-09-03)
Context: the engine links a topic when its id appears verbatim, accent-sensitive, in dialogue text. Fixing a misspelled word in text silently breaks the link unless the topic id changes with it.
Decision: `scripts/rename_topic.py` is the only way to rename a topic; it updates AddTopic refs and the topic file. Filters that name a class/race/faction are left alone (f6df938).
Consequences: 11 topic renames in the spelling pass; more in pass 2.
Status: applied.

## 5. Script text is authoritative; OpenMW compiles it (2026-09-03)
Context: tes3conv preserves compiled script bytecode and never recompiles, so a text edit does not change what the vanilla engine runs. OpenMW compiles every script from source at load time.
Decision: this project targets OpenMW; editing MessageBox/Choice literals and cell/topic names in `Script.text` is enough. Tools print a notice; `rename_cell.py --no-scripts` exists for vanilla targets.
Consequences: GUIDELINES "What never changes".
Status: applied (3f6155a).

## 6. Translator notes live in the JSON as "_note" (2026-09-03)
Context: rationale was scattered in scratch files and commit messages; front matter was considered.
Decision: any key starting with "_" on a record is editor-only; `just build` strips it. Free text for people, not read by scripts.
Consequences: `split.py` strips in dump and join; `just unpack` drops notes, so never re-unpack over an edited src/.
Status: applied (bae2d43).

## 7. yurt -> yurta (2026-09-03)
Context: hunspell flagged 128 uses; RAE spelling is yurta; 54 Spanish cell names carry the word.
Decision: yurta everywhere, cell names included. The 54 deleted English-named cell records keep their names, since the engine needs them to match the originals it removes.
Consequences: `scripts/rename_cell.py` written for this; yurta in spell-allow (hunspell lacks it); glossary line.
Status: applied (30e0d58).

## 8. Miner Arobar is a given name (2026-09-03)
Context: the inventory read "Miner" as a Redoran rank and proposed "Minero Arobar".
Decision: Miner is the councilor's first name (NPC id "miner arobar"); kept as in English, like other proper names.
Consequences: Miner in the permanent allowlist; glossary line; one journal title corrected back (266edc6).
Status: applied (448d9fd).

## 9. "lords" as a common noun is "señores" (2026-09-03)
Context: 39 records used "lords" inside Spanish sentences ("los Lords Daédricos"); the rest of the corpus says señores.
Decision: señores/Señores wherever lords is a Spanish plural noun. "Lord" as a title before a name (Lord Vivec) stays, as upstream does. Señores vs Príncipes Daedra for the plural-of-title is open for pass 3.
Consequences: topic "Lords Daedra" -> "Señores Daedra"; 46 replacements; 6 lint rows for "los Lord Daedra".
Status: applied (e81a271).

## 10. Chest, Crate, Jug and Common are pass 3 term decisions, not pass 2 errors (2026-09-03)
Context: the glossary report listed "Arcón" for Crate and "Botella" for Jug among errors, but each is a term with several live renderings (Cofre/Baúl/Arcón is a three-way tie).
Decision: pass 2 fixes only what the English alone settles; contested terms wait for pass 3 so one decision drives one rename pass.
Consequences: ROADMAP pass 3 items.
Status: applied (e73e745).

## 11. Plugin copies of one record carry the same Spanish (2026-09-03)
Context: several journal entries and GameSettings existed with English or divergent Spanish in the Bloodmoon plugin, which loads last and therefore overrode the translated text.
Decision: when the same record id exists in more than one plugin, all copies get the best text; a fix is not done until every copy agrees.
Consequences: `just en <id>` without a type shows every copy; sWerewolf* settings, six journal titles and two entries unified.
Status: applied (3fb0648, 4aaf332, dfa4f18).

## 12. Deliberately English strings are allowlisted with a reason, never translated (2026-09-03)
Context: sMagicBound*ID and atronach-id GameSettings are engine record ids (translating them breaks summons); key-name captions, in-world languages, developer test records and Argonian names like On-Wan are English on purpose.
Decision: those words live in permanent sections of `spell-allow.txt` with a reason per line; the "untranslated" section is only for work still to do and must trend to empty.
Consequences: 19 words moved; the untranslated section is pruned after every batch.
Status: applied (448d9fd).

## 13. English loanwords in Spanish prose are translated, with two exceptions (2026-09-03)
Context: warlock, drakes, Master/Mistress, Manor, Emperor, Friar, Chaplain, Shaman, Coven, Scarab, River, Monarch and similar appeared inside Spanish sentences.
Decision: Brujo, draques, Maestro/Maestra, Mansión, Emperador, Fraile, Capellán, Chamán, Aquelarre, Escarabajo, Río, Monarca, following the majority form already in src. Kept: "phenomena/noumena" (philosophical Latin) and Cell names upstream left English.
Consequences: glossary lines per term; Buoyant Armiger -> Boyante Armiger across the corpus.
Status: applied (03b2502, d735200).

## 14. Manor follows the cell name, not one word (2026-09-03)
Context: entry 13 said Manor -> Mansión. The live cells say "Ald-ruhn, Feudo Sarethi" (every Ald-ruhn manor is Feudo) and "Mournhold, Mansión Velas".
Decision: prose naming a manor uses the word its cell uses; the glossary line lists both. Corrects entry 13 for this term only.
Consequences: "Feudo Sarethi", "Mansión Velas" in dialogue; glossary variants.
Status: applied (03b2502).

## 15. Quality adjectives on potion names agree with the implied "Poción" (2026-09-04)
Context: "Fortalecer Agilidad Barato" and 16 siblings had a masculine adjective; "Restaurar Salud Barata", "Resistencia al Fuego Barata" and every "Poción de X <adj>" name were feminine. The quality-graded Fortify names drop "Poción" because the full name exceeds the 31-character limit.
Decision: the quality adjective (Barata, Normal, Exclusiva, ...) is feminine in every potion name, agreeing with the implied Poción rather than the nearest noun.
Consequences: 17 Alchemy renames; `_note` on p_fortify_agility_c; `scripts/typecheck.py` accepts the "Poción"-less names.
Status: applied.

## 16. "Chest" is Cofre, and the mesh-family split goes (2026-09-04)
Context: 468 name rows contain Chest, split Cofre 216 / Baúl 118 / Arcón 108 / Cómoda 25. The split is not random -- upstream gave each mesh its own word (com_chest_02 = Baúl, de_p_chest_02 = Arcón, de_r_chest_01 = Cofre) -- but the English calls all of them "Chest", so the distinction is invented.
Decision: Cofre for Chest and every compound (Wooden, Small, Large, Old, Ancient, Ornate Dwemer, Salyn Sarethi's). Chest of Drawers stays Cómoda, and the Armor "Chest of Fire" stays Peto de Fuego because its English deliberately says Chest, not Cuirass.
Consequences: 226 records renamed; glossary variants Cómoda, Pecho (the body sense) and Peto keep the two exceptions quiet. One name passed 31 characters and was shortened by hand (see entry 25).
Status: applied.

## 17. "Common" is the quality tier Común, not Normal (2026-09-04)
Context: the clothing tier reads Común 51 / Normal 59 across names. The 21 Common Ring and Common Amulet records were uniformly Común and had never been in the glossary, so "Normal" was only ever the clothing half of the tier.
Decision: Común for every Common item, agreeing in number (Camisa Común, Pantalones Comunes). Normal is freed for the potion grade, where entry 15 already uses it.
Consequences: 52 clothing renames; the jewellery is untouched; five glossary lines flipped and Common Ring / Amulet / Belt / Left Glove / Right Glove added.
Status: applied.

## 18. Armour head nouns: Casco, Grebas, Guantelete, Brazal (2026-09-04)
Context: four slots had two live words each. Helm/Helmet: Casco 46 / Yelmo 25 names. Greaves: Grebas 15 (base game) / Canilleras 12 (expansions). Gauntlet: Guantelete 21 / Guante 22 -- but Guante is Glove, 27 Clothing records, so "Guante Izq. del Puño Óseo" named both. Bracer: Muñequera 25 / Brazal 2, and a muñequera is a sports wristband.
Decision: Casco (both English words; the Helm/Helmet split is editorial, not a distinction), Grebas, Guantelete, Brazal. Cuirass stays Coraza, which was already uniform.
Consequences: 25 + 12 + 22 + 25 renames. Guantelete is four characters longer than Guante, so seven names use the upstream abbreviation "Guant."; Brazal is three shorter than Muñequera and un-abbreviates four names. Slave's Bracer stays Esposa, a deliberate shackle pun, as a glossary variant.
Status: applied.

## 19. Claymore is Mandoble (2026-09-04)
Context: six claymores were left as "Claymore" and five were called "Espada Larga", which is Longsword -- ten other weapons already use that name.
Decision: Mandoble, the Spanish greatsword word and Bethesda's in Skyrim. Ice Blade of the Monarch keeps Espada de Hielo, being a name rather than a kind.
Consequences: 11 renames; the Longsword collision is gone. typecheck.py already accepted mandoble for the "sword" kind.
Status: applied.

## 20. Belt is Cinturón; Cinto is the length variant (2026-09-04)
Context: Cinturón 55 names / Cinto 11. The 11 are one set -- the ten Sanguine belts and Linus Iulus's -- and six of them pass the 31-character limit as Cinturón ("Cinturón Artes Marciales Sanguíneo" is 34), so upstream's shorter word was deliberate.
Decision: Cinturón is canonical and is what prose uses; Cinto is an accepted variant, used only where 31 characters bite, and the Sanguine set stays uniformly Cinto rather than splitting mid-set.
Consequences: zero renames; the glossary line carries Cinto as a variant so the checker stays quiet. Any future name that overflows may reach for the same variant.
Status: applied.

## 21. "Sanguíneo" agrees with the effect, not the item (2026-09-04)
Context: the 54 Sanguine items are named "Belt of Sanguine Denial" in English: the adjective belongs to the effect, which is itself a Spell name. Five Spanish names agreed with the item instead ("Zapatos de Salto Sanguíneos").
Decision: the adjective agrees with the effect noun, so the item name contains the Spell name verbatim, as the English does.
Consequences: five renames; one of them, "Cinto Artes Marciales Sanguíneas", is 32 characters and was abbreviated by hand (see entry 25). The rule is not expressible in glossary.tsv, so it lives here.
Status: applied.

## 22. Daedra Lord and Daedric Prince are rendered 1:1 (2026-09-04)
Context: the English itself uses both, about 70 Lord to 30 Prince. The Spanish had "Lord(s) Daedra" 49 (English word left in), Señor(es) Daedra 12, Príncipe(s) Daedra 26. Entry 9 settled the plural common noun but left the singular title open.
Decision: Daedra Lord -> Señor Daedra, Daedric/Daedra Prince -> Príncipe Daedra, feminine where the prince is ("la Señora Daedra Azura"). No unification onto one word: the English distinction is carried, not erased.
Consequences: glossary lines added now; the 49 "Lord Daedra" rows are prose and are rewritten in pass 5, not here.
Status: proposed; applied in pass 5.

## 23. Rusted is Oxidado, correcting the glossary (2026-09-04)
Context: the glossary said Rusted -> Herrumbrado, a word the corpus uses twice against Oxidado's 39 names and 4 prose uses. The wrong line produced 30 of the lint rows on its own.
Decision: Oxidado. Corrects the glossary line, not the translation.
Consequences: two renames (Rusty Dwemer Key, Rusted Riekling Blade); 30 lint rows resolved.
Status: applied.

## 24. Goldbrand and Eltonbrand are a matched pair, pending a better one (2026-09-04)
Context: "brand" here is the archaic word for a blade, so neither Marca (a cattle brand) nor upstream's Estigma (a stigma) is right; the two names existed in both renderings and did not match each other.
Decision: Marca Dorada and Marca de Elton for pass 3, so the pair is consistent and one word governs both. A truer rendering goes on the pass-5 artifact list.
Consequences: two renames; glossary line for Eltonbrand added.
Status: applied; revisit in pass 6.

## 25. A name that passes 31 characters is abbreviated, never re-worded (2026-09-04)
Context: the engine shows 31 characters of an item name, and entries 16-19 lengthened four head nouns (Cofre, Guantelete, Mandoble) while shortening two (Grebas, Brazal). Eight names came out over the limit, and eight abbreviated ones now fit unabbreviated.
Decision: keep the decided word and shorten the rest of the name the way upstream already does -- the "Guant." abbreviation for Guantelete, dropping a preposition ("Cofre Abastos Gremio de Magos"), never by picking a different head noun. Where the decided word is shorter, the abbreviation is undone.
Consequences: `glossary.py fix` skips and lists any name it would push over 31 instead of writing it. Seven gauntlets took "Guant."; the Mages' Guild supply chest dropped its "de"; four bracers and three Sanguine rings were un-abbreviated. Each carries a `_note` where the choice is not obvious.
Status: applied.

## 26. Sentence case for names, run right after pass 3 (2026-09-04)
Context: entry 2 kept upstream Title Case ("Zapato Común") and deferred sentence case to the last pass. With the term pass done and lint clean on names, the prose passes are next, and they quote item names; writing them against final casing avoids a second correction round.
Decision: names switch to standard Spanish sentence case ("Zapato común", "Espada de hierro") as ROADMAP pass 4, one mechanical commit driven by a proper-noun table, before any prose work. glossary.tsv converts in the same commit.
Consequences: ROADMAP passes renumbered (prose is 5, flavor is 6); GUIDELINES "Names" to be rewritten when the pass lands; the "Deferred convention changes" section is folded into pass 4.
Status: applied (286ea7a, f8841de), with the demonym half decided by entry 30.

## 27. Nordic Fur is Piel Nórdica (2026-09-04)
Context: upstream named nine pieces of the set "de Cuero Nórdico" and the left gauntlet "de Piel Nórdica"; pass 3 had matched the odd one to the majority.
Decision: the set is fur, the winter base of Solstheim, so Fur -> Piel and all ten pieces say "Piel Nórdica". Cuero stays for leather (Netch Leather).
Consequences: 10 Armor renames; glossary line "Nordic Fur".
Status: applied.

## 28. Terms are checked against the English, not the majority (2026-09-04)
Context: entry 27 fixed "Nordic Fur" only after noticing that pass 3 had settled it on a 9-to-1 count instead of on the English word. A re-read of every glossary line and every settled term against what the English says (scratch/20260904-majority-sweep.md) turned up seventeen more that the majority rule would never have caught, because the wrong rendering was the only one live.
Decision: the English settles a term; the corpus count only breaks a tie between renderings that are both defensible. Applied: Colovian Fur Helm -> Casco de Piel Coloviano (fur, not cuero); Bloodworm Helm -> Casco del Gusano de Sangre (a bloodworm is a worm, not worm's blood); Her Hand's ... -> de Su Mano (Almalexia's title is singular, as Spell:her_hand already said); Peach Glass Pot/Bowl -> Cristal Melocotón (peach is a colour, not brown); Spell "Hide" -> Ocultarse (the verb, not a hiding place); Dreugh Wax -> Cera de Dreugh (cerumen is earwax); Bonemeal -> Harina de Hueso (meal is ground bone, and Pasta de Hueso is Bonemold); Scuttle kept as the English word (barrena is a drill bit, read off the nautical verb); Horn Lily (Bulb) -> Lirio Cornudo (a lily is a lirio, not a lila); Holly Berries -> Bayas de Acebo (bare Bayas dropped the holly and collided with Comberry); Fearsome Grahl -> Grahl Temible (miedoso means frightened); Corky -> the guar's pet name, kept as in English; Dwemer Coherer -> Cohesor Dwemer, matching its Powered sibling; Beaker -> Probeta (Jarra is Mug); Cup (misc_com_wood_cup_01) -> Taza; Rusty Dwemer Key -> Llave Oxidada Dwemer (entry 23 said this was applied; it was not); and Gateway -> Portal (entry 29).
Consequences: 17 terms, about 250 name and text fields, 7 topic renames and 4 cell renames; glossary lines added or corrected for each, including a "Rusty" line, since the "Rusted" line alone never matched it. Wickwheat ("Maíz torcido" for a wheat) was left for the owner. The sweep's ASK list -- Bonemold, Goblet/Cup, Bolt, Fabricant, the plant ingredients, the faction ranks and a dozen more -- is untouched and stays open.
Status: applied (cb3905b, 4e27f70, 75c2a13).

## 29. Gateway is Portal, and the inn's cells and topics move with it (2026-09-04)
Context: "Pasarela" (a catwalk or footbridge) rendered Gateway in 68 rows: the Sadrith Mora inn, its haunt, "Gateway to Morrowind" at Seyda Neen and "gateway to Bal Ur" at Suran. Unlike the rest of the sweep this one was not a name-field edit: the word is a Cell name and two topic ids, so the engine's identifiers had to move with the prose.
Decision: Portal. Gateway Inn -> Posada del Portal, Gateway Haunt -> Aparición del Portal (matching the topic, which is what the surrounding prose already says), Gateway to Morrowind -> Portal a Morrowind.
Consequences: 4 Cell renames through rename_cell.py (8 door destinations, 4 path grids, 7 info cell filters, 2 Cell/NotCell filter ids) and 2 topic renames through rename_topic.py; 110 text and name occurrences rewritten so every mention spells the topic ids exactly. Four prose uses of "portal" elsewhere (a Bloodmoon maze gate, a portal to Sovngarde, one to Mournhold, one in a Skull Crusher legend) will now hyperlink to the inn's topic once the player knows it; judged acceptable, as the previous id was never a common word.
Status: applied (75c2a13).

## 30. Sentence case is applied, and demonyms are lower case everywhere (2026-09-04)
Context: entry 26 settled sentence case for names but left four questions open: the demonyms and race adjectives (36 rows of the proper-noun table, worth 125 more names), "Sanguíneo/a" (33 names, the Daedric Prince's name used as a brand), the four Temple ranks the table protected as titles, and the 44 rows the groundwork marked AMBIGUOUS. The prose capitalizes the demonyms thousands of times, so deciding them for names alone would have split the corpus.
Decision: names convert to sentence case, and demonyms and race adjectives are lower case in names AND in prose, as standard Spanish writes them ("espada dwemer", "casco nórdico"). Spanish lowercases nationality nouns too ("los daneses"), so a race name used for a people follows the rule ("los dunmer", "un nórdico"); a race word inside an organization's name keeps its capital through that phrase ("Legión Imperial", "Culto Imperial", "Ciudad Imperial"), not through the word. "Sanguíneo/a" lowercases with them. The Temple ranks used adjectivally (Apóstol, Templar, Templares, Inquisidor) leave the protected table: ranks and offices are common nouns. Of the AMBIGUOUS rows, Norte/Sur/Este/Oeste, Propylon, Santo, Ordenanza and Skaal lowercase (prose already writes all of them lower case, except Ordenanza, which follows the ranks); San/Santa, Casa, Imperio, Gremio, Templo, Legión, Consejo, Ministerio, Censo, Morag/Tong, Almsivi, Ysmir, Armiger, Wyrd, Nerevarine, Nirn, Anuad, Molagmer, Ícaro, Aegis, Stalhrim and the roman numerals keep their capital.
Consequences: 4625 name and rank_name fields and 101 glossary.tsv rows converted, then 21 more names and 12 hand corrections after review; 8312 prose replacements in 4441 records through the new scripts/demonyms.py. GUIDELINES "Names" rewritten; the proper-noun and exception tables carry the decision, so both scripts are idempotent. No topic was renamed: the engine matches a topic id in text case-insensitively, so a casing pass breaks no link. 126 topic ids still spell a demonym with a capital ("cultura Imperial", "ruinas Dwemer"); making them match the prose is cosmetic and was left for the owner.
Status: applied.

## 31. Sweep leftovers decided with the owner (2026-09-04)
Context: the majority sweep (entry 28) left ASK items where the English did not settle the term alone. Reviewed one at a time.
Decision: Wickwheat -> Trigo de mecha (wick is mecha; upstream "Maíz torcido" was corn). Fabricant -> Fabricado (a thing fabricated; "Fabricante" is a manufacturer); Hulking -> descomunal. Whimsy rule: match the English register; translate the sense of transparent compounds, keep opaque coinages and proper names, and leave bolder renderings to pass 6.
Consequences: topic "maíz torcido" -> "trigo de mecha"; 14 Creature, 2 Alchemy, 1 Spell and ~9 prose rows for Fabricant; glossary lines. Further items append to this entry's successors.
Status: applied.

## 32. Bonemold is "de hueso" in names and "pasta de hueso" in prose (2026-09-04)
Context: 22 armor pieces said "de hueso", the bow, arrow and bolt "de pasta de hueso"; the truer form overflows 31 characters on four names, and prose already calls the material "pasta de hueso" 17 times.
Decision: item names use "de hueso"; prose discussing the material keeps "pasta de hueso". A documented split, not a rename.
Consequences: 3 Weapon renames; glossary line with the prose variant.
Status: applied.

## 33. Coined names use Spanish word formation (2026-09-04)
Context: reviewing Marshmerrow, Wolfsbane and Heartwood raised the fairness question: the English gets one-word coinages and the Spanish was degrading to "X de Y" glosses ("Perdición de lobos", "Corazón de la madera") or a wrong real word ("Malvavisco", the candy).
Decision: the rule now in GUIDELINES "Names": real word -> real word; transparent coinage -> Spanish coinage by a native pattern (verb+noun, -era plant suffix); "X de Y" as last resort; opaque coinages kept. Dialect-neutral words preferred (Pantanera, not Marismera, for a Mexican reader). Bonemold (entry 32) and Wickwheat ("Trigo de mecha", a crop-name shape) stand; Wickwheat may become "Trigomecha" in pass 6.
Consequences: Marshmerrow -> Pantanera (5 names, topic, 47 prose uses with article agreement), Wolfsbane -> Matalobos (2 names, 12 prose), Heartwood -> Corazón de madera (1 name, 1 prose); glossary lines.
Status: applied.

## 34. Four faction ranks corrected against their sense (2026-09-04)
Context: the majority sweep flagged rank names never scoped by pass 3: Primate rendered Cardenal while dialogue said Primado; Gallant as Galán (a ladies' man); Ringleader and Mastermind swapped on the Thieves Guild ladder.
Decision: Primate -> Primado, Gallant -> Gallardo, Ringleader -> Cabecilla, Mastermind -> Cerebro.
Consequences: 4 rank_names in 04_Faction.json; 4 Imperial Cult ladder lines and 1 Thieves Guild line in dialogue; glossary lines.
Status: applied.

## 35. Five sweep ASK items settled: Virote, ínfima, Veta, muerto, Cuchilla evasiva (2026-09-04)
Context: five entries from the ASK list of `scratch/20260904-majority-sweep.md`, each one where the corpus said a term two ways or said it with a word that means something else. Bolt was "Saeta" on 18 weapons and "Virote" on one (bm huntsmanbolt), with 16 dialogue rows calling crossbow ammunition "saetas"; Petty Soul Gem was "banal" against a tier ladder of menor/común/mayor/grande; Raw Adamantium was "Adamantio crudo" on 14 mineable rocks while the Raw Ebony and Raw Glass rocks are "Veta de X"; the Raw Ebony rocks themselves split 7 "Veta de ébano" against 5 `_colony` copies saying "Ébano en bruto"; Dead Rat/Scamp/Guar were "Mortecino" while Dead Adventurer/Hero/Smuggler are "muerto"; and Jinkblade was "Cuchilla evasiva" twice, "Espada evasiva" once and dropped entirely on adamantium_shortsword_db.
Decision: Bolt -> Virote (the exact word for crossbow ammunition; saeta is an arrow, and Dart keeps Dardo), with masculine agreement, so "Saeta horrenda" becomes "Virote horrendo" and "Saeta orca" becomes "Virote orco". Petty Soul Gem -> "Gema de alma ínfima", the smallest rung of ínfima/menor/común/mayor/grande, since banal means trivial rather than small. Raw Adamantium -> "Veta de adamantio", following the rock-container pattern of Raw Ebony and Raw Glass; "en bruto" stays the Ingredient form, and adamantium has no ingredient. The five `_colony` Raw Ebony rocks join the other seven as "Veta de ébano". Dead -> muerto/muerta with agreement: "Rata muerta", "Bribón muerto", "Guar muerto". Jinkblade -> "Cuchilla evasiva" everywhere, matching the silver family, where every "-blade" is a Cuchilla; Jinksword stays "Espada evasiva".
Consequences: 44 name fields (18 Weapon bolts, 1 MiscItem, 14 + 5 Container rocks, 4 Creature, 2 Weapon jinkblades) and 16 DialogueInfo text rows ("saetas" -> "virotes", "una saeta" -> "un virote"). glossary.tsv gains Bolt, Petty Soul Gem, Raw Adamantium, Dead Rat/Scamp/Guar and Jinkblade lines; the Flamebolt, Viperbolt, Dart of Judgment and Raw Ebony lines were corrected to match. "Adamantium Jinkblade of Wounds" is 40 characters spelled out, so it is abbreviated to "Cuchilla evasiva adam. heridas" (30) per entry 25; "adam" needs a spell-allow.txt line the way "Guant" has one. `just lint` reports no name-field divergences; the new Bolt line adds 18 prose rows to the report, where books use "bolt" for an arrow or a door latch, the same noise the Master, Staff and Chest lines already produce.
Status: applied.

## 36. Cliff Racer -> Riscazor, Berserker kept as a loanword (2026-09-04)
Context: upstream invented "Guñazú" (59 uses) with no link to the English, and rendered Berserker as "Luchador Salvaje", losing the rage sense. Bethesda's Spanish for Online and Legends uses "Asolador de acantilados", which overflows 31 characters on the blighted variant; the owner prefers a good short coinage over copying other games.
Decision: Cliff Racer -> Riscazor (risco + azor, by the entry 33 rule), plural riscazores. Berserker -> "berserker", the loanword Spanish fantasy already uses, invariable in gender; Denmother -> "Matriarca berserker"; the Orc power Berserk -> "Frenesí".
Consequences: topics "guñazú", "plumas de guñazú", "luchadores salvajes" renamed; 3 Creature + 1 Ingredient + 1 Clothing names and 52 prose uses for Riscazor; 9 Npc, 3 Creature, 2 Weapon, 1 Spell names and 15 prose uses for berserker; both words allowlisted.
Status: applied.

## 37. The remaining plants read off the English get coinages (2026-09-04)
Context: after entry 33, five plants still carried a wrong real word or a gloss. Reviewed one at a time with the owner.
Decision: Scathecraw -> Quemabuche (quema + buche, the plant that scathes the craw). Roobrush -> Zarzarrú (zarza + a Spanish-spelled roo; Bermejal and Matarroja were rejected, the first because Mexicans do not know bermejo, the second because it would read as a sibling of Matalobos; ESO's "Rastrojo" was considered and rejected as a basic dictionary word, though its "-rojo" is a happy accident). Kreshweed / Kresh Fiber -> Hierba kresh / Fibra de kresh (the opaque half stays, as in the English; upstream "Jaramago" was hedge mustard). Hackle-lo stays "Palma-lo": upstream already coined it by our rule. Fire Petal -> Pétalo de fuego (1:1; the English settled it, no question asked).
Consequences: topic "ulcera" -> "quemabuche"; 1 Ingredient, 2 Container names, 1 prose use; glossary and allowlist lines.
Status: applied.

## 38. Other Spanish translations are consulted, never copied (2026-09-04)
Context: Bethesda's Spanish for Online, Skyrim and Legends, and the Spanish fandom wiki, settle many of the same terms ("Asolador de acantilados" for Cliff Racer, "Rastrojo" for Roobrush, "Ira del berserker"). They are useful for seeing how a term was read and what a Spanish player may already know.
Decision: those sources are informative only. A term is decided by this project's rules (entries 28 and 33): match the English register, prefer a Spanish coinage where the English has a unique or playful word, and never settle for a basic dictionary word just because another game did. Agreement with them is a bonus, not a goal; a rejected official term is noted in the glossary line so nobody re-proposes it.
Consequences: GUIDELINES "Names" bullet; Riscazor and Zarzarrú stand over the official forms.
Status: applied.

## 39. Target variety is neutral Latin American Spanish, Mexican tie-break (2026-09-04)
Context: entry 1 kept the upstream's castellano (vosotros 421, coger 343, "vale" 70) because no pass had reached prose yet. The owner's readers are Latin American, Mexican first. Naturalness (the prose pass) is dialect-relative: "coge el dinero, vale" is natural castellano and unnatural for a Mexican, so every prose rewrite done under the old target would be touched twice.
Decision: the target is "español latino neutro", the dubbing and game-localization standard: Latin American Spanish that avoids regionalisms, with Mexican usage as the tie-breaker when varieties disagree. Not Mexican slang. Concretely: ustedes replaces vosotros (with the verb moving to third person plural), the peninsular lexicon is replaced (coger -> tomar/agarrar, vale -> "está bien"/"de acuerdo", and the rest of `variety-lexicon.tsv`), tú stays as the informal address (entry 1's second half stands; usted for particular formal speakers is a flavor choice for the whimsy pass, not a migration item). The present perfect for recent past and leísmo are NOT migrated globally: both are understood everywhere and a blanket rewrite would do more harm; the prose pass handles a line only when it sounds off.
Vosotros and the reverential vos ("vos sois", "vuestra merced") keep one deliberate use: as the archaic or sacred register that Latin American readers know from the Bible and dubbed period drama. They are allowed where the English itself marks register (thee, thou, ye, sermon voice): the 36 Lessons, Tribunal and Daedric speech, prophecies, ancient books. They are not used to mark foreigners or Imperials: that would split shared guard and greeting lines by race, be impossible to keep consistent, and carry overtones the project does not want. The migration must otherwise be complete, since a stray vosotros in a guard's line reads as a bug, not flavor.
Consequences: new ROADMAP pass 5 "Variety", before prose; the old passes 5 and 6 become 6 and 7 (earlier entries that say "pass 5" mean prose and "pass 6" mean whimsy). `scripts/variety.py` and `just variety` report peninsular usages; `variety-lexicon.tsv` holds the word list; `variety-keep.txt` lists the records that keep the archaic register, in the format of `spell-nofix.txt`, each with a reason, and every scripted pass skips them. GUIDELINES "Variety" rewritten. Names get the same lexicon sweep (few hits expected); the whimsy pass already follows the Mexican tie-break (entry 33).
Status: applied (pass 5 closed 2026-09-04: 665 dialogue lines, 67 script records, 147 mixed items, 135 books and the follow-up batches through the reviewed-batch workflow; entries 40 to 42 record what the pass taught).

## 40. Calques are errors; a fix may restructure its clause (2026-09-04)
Context: the variety pilot (30 dialogue lines, Sonnet writes, Opus verifies) produced a dispute over "Fuimos tomados totalmente por sorpresa" (minimal edit, English passive kept) against "Nos tomaron totalmente por sorpresa"; the brief said to change only what the flag forced, which protected the calque. The owner: avoiding calques is a top-level rule for all translation work, not a prose-pass nicety.
Decision: a calque (English word order, passive, possessive, article, literal idiom or verb-for-verb rendering) is an error even when every word is correct. Any pass that touches a line may restructure the clause it sits in to remove one; "minimal change" never means keeping the English shape. Untouched lines are still the prose pass's job (ROADMAP 6), so a pass does not go hunting for calques outside the lines it edits.
Consequences: GUIDELINES gets a "No calques" section above everything else; the variety brief says a flagged fix may de-passivize or reorder its clause; pilot disputes 2 and 3 resolved for the restructured reading. Pilot outcome: 25 accepted, 2 corrected, 3 disputed, so Sonnet-first with Opus verification is the workflow for pass 5.
Status: applied.

## 41. Disputes are decided by a full-line review, and the rules learn from them (2026-09-04)
Context: the dialogue variety pass (665 lines) left 38 disputes between writer and reviewer. A Fable subagent re-read every disputed line with its English and full context, free of the brief's default tables. Result: writer 0, reviewer 12, third rendering 26. Twenty-four lines carried a second defect both models had seen and left alone because the brief said "change the flag and nothing else": mistranslations ("te lo recordaré" for "I'll remember you", "reponer" for "spare", "te olvidará" for "forgive"), gender slips, dropped words.
Decision: the 38 decisions applied as written, except three where the chosen wording dropped a live topic link ("beneficio", "mi amigo", "enfermedad"), where the link phrase was kept and the rest of the decision stands; "arena" was an incidental match and was forced. Rules changed: (1) GUIDELINES "No calques": a meaning error is never out of scope; an agent rewriting a clause fixes every error in that clause and notes errors elsewhere in the line. (2) Brief coger table by sense: bare "Toma"/"Ten" for something handed over, quitarle for taking off a person, sacar for taking ore or goods out, llevarse or quedarse con for carrying off or keeping; tomar only for routes and payment. (3) Brief vale table by discourse function: "está bien" concession, "bueno" recap or opening, "bien"/"listo" completion, "¿verdad?"/"¿no?" for the tag "right?". (4) Lexicon: coste, camarero, cuneta, "ir a por", "hasta que no", "una vez" without "que". (5) GUIDELINES "Variety": a rank vocative does not switch to usted. About 30 of the 38 disputes would not recur under these rules; the rest are line-level taste, and the reviewer reporting them is the intended outcome.
Consequences: 40 records (twins included); `scratch/20260904-dialogue-disputes.md` holds every decision with its justification; `just ctx` built so reviewers get English, speaker, filters, journal, neighbours, twins and protected phrases in one call.
Status: applied.

## 42. Address inside books follows the characters; usted upward (2026-09-04)
Context: the book pass (135 books) left 13 disputes; seven turned on how characters address each other. Entry 39 said "do not introduce usted", a rule written for NPCs speaking to the player, and the writers applied it inside novels, producing "su majestad, ¿estás en lo cierto?", a contradiction to a Mexican ear. Two Barenziah volumes had already gone to usted, so the corpus was split.
Decision: the tú rule is about the player: NPC lines and letters to the player stay tú everywhere. Between characters in a book, address follows the relationship and the register the English marks: tú between equals, kin, friends and downward; usted upward where the English is deferential; vos/vosotros only in the archaic register. Honorifics are the fossilized "Su Majestad" / "Su Alteza" / "Su Excelencia" / "Su Señoría" or bare "Majestad", always with third-person agreement, never "Vuestra Majestad" outside the archaic register. One form per ordered pair per book, and a fix that changes a pair's address brings the pair's other lines along. Also decided: the 13 disputes as reviewed (6 writer, 1 reviewer, 6 third rendering; `scratch/20260904-book-disputes.md`); "haber de" for obligation, "llevar razón" and "atracar" for a hold-up join the lexicon; the topic-link check no longer runs on books, since books are never hyperlinked and the pronoun "vos" matched the town of Vos in 26 chunks.
Consequences: GUIDELINES "Variety" bullet; a sweep over the books this pass had migrated to tú-plus-honorific (the 2920 series, heavy armor 4, speechcraft 4, hand to hand 5, marksman 4, Conjuration 3 leaves the keep list); a "haber de" batch of about 120 records.
Status: applied.

## 43. Verminous Fabricant is "Fabricado verminoso" (2026-09-04)
Context: all nine uses of "abichado" translate Verminous Fabricant: seven
Creature names, one Alchemy name and one MagicEffect description. "Abichado"
is a regionally marked adjective for an animal or wound infested with
parasites. The record contexts contain no infestation. Later lore identifies
the Verminous as an extinct reptilian creature that Sotha Sil recreated with
flesh and metal. Later Spanish Elder Scrolls material independently uses
"verminoso"; this is informative under entry 38 rather than controlling.
Decision: Verminous Fabricant -> Fabricado verminoso. "Verminoso" preserves
the extinct creature's name and the unusual register of the English.
"Fabricado" remains as settled in entry 31.
Consequences: 7 Creature names, 1 Alchemy name and 1 MagicEffect description;
glossary and glossary-fix entries updated; "verminoso" allowlisted because
hunspell es_ES does not recognize the species epithet.
Status: applied.

## 44. Headings inside book text follow the names' sentence case (2026-09-04)
Context: pass 4 sentence-cased every Book `name`, but the title, part and
chapter lines inside the `text` field kept the upstream Title Case, so the
inventory read "Un baile en el fuego, cap. 1" and the open book "Un Baile en
el Fuego, Capítulo I". 251 books were affected.
Decision: every heading line inside a book (title, part, chapter, volume,
the lowercase part after a colon) takes the same sentence case as names,
with the same proper-noun tables; bylines, datelines and ALL-CAPS headings
(scroll incantations, a few shouted titles) stay as written. A title cited
inside prose is prose and is left to the prose pass.
Consequences: `scripts/book_headings.py` (dry-run by default, `--apply`);
251 records, 41 of them in the skip lists done by hand; one pass 4 residue
found on the way (names whose small words stayed capitalized, "Un juego En
La cena") is fixed in the same wave.
Status: applied.

## 45. DialogueInfo records are keyed by topic; duplicated vanilla ids are real (2026-09-04)
Context: the roadmap listed two DialogueInfo ids that exist twice with
different content and asked whether to split them. Both are vanilla: Bethesda
reused 98 INFO ids under a second topic in Morrowind.esm, and the engine and
tes3conv key an INFO inside its DIAL group. Until now `align.py` collapsed
each such id to one row, so for about 30 of them `just en` and `just ctx`
showed the English of the other copy, and `batch apply` refused the id.
Decision: the ids stay as the ESM has them. The record identity in the tools
is (type, id, topic): `align.py` writes a `topic` column, `en.py` and
`ctx.py` print every copy under its topic, `batch.py` matches on
`meta.topic` and refuses an ambiguous item that lacks it. The one wrong copy
found so far (Neminda's Ascenso line, which carried the Thieves Guild
requirements text) is fixed; the other 97 ids are audited copy by copy
against their own English before the prose pass starts.
Consequences: commits 1c2310a and ac54a19; `scratch/20260904-duplicate-ids.md`
holds the audit; earlier passes that judged one of the 30 mismatched pairs
from `just en` may have judged against the wrong English, which the audit
also catches.
Status: applied; audit in progress.

## 46. Ranks, offices and member nouns are common nouns in prose (2026-09-04)
Context: pass 4 sentence-cased every name and rank_names entry, so the
inventory read "Botas del apóstol" while the line that hands them over said
"las Botas del Apóstol", and prose kept the upstream's English habit:
"el Maestro Aryon", "los Ordenanzas", "el Emperador", 6274 occurrences in
3124 records, split against itself (asesino 168 lower / 7 upper, mago
353 / 220). Standard Spanish writes ranks and titles lower case, also before
a name and in the vocative; Bethesda's own Spanish localizations do the
same. Brief: `scratch/20260904-rank-words.md`.
Decision: every faction rank, class name, civil, military and religious
title and member noun goes lower case in prose ("el adalid", "los
ordenanzas del Templo", "el maestro Aryon", "el capitán Carius", "el
emperador", "Sí, capitán"). The capital survives at the start of a
sentence; in the English loans Lord, Lady and Armiger; in the fossilized
treatment formulas (Su Majestad, Su Alteza, Su Excelencia, Su Señoría,
bare Majestad/Alteza); in San/Santa before a name; in the epithets
Nerevarine and Encarnado ("el encarnado" would read as "the red one"); and
in every phrase the proper-noun table protects: organizations (Gremio de
Magos, Guardia Real, Boyantes Armiger, Sacerdotes Disidentes, Orden de los
Vigías), god names and epithets (Señora de la Misericordia, Príncipe
Daedra, Rey de los Gusanos, Reina Loba), personal epithets (Celarus el
Sabio), and "los Tribunos" for the three god-kings. An NPC name that begins
with its title keeps that capital as the first word of a label, so label
and prose diverge on purpose ("Duque Vedam Dren" over his head, "el duque
Vedam Dren" in speech). Rejected: keeping capitals as a game-flavor
convention; it loses because names already went lower case and the corpus
would stay split forever. Adalid lowercases like any office; "el Emperador"
lowercases because the tolerated absolute-use capital cannot be mechanized
without dragging Rey and Duque along.
Consequences: `scripts/ranks.py` (modelled on demonyms.py, table-driven,
`--apply`); 5912 occurrences in 3031 records by script plus 128 by hand in
skip-list books (three archaic-register deity lines kept); 48 topic ids
renamed; four prose-only glossary rows lowercased (señor daedra, príncipe
daedra); GUIDELINES paragraph under the sentence-case bullets; an
adversarial review of the diff by a second reviewer (about 2300
occurrences read in context plus full mechanical sweeps) found 169 wrong
occurrences in two systematic classes, both fixed: rank words inside
quoted cell names and deity or personal epithets (Pabellón del Gobernador,
Sotha Sil el Mago, Reyes Cercenados; 23 phrase rows added) and rank words
after a hyphen, which the sentence-start test had treated as a sentence
boundary (Lord-mago, maestra-maga). Viuda, Gentilhombre, Jefe and
Prestamista joined the word list on the way (d889f77 and after).
Status: applied.

## 47. Leísmo is normalized: lo/la for direct objects, le for the indirect (2026-09-04)
Context: entry 39 left leísmo alone as "understood everywhere". A count over the whole corpus (`scratch/20260904-leismo.md`) found 5389 le/les occurrences: 2944 genuine datives, 677 le for a masculine person object, 502 le/les for a feminine or plural object, 929 with a verb that takes both objects. For the very verbs concerned the corpus already writes lo/la/los/las 2315 times against le/les 1223, so the leísta lines are a minority inside a corpus that is otherwise etymological, and a Mexican reader hears "matarle" as bookish or peninsular.
Decision: direct objects take lo/la/los/las, indirect objects le/les, in every record. Verbs that admit both (ayudar, seguir, obedecer, creer, escuchar, oír, llevar, dejar, hacer) convert by default and keep le only where the English shows an indirect object. le stays in genuine datives, datives of possession ("le salvó la vida"), impersonal "se le / se les", fixed expressions ("le va bien", "le tengo miedo") and llamar in the naming sense ("se le llama Stalhrim"). Leísmo de cortesía does not arise: NPCs speak tú. Rejected: entry 39's "only when it sounds off", which spreads the same defect over every prose batch with no written criterion.
Consequences: `scripts/leismo.py` (modelled on ranks.py) reports every candidate with a class; `--apply` rewrites the unambiguous class, the rest goes to `scratch/20260904-leismo-check.tsv` and the prose batches finish it inside their lines. Records in spell-nofix.txt and variety-keep.txt are untouched. The rule joins the prose brief.
Status: applied (see git log for the scripted commit).

## 48. Pass 6 is batched by journal quest, then by topic, one book per unit (2026-09-04)
Context: the first pass 6 item asked for a batching unit. A survey (`scratch/20260904-batching.md`) counted 34471 DialogueInfo (6609 journal entries, 27857 spoken lines, of which 9501 attach to one of 668 quests through their filters and 18356 to no quest) and 579 distinct books. 77% of quests span more than one topic and 950 of 2191 spoken topics mix lines of two or more quests.
Decision: a quest's spoken lines and journal entries form one unit; the lines that attach to no quest are grouped by Dialogue topic; every book is its own unit; a unit over 40 records is split into ordered parts of 25 to 40. That gives about 1645 units covering every record once. Order of work: Morrowind main quest, Morrowind side quests, generic Morrowind topics, Tribunal, Bloodmoon, Correccion journals, books; Voice barks (about 190 units) go last and may be deferred. One unit is one chunk of the `translate-batches` workflow; Sonnet writes dialogue and journal units, Opus writes books, Opus verifies everything (entry 40). Rejected: pure topic units, same cost, but no reviewer would see a storyline whole.
Consequences: `scripts/prose_report.py` (`just prose-report`) emits the variety-style report a unit needs and `--write-plan` the full plan; `batch.py extract` chunks it as before. The brief is `scratch/20260904-prose-brief.md`.
Status: applied.

## 49. Prose style rulings for pass 6 (2026-09-04)
Context: the calque inventories (`scratch/20260904-calques-dialogue.md`, `scratch/20260904-calques-books.md`) raised choices the brief must settle before the first batch.
Decision: (1) Dialogue inside books uses the raya (U+2014) with Spanish punctuation placement and the speech tag outside the quote; quoted speech inside NPC lines uses double straight quotes, never single quotes (579 records to convert). (2) "el Nerevarine" carries the article in third-person reference and none in the vocative. (3) Fillers that track the English token for token (realmente, por supuesto, sentence-initial "Así que", "Oh,") are thinned to at most one per paragraph and never two in a row; a speaker whose English is fussy keeps the tic. (4) Removing a progressive or a passive may restructure the whole sentence (entry 40). (5) Carried English capitalization in dialogue is a scripted casing pass (`scripts/dialogue_case.py`, `scratch/20260904-dialogue-case.md`), not writers' work: a cited record name follows its name field, an explicit list of common nouns lowercases in prose, a journal quest name is a title in sentence case with a capital after the colon, and the proper-noun table gains the person and place names pass 4 never saw because they only occur in prose. "Casas", "Grandes Casas", "Tribunal" and "Nueve Divinos" keep their capitals as decided names; "dios", "dioses" and "disidentes" beside a lowercase head noun lose theirs. (6) "solo" and the demonstratives carry no accent (2010 orthography), in books too. (7) "DOLOR SOBRE TI" (and Bloodmoon's "CALAMIDAD SOBRE TI") in the scroll incantation for "WOE UPON YOU" becomes "¡AY DE TI!", in capitals like every other Daedric-font inscription: 83 records. (8) Interior section headings in books follow sentence case (entry 44 extended); a book title cited inside prose follows the book's name field verbatim. (9) Left as is: the era format "426 3E"; verse keeps literal fidelity and takes rhyme only when it comes free. Rejected: quotation marks in fiction (the most visible anglicism in the corpus), deleting fillers whenever deletable (flattens fussy speakers), rewriting rhyme at the cost of meaning.
Consequences: all of it is written into the prose brief; (5), (6) and (7) run as scripted commits before the first batch.
Status: applied.

## 50. Glossary follow-ups the prose divergences exposed (2026-09-04)
Context: fixing the 684 prose glossary divergences (ten commits, see git log; `prose-ok.tsv` records 238 reviewed sense splits) left a few splits between item names and prose that the glossary could not settle by itself.
Decision: glass the material is "vidrio" everywhere (the armor and ore items already say vidrio; "cristal" was the prose form), swept over names and prose together; "Tower Shield" is "Escudo torre" without the upstream hyphen; the creature "Kwama Queen" is "Reina kwama", the head first, and prose keeps "reina kwama"; "Bittergreen Plant" is "Planta de verdeamarga"; "6th bell hammer" is "Martillo campanero Sexta Casa" (the inventory shows 31 characters); "Holly Bush" is "Arbusto de acebo". The two artifact-list books with identical English (`bk_Yagrum's_Book`, `bk_Artifacts_Tamriel`) share one Spanish text for the artifact list, the Morrowind one (entry 11); each keeps its own intro paragraph, since the English intros differ. "Lame Corprus" ("Cojitranco corprus") waits for the whimsy pass. Also: Mournhold's "Recusador" for Ordinator is unified on "ordenanza" (entry 46).
Consequences: glossary.tsv rows updated; `scripts/glossary.py check` now reads `prose-ok.tsv` and matches terms across escaped newlines.
Status: applied.

## 51. Opus writes the prose batches; Sonnet does not (2026-09-04)
Context: entry 40 chose Sonnet as writer and Opus as verifier on a 30-line variety pilot (25 accepted, 2 corrected, 3 disputed). Pass 6 gives the writer every sentence of the item, not a flagged word. Run 1 of the Morrowind main quest (Sonnet): 201 accepted, 175 corrected, 10 disputed; most corrections were items returned unchanged, a defect of the workflow prompt, which still carried the pass 5 scope. Run 2 (Sonnet, prompt fixed): 228 accepted, 122 corrected, 14 disputed; the corrections were false friends, peninsular idioms and meaning drift. Run 3 (Opus): 342 accepted, 37 corrected, 11 disputed, for fewer total tokens than either Sonnet run, since the verifier rewrote less.
Decision: Opus writes every prose batch, dialogue and books alike; Opus verifies. A verifier's correction is text nobody checks, so a third of the corpus rewritten by the verifier is the outcome to avoid, not the token bill. Sonnet stays the writer only for flag-driven passes (entry 40 stands for those).
Consequences: `translate-batches.js` is run with `writer: "opus"` for pass 6; its `whenToUse` note says so. Chunks are extracted immediately before their run, never earlier, so twins rewritten by the previous run are current. Disputes are decided per run in `scratch/20260904-prose-disputes.md`.
Status: applied from run 4 onward (run 3 was the comparison).

## 52. Terms the main-quest batches settled: maestro supremo, Felicidades, Imperio, yurta (2026-09-04)
Context: the first five pass 6 runs (Morrowind main quest, units 1 to 70) raised disputes that were corpus splits rather than line-level taste, listed in `scratch/20260904-prose-disputes.md`.
Decision: (1) Archmagister is "maestro supremo" everywhere: the Faction rank and most prose already said so, the topic "maestro mayor" was the divergence; renamed with `rename_topic.py`, glossary row added. (2) "Enhorabuena" is peninsular: "Felicidades", "dar la enhorabuena" -> "felicitar"; lexicon row, 21 records swept. (3) The topic "el Imperio" is renamed "Imperio" so the link no longer forces the ungrammatical "a el Imperio" (48 occurrences became "al / del Imperio"). (4) "yurta" is feminine; 33 masculine articles swept. (5) "por libre" is peninsular: "por cuenta propia"; lexicon row, topic renamed. (6) Cited item names follow their name field even against the proper-noun table ("Corazón de fuego de Sanit-Kil"). (7) A repeated emphatic in the English ("what really happened ... what really happened") is parallelism, not filler; the brief's quota does not delete it.
Consequences: glossary.tsv, variety-lexicon.tsv and the brief updated; each sweep rides in the commit of the run that raised it.
Status: applied.

## 53. Crassius Curio's pet names and the "join X" topic ids (2026-09-04)
Context: the run 8 review raised two corpus splits. (a) Curio calls the player "dumpling" (31 lines), "pudding" (18) and "honey" (11); the Spanish had "bola de carne" for both dumpling and pudding, plus "masa de carne", "budín", "pastelito" and the calque "miel". "Bola de carne" reads as an insult, not an endearment. (b) Seven join topics were preposition-initial ids ("al Templo", "al Consejo", "al Gremio de Luchadores", "al Gremio de Magos", "al Culto Imperial", "a la Morag Tong", "a la Casa Redoran"). The engine links the longest id found in a line, so every "ve al Templo" in unrelated dialogue linked the join topic, and writers had to phrase around 250-odd incidental matches.
Decision: (a) One Spanish word per English word, chosen by the English of each record: dumpling -> "bomboncito", pudding -> "pastelito", honey -> "cariño". The four idle lines "Ummm... pudding!" are food and keep "pudin". Rejected: keeping "bola de carne" as a grotesque tic; the English tic is saccharine, not grotesque. (b) The seven ids are renamed to "unirte a X", the form the NPC lines already use ("si quieres unirte al Templo"), with `rename_topic.py`. "a nuestra causa" stays: it almost never appears incidentally. Lines that say "unirme a" or "unirse a" lose the inline link but keep the topic through the result scripts; they are not rewritten.
Consequences: 50 Curio records swept by id (`tmp/curio.py`); seven topic files renamed; "bomboncito" in spell-allow.txt. Writers no longer need to avoid "al Templo" and the like; the brief's protect list is unchanged because the topic ids are still matched verbatim.
Status: applied.

## 54. Órdenes, etapa, guarnecer (2026-09-05)
Context: pass 6 run 10 (Morrowind side quests, Redoran and Telvanni strongholds). The topic id "Ordenes" had no accent, and because the engine matches ids verbatim the writers kept "las ordenes" misspelled on every line that touched it: about 245 occurrences corpus-wide, all forced by one id. The stronghold quests split "stage" between "etapa" (journal) and "fase" (dialogue), and "garrison" between "guarnecer" and "guarnicionar".
Decision: (1) The topics are renamed "Órdenes" and "órdenes selladas" with `rename_topic.py`; 276 topic files already carry accented ids, so matching is not at risk. The noun is swept to "órdenes" everywhere, verb forms ("que me ordenes") kept. A misspelled topic id is a bug in the id, never a constraint on prose. (2) Stronghold construction "stage" is "etapa" throughout; quest-internal terms follow the journal entry, which the player rereads. (3) "garrison" as a verb is "guarnecer"; "guarnicionar" swept (16 forms). The noun "guarnición" stays. (4) An accidental topic link (a common word that happens to be a topic id, such as "prueba" or "suerte") never outranks fidelity: the line is applied with `--force` and the dispute file notes it.
Consequences: three topic files renamed; 259 occurrences swept for the accent, 16 for the verb; the brief's protect rule is read as protecting the ids the English line actually links, not every id the old Spanish happened to contain.
Status: applied.

## 55. Correction to 53: Curio never says "honey" (2026-09-05)
Context: entry 53 took the run 8 review's claim that Curio calls the player "honey" in 11 lines and rendered it "cariño". The 11 English hits for "honey" are literal honey: the Bloodmoon mead lines ("honey wine", "fermented honey") and the "honey jar" idle lines. The sweep matched them by the English word and changed "vino de miel" to "vino de cariño".
Decision: those 11 lines are back to "miel". Curio's pet names are only dumpling -> "bomboncito" and pudding -> "pastelito". A sweep keyed on an English word must check the speaker, not just the word; the owner's question caught this one.
Consequences: 11 records restored; the Curio sweep touched 39 records, not 50.
Status: applied.

## 56. Run 11 twin sweeps: me hablas, Aquí te espero, Fondo de Viudas y Huérfanos (2026-09-05)
Context: pass 6 run 11 (Imperial Cult and Fighters Guild side quests) improved lines whose identical-English twins sit outside the batch, and one twin pair was rewritten differently by two units of the same run.
Decision: (1) "I don't know what you're talking about" is "No sé de qué me hablas" (11 lines), the fixed formula, not estar+gerundio. (2) "I'll be waiting" as a farewell is "Aquí te espero" (5 lines). (3) The Widows and Orphans Fund is "Fondo de Viudas y Huérfanos", the majority form (5 minority lines swept). (4) When a twin set outside the batch already reads well, the writer matches it even where the brief maps the English phrase differently ("Very well. Continue." stays "Muy bien. Continúa."). (5) Unit extraction now drops a record that an earlier unit of the same run already carries, so two units cannot rewrite one record two ways.
Consequences: replace.py sweeps in the run 11 commit; `tmp/dedupe_units.py` runs inside `tmp/make_units.sh`.
Status: applied.

## 57. Tradehouse is "taberna" (2026-09-05)
Context: "tradehouse" was "tienda" in 94 dialogue lines, 8 books, 5 signs, a key and 9 cell names ("Seyda Neen, Tienda de Arrille"). A Morrowind tradehouse rents beds, serves drink and trades a few goods over the counter; its keeper is a publican. Lines such as "recorre las tiendas y clubes y pregunta a los cantineros" made no sense with "tienda", and run 11 raised it.
Decision: Tradehouse -> "taberna", owner's call. The nine cells are renamed with `rename_cell.py` ("Seyda Neen, Taberna de Arrille", "Vos, Almacén de la Taberna de Varo", ...), and every record whose English says tradehouse follows: signs, the key, the tradehouse notice, prose. "Tienda" stays for shop and store, so "Houses, shops, and tradehouses" is "Casas, tiendas y tabernas"; "Mournhold, Tienda de Magia" is a shop and is untouched. Rejected: "casa de comercio" (a calque nobody says) and "posada" (loses the trade counter).
Consequences: glossary row; 9 cells, 108 fields swept by `tmp/tradehouse.py`; the "Tienda de Arrile" misspelling went with it.
Status: applied.

## 58. "To the death!" is "¡A muerte!" (2026-09-05)
Context: the combat bark "To the death!" was "¡A morir!" in three Attack lines; pass 6 run 12 rewrote one as "¡A muerte!", the idiom, and the verifier flagged the split.
Decision: "¡A muerte!" everywhere; the two remaining barks swept. Also restated from runs 9 and 12: an English one-line misspelling of an NPC name ("Tuveso Beloth", "Aurius Rulician") follows the NPC record, because the player has to find that NPC.
Consequences: two records swept in the run 12 commit.
Status: applied.

## 59. "Ya te di", and Mephala is always the Tejedora de Telarañas (2026-09-05)
Context: pass 6 run 13 (Mages Guild, Morag Tong). (1) The Morag Tong masters say "I have already given you this writ" in 32 twin lines; the writer put nine of them in the preterite, "Ya te di este escrito", and the verifier asked for a project decision rather than a split. (2) "Threads of the Webspinner" and Mephala's epithet were "Tejedora de Telarañas" in 63 prose lines and bare "Tejedora" in 57, inside the same topic files.
Decision: (1) "Ya + present perfect" is the peninsular pattern the variety pass targets; with "ya" the preterite is the Latin American form. Every "Ya te he dado" becomes "Ya te di" (9 in the batch, 24 swept). GUIDELINES' caution against rewriting the present perfect in bulk still stands for perfects without "ya". (2) The epithet is "Tejedora de Telarañas" everywhere, as the proper-noun table already said; bare "Tejedora" swept (55 lines).
Consequences: two replace.py sweeps in the run 13 commit.
Status: applied.

## 60. Journal sweeps: N de oro, noreste, consejero, Santa dorada (2026-09-05)
Context: pass 6 run 17 rewrote the 41 side-quest journal units of Morrowind (1242 accepted, 119 corrected, 34 disputed; the review is in `scratch/20260904-prose-disputes.md`). Four of its disputes were corpus splits.
Decision: (1) English "gold" as a sum is "N de oro" (corpus 289 to 111 against "N monedas de oro"); "draques" stays reserved for English "drake"; "septims" stays "septims". (2) "northeast" is "noreste", the Mexican tie-break (84 prose lines and the cell "Tel Vos, Torre del Noreste" swept; "nordeste" is gone). (3) Councilman of a Great House is "consejero" in prose and in the Faction rank label alike: prose already said "consejero" 38 times, only the two rank labels and 21 prose lines said "concejal"; glossary row added. (4) Golden Saint takes the feminine "Santa dorada" for named Aureals such as Staada; glossary variants added. (5) The cornerclub is "Las Flores de Oro", after its cell name.
Consequences: sweeps ride in the run 17 commit; `04_Faction.json` rank labels renamed; glossary rows Councilman and Golden Saint.
Status: applied.

## 61. FG_AlofsFarm: the missing index-15 journal entry (2026-09-05)
Context: the run 17 review found that the Spanish journal FG_AlofsFarm has four entries where the English has five. The Spanish record with id 53567799791415 sits at index 10 and carries the text of the English index-10 entry (id 33331678365682641); the English index-15 entry ("Alof was our source of information on this, and he's dead", the id 53567799791415 proper) is missing, so a player who finds Alof dead never gets that entry.
Decision: the id chain is restored to the English one. The index-10 record takes its true id 33331678365682641; a new record 53567799791415 at index 15 is inserted with a fresh translation and the prev/next links of the English; the index-30 record's prev_id follows. This is a structural fix, kept in its own commit so it is easy to audit.
Consequences: one file, `31_Dialogue/0413_FG_AlofsFarm.json`; `just typecheck` and `just build` confirm the chain.
Status: applied.

## 62. Greeting sweeps: "se ha alzado", "sentencia", the caravaners' "O si" (2026-09-05)
Context: pass 6 run 18 rewrote the 54 greeting units of Morrowind (1357 accepted, 98 corrected, 49 disputed; the review is in `scratch/20260904-prose-disputes.md`). Three of its decisions reach identical twins outside the batch.
Decision: (1) The Dagoth greeting "The Sixth House has risen" is "La Sexta Casa se ha alzado" (47 twins; "ha emergido" was a calque of the surface sense). (2) In the same twin set "the verdict is death" is "su sentencia es la muerte" (15 twins); a verdict that kills is a sentence in Spanish. (3) The caravaners' greetings list alternatives with a repeated English "Or"; that is content, so the Spanish repeats "O si", not "Y si" (3 occurrences in two records). (4) Three greetings drop an accidental topic link to keep fidelity: "oportunidades" (Vistha-Kai, "take your chances with me" is "arriesgarte conmigo"), and the feminine "esclava" and "patrona" where the speaker is a woman, applied with `--force` under entry 54.
Consequences: one sweep script in the run 18 commit; no glossary change.
Status: applied.

## 63. Topic sweeps: "Te expulsaron", "Ve a expiar tus culpas", "mujer sabia" casing (2026-09-05)
Context: pass 6 run 19 rewrote the first 50 generic-topic units of Morrowind (1394 accepted, 119 corrected, 40 disputed; the review is in `scratch/20260904-prose-disputes.md`). Two decisions reach identical twins outside the batch, one settles a casing question.
Decision: (1) The Imperial Legion expulsion line "You have been expelled, but you may be able to rejoin" is "Te expulsaron, pero quizá puedas volver a unirte a la Legión Imperial." (agentless passive stays impersonal, no gender mark; 16 twins). (2) The "make amends" instruction is "Ve a expiar tus culpas" wherever the English is the bare imperative "Make amends" (19 twins had "Consigue expiar tus culpas", which is not a Spanish collocation); the many variants that translate a different English shape ("until you make amends", "you must make amends") stay as they are. (3) "wise woman" follows the English's own case: lowercase where the English is lowercase ("the wise woman"), capitals where the English capitalizes the office; the proper-nouns table does not force capitals on the generic use. The corpus (91 lowercase, 41 capitalized) is swept in a later pass. (4) Two accidental links are dropped under entry 54: "contrato" (English "a contact", a mistranslation) and "anillo" ("the ring of truth" is "suena a verdad").
Consequences: one sweep script in the run 19 commit; three prose-ok rows for "worshipper" as a verb, a generic "common amulet" and "manor houses".
Status: applied; the wise-woman sweep is pending.

## 64. Topic ids that are Spanish words: "Vas" becomes "ruinas de Vas" (2026-09-05)
Context: the engine hyperlinks a topic id wherever it occurs whole-word, case-insensitively, in a line whose speaker has a response on that topic. Some translated ids are ordinary Spanish words. The Dwemer ruin "Vas" is answered by Percius Mercius and Ulyne Henim, so every generic "vas a" line either of them can speak linked to the ruin. English never has this problem, and a data-driven check is needed because Tamriel Rebuilt will add topics of its own.
Decision: (1) `just topic-collisions` (scripts/topic_collisions.py) reports these lines for every single-word topic id that hunspell accepts as a Spanish word; accepted rows go in `topic-collisions-ok.tsv`. It is a review list, not a zero-target lint: links to the topic's own concept (guardia, bendición, magia) are fine. (2) A common-word topic that names a place or item gets a qualified id: "Vas" is now "ruinas de Vas"; the cell keeps its name, the journal keeps the bare name, and the eight dialogue lines whose English names the ruin say "las ruinas de Vas" so they keep linking (the topic has no AddTopic script and is learned only through Percius's Órdenes line). (3) The other common-word topics are triaged in their own pass under this policy: proper names and items get a qualifier, verb or function-word topics take a noun form when the English allows, content words are accepted.
Consequences: `scripts/rename_topic.py` for the id, one prose script for the eight lines; `topic-collisions` drops from 56 Vas rows to 0.
Status: applied for Vas; the triage of the remaining topics is pending.

## 65. Forastero is the Outlander; stranger takes a palette; steward is administrador (2026-09-05)
Context: the run 18 review raised "stranger" and "steward"; the owner then reopened "Outlander", which the corpus rendered with the flat "extranjero" (a passport word) and which also lost the distinction the English keeps between outlander and stranger. Other Spanish translations were not consulted (there was no official Spanish Morrowind).
Decision: (1) "Outlander" is "forastero/forastera": a local's word for someone not from these parts, with the hint of suspicion the Dunmer put in it, and neutral across regions. The topic id is now "forastero" (file 3021_forastero.json). The word is RESERVED for Outlander: `reserved.tsv` lists it and `just lint` reports any Spanish field that uses a forastero form while its English does not say outlander. (2) "extranjero" is therefore free and is the word for "foreigner/foreign"; the topics "foreigners" and "Ashlanders hate foreigners" are now "extranjeros" and "Ashlanders odian a los extranjeros" (they had been built on forastero and would have swallowed the Outlander prose as accidental links). "outsider(s)" takes "de fuera" or "ajeno". (3) The vocative "stranger" is never "extraño" (a dubbing calque: the adjective sense dominates and nobody addresses a person that way) and never "forastero" (reserved). The writer chooses from a palette by speaker and setting: "viajero/a" as the default, "caminante" on roads and in the wilderness, "peregrino/a" around temples and shrines, "desconocido/a" for a wary speaker, "amigo/a" for a warm one, or no vocative when the sentence reads better without it; twins with identical English and filters get identical Spanish. The third-person noun ("a stranger came asking") keeps "un extraño" or "un desconocido". (4) "steward" as a guild or House office is "administrador/administradora", gender from the person named (several upstream lines had the wrong gender for Eydis Fire-Eye, Ranis Athrys, Edwinna Elbert and others); the East Empire Company rank "Steward" is "Administrador"; the household steward of a castle in the skill books stays "mayordomo" (prose-ok rows). "sobrecargo" is gone: to a Mexican reader it is a flight attendant or a ship's purser.
Consequences: 731 Outlander records, 138 stranger vocatives (viajero 79, desconocido 24, caminante 19, amigo 9, peregrino 6), 70 steward records, about 100 foreigner/outsider records, three topic renames; glossary rows Outlander and Steward; `reserved.tsv` and the reverse check in `scripts/glossary.py`; the brief for later runs cites this entry for stranger.
Status: applied.

## 66. Run 20 sweeps: Bretón, espectros del Corazón, "Modérate", the expulsion twins (2026-09-05)
Context: pass 6 run 20 rewrote generic-topic units 051-100 of Morrowind (1519 accepted, 137 corrected, 50 disputed; the review is in `scratch/20260904-prose-disputes.md`). Four decisions reach beyond the batch.
Decision: (1) The race topic "Breton" kept the English spelling, so prose had to misspell the demonym to link it. The id is now "Bretón", capitalized like its siblings "Nórdico" and "Orco", and the 13 prose mentions read "bretón" (links are case-insensitive). (2) "Heartwight", Dagoth Ur's brothers bound to the Heart, is "espectro del Corazón" (glossary row); "criatura sobrenatural" lost the undead sense. Three dialogue lines carry it; the two books that paraphrase it are prose-ok until the book pass. (3) "Tone down your act, settle your debts" is "Modérate un poco, salda tus deudas" (7 twins; "Cálmate" is calm down). (4) The "First make amends" twins of the Fighters Guild expulsion line read "Primero ve a expiar tus culpas", matching entry 63(2); "Habasi ha oído que rompiste nuestro acuerdo. Habasi no quiere hablar contigo ahora." for Habasi's line; "¿Sí? ¿Qué pasa?" for a curt "Yes? What is it?". (5) Housekeeping from the lint: "outland" joins "outlander" as a source of "forastero" in `reserved.tsv`; "brave and gallant" is "valiente y gallardo" (the glossary word; "galante" is courtly); "el Profetizado" joins the proper-nouns table beside "el Encarnado".
Consequences: `scripts/rename_topic.py` for Bretón, one sweep script, glossary row Heartwight, prose-ok rows for river basins, manor houses, the verb recall and the two heartwight books.
Status: applied.

## 67. Run 21 sweeps: asesinato vil, gremio de oficios, la señora daedra Azura (2026-09-05)
Context: pass 6 run 21 rewrote generic-topic units 101-150 of Morrowind (1489 accepted, 126 corrected, 42 disputed; the review is in `scratch/20260904-prose-disputes.md`). Two owner calls and two sweeps reach beyond the batch.
Decision: (1) "Foul Murder", the Ashlanders' name for the killing of Nerevar, is "asesinato vil" (glossary row; the corpus was split 28 "sucio asesinato" to 10 "asesinato vil", and "sucio" fronted a descriptive adjective). (2) "trade guild" is "gremio de oficios" (glossary row): the English glosses it as an organization of craftsmen and professionals, so the book's "gremio comercial" read the phrase as commerce and is aligned. (3) Azura takes the feminine "la señora daedra Azura" everywhere (glossary row 73 already had it; 6 twins outside the batch fixed). (4) Thirteen records drop a protected phrase under entry 54 with a speaker test added to the rule: a topic that no possible speaker of the line answers never links, so "necesidad" (Sul-Matuul only), "escrito" (Morag Tong only) and "tanto" (the Akaviri dagger) stop forcing stiff Spanish; and the seven "conjuration spells" records repair a vanilla copy-paste slip ("four classes of restoration spells" heading a list of conjuration classes) instead of reproducing it, which drops the accidental link to "hechizos de restauración".
Consequences: one sweep script in the run 21 commit; two glossary rows; "tanto" is a candidate for a qualified topic id under entry 64(3).
Status: applied.

## 68. Run 22 (mw-topic-151..175): Addhiranirr's refusal, Mephala's dark name, the "yield" topic (2026-09-05)

Decision: (1) Addhiranirr's "is not talking about this with you" is a present refusal, "Addhiranirr no habla de esto contigo" (9 records across 5 topics, the greeting included); the female referent takes "la distrae", not the leísmo "le distrae". (2) "in Mephala's dark name" attaches "dark" to the name: "en el oscuro nombre de Mephala" (5 twins); "return to us one by one" stays "vuelven a nosotros uno por uno" (5 twins; "a nuestras manos" invented content). (3) Casing rules already settled are restated for writers new to the project: demonyms lower case in prose (ashlanders, dwemer, DECISIONS 30), faction and House names upper case (cruzados Redoran, altos Telvanni), item names in sentence case even when a topic id capitalizes them (links are case-insensitive), the epithet "Demonio Dagoth Ur" as in proper-nouns.tsv. (4) "both illegal and utterly evil" is a plain "y" (no "no solo... sino"); "when he brought Tsiya these things" takes the subjunctive "cuando le trajera" because Ernil died before delivering; the malformed "if he got lost interest, or got eaten" is repaired as three outcomes under the slip-repair rule of entry 67. (5) "Rolf the Uber" is "Rolf el Uber": an opaque coinage paired with the untranslated "Im-Leet"; "el Súper" would strand half the joke. (6) "You have been expelled from the Temple" keeps the impersonal "Te han expulsado del Temple" shared by 15 records; a rewrite naming the Temple as agent invents one. (7) "let us show this witch the way to her grave" is "enseñémosle juntos a esta bruja el camino a su tumba" (twin of run 21 realigned). (8) Bolvyn Venim's duel line drops the accidental link to the topic "ceder" (English "yield", answered by Venim alone, never in a Tel Branora filter: speaker test of entry 67); "ceder" joins "tanto" as a candidate for a noun-form id under entry 64(3). (9) Process: this run's writer was the Codex CLI with the Opus verifier unchanged, as an experiment to save Claude tokens. Codex needed correcting three times as often as the Opus writer (23% vs 8%), mostly explicitation (naming withheld referents, adding causal links, flattening hedges) and trimmed carriers ("So", "aquí", modals); the owner retired the Codex path the same day. The verified lines stand: every item passed the same Opus verification and dispute review as runs 1-21.
Consequences: 27 chunks, 760 items (555 accepted, 177 corrected, 28 disputed); one forced apply (mw-topic-175.000); three sweeps (Addhiranirr x9, la distrae x1, bruja x1); spell-allow rows Uber, sudoriental, extático and six regular enclitics; five prose-ok rows (River x3 geography, Crate figure, master verb). Codex tooling removed in the following commit.

## 69. Run 23a (mw-topic-176..200): "Start small", "Talk around", the rats, "el Gremio" (2026-09-05)

Decision: (1) "Start small" is "Empieza con poco" (7 twins): "empieza por poco" collides with the fixed phrase "por poco" (almost). (2) "Talk around" in the Thieves Guild advice is "Habla por ahí;" (7 twins): the collective "la gente" cannot take plural clitics, and the topic word "Habla" keeps its link. (3) "retrace the holy steps of the saints" follows the pilgrim book's "volver sobre los pasos de los Santos" (4 twins); "recorrer" does not collocate with "gestas". (4) The Hlaalu rumor "would much rather have the Caldera charter" is "preferiríamos tener la cédula de Caldera" (batch item plus the two "últimos rumores" twins in Morrowind and Tribunal); "tendría que tener" is "should have". (5) Creature names in prose follow the creature records: glossary rows Waste Rat "rata de los yermos", Rust Rat "rata de herrumbre", Nix-Hound "sabueso de la nada", with their plurals as variants. The predator line's vanilla slip ("the cave rat and the rust rat" as relatives of the cave rat) is repaired in the waste-rat twin under entry 67, and left as the English has it in the twin that says "the rat". (6) "el Gremio" standing for the named guild keeps its capital, "los miembros del Gremio" included; lower case is for a guild in general. (7) "well-spoken" is "bien hablado" ("de buen hablar" is not current); "join a guild" is "unirte a un gremio" ("entrar en" is peninsular). (8) Boderi Farano's line drops the accidental link to "quería saber" (a topic she alone answers, under a journal filter the apothecary lines never share: speaker test of entry 67). (9) Open: the Great House rank "Retainer" is "Simpatizante" upstream, which means sympathizer. The reviewer recommends "Servidor" for the faction record and the ~24 prose mentions in one commit; the two prose lines of this run keep "simpatizante" so rank and prose do not split mid-pass. Owner call, listed in STATUS.md.
Consequences: 27 chunks, 832 items (750 accepted, 60 corrected, 22 disputed); one forced apply (mw-topic-179.000); one sweep (2 records); three glossary rows; two prose-ok rows (Associate as colleague, Hide as verb); nine spell-allow rows.

## 70. Run 23b (mw-topic-201..225): the sanguine items, "dioses-reyes", Mephala's blessing (2026-09-05)

Decision: (1) The Tribunal are "dioses-reyes" (glossary row God-King, variants for case and number): the English puts god first, so "reyes-dioses" inverts the compound; 13 out-of-batch records in the Vivec, Templo, Almalexia and Sotha Sil topics swept. (2) "Mephala's skill" is "la destreza de Mephala", and the Threads reward line reads "Mephala te bendecirá con su destreza" (corpus 17 to 1 for destreza over habilidad; the sanguine-topic twins swept). (3) The Threads of the Webspinner lines keep "vuelven a nosotros uno por uno" (entry 68) and "¿Devolverás este Hilo?", the reading shared by all copies; the writer's "¿Vas a devolver...?" also injected "Vas", a topic id (entry 64). "Shall it be returned to Mephala's dark hands?" keeps the deontic without "haber de" (a pass 5 usage): "¿Hay que devolverlo a las manos negras de Mephala?" (4) Sanguine item lines name the item the English names, in sentence case, with the protected topic phrase intact; five records where the writer pasted a sibling item's name were restored by the verifier. (5) "head of House X" is "líder de la Casa X" everywhere (3 twins aligned with Venim, Gothren and Dagoth Ur); "led the Dunmer out of the Summerset Isles" keeps the place-to-place movement: "sacó a los dunmer de la Isla Summerset, su decadente tierra natal, y los llevó a la tierra prometida de Morrowind" (4 twins). (6) Golden Saints are "hembras" where the English says "females" (creature records, clinical noun; 2 twins); "guar fetcher" stays "pastor de guars" (fetcher is an expletive, not a term; "entrometido de guars" is not Spanish). (7) "wise women" follows the English's lower case (entry 63); "Fuera de mi vista" for "Get out of my sight"; "alguien nuevo en escena" for "a new face". (8) Two Pauper lines drop the accidental link to "necesidad" under the speaker test of entry 67 (Sul-Matuul alone answers it).
Consequences: 32 chunks, 884 items (806 accepted, 62 corrected, 16 disputed); one forced apply (mw-topic-208.000); one sweep (dioses-reyes, 13 records; every copy of the Mephala line was in the batch); one glossary row; the Thieves Guild line aligned to "gremio de oficios" (entry 67); prose-ok rows for three books that say "reyes-dioses" until the book pass and for "puzzle out" as a verb; eight spell-allow rows.

## 71. The Great House rank ladder: Servidor, Juramentado, Letrado, Archimagíster (2026-09-06)

Context: the open call from entry 69 ("Retainer" was "Simpatizante", sympathizer) widened into a look at the whole ladder shared by Hlaalu, Redoran and Telvanni. The owner weighed each rank against the flavor of the English.
Decision: (1) Hireling stays "Secuaz" (rejected: Jornalero, a field hand; Asalariado, flat). (2) Retainer is "Servidor" (rejected: Paniaguado, the exact historical word but a crony in modern ears; Allegado; Protegido). (3) Oathman is "Juramentado", one word for the sworn member (rejected: the calque "Hombre de juramento", gendered and six syllables on a badge). (4) Lawman is "Letrado": the rank is a member versed in House law, not an enforcer, and letrado is the Castilian term for a lord's law-learned counselors (rejected: "Hombre de ley", which means an honest man; "Hombre de leyes", a lawyer's shingle; Alguacil, an enforcer; Legista). (5) Mouth stays "Vocal", a voting member of a board (rejected: Portavoz). (6) The Telvanni Archmagister is "Archimagíster", formed like archimago; it had collided with Redoran's Archmaster "Maestro supremo", which stays, as does the Mages Guild Archmagister "maestro supremo" of the histories (entry 52). Topic ids "maestro supremo" and "maestro supremo Gothren" renamed through scripts/rename_topic.py; the HT_Archmagister journal name reads "Archimagíster Gothren" in all four plugin trees. (7) The rank greetings and mentions that rendered these ranks with other words are aligned: "Empleado de la Casa X" and "un empleado Hlaalu" to Servidor, "Hombre de Palabra de la Casa X" to Juramentado, "Ley de la Casa X" to Letrado. (8) Where the English says kin, not retainer, the guidebooks say "parientes"; "simpatizante" survives only where the English says sympathizer (Dagoth Ur's plans, Barenziah's cronies); the Direnni retainer in Talmarog's researches and Nerevar's rephrased aside are prose-ok, not ranks.
Consequences: the three faction records; 119 prose occurrences across 32 files plus 37 rank greetings (logs in tmp/rank-applied.tsv and tmp/rank-greetings.tsv, untracked); one script Choice literal; glossary rows Retainer, Oathman, Lawman and a rewritten Archmagister row; two prose-ok rows; spell-allow Archimagíster.
Status: applied.

## 72. The rank ladders reimagined, and the upstream text loses its authority (2026-09-06)

Context: the Retainer call of entry 71 led the owner to review every faction's rank ladder against the English. The upstream Spanish was one person's forum work; the owner ruled that the project is not anchored to it and that any term may be replaced by a better ideal (GUIDELINES.md opening, rewritten in this commit). Ranks are the first sweep under that rule.
Decision: (1) Cross-cutting: "Master X" is "X maestro" on the pattern of llave maestra (Mago maestro, Ladrón maestro, Asesino maestro); Spymaster is "Maestro de espías", Grand Spymaster "Gran maestro de espías"; "archi-" where Spanish has the word (Archimago, Archimagíster) and "supremo" where it does not (Maestro supremo stays for the Redoran Archmaster, and for nothing else: the six Mages Guild histories now say archimagíster for Galerion's title); "Operative" is "Operativo" (Operario is a factory hand); "Associate" is "Asociado" in all three guilds; "Clerk" is "Escribiente" (Escribano is a notary); no English word survives on a badge (the vampire Lord is Señor); English ranks that differ take different Spanish (Rastreador for the Blades' Finder against the Census Inspector, Custodio for the Knights' Keeper against the Fighters' Guardian, Guía for the Ashlander Guide against the House Councilman, Artífice for the Telvanni Spellwright against the Mages Guild Magician "Hechicero" and the Sorcerer class). (2) Per faction: Thieves Guild Mocoso (Wet Ear: "wet behind the ears", the calque "Oreja mojada" meant nothing), Salteador (Footpad, the dictionary sense; Bandolero stepped on Bandit), Encapuchado (Blackcap; Compinche is a crony); Camonna Tong Malandro (Thug; Gamberro is Spain slang), Quitavidas (Lifetaker, a coinage formed like quitamanchas; Asesino collided with Assassin), Enterrador (Chiller; Verdugo is the Brotherhood's Executioner), El Viejo, Cacique (Strongman, the Mexican word); Morag Tong Conocedor (Knower, keeping the Thinker/Knower oddity) and Maestro excelso (Exalted Master; "exaltado" is hot-headed); Temple Augur (Diviner; Adivino is a fair-ground fortune-teller); Imperial Cult Teúrgo (Theurgist; Taumaturgo is a thaumaturge); Knights Doncel (Gallant, the medieval word for the unknighted noble) and Custodio; Legion Caballero andante and Caballero novel (the Spanish terms for knight-errant and the newly dubbed knight; "licenciado" is a graduate), and the order names capitalized (Guirnalda, Dragón Imperial); Ashlanders Amigo del clan and Miembro del clan (the project says clan for clan and tribu for tribe, and the English distinguishes them in one line), Amigo del hogar (Hearthfriend), Vidente (Farseer; a visionario is an idealist; Haema Farseer is "Haema la Vidente"); vampire clans Acechador (Stalker; Cazador is a hunter) and Consanguíneo (Bloodkin); East Empire Company Gestor (Fixer, the Mexican word) and Delegado (Deputy). (3) Kept on purpose: Secuaz, Vocal (entry 71), Esclavo for the Morag Tong thrall (Siervo would be better but belongs to the vampires' Servant; the owner declined the swap), Segador for Reaver, Clérigo for Curate, Patrón, Sicario, Fámulo. (4) Repairs the sweep forced: the Telvanni Wizard greetings said "Hechicero de la Casa Telvanni" and now say "Mago" (the English is Wizard); "El Acosador de Berwen" is "El acechador de Berwen" (the corprus stalker); the CO_13 line said Comisionado where the English says Factor; Addhiranirr as an "operative" in lower case is "agente", never the rank. Bolvyn Venim called "Archmagister" in one English line stays "maestro supremo": the English slipped, he is the Redoran Archmaster.
Consequences: 44 rank names in the three faction files; 200 prose records in 95 files (224 occurrences, log in tmp/rank2-applied.tsv, untracked); four topic ids renamed through scripts/rename_topic.py ("archimago", "ladrón maestro", "amigo del clan", "ascendido a Operativo"); 33 glossary rows added and 5 rewritten, with no Guide or Lord row because both words are almost always the common noun; 10 prose-ok rows; 6 spell-allow rows; GUIDELINES.md opening paragraph.
Status: applied.

## 73. Run 24 (mw-topic-226..255): carterismo, "distrito de Vvardenfell", Grey, the ash vampires (2026-09-06)

Decision: (1) "pickpocketing" is "el carterismo" and "pickpocket" is "carterista" (glossary row; the corpus already said carterista in the Thief class, the Sneak skill and two Thieves Guild lines, and "robar bolsillos" was a calque; five records aligned, one outside the batch). (2) An administrative district is "el distrito de X" in lower case: the head noun is generic and the name sits in the "de" complement (entry 46); 71 mid-sentence occurrences swept, sentence-initial ones and the topic label "Distrito de Vvardenfell" keep their capital (links are case-insensitive), the two cell names that contain Distrito are untouched. One upstream "Vvardenfel" typo repaired in the sweep. (3) When an English line names an NPC by editor id and the Npc record shows a different name, the Spanish uses the name the player sees: the bandit "Herd" is "Grey" (rumor twins in Morrowind and Tribunal). (4) The topic id "vampiro de ceniza" is singular while the English prose is always plural ("ash vampires" contains the English id "ash vampire"; "vampiros de ceniza" does not contain the Spanish one). Holding position for this run: the plural is carried by the determiner, "los vampiro de ceniza", never respelled and never padded with "los llamados". The rename to a plural id is an owner call (STATUS.md): 12 plural against 50 singular mentions, a dozen of them the invariable form. (5) Line calls: "Worshipper" is "devoto" (glossary), not "fiel"; "often" is "suele", not "casi siempre"; "Work hard" is effort, "esfuérzate", not "haz bien tu trabajo"; "the Mage's Oath" is "el Juramento del mago" (rite capital, office lower, matching the record's own Choice button); an opening "Oh," is dropped (brief rule 8); "¡Qué decepción, %PCName!" takes its marks (twin swept). (6) "You are now a member" keeps "Ahora eres miembro" against the sibling "You are already a member" = "Ya eres miembro" (three join lines restored by the verifier); the epithet "Demonio Dagoth Ur" keeps its capital (entry 3); "Legión Imperial" is a proper noun; "levantar el campamento" means to break camp, so "build our camps" is "montamos nuestros campamentos"; "se torció" and "en horizontal" are peninsular and were replaced.
Consequences: 33 chunks, 897 items (821 accepted, 61 corrected, 15 disputed); four dispute sweeps (carterismo, the exclamation twin, the Grey rumor, a Lord's Mail colon); the district sweep (71 occurrences, 13 files); one glossary row; one prose-ok row (the restoration skill book paraphrases the pickpocket until the book pass); six spell-allow rows (carterismo, S'wit, bocón, castigarlas, paquetitos, problemita).
Status: applied.

## 74. Run 25 (mw-persuasion-01..16): the persuasion barks (2026-09-06)

Decision: (1) "Get lost" from a blunt speaker is "Lárgate." (brief, Register); the two Hello twins that still said "Piérdete." are aligned so one English bark reads one way. (2) "When we're better friends, ask again" is the plain "Cuando seamos más amigos, vuelve a preguntar." for a generic NPC; "haya más amistad entre nosotros" is bookish, and "mejores amigos" would read as best friends. (3) "I hear you" after a successful bribe stays "Te escucho, %PCName.": the money buys attention, which is what the line says; "Entiendo" is the flatter reading. (4) Verifier rulings restated: the flirtation-rejection line at the top of the ladder is "¡Cómo! Y yo que creía que nos íbamos acercando." (romantic approach, not friendship); "how artlessly self-serving" is "qué poco disimulan tu interés", not the qué + -mente + adjective calque; every exclamative clause takes its opening mark ("¡Qué lástima!", "¡qué detalle!"); a line filtered on class alone is spoken by women too, so it takes no masculine adjective ("no sé si deba hablar de eso"); "Just take it easy" from an NPC backing down is "Cálmate"; "acechador corprus" is lower case (glossary).
Consequences: 16 chunks, 459 items (445 accepted, 11 corrected, 3 disputed); one sweep (2 records); no glossary, prose-ok or spell-allow rows. With this run the Morrowind generic topics, greetings and persuasion block is complete and its ROADMAP item is ticked.
Status: applied.

## 75. Run 26 (tr-quest-01..24): buenos daedra, chupascribs, the armor price twins (2026-09-06)

Decision: (1) "the three Good Daedra" is "los tres buenos daedra", lower case and adjective first: only that order carries the live topic id "buenos daedra" (one Tribunal twin swept). (2) "scrib-sucking" is the solid compound "chupascribs", on the chupasangre pattern (four records; spell-allow row). (3) "OUT! Now!" is "¡FUERA! ¡Ahora!": the capitals go on the word that means out (two Hello twins swept). (4) The armor-smith families of Bols Indalen: "armor requirements and prices" is "requisitos y precios de las armaduras" in both the ebony and the adamantium lines (16 adamantium records aligned to the ebony wording); "raw ebony" is "el mineral de ébano" because "ébano en bruto" is itself a topic id and swallows the link to "ébano" (rule: a topic id that is a prefix of a longer id loses its link inside it; the batch checker's failure is the signal). A second split in the same families ("forjar una armadura sin el material necesario" against "hacer una armadura sin los materiales necesarios") is noted for the next Tribunal run. (5) A topic id fixes the term over the better dictionary word: the MS_BadPets pets stay "scribs y ratas entrenadas", not "amaestradas". (6) An insult aimed at the player takes no gender when a neutral rendering is free ("Mientes... robas"); the barbarian's verbless "Dilborn back!" stays verbless ("¡Dilborn de vuelta!"); "Oh, no" is dismay, "¡Ay, no!"; "that lizard worm" is the binominal "Ese gusano de lagarto"; "often" is "a menudo", the word every dialect knows, over the Mexican tie-break "seguido". (7) Verifier rulings restated: "Healer" is "sanador" (class record); the Mournhold district is "Patio del Templo" with its capital (cell name); the Wood Elf slur is "elfitos del bosque", never "enanos" (dwemer); "I won't forget you" as a threat is "No me voy a olvidar de ti"; the possessive calque "arruinando mis asuntos" takes the dative "arruinándome los asuntos"; the "asistir" topic word stays in the Warlords greeting because it advances the quest.
Consequences: 24 chunks, 690 items (624 accepted, 47 corrected, 19 disputed); three sweeps (3 records); five spell-allow rows (chupascribs, elfitos, Pobrecita, rarísimos, Desactívamelos) and one spell-nofix row for a drunk stutter; no glossary or prose-ok rows. Owner calls declined as recommended by the reviewer: both "ébano" and "ébano en bruto" stay as ids, "entrenadas" stays.
Status: applied.

## 76. Run 27 (tr-quest-25..48): autómatas, desprenderse, la señora Barenziah (2026-09-06)

Decision: (1) A Dwemer or Sotha Sil "construct" is "autómata" (glossary row): "construcción" reads as a building and "constructo" is RPG jargon; the phrase keeps the topic id "los dwemer" whole ("autómatas de los dwemer") where the link is live; one Bamz-Amschend journal twin swept. (2) "to part with" a valued object is "desprenderse de", never "deshacerse de" (the museum lines; one Symmachus dagger twin swept). (3) "Lady Barenziah" is "la señora Barenziah", as "la señora Almalexia" in the same chain and the direction of entry 65; entry 46's licence for "Lady" is not used for her. (4) Prices are bare digits ("10000 de oro"): the brief converts an English thousands comma and there is none. (5) The speaker test of entry 67(4) covers a dropped link, not only an accidental one: Barenziah's line loses the "brandy" link either way (Ra'Tesh alone answers the topic), so the drink takes the alchemy record's name "brandy cyrodílico" and unit 40 was force-applied; unit 45 was force-applied for the upstream mistranslation "tormenta de arena" ("ashstorm", now "tormenta de ceniza"), which had linked the deleted topic "Arena" by accident. (6) "vague falsehoods" is "falsedades vagas" in all four Common Tongue records; "improper" from a formal speaker is "No es correcto"; "seen the world" is "he visto mundo"; the ghost's "Bad place, that" keeps its article-less dislocation "Mal lugar, ese."; "depths" is "profundidades", not "honduras", which reads as the country. (7) Verifier rulings restated: "not the brightest star" is "No es ninguna lumbrera"; "entrar a" (not "en") a guard or a sewer, Mexican tie-break; "report back to me" is "ven a informarme" ("vuelve a informarme" means inform me again); lines with no speaker sex take no gendered adjective; "Ice Blade of the Monarch" is the glossary's "Espada de hielo del monarca" even when the protected topic word "sable" must also appear; "a mano limpia" for unarmed, not "a manos limpias".
Consequences: 24 chunks, 583 items (539 accepted, 29 corrected, 15 disputed); two forced applies (tr-quest-40.000, tr-quest-45.000); three sweeps (3 records, the third a Morrowind Mages Guild line found by the new glossary row); one glossary row keyed "Dwemer construct" because the checker matches "construct" inside the verb; three spell-allow rows (faltarte, queridísimo, rumora).
Status: applied.

## 77. Run 28 (tr-topic-01..24): museum families, Denegor's bark, el Mecánico (2026-09-07)

Decision: (1) Torasa Aram catching the thief is one Spanish line in all twenty records: "¿Qué? ¿Cómo es que tienes esto? ¡Eso formaba parte de la colección del museo! ¡GUARDIAS!" ("formar parte de" is the collocation a collection takes; "eso" points at the object in the player's hands). (2) The museum donation thanks is "Sí, gracias por permitirnos agregarlo a nuestra colección.", the clitic agreeing with the artifact's Spanish name; the inherited "dejar que lo agreguemos" carried no authority and six of the seven swept twins had a gender slip. (3) Denegor's bark is "Sí, sí, claro. Ya te oí la p-p-primera vez." in all twenty-four records: the brief's filler rule (drop a sentence-initial "Oh,") beats the twins rule when the twins are untouched upstream, because the twins rule is about matching a twin that has been through the pass. (4) Bols Indalen's made-to-order armor has one delivery sentence and one "isn't ready yet" sentence across all twenty-seven records: "hecho a mano por este servidor", "Seguro que quedará a tu gusto" (the item as subject, so no adjective genders the player), "y vuelve si quieres hacer otro encargo" (keeps the protected "encargo" occurrence), "Tu X todavía no está listo/lista"; this closes the split noted in entry 75(4). (5) "the Tinkerer" is "el Mecánico" (glossary and proper-nouns rows): "el Constructor" is the Builder's word in four Temple shrine literals, and "Rey Mecánico" is already Sotha Sil's epithet, so the short form names the same god. (6) The speaker test (entries 67(4), 76(5)) is now the routine tool for a disputed link: "Encargo" is answered only by Sharn gra-Muzgob and "sable" only by Garothmuk gro-Muzgub, both Vvardenfell NPCs, so neither link fires for Bols Indalen, Torasa Aram or Gaenor; five records forced. (7) A vocative that genders the player is replaced when a neutral one is free: a priestess's "my child" is "criatura", not "hijo mío"; extends entries 74 and 75(6) from adjectives and epithets to vocatives. (8) "to part with" stays "desprenderse de" (entry 76(2)) against a run-27 Chrysamere record that said "venderla", swept; museum prices stay bare digits (entry 76(4)), one "10.000" regression repaired. (9) The oracle's "twilight wings" phrase is "alas de penumbra" wherever the sage quotes it (one Morrowind greeting swept; the Bloodmoon copy waits for its own run). (10) The elliptical "el Museo" stays lower case for now: the corpus short form is lower case about five to one and "la colección del museo" is lower case in the English too; capitalizing it corpus-wide is an open owner call in STATUS.md.
Consequences: 24 chunks, 749 items (677 accepted, 48 corrected, 24 disputed: 10 writer, 4 verifier, 10 third, most of the third rulings run-level unifications of the four families above); three forced applies (tr-topic-07.000, -19.000, -20.000) for the dead "Encargo" and "sable" links; six sweeps touching 28 records; one glossary row (Tinkerer) and one proper-nouns row (Mecánico); four spell-allow rows (durísimo, malísimos, reforjada, untártelo).
Status: applied.

## 78. Run 29 (tr-topic-25..48): dead topics, mistranslation-born links, "Ese soy yo" (2026-09-08)

Decision: (1) A topic whose Dialogue record is DELETED ("saber", "Nords") carries no link: the protect check's failure on it is noise, so brief rule 9's "avísame" for "let me know" and the demonym "nórdicos" apply with nothing on the other side. This is the limit case of the speaker test (entries 67(4), 76(5), 77(6)): no speaker answers a topic that does not exist. Eight records forced, one swept. (2) A protected phrase that entered the Spanish only through an upstream mistranslation does not outrank the English, even when the topic is live and the speaker answers it, because keeping it costs invented content: "eres el Elegido" in Galms Seles' shell game ("That's not the one"), "trabajos" in Fons Beren's line, "extranjeros" for "outlanders" in the Balmora rumor, which now says "forasteros" and so links the right topic "forastero" instead. Three forced. (3) Galms Seles' shell game is one family: "Let me know if you want to..." is "Avísame si quieres..." in all six records. (4) "That's me." is "Ese soy yo." or "Esa soy yo.", gender from the speaker, in all nine records; five swept. (5) The elliptical "el museo" stays lower case, closing entry 77(10): "Museo de los Artefactos" keeps its capitals as the full name and a cell name; three run records harmonized, one against a correction that had restored the capital. (6) "algún que otro" is peninsular; the neutral form is "uno que otro" (variety-lexicon row; 16 inherited occurrences swept, the Barenziah book in variety-keep left alone). (7) "the Dwemer table set" is tableware, "vajilla de los dwemer" (glossary row), not "juego de mesa". (8) The museum-GUARDS deictics of entry 77(1) hold in the present-tense sibling too ("¡Eso forma parte...!"). (9) "Pandilla del dardo negro" stays lower case, the run-24 district shape. (10) Verifier rulings restated: Helseth's "our mother" recovered from the English as "nuestra madre"; "Fair enough" accepting a refusal is "Está bien"; "for a while" of mourning is "por un buen tiempo", not "un buen rato"; "a city of two minds" is "una ciudad dividida en dos"; a shopkeeper's uno/una for the animal on sale carries the choice filter and stays; Holmar's "hits the ssssspot" is "eso sí que sssssienta bien".
Consequences: 24 chunks, 757 items (687 accepted, 47 corrected, 23 disputed: 3 writer, 17 verifier, 3 third); four forced applies (tr-topic-26, -30, -37, -45) for eleven dead or mistranslation-born links; three sweeps (7 records) plus the variety sweep (16 records); one glossary row, one variety-lexicon row, three prose-ok rows ("diamond pattern" is "estampado de rombos" twice; "an old man" about the dead king), eight spell-allow rows. Open owner call in STATUS.md: whether scripts/protect.py should skip DELETED topics (recommended yes).
Status: applied.

## 79. Terminology scope follows each translated field (2026-09-08)

Context: preparation for the structured term store requires distinguishing a
plugin's ownership from the terminology of text it inherits. The old alignment
discarded source paths and collapsed plugin copies before consumers saw them.
Decision: all four existing Spanish plugins belong to core. Additional layers
declare one parent and their source inputs explicitly. An unchanged Spanish
field retains its uniquely resolved parent's terminology scope; a changed or
new field takes child scope. DialogueInfo identity includes its topic.
Conflicting copies remain inspectable, and an ambiguous parent is an error.
English masters keep their declared load order. No translation is changed by
this infrastructure step.
Consequences: alignment carries layer, field scope, and exact source files.
Core readers and batch application preserve topic and copy identity. Legacy
terminology consumers reject non-core input until the JSON store cutover;
the four terminology TSV files remain authoritative for that next commit.
Status: applied.

## 80. Current terminology lives in scoped JSON collections (2026-09-08)

Context: current forms, rationale, prose allowances, reverse reservations and
name-fix instructions were spread across four TSVs and this history. The
TSVs also mixed inflections with sense alternatives and retained superseded
instructions. A verifier needs one inspectable answer before disputing a term.
Decision: `terms/<layer>/collection.json` is authoritative. Stable concept IDs
survive rendering changes; identical-policy spelling aliases share a concept.
Collections declare their source inputs and one parent. A child addition needs
a rationale, and an override replaces the complete definition with a reason
and decision reference. Lookup, lint, the generated decision index, name fixes
and glossary casing use the same validated definitions. This log remains
append-only history; its old TSV paths describe the workflow of their time.

The initial migration preserves explicit legacy matching lists: whole words,
case/accent folding and escaped-whitespace normalization. Inflections and
human qualifications do not silently add matching behavior. Overlapping senses
report non-enforcement until a supported selection rule exists. Unclassified
legacy variants, missing provenance and deferred work remain visible. Exact
term/direction/scope/type/ID/field/topic exceptions cannot exempt names.

Consequences: 310 glossary rows become 306 concepts, with 288 exact exceptions
and the separate Outlander reservation. The archived TSV bytes and the
line-by-line migration report preserve every row and note. Tower Shield's old
hyphen instruction stays inactive under entry 50; Resist Fire's instruction
stays inactive because its old form is already accepted by the current choice.
Two reused-ID Belt allowances are narrowed to the ring/boots topics identified
by their existing reasons, not expanded to every copy. The frozen comparison
preserves all nine existing prose findings, zero name/reverse findings, 255
used allowances and 33 stale allowances. No translation changes in this step.
`just term` is the writers' and verifiers' first stop for a settled rendering;
`just term-index` refreshes its decision links. TODO 1 closes; TODO 2 remains
open for sense selection and broader explicit matching, not the disproved
claim that Construct currently matches inside constructed.
Status: applied.

## 81. Reconcile the exposed Bloodmoon journal-title copies (2026-09-08)

Context: provenance-aware alignment exposed nine term findings in eight live
Bloodmoon journal titles that previously disappeared behind other plugin
copies. The owner approved the established Spanish terms after reviewing
the English, old wording and recommended forms.
Decision: apply pantanera, Medallón de Hlervu, acechador, portal, ladrón
maestro, bastón and bastón de Magnus to these titles. Each Bloodmoon title
now agrees with its live Tribunal counterpart, following entry 11.
"Gateway Ghost" is "El fantasma del portal", not a ghostly entrance.
The two Marshmerrow titles share "Culto Imperial: Recogiendo pantanera".
Consequences: one text field in each of IC1_marshmerrow,
IC1_marshmerrow_not, TG_SS_Generosity1, FG_CorprusStalker, town_Sadrith,
FG_BigBosses, TG_EbonyStaff and MG_StaffMagnus is corrected. The corresponding
old Correccion Quests records are DELETED and remain untouched. No record,
topic or cell identifiers change. This applies the existing term definitions;
it does not change matching rules or add exceptions.
Status: applied.

## 82. Gather full context before title and sense decisions (2026-09-08)

Context: run 30's Gaenor quest title, "The Natural", was recommended as
"El prodigio" after reading the five journal entries but not the complete
character dialogue. The owner asked for the full quest context. Reading all
31 associated dialogue/journal records, scripts, NPCs and abilities showed a
consistent luck motif: Gaenor calls his bad luck unusual (1225621782201019766),
claims excellent luck when promising repayment (2076874752574127188), and
credits his riches and undefeated streak to fortune (13514253082346028041).
The gaenor_abilities Spell record also grants Fortify Luck 500.

Decision: the owner approved "El afortunado", retaining the writer's title
for DialogueInfo 2639234031414822333 in MS_Natural. "El prodigio" emphasizes
innate talent without the same support from the quest. No external allusion
is asserted. More generally, title and context-dependent sense decisions
require the full relevant English quest dialogue/journal or book, with
mechanics checked when they distinguish the readings. Notes and dispute
reasons cite decisive evidence and record IDs; reviewers independently check
those sources. Missing context is unresolved research, not a taste call.
Routine spelling, punctuation and unambiguous grammar fixes remain local.

Consequences: GUIDELINES defines the research rule, AGENTS points to it
(CLAUDE imports AGENTS), and the prose brief and both workflow prompts
reinforce it. The rule applies to retaining a rendering as well as changing
one. Existing saved Claude workflow scripts and journals are not rewritten.
Status: instructions applied; Gaenor title approved in the verified batch,
pending run 30 application to src/.

## 83. Run 30: Tribunal greetings and journals, Trueflame (2026-09-08)

Context: the final Tribunal run covers tr-greeting-01..07 and
tr-journal-01..13 (20 chunks, 582 entries). Claude completed all rewrites and
17 verifiers before its weekly credit limit; the owner authorized direct
Codex verification of the last three and subsequent dispute adjudication.
The full run's verifier accounting is 519 accepted, 47 corrected and 16
disputed. Accepted counts in three original Claude reports were too high;
519 is derived from input counts minus distinct corrected/disputed IDs.

Decision: (1) Trueflame is "Llama Verdadera", approved by the owner after
reviewing the weapon names and its dialogue/history. Both weapon records
already use that name; "Llama Real" can mean genuine but also suggests
royalty, unsupported by the source. Rename its topic with rename_topic.py
and reconcile all nine prose references, including three in this run.
(2) Detritus Caria's "Champion of Clutter" is "campeón de los cacharros".
The complete collection quest concerns household objects, fabric and
silverware, not scrap metal. Keep the journal family and reconcile the eight
"chatarra" dialogue variants. Both recurring names enter the term store.
(3) The owner-approved Gaenor title is "El afortunado" (entry 82).
(4) False links introduced by mistranslation yield to the English under
entry 78(2): "report to" the plaza is "presentarse", date outcomes do not
invent "trabajo", and "reported as a crime" does not invent a written
"informe". Five records across three chunks need these reviewed overrides.
(5) Almalexia's praise and Gaenor's sarcastic affection are recast without
male player agreement; Fons Beren's greeting drops the male vocative.
(6) "Entrar a" follows entry 76(7) in both Holmar outcomes. "Arena robot"
retains the established sentence-case journal title. "Avisarle" alongside
"ayudarlo" is grammatical; each verb takes its own construction. Defensible
writer choices for Calvus's service, Vivec's servant and the Imperial
silverware wording remain.
(7) TR_Bamz journal 2364417248242112556 sends the player back to Fedris Hler,
not Drin. English dialogue 670117236176892167 and 848132832549217153
explicitly orders a return to Hler, and 2473522454227912742 receives that
report. This is a source journal mistake settled by the actual quest.
(8) Salas Valor's death removes the threat he posed, not every threat to
Mournhold; three journal outcomes preserve that limitation. Shrine
corruption is spiritual corruption; Azura's final journal names Almalexia
explicitly to avoid attributing her madness to Azura.

Consequences: the adjudicated run and 14 out-of-run terminology records
complete the Tribunal dialogue/journal block. The two term definitions
record current names; rejected wording does not authorize unrelated fixes.
No gameplay filters, quest stages or result scripts change. Detailed review,
application and validation records are linked from STATUS.md and
scratch/20260908-run30-adjudication.md.

## 84. Run 30 preflight and validation follow-ups (2026-09-08)

Context: the complete preflight found two additional overrides explicitly
identified in the saved verifier notes but omitted from the initial dispute
list. Entry 83(4)'s five records are therefore not the entire override set.
Decision: also accept 21811258015411882 dropping "diamante" for the fabric's
"estampado de rombos", and 168302404413426767 replacing "juego de mesa ...
enano" with "vajilla dwemer", consistent with Detritus's dialogue and entry
78. The final set is seven exact records in four chunks, each checked before
any forced application. Add one exact Diamond forward exception for the
fabric-pattern journal entry; do not weaken the gemstone rule elsewhere.

Consequences: the build exposed a decomposed accent in 1624416215278124343;
normalize "Insulté" to composed Unicode so the Windows-1252 ESP encoder can
write it. No spell allowances are added. The migration test now freezes the
migration report's inventory and verifies each legacy rule in the live store,
while allowing post-migration terms and reviewed exceptions. Current store
sizes are not historical migration invariants.
Status: applied; final checks and run status are recorded in STATUS.md.


## 85. Project-owned review evidence across execution tools (2026-09-08)

Context: run 30 crossed from Claude Workflow to direct Codex verification
when Claude credits ran out. The owner approved continuing TODO 3 with shared
run state independent of the execution tool. Provider journals and output
filenames alone cannot establish which exact content a review covered.

Decision: record versioned run inputs, writer/verifier attempts and targeted
adjudications in a project-owned format. Bind direct work to exact input and
output hashes; preserve conflicting attempts until explicitly superseded.
Derive counts from validated target membership, retaining discrepant original
reports. A registered review does not apply translations or authorize force.
Research and owner-choice requirements continue to come from GUIDELINES.

Consequences: historical Claude collections and direct work use the same
registration/accounting contract. Missing original bindings remain explicit,
so historical imports cannot become fresh application candidates. The mixed
run 30 replay accounts for 17 Claude plus three Codex reviews, 582 targets and
519/47/16 derived counts; separate amendments record the resolved disputes.
Its original workflow, translations and preparation trial remain untouched.
No new blanket model authorization or model-launch interface is introduced.
Status: registration/reporting implemented; application, reliable checks and
completion bookkeeping remain later increments.

## 86. Run 31: Louis Beauchamp context and narrow application exceptions (2026-09-08)

Context: the owner authorized a small Bloodmoon batch through the shared
run state in Codex. Frozen unit bm-quest-01 contains 25 targets, including
six without aligned English. Original Bloodmoon records were recovered by
matching speaker, corresponding topic, quest filters and result script.
The complete airship journals, all Louis dialogue, captain's journal, door
script and amulet effects establish the context; exact IDs are recorded in
scratch/20260908-run31-review.md.

Decision: preserve Louis's explicit hesitations and repeated false starts
across the batch, while correcting omissions, calques and broken grammar.
The full English supports his offer to hire the player, salvaged Dwemer
parts, self-praise and the final seduction/fever payoff. Use barco volador
consistently within these lines, retaining the existing mi barco volador
topic; this is not a global airship terminology change or a quest-title
decision. Correct Horthmund to Hrothmund in the recovered line, as identified
by the quest, tomb and related dialogue.

Two application exceptions follow directly from source evidence and require
no owner taste choice. (1) Restore the omitted introduction and single
%PCName in 2535126652162589477 by a separately checked direct edit; never
force the placeholder guard. (2) Caius 7182300462392120168 matches reviewed
twin 13405161733617114, including future copying, the cover-story clause
and Book bk_progressoftruth's current name, El progreso de la verdad.
Only its accidental Avance topic link may be forced away. No other link
or token override is authorized by this entry.

Consequences: independent Codex verification accepts all 25 writer results,
with zero corrections or disputes; 21 fields change and four greetings stay
unchanged. Writer, verifier and exception decisions retain separate hashed
events. A pre-apply report establishes review completion; source readback
establishes application. Version 1 reports the intentionally changed source
basis as stale afterward, so that report alone cannot represent completion.
Validation and the remaining infrastructure work are recorded in STATUS.md.

## 87. Required check evidence and thresholds (2026-09-08)

Context: the owner authorized the reliable-checks increment after the run 31
trial. The shell wrapper could hide command failures behind filtered output;
individual reporting tools can also exit zero with findings.

Decision: preserve each command's logs and exit code, and separately enforce
the required result thresholds. Lint consumes structured findings; name/rank
issues block completion while prose findings remain visible under the existing
commit rule. Type mismatches, unknown words and variety hits must be zero.
Missing/malformed summaries fail. A later success cannot erase an earlier
failure. The existing strict just build recipe already propagates failures.

Consequences: each attempt has a new directory, atomic versioned receipt and
source/rule fingerprints; changed inputs or incomplete execution cannot pass.
Read-only status checks current inputs and preserved logs. External English
masters and installed dictionaries remain environment dependencies; recheck
after environment changes. Check evidence neither approves translations nor
proves application, and does not update allowlists or shared review state.

## 88. Reviewed prose application and interruption recovery (2026-09-08)

Context: the owner authorized the application increment after reliable checks.
Run 31 showed that intended source changes need application evidence distinct
from review-state freshness, and that broad force flags mix unrelated risks.

Decision: preflight the complete fresh reviewed run into immutable file
snapshots and exact source/review bindings, then apply explicitly and serially.
Only core dialogue/book text is supported in this increment. Every plugin
copy must agree with the prepared text. Protected exclusions, exact topic
identity, placeholders and book markup remain enforced. A recorded amendment
may waive only the exact dropped links for its exact final text; other
failures cannot inherit that waiver. Renames, scripts and source-restored
placeholders remain separate reviewed operations.

Consequences: each source file is replaced atomically and checked by readback.
After interruption, source bytes determine whether it is original, applied,
or unexpected; retries skip applied files and refuse unexpected versions.
The application receipt does not imply validation succeeded, and the original
review state remains intact. Checks and application share a local lock.
No automatic rollback overwrites an intervening edit. Validation evidence and
the isolated real-data replay are recorded in STATUS and the run-loop plan.

## 89. Completion from matching evidence (2026-09-08)

Context: review, application and checks each establish a different part of a
run's outcome. The owner authorized the next bookkeeping increment.

Decision: a read-only completion command joins the saved completed review,
verified applied snapshots and passing checks over exactly the final source
and rule basis. It validates required logs and metrics again, retains warnings
and original verifier counts, and reports resolved disputes separately from
remaining decisions. It never makes the original review basis artificially
fresh after application.

Consequences: the result includes a STATUS row draft and optional evidence
hashes, not an automatic STATUS/queue edit or commit claim. Scope is editorial
input; chunk count cannot substitute for frozen-plan unit coverage. Changed
inputs or evidence require another inspection; changed external environment
requires fresh checks. Historical/manual receipts need their existing audit
path and cannot silently become current completion evidence.

## 90. Ristaag dialogue context and name references (2026-09-08)

Context: run 32 reviews the 28 records in `bm-quest-02`, the first dialogue
unit for BM_BearHunt1. Complete BearHunt1, BearHunt2 and FrostGiant1 journals,
associated character dialogue and the alternate branches were checked by the
writer and independently by the verifier (28 accepted, no disputes).

Decision: preserve Rolf's third-person self-reference and the change from
player as helper to player as leader. Match in-batch references to the NPC
name fields `grerid axe-wife` (Grerid Esposa-Hacha) and `sattir the bold`
(Sattir el Osado); this changes no NPC name or established term. Both ritual
purpose twins receive identical Spanish. The Hello twins remain consistent.

Korst's castle directions restore the omitted underwater entrance. English
DialogueInfo 28183214392602821366 locates it in the waters north of the castle;
BM_FrostGiant1 29424225121377211373 explicitly specifies under the water.
The previous Spanish omitted a fact the player needs to find the entrance.
Keep Korst's suspicion of mortal involvement uncertain, as the full quest
later clears the rieklings. The protected `trabajo` links fit both rewrites.

Consequences: 21 text fields change across five Bloodmoon dialogue files;
seven reviewed records remain unchanged. No link waiver, placeholder repair,
source recovery, renaming operation or out-of-batch sweep is required.
This completes one frozen unit, not the whole Ristaag quest or its journals.
Evidence and infrastructure inventory: `scratch/20260908-run32-review.md`.

## 91. Ristaag completion, hunt language and invitation twins (2026-09-08)

Context: run 33 covers frozen unit bm-quest-03 (28 targets) and one explicit
companion, the identical-English invitation 7585277012213828179. The writer
and independent verifier read the complete BearHunt1/2 and Ceremony1 journals
and relevant NPC dialogue, including unfiltered lines. All 29 targets were
accepted, with no corrections or disputes.

Decision: preserve the hunt's completion deadline and conditional failure
warning. English journal 17474207751222521222 requires slaying the Spirit
Bear and returning its heart by daybreak; dialogue 26117263882304727628 and
314634311347826444 describe the deadline and possible divine displeasure.
Assisting means helping the hunters, not merely attending the ceremony
(33121380253777860 and journal 5851227881731623173); both affected lines
retain asistir with the hunters as its explicit object. Praise in
88162600726978799 becomes Alabado sea el Creador.

Dialogue 3178757569999592 describes a ritual kill, not murder. Its final
text is "Hemos abatido al Espíritu Oso. Debemos llevarle el corazón a
Ojo-de-Viento." Drop only the accidental asesinado topic link for that
exact text. All ten responses to that topic belong to Carnius or Falco's
unrelated assassination branches; none belongs to Rolf. Preflight refused
the drop before the exact amendment, then passed with all other guards
intact. This requires no broad force flag or topic rename.

Invitation twins 303272634939816501 and 7585277012213828179 use identical
Spanish, including the existing NPC name Rolf Diente-Largo. Their separate
BearHunt1 and Ceremony1 gates lead into the same hunt; both result scripts
set BearHunt1 to 15. Correct the other in-batch Diente-largo references to
that name's casing, without renaming an NPC or changing terminology.

Consequences: 22 fields change across three files; seven stay unchanged.
The companion is separately registered and verified before the combined
application, with the original preparation basis preserved. Completion
counts 29 targets and two chunks, but only one frozen unit is credited;
bm-quest-06 and the quest journals remain queued. Evidence and infrastructure
inventory: scratch/20260908-run33-review.md.

## 92. Explicit companions during fresh run preparation (2026-09-08)

Context: run 33 needed one identical-English invitation outside its frozen
unit. The companion was reviewed normally, but preparing its input and a
combined manifest required one-off Python. The owner authorized a supported
preparation path and the next translation unit.

Decision: extend prepare-run with --companions FILE. Each request names an
exact core dialogue/book text target and a reason; dialogue requires its
topic. Extract current source context through the normal batch path, retain
protections and twins, and refuse unavailable/protected targets or conflicting
copies. Deduplicate against selected unit targets and chunk additions normally.
Bind the manifest to the preparation basis, preserve reasons in the inventory,
and give companions no frozen-unit credit.

Use a new run directory with the original ranges when research adds scope.
Do not edit an existing run, infer companion membership, inherit its approvals
or construct a parallel state-expansion mechanism. The prepared output enters
the existing writer/verifier/application path. The live run 33 replay prepares
29 targets in two chunks with one frozen unit and no source writes; new review
state correctly requires both chunks to be written and verified.

## 93. Ulfgar's quest context and cured-werewolf dialogue (2026-09-08)

Context: run 34 reviews bm-quest-04 (23 targets) with four explicit companions
prepared by --companions. Full Brodir Grove journals, Ulfgar's living/ghost
dialogue, bk_Sovngarde and the stone scripts establish the story; the Hircine
mission and cure journals establish Korst's and the witch's alternate gates.
Two missing English lines were recovered by matching the corresponding topic,
speaker, data, quest filters and result script: Spanish22205205841615211722
to English191342994444195886, and Spanish1942945082700022113 to
English1302623000259477530. Prepared English fields remain untouched; research
records the exact original sources.

Decision: preserve Ulfgar's mistaken search for a physical entrance before
bk_Sovngarde and journal1178610488487319471 reveal honorable death as the
entrance. Keep his five-hundred-year and Ysgramor claims as the English gives
them. Fix the elf greetings' hewn/oak image to talado/roble and the blood's
owner to the addressed player. Keep repeated greetings identical. Distinct
ghost greetings retain their triggers and the first greeting's additional
thanks for willingness to help. Each stone grants its own attribute, as the
four stone scripts establish; do not promise all attributes from one stone.

Keep the coughs, gasps and interruption in death speech1680795301035110486.
Its final "Ya vooo..." renders the source's interrupted "I'm cccooo...";
vooo is an explicit spell allowance for this utterance. Pronoun las refers
to the gates Ulfgar sees before mentioning his brothers. No broad exclusion
or protected-record change is needed.

Korst's cured-curse response first restores friendship with the skaal, then
names the player Blodskaal. It does not say that tribal membership has already
been restored. The primary and two companions receive identical wording,
retaining Rigmor Mediamano and camarada de sangre. The witch's primary and
two companions retain Hircine as the player's master and require finishing
his current orders before the cure ritual continues. Full BearHunt2,
Ceremony2, FrostGiant2 and cure branches support the same text at all gates.
No new term, title, topic rename or link waiver is introduced.

## 94. Preserve Spanish letters in source filenames (2026-09-08)

Context: the ASCII-only filename filter rendered búsqueda as b_squeda.
The owner requested Spanish characters specifically, after proving round-trip
correctness.

Decision: split.safe_name preserves áéíóúüñ and their uppercase forms in
addition to its existing ASCII set. Normalize labels to NFC before filtering
so composed and decomposed accents produce the same label. Other character
runs still become underscores; the 60-character cap and order prefixes stay.
rename_topic already shares this helper. Rename the 640 existing source
files with Spanish letters in their labels without changing any file bytes,
record IDs, translations or editor notes.

Before migration, all four plugins were tested in disposable trees: joined
JSON and built ESP bytes were identical before/after filename changes.
ESP decode, split using the proposed rule, join and rebuild also reproduced
identical ESP bytes. Evidence: tmp/spanish-filenames/, including moves.json
with before/after paths and content hashes. Behavioral tests cover the
Spanish whitelist, Unicode normalization, unsafe characters and split/join.
All 14 allowed lowercase/uppercase Spanish letters also survived a dedicated
JSON-to-ESP-to-JSON probe unchanged. All 156 tests and the required project
checks pass; the live build matches the pre-migration ESP bytes for each plugin.
Historical path-bound run evidence remains historical; fresh preparation and
alignment use the renamed paths. No terminology decision changes.

## 95. Carius disappearance dialogue in full quest context (2026-09-08)

Context: run 35 reviews all 36 targets in bm-quest-05 after the filename
migration. Fresh alignment and preparation use current Spanish filenames;
all 640 migrated files were byte-identical renames, and all 4611 aligned
source paths exist. Record IDs and game references are unchanged.

Decision: preserve the different accounts in the full BM_CariusGone journal
and associated unfiltered NPC dialogue. Gaea suspects the skaal; Saenus
denies they instigated the attack but believes they know more. Their orders
to earn trust and remain in the village keep that distinction. In
13282156451364528343, the clear course is the next action, not a clear road.
Gaea's Npc record establishes female agreement in 49481578831127375.

Tharsten's disclosure refusal means all he is willing to say, not all he can
say. His twin descriptions of Imperial toil mean poor results and slow
self-destruction; unfiltered English632432633395725344 and1557527166286930339
support that reading, without inventing mutual killing. The returned gift
is ancestral remains: journal20/25 and the misc_Skull_Skaal transfer identify
the skull. Korst asks what winds brought the visitor, not what news they
bring. Repeated English lines remain consistent across alternate gates.

Tharsten's greeting5994255621904029621 speaks for the skaal: we do not know
you. Correct no te conozco to no te conocemos. Dropping exactly te conozco
is allowed only for this reviewed final text: that unrelated topic has one
Blatta Hateria response1729619450435728325, gated by A2_4_MiloGone>=20.
Tharsten has no response to it. The exact-link amendment handles the correction
without a general force flag, topic rename or manual source edit.

## 96. Ordinary direct-result registration without handwritten specs (2026-09-08)

Context: runs 31-35 used per-run Python to assemble run identities, input/output
hashes and verifier parent IDs. The owner authorized the next infrastructure
increment after run 35. Existing shared state remains the evidence authority.

Decision: add run-state record for ordinary writer/verifier results. Derive
identity and input hashes from saved state, hash the actual output, and pass
through the existing validator and atomic state save. A verifier must explicitly
name the writer event it reviewed and supply its classification report. Never
infer the newest writer or invent a review. Origin and research references are
required; these references remain narrative evidence, while the report content
is embedded in the event. The caller asserts the work covered the bound inputs.

Reject stale inputs and active outputs, historical runs, foreign or superseded
parents, and invalid role arguments. Recheck freshness before publishing under
the existing lock. Identical retries retain the same event; distinct results
remain conflicts. Explicit register specs remain available for amendments,
exact links, historical work and superseding attempts. No format change,
source application, model launch or automatic bookkeeping is introduced.

The live preparation-only trial registered an unchanged mechanical writer
output for the already-completed bm-quest-05, then correctly reported missing
verification. It gives no unit credit or application authorization. This trial
also exposed run-state's old just argument interpolation: the recipe now passes
positional arguments intact, including spaces, apostrophes and punctuation.

## 97. Ristaag preparations and the cursed captain (2026-09-08)

Context: run 36 reviews bm-quest-06 (33 targets) and one explicit journal
companion. Full BM_Ceremony1/2 and BM_CursedCaptain/_a journals, Geilir's
related BM_SadSeer branches, unfiltered NPC dialogue, the complete English
bk_BM_Aevar and relevant scripts establish the story. Writer and independent
verifier recovered two missing English lines by topic plus exact record
signature: ES 31268104452642012994 -> EN 2915219787326317995 and
ES 1397818698383126190 -> EN 22290490614177109, both under that night at sea.
Signatures alone also match other topics, so topic identity is essential.

Decision: restore the companion journal 30/12062275342203125141's missing
negation and duration: Thormoor has not slept since the wreck, over six months
ago. Preserve his guilt after the curse is lifted and the permanent curse if
Geilir dies. Correct Gyldenhul reward directions to a barrow on an island off
the northeastern coast, rather than equating the barrow with the island.
Whitespace-only English reward variants 2467914181324123642 and 3187114073240217891
now share identical Spanish. Preserve 71382752095631387's explicit English
ice-dungeon variant; its common key/map scripts and actual tomb interior do
not justify silently harmonizing a discrepancy in the original dialogue.

For the Ristaag, EN 2526574592875611269 says the time has almost come;
EN 212221359119662936 assigns retrieval to the player. The latter's divine
breath image concerns the All-Maker's spirit/favor, not anxious breathing:
bk_BM_Aevar identifies the Winds with his Spirit, and Korst's
Oneness 826332363216429923 connects harmony to his grace. Preserve the image
as the Creador's aliento not flowing freely among the Skaal. Wolf summoning
explicitly puts the wolves at their side. Existing reviewed cure, witch and
invitation twins stay unchanged; Hello 1327476691554731527 matches the existing
Greeting 1/240861350657846783.

Tumbas de Skaalara 1287921638283156835 has no direct English counterpart
found. Keep it unchanged: BM_Ceremony1 journal 20/10707733998420530 and
Korst 3617189622590827468 independently corroborate its directions. This is
content corroboration, not a recovered English record.

One exact-link amendment permits robado to disappear from
DialogueInfo 3369166081042929178's reviewed simple-past theft wording.
All four live robado responses belong exclusively to Athanden Girith and
MV_OutcastAshlanders, concerning stolen guar hides; Korst has no response.
Preflight refused the drop before the amendment and passed afterward.
No general force switch, source bypass or protection-rule change is used.

The live topics eterno despertar and mi único amigo remain unchanged in this
text-only run. The former describes sleeplessness; the latter refers to
Oddfrid, explicitly female in Geilir 1690423295912415616 and 20888149043190219153.
A separate rename_topic.py operation must correct labels and linked prose
together; these are recorded follow-ups, not permission to drop functional
links in batches.

Consequences: 30 accepted, four verifier corrections, no disputes; 30 fields
change across seven files, four stay unchanged. One companion earns no extra
frozen-unit credit, and later journal units remain queued. Both ordinary
writer/verifier pairs use run-state record with explicit writer parents;
the link amendment still uses an explicit spec. Operative preparation and
receipts: tmp/runs/run36-expanded/. Audit: scratch/20260908-run36-review.md.

## 98. Exact-link amendments without handwritten specs (2026-09-08)

Context: run 36 used run-state record for ordinary writer/verifier results,
but the reviewed robado exception still needed a per-run Python spec wrapper.
The owner authorized the next infrastructure increment.

Decision: add run-state amend-links for one exact DialogueInfo.text target at
a time. Require an explicit verifier/amendment parent, topic and record ID,
complete dropped-link set, reason, origin and evidence. The field is text;
the parent supplies the chunk, complete final text and unchanged output
artifact. No new translation text, output copy or source write is involved.
Books are excluded: they do not use dialogue hyperlinks, and application does
not produce the topic-link failure that this exception handles.

Require either source-settled or recorded owner authorization. These declare
the caller's judgment; the tool cannot prove the research or approval. Inspect
the English and the relevant speaker/quest before declaring an accidental
match. Check the exact dropped set with the application's existing live
vocabulary and matching rules, preserving case-insensitive, accent-sensitive
whole-word behavior. Narrative evidence references retain their limitations.

The selected chunk must be fresh and review-complete, without disputes or
conflicts. New decisions extend its current event; exact retries of active
chain events remain idempotent. Refuse historical, stale, superseded or foreign
parents, topic reconciliations and new branches from older parents. Share the
existing registration validator, state lock and atomic save, rechecking inputs
before publication. Other chunks may remain unfinished; application still
requires the whole run and checks every existing guard.

The fresh structural trial in tmp/runs/link-amendment-trial1/ uses current
completed run36 text, with one deliberate companion paraphrase dropping
superviviente. All three responses to that topic belong to Falco Galenus and
CO_3b, not the journal's Geilir. Preflight refused the drop, then passed after
the exact amendment. Retry returned the same event and preserved state bytes.
Trial writer/verifier records are mechanically checked fixture evidence, not
new independent translation review. Nothing is applied and no unit is credited.

Explicit register remains for changed text, disputes, superseding attempts and
advanced operations. Launch and automatic bookkeeping remain unfinished.

## 99. Aesliip and the test of strength (2026-09-08)

Context: run 37 reviews bm-quest-07 and three explicit BM_Draugr journal
companions. Full English quest journals, unfiltered Aesliip/Korst/Tharsten
dialogue and the barrier, frost-daedra and Aesliip scripts establish the
sequence, alternate outcomes and prophetic meaning of the lake fire.

Decision: restore the forces involved in Korst's lake explanation
(ES70118945228974565 / EN12900302982468010011), not additional work to do.
EN261332120581947192 identifies the fire as a prophecy sign. Aesliip's account
(ES19720256761346027373 / EN1484314981653727885) says the daedra would destroy
island life and his people; remove the invented personal victim and restore
the certainty of their plans. EN31723277251434822930 describes living flesh,
not fresh flesh. EN17076290772015220859 preserves possible victory and an
unholy plane, not guaranteed victory and pagan religion. Mortal in
EN9090145591785413729 addresses the player, corroborated by the unfiltered
greeting 25975301582375416567; retain the vocative.

The farewell 14708102491166918715 allows Aesliip to rest, rather than imposing
an obligation. BMFrostDaedraScript reaches journal 80 after ten deaths;
aeslipScript forces the farewell, whose result grants the ring, sets stage 85
and kills him. Refusal and earlier death remain separate branches.

Companion journal 62/1650197381186913157 restores the Skaal's actual refusal
to listen and figurative exclusion, before his self-transformation. Journal 65/
85037611666131569 restores eventual death anticipated in the past, not
imminent present death. Journal 100/9873180303193814842 reports what happened,
not a plot. Aesliip 1984363691010128667 and 3258053912282825504 independently
corroborate the sequence. Remaining journal prose stays in its queued unit.

Missing ES 16151297751687713013 is recovered as EN 41071852046625801 under
lago Fjalding/Lake Fjalding. All nontext fields except adjacency/record IDs
and the translated speaker_cell match; normalize only Skaal Village to
Poblado Skaal. Both require BM_Draugr >=100. The question asks what the lake
events mean, not what other speakers mean by their words.

Exact-link review covers trabajo on Korst's explanation and matarme on
Aesliip's account. Every live trabajo response is restricted to other named
Morrowind NPCs (79 responses). The only matarme responses are seven for
Tongue-Toad and two for Carnius Magius. Neither topic has a response for the
relevant speaker. Source-grounded amendments must bind the exact unchanged
verified text and actual dropped links; no broader protection waiver applies.

Operative research and receipts: tmp/runs/run37-expanded/. Tracked audit:
scratch/20260908-run37-review.md. The three companions earn no additional
frozen-unit credit, and the initial preparation remains preserved.

Consequences: all 25 targets independently accepted, no corrections or disputes;
25 fields changed across 12 files. Both exact-link amendments use the supported
helper on unchanged verified output, after preflight refused each drop in turn.
All required checks and completion pass, with no other exceptions or warnings.

## 100. Atomic alignment publication and context snapshots (2026-09-08)

Context: run 37's expanded preparation overlapped an existing context reader.
align.py truncated the live table and rewrote it in place; ctx encountered an
incomplete row. The owner authorized atomic publication. Investigation also
found that candidate sidecars were unbound and the twin cache used current path
metadata even when its rows came from an earlier read.

Decision: stage both UTF-8 outputs as temporary siblings, flush complete data
and replace paths atomically, sidecar first and main table last. Preserve the
mode of existing files and remove temporary files on handled failure. Parsing
or staged-write failure preserves prior outputs. Main replacement failure
preserves the prior table; the sidecar can already be newer. This is atomic
per-file publication, not a two-file transaction or a power-loss durability
guarantee. Concurrent source writes and alignment producers still need coordination.

Each candidate row records its main table's SHA-256. ctx hashes and parses the
same open-file snapshot, passes that identity to candidate lookup and omits the
whole sidecar with a diagnostic if any binding differs. Empty sidecars contain
no suggestions. Legacy unbound sidecars remain readable with an explicit warning.
After interruption or competing publication, rerun alignment to restore matching
candidates. No stale candidate is silently offered as belonging to a new table.

Twin-cache identity includes the actual supplied context rows, including text,
topics and provenance, rather than the current file path's timestamp/size.
Cache publication is atomic too; a late old reader can replace the cache but
cannot make its contents appear valid for different rows. Existing public row
parsing behavior is retained through a shared stream parser. Remove the unused
legacy candidate writer rather than leaving another direct-write path.

Tests exercise visible complete snapshots, failure preservation, mismatched
candidate omission, held old snapshots, legacy input and cache correctness.
The live full-corpus publication trial is under tmp/atomic-publication/.
All 201 tests pass, including 13 new behavioral tests. The live trial observes
five complete snapshots across publication, with identical main-table bytes,
45,352 fields, 461 candidate topics and 8,850 unchanged source files. Distinct
old/new generations and injected failures are covered by the isolated fixtures.
Required checks pass in tmp/checks/atomic-alignment1/: lint name/prose,
typecheck, spell and variety report zero; all four plugins build. No source
translation or frozen-unit credit changes.

## 101. Read-only next-work recommendations (2026-09-08)

Context: preparation, result registration, reviewed application and checks are
available, but deciding which writer/verifier work to launch after interruption
still requires manual interpretation. The owner authorized run-state next as
the next bounded step toward launch automation.

Decision: derive a read-only guide from the existing report and immutable event
bindings. Each chunk is write, verify, resolve, blocked or ready. Writing names
the prepared chunk/hash and brief; verification names one unambiguous active
writer event and its output/hash; resolution names the current review/amendment
and the exact remaining disputed targets/reasons. Superseding work never
silently selects a conflicting or mismatched parent. Ready chunks wait for the
whole run; only all-ready recommends preflight, never direct application.

Historical runs/events and stale inputs suppress work globally. Check every
active result output, including a lone writer or an unreachable amendment;
the report's chain checks alone cannot establish their freshness. Superseded
outputs can be ignored only when an active review no longer depends on them.
Local conflicts block their own chunks while retaining independent work
elsewhere. Run-level review is an umbrella phase, not a scheduling instruction.

Return human output or version 1 JSON. Read one state snapshot, repeat evidence
inspection and compare state bytes before printing; reject observed drift.
No lock file, directory, state mutation, provider selection, launch, reservation
or approval inference is performed. A printed result is only a snapshot, not a
guarantee about later inputs. Exit zero includes successfully inspected blocked
states; unreadable/invalid state or observed drift exits nonzero.

Do not discover application or check receipts. Applied translation runs retain
their stale preparation basis, so direct the operator to existing receipts
instead of recommending reapplication. Application preflight still checks its
own supported operations and every protection guard.

The fresh structural trial in tmp/runs/next-action-trial1/ uses bm-quest-08,
22 targets. Initial next recommends writing; a mechanically unchanged writer
result makes it recommend independent verification of that exact event.
Inspection preserves state bytes. This is fixture evidence, not translation
review: no verifier, application or queue credit is claimed. Existing completed
run37 correctly reports blocked from its stale original basis.

Validation: all 219 tests pass, including 18 new behavioral tests. Independent
review found no blockers. Required lint name/prose, typecheck, spell and variety
checks report zero; all four plugins build (tmp/checks/next-action1/).

## 102. Explicit direct-agent task handoffs (2026-09-08)

Context: next-work recommendations identify exact eligible inputs, but direct
agent assignments still require manually rebuilding writer/verifier instructions.
Preserve full-context translation standards across execution tools without
coupling the project state to a model provider.

Decision: run-state task requires an explicit chunk and emits a read-only
writer or verifier handoff from the current next recommendation. Include the
run identity, repository root, state snapshot hash, original chunk, current
input and brief hashes, exact writer parent and complete task instructions.
Verification needs the original batch as well as the writer output. Refuse
noneligible chunks, historical/stale evidence and observed concurrent drift.
Keep independent eligible chunks available despite unrelated local conflicts.

Require complete relevant English journals, alternate outcomes, unfiltered
speaker dialogue, whole books and gameplay evidence when interpretation needs
them. Both roles consult settled terms; the verifier independently checks the
sources. Preserve exact target identity, including reused INFO IDs' topics,
and return complete batches plus exact verifier classifications. Missing
context stays unresolved; owner choices return to the orchestrator after
research. Instructions alone do not prove the work was performed.

No provider choice, launch, reservation, result registration, adjudication or
application is added. The orchestrator assigns independent agents and new
artifact paths, checks freshness before dispatch and records completed results.
The packet is a snapshot; existing registration/application validators remain
authoritative. Current GUIDELINES.md remains required reading, not a newly
fingerprinted preparation input. Translation queue and unit credit do not change.

Validation: all 232 tests pass, including 13 new handoff tests. An exact-topic
writer/verifier registration round trip retains a dispute for only the intended
reused INFO ID. The live mechanical trial generates a 22-target verifier task,
checks its exact parent and all artifact hashes, and preserves state bytes;
it dispatches no agent and grants no approval or credit. Required lint,
typecheck, build, spell and variety checks pass in tmp/checks/task-packet1/.

## 103. Aesliip's account and strength-test completion (2026-09-08)

Context: run 38 reviews bm-quest-08, 22 dialogue fields continuing the
BM_Draugr strength test. Both roles independently read all target contexts,
the complete 16-stage journal, unfiltered Aesliip/Korst/Tharsten dialogue and
four quest scripts. Each retained 267 complete English source records.

Decision: Greeting 1/9350210202355119218's "this poor soul" refers to Aesliip,
not the player's soul. His full account identifies stronger frost daedra and
his own miserable existence. Preserve the conditional threat if interrupted.
English grew old/3258053912282825504 (Spanish envejecí/1344831305125161186)
describes an Eater of Flesh, not viscera. Restore the voluntary extension of
his life and past ability to maintain the barrier for his people's survival.
The journal and scripts distinguish immortal life from invulnerability and
support both hostile death and voluntary release after the daedra die.

Korst's Aesliip/2661814100341231315 says he read historical accounts, not heard
stories. Preserve his early incomplete knowledge rather than inserting the
later revelation. Greeting 1/271356762257920696 asks for news about Aesliip;
match the meaning of Hello/5732240791013118403. The completion branches
313774185293056124 and 1914988672101923 distinguish discovering more creatures
from recognizing Aesliip's unexpected nature. Korst's "would be proud" remains
conditional personal endorsement, not formal admission or a future promise.

Retain aldea skaal in the parallel return instructions. Replacing it with
poblado skaal caused the longer cell match to hide the separate Skaal topic
match in two lines. Both phrases express village accurately; no protection
exception is necessary. Retain the Vas cell string naturally in the existing
directive "Vas a probar tu fuerza". No topic/cell renames or term changes.

The generated writer and verifier tasks were used for actual work for the
first time. The verifier independently corrected three "al aldea" agreement
errors introduced by the writer's late phrase substitution. Final review:
19 accepted, three corrected, zero disputed; 18 changed fields across four
files and four unchanged. No companions, owner choices or application
exceptions. The exact parent/output bindings and full research are retained
in tmp/runs/run38/; scratch/20260908-run38-review.md records the audit.

Validation: all required checks pass, including zero lint name/prose findings,
type mismatches, unknown words and variety hits; all four plugins build.
complete-run confirms matching review, application and checks. Snapshot audit
confirms only the 18 reviewed text fields changed. No implementation changed;
the previously passing 232-test suite was not rerun. One frozen unit is credited;
next is bm-quest-09. Generate both human and JSON handoffs next time so agents
can inspect hashes without parsing the human prompt's embedded JSON.

## 104. Athellor's research, hiring and ancestry links (2026-09-08)

Context: run 39 reviews bm-quest-09 plus one explicit refusal companion.
Both roles independently read all 19 unfiltered Athellor responses, the full
eight-stage BM_Falmer journal, the complete bk_snowprince and SnowPrinceBook
script. Fresh expanded preparation retained the original 14 targets and added
the refusal response; no approval was inherited from the initial preparation.

Decision: preserve Athellor's personal conviction about Falmer ancestry and
assimilation. The book supplies evidence he interprets; it does not prove his
genealogy. English Elven ancestry/73568883172923504 and BM_Falmer30/
51002920850123312 describe understanding himself and his past. Render this
naturally as conocerme mejor, and preserve his current long-standing belief.
Some physical work means part of the work, not most. Hire an explorer/
109292383113818899 sends the player alone; Athellor remains behind. Restore
the missing insulting judgment in some research/2825917023607604 and Solstheim
in 935324048267962220. Keep the deliberate vacííío and the farewell's drink-or-
three joke. Identical returning-player questions retain identical Spanish.

The companion, Spanish contratar un explorador/31046653311261338, maps to
English hire an explorer/291199704243078759. Fix ibas a ayúdame and restore
the explicit offer remaining open unless another person accepts. This is
the same quest's refusal branch, with Choice2 and BM_Falmer40.

Permit only the exact descubrimiento drop on ancestros elfos/
32160324403001111747. Its sole response, Falco Galenus/25073168511684320665,
describes burial-cavern ice and starts CO_8; Athellor cannot answer it.
The source's self-discovery does not require this unrelated topic. Record
the source-settled exception against the unchanged verified text.

Independent verification also restores ancestros elfos in noción absurda/
17893171522351311733: English absurd notion/2454977152471127391 explicitly
mentions the functioning Elven Ancestry topic. Both inherited ancestros élficos
and the writer's ascendencia élfica missed the Spanish topic phrase. The
current protection guard only detects dropped existing matches; it cannot
detect this already-missing link. This supports the existing topic-graph TODO,
without adding new infrastructure in this translation run.

Queued follow-up in bm-journal-07: BM_Falmer100/30751120132903932323 should
attribute the Falmer identification to Athellor (English "he's convinced"),
rather than state it as independently established. This journal record has
no wording dependency on the current dialogue rewrite and remains unedited
for its scheduled full journal review. No new term or topic names are chosen.

Validation: all required checks pass in tmp/runs/run39-expanded/checks1/:
zero lint name/prose findings, type mismatches, unknown words and variety hits;
all four plugins build. complete-run confirms matching review, application
and checks. Final count: 15 reviewed, 14 accepted, one corrected, no disputes;
14 changed fields across five files. One frozen unit credited; next is
bm-quest-10. No implementation changed; the previously passing 232-test suite
was not rerun.

## 105. Castle Karstaag investigation and prophecy branches (2026-09-08)

Context: run 40 reviews bm-quest-10 plus one explicit prophecy twin. Both
roles independently read the full BM_FrostGiant1/2 journals, unfiltered
Korst/Krish/Dulk dialogue, the full BM_WildHunt journal and relevant scripts.
The alternate prophecy response was added through fresh preparation before
writing, with no inherited approval or extra frozen-unit credit.

Decision: English prophecy 42001525078441237 and 290981711030222697 are the
same Korst speech at BM_FrostGiant1>=100 and BM_FrostGiant2>=100. The god
walks the land, not the lake; preserve identical Spanish in targets
22505136992110713906 and 271142400264930759. The lake fire is a separate
sign. Earlier prophecy 669810812554831620 says only some signs have been
seen. Retain its mythic time-before-time wording without asserting that all
signs are already present. Keep the functioning three-signs topic phrase.

Krish 383724071193512580 describes taking over after Karstaag left, not
Karstaag resigning. His 11774196773100623651 "in good shape" means improved
prospects at the castle, not physical health. The pact with grahl in
3732126002875911563 is past; they turned on and ate his followers. Journal
16483189241199831812 corroborates the betrayal. Keep his short, conversational
voice and the functional hacerse cargo and ir arriba phrases.

Dulk 13408192562450215670 deliberately repeats "No more to say"; restore it.
His 11007238811106811874 describes having no opportunity to kill horkers while
occupied with the castle rebellion, as journal 28761198473158622384 confirms.
The wolves took Karstaag and left Dulk alone in 25490176701728415688; the
plural subject matters. Preserve Dulk's panic, repetitions and self-naming.
Korst 15628193861261426220 reports one massacre, not ongoing massacres;
15547192482998724673 says nothing more to learn, not nothing left to do.

Permit only the exact seguridad drop on core DialogueInfo 1205731571564212349,
text, topic muerte de los Horkers. English 33065093224215091 means keeping
the player safe, naturally te mantenga a salvo. The complete seguridad topic
contains a Savant response 9397279062618732489 about locks/traps and a Hecerinde
response 22900249262481225255 for TG_BalmoraDefenses. Korst is a Shaman and
cannot answer either. His result gives BM ice longsword_FG_Unique, a sword
with BM_icefire (FireDamage and WeaknessToFire). Journal 23622907264037847
agrees; karstaagtrollScript removes grahl regeneration while they burn.
No reward-source discrepancy, term change or topic rename is needed.

The first checks found redecorar as one unknown word. It is valid re- +
decorar and directly matches English 11774196773100623651 "redecorate";
previous redecorarlo uses the same verb. Independent review confirms a
documented spelling allowance, with no prose change. Original application1
and failed checks1 stay unmodified. After verifying the entire live basis
and snapshot hashes, restore only this run's seven files, refresh alignment,
and prepare application2 with the new allowance. Its reviewed targets and
source changes are identical; only the spell-allow.txt basis changes.
This reveals a useful next step for TODO 3: check proposed spellings before
source application while keeping allowance decisions explicit.

Validation: application2 and checks2 pass complete-run. Final lint name/prose,
typecheck, spell and variety report zero findings; all four plugins build.
Review totals: 22 targets, 20 accepted, two corrected, no disputes. Exactly
20 text fields change across seven files, two remain unchanged. One frozen
unit credited. No implementation changed; the previously passing 232-test
suite was not rerun.

## 106. Check proposed spellings before application (2026-09-08)

Run 40 discovered valid redecorar only after source application, making an
allowance change require a fresh application basis. Add an explicit read-only
spell-batch diagnostic over complete proposed dialogue/book text before result
registration and application preflight. Reuse corpus tokens, es_ES dictionary,
allowances and record exclusions; preserve topic-aware locations and input/rule
hashes. Unknown words fail the diagnostic. Invalid inputs, dictionary failures
and observed snapshot drift cannot count as clean results.

Generated writer/verifier tasks request this check and report dictionary gaps
to the orchestrator. Allowances still require an explicit researched decision;
agents may not silently add them or distort accurate Spanish to appease the
dictionary. A diagnostic does not grant review or application approval, enforce
batch membership against a prepared run, or replace final whole-corpus checks.
It writes no state or source and introduces no automatic rollback. Rerun after
text/rule changes; dictionary and environment versions remain unbound.

## 107. Castle Karstaag loyalty, takeover and red moon (2026-09-08)

Run 41 completes bm-quest-11 with 20 dialogue/voice targets and one explicitly
prepared alternate-branch prophecy twin. Both roles independently read all
BM_FrostGiant1, BM_FrostGiant2 and BM_WildHunt stages, unfiltered Korst/Krish/Dulk
dialogue and relevant scripts. Original run41 is research/preparation only;
run41-expanded has fresh writing and review, with unchanged original chunk and
English master hashes across expansion. The companion earns no extra unit.

The prophecy twins ES 414417936117181931 and 99782237120907437 / Tres Señales
map to EN 141306367236213831 and 261332120581947192. Both explicitly describe
the young moon turning red with the Hunter's prey's blood. Restore that missing
color identically in both branches; BM_WildHunt10 / 19182247651731523235 and
bloodmoonScript's TurnMoonRed corroborate it. Keep the prior hope that the
draugr lord caused the fire and the third sign's present arrival. Idle
8809874424693950 names the same Luna Sangrienta; no new astronomical identity,
term coinage or topic rename is introduced.

Krish's 1284297682371223285 "run this place" means future rule, not fleeing;
EN 31669231022017628961 (ES 30593824254287529) means eliminate the grahl,
not care for them. His coup account, complete journals and krishScript's eight
dead trolls support both. Greeting 112977253163236084 likewise says all the
grahl are dead. EN 1941822209192246392 (ES 2368196122782210820) interrupts
"master", not a mast: preserve am... from amo, supported by the same
self-correction in EN 30933148762572015263. Journal75/81 and door2Script
confirm that Krish escorts the player through his own blessing, rather than
granting the player an independent blessing.

EN 234220305213779147 (ES 48272379267125847) excludes loyal Dulk from the
rebels; inherited Spanish denies his loyalty. Restore his loyalty, anxious
self-naming and repeated plea. Master means amo, not teacher, in this line
and EN 24212372218910167 (ES 30793180538807175). Krish's revolt is ongoing
in EN 996297451117310186, and greeting 1007553131631515279 resumes prior
speech rather than promising to begin it.

The new proposed-spelling diagnostic found one unknown before application:
lamebotas in ES 18048280613025428051 / ir arriba. Both roles and orchestrator
support the familiar verb+noun insult for EN 1550211948009970 "What a suck-up",
reinforced by EN 30933148762572015263 "Toady. Master's pet." Add the explicit
allowance before preflight; do not weaken accurate prose to satisfy a dictionary.
The intentional am... fragment is already accepted. No exclusion changes or
application exceptions are needed. Independent verification corrects the
exclamation punctuation in 493623105902821679; 20 targets accepted, one
corrected, none disputed. Research/audit: scratch/20260908-run41-review.md.

Validation: application1/checks1 pass complete-run with 21 changed fields in
five files. Lint name/prose, typecheck, spell and variety report zero, and all
four plugins build. No implementation changed; the previously passing 244-test
suite was not rerun. Next: bm-quest-12 (run42).

## 108. Castle Karstaag siege and dead horkers (2026-09-08)

Run 42 reviews the ten bm-quest-12 targets against the complete English
Castle Karstaag, prophecy and cure quests, unfiltered relevant NPC dialogue,
filters and scripts. Five already sound passages remain unchanged, including
the prophecy, three signs, cure reward and ritual gate that match their
previously reviewed twins. No companion or terminology change is needed.

- Dulk's ES272823837225008341 / muerte de los Horkers maps to English
  215385512496216291: Krish must be stopped. The natural active expression
  of necessity is "Hay que detener a Krish". The dropped debe ser detenido
  match belongs to the Tribunal topic whose four responses are restricted
  to Almalexia: 10595234251110012617, 1990240971700628651,
  2522624425119794794 and 94831432515119503. Their Choice/TR_SothaSil
  filters and Sotha Sil dialogue cannot answer Dulk. Record one exact
  source-settled link exception; retain preguntas. No topic is renamed.
- Dulk's success greeting ES/EN11397230202253620097 runs at
  BM_FrostGiant2 == 70. English journal70/11705287801755628000 explicitly
  says all grahl and Krish were killed; karstaagtrollScript and krishScript
  count those deaths. Gone therefore becomes muertos/muerto, not se han ido.
  Preserve Dulk's repetition, contempt, self-reference and distinction
  between his master Karstaag and the player's master Hircine.
- ES/EN2747519102473220701 sends the player through the Banquet Hall to
  the caverns below. Restore the downward direction and match the current
  Cell suffix Salón del Banquete, without renaming the cell. Journal50/
  375711667127031229 confirms the objective includes both grahl and Krish.
- In the horkers topic, ES/EN30362299842846721458's dead ones are dead
  horkers seen across the island, not unspecified dead people or undead.
  Name the animals explicitly and preserve hearsay and the uncertain cause.
  Korst's ES/EN1565326552349613025 welcomes the player now that the curse
  is lifted: "Me alegra volver a hablar contigo" replaces an abstract calque.
  Its PCWerewolf == -1 filter and the complete cure journal settle the timing.

Both roles independently researched these readings before final verification.
Research and diagnostic artifacts: tmp/runs/run42/; tracked audit:
scratch/20260908-run42-review.md. No spelling allowance is needed.

Validation: all ten accepted, five fields changed across three files.
Application1/checks1 pass complete-run; lint name/prose, typecheck, spell and
variety report zero, and all four plugins build. No implementation changed;
the previously passing 244-test suite was not rerun. Next: bm-quest-13 (run43).

## 109. Brynjolfr's custom armor orders and shared refusals (2026-09-08)

Run 43 covers bm-quest-13, BM_FurArmor part 1/2, plus nine explicitly
prepared identical-English bear-armor companions. Both roles independently
found the eight insufficient-gold twins and one work-in-progress twin before
writing. Fresh run43-expanded preparation includes all 35 targets; the initial
run43 is research only. Its original chunk and English masters stayed identical.

The full English journal (138282586133313863, 2776324218122586917,
2087519112815410551), all unfiltered Brynjolfr dialogue, both complete price
lists (Book bk_fur_armor and sc_fur_armor), order filters/result scripts and
BrynjolfrScript establish the following readings:

- Come through in the eight successful order responses means supplying the
  required materials and money, not merely returning. EN2137324268882516639
  (ES134117710257325065, helmet) and its seven equipment variants remove
  snow wolf pelts and gold and set the specific crafting flag. Restore pieles
  and the missing custom-made sense. Preserve each item, grammatical number,
  left/right distinction and the promise to return tomorrow at the same time.
- All sixteen insufficient-gold twins refer to requirements AND prices;
  making fine armor takes work AND skill, and that quality costs money.
  EN840455041025321946 and bear EN1244467361973820396 exemplify the
  identical source. Restore prices and remove the unsupported perfection
  claim consistently across both armor topics.
- The eight insufficient-pelt responses likewise mention prices and a single
  custom piece, with suitable materials and enough snow wolf pelts. English
  453030616165777395 and its seven variants are all in the main selection.
- Busy responses EN17064242641141122709 and EN189122828877515431 mean
  one custom piece is already underway: be patient; quality cannot be rushed.
  Preserve armadura a medida and use the same Spanish in both branches.
- The ordering menu EN29386163853098932001 specifies one custom piece,
  pelts and gold, prices and pelt requirements, and twenty-four hours.
  BrynjolfrScript counts calendar day changes; it does not substantiate a
  literal elapsed-hour timer. Preserve the stated English promise rather
  than changing dialogue to describe that implementation detail.

The delivered price list is sc_fur_armor (granted by EN2721026021117127366
and EN19687285231110129998); it distinguishes both pauldrons correctly.
No book, script, item name or topic rename is needed for these dialogue fixes.
Related bear-specific orders, journals and books remain in their queued units.
The nine companions earn no additional frozen-unit credit. Research and
review artifacts: tmp/runs/run43-expanded/ and original research in run43;
tracked audit: scratch/20260908-run43-review.md.

Validation: all 35 accepted, no corrections or disputes; all 35 fields change
across two files. Application1/checks1 pass complete-run with no exceptions
or spelling allowances. Lint name/prose, typecheck, spell and variety report
zero, and all four plugins build. No implementation changed; the previously
passing 244-test suite was not rerun. Next: bm-quest-14 (run44).

## 110. Bind frozen-unit credit to reviewed extraction (2026-09-08)

Automatic bookkeeping needs exact unit evidence. Chunk counts are unsuitable:
preparation splits large units, deduplicates overlapping selections and adds
companions without additional unit credit. New preparations therefore bind a
coverage artifact, frozen-plan rows and raw topic-aware extraction membership
into their input fingerprints and review identity. Rereading the selected rows
after fingerprint capture closes a race where old rows could name a new plan
hash. Changes after capture prevent publication of ready workflow arguments.

Reviewed application retains those bindings. Completion validates the selected
membership against the reviewed application, lists exact units and fills the
STATUS draft's unit count. Overlapping units may share targets; explicit
companions add no units. An empty selected unit is recorded within a nonempty
run. Credit describes the extraction under existing protections and selectors,
not every record in a whole quest or topic. All-empty review is still unsupported.

Existing preparations and applications keep their identities and can complete
with coverage unavailable. Do not upgrade their receipts or infer coverage
from filenames, caller scope or matching counts. Missing or altered bound
coverage fails validation. Completion remains read-only; persistent completion
records, automatic STATUS/queue updates and commit lookup are the next increment.

## 111. Preserve completion as immutable history (2026-09-08)

Live validation must become stale when source or rules change, but completed
work must remain recorded. completion-ledger record therefore saves one
immutable record per run identity after fresh application, checks and bound
unit coverage pass. The record preserves the final source/rule basis, selected
frozen-plan rows, review totals and evidence hashes. Commit it with the work.
Temporary evidence is referenced rather than copied into a permanent archive.

Historical status reads the saved records without requiring those temporary
artifacts or revalidating current source. It counts the union of unit IDs per
frozen-plan hash: overlapping runs retain their separate results without
inflating unit credit. Different plan hashes are distinct inventories. An empty
ledger contains no recorded history; it does not erase manually recorded work.
Legacy runs lacking bound coverage cannot be upgraded through this command.

Exact retries require matching request scope, application/check paths and the
three original receipt hashes. They return previously_recorded, leave the
record untouched and explicitly make no claim about current source. Changed
requests fail. A complete staged file is published without replacing an
existing record; the shared check/application lock serializes cooperating
operations. Digests detect corruption, not maliciously recomputed history.
Directory metadata is not fsynced; power-loss durability is outside the existing
publication guarantee. STATUS/queue projection and commit lookup remain next.

## 112. Generate progress without resetting editorial history (2026-09-08)

The completion ledger starts after run43, so it cannot alone define the
remaining queue. progress/pass6/baseline.json explicitly preserves the existing
718 required-unit credits and 189 optional voice units. Its frozen-plan hash
and STATUS document at commit 479cfbd0 are bound and checked. The completed
Morrowind topic selection includes its explicit empty unit; the baseline is
editorial history, not a fabricated review/application receipt.

progress-report unions baseline credit with matching ledger selections. It
reports remaining required units in frozen-plan order, then optional units;
changed plan hashes and foreign units fail. The initial report reproduces
738 required units remaining and bm-quest-14 next. --write replaces only the
marked STATUS section atomically, preserving manual history and deferred items.
Repeated identical writes leave the file unchanged; observed input or STATUS
changes prevent publication. The shared check/application lock coordinates
writers, with the existing atomic publication limitations for external writers.

Commit lookup uses actual record bytes in reachable Git history and requires
HEAD to contain those same bytes. Staged or modified records say pending commit;
a later report resolves the hash after commit without changing the record.
No self-referential commit hash is inserted into its own completion record.
Checked-in STATUS is refreshed explicitly; old manual run-row placeholders
remain historical housekeeping rather than inferred ledger entries.


## 113. Advisory missing topic links before enforcement (2026-09-08)

Run 39's inherited Spanish already lacked ancestros elfos, so preserving
existing Spanish matches could not detect the defect. Add a read-only diagnostic
that searches English for paired topic names, checks exact Spanish presence and
uses the collision checker's approximate speaker compatibility. It accepts live
dialogue or explicit proposed batches and reports candidates with context and
input hashes. It never approves, applies, renames, blocks translations or writes
state. Exit 0 may contain findings; invalid input exits 2.

The saved writer has three candidates: the confirmed Elven ancestry link plus
Nord and ancestors. The corrected verifier retains only the latter two. These
are false positives from treating blank line filters as unrestricted even for
a named NPC: Athellor is a High Elf Noble with no faction, which does not meet
the reported generic response filters. Review evidence is in
scratch/20260908-missing-topic-links-review.md. The next useful refinement is
resolving known NPC attributes, followed by more findings review. Do not turn
this approximate search into enforcement. Launch adapters remain optional and
are deferred while this demonstrated translation-quality gap is investigated.


## 114. Conservative NPC attributes in missing-link diagnostics (2026-09-08)

The first run 39 replay found the real ancestry defect plus two false positives:
blank response/line filters hid Athellor's known race, class and faction. The
advisory diagnostic now rejects a candidate response when a named actor's known
attributes contradict either side's explicit filters. The NPC may be named by
the line or the response. Race/class/faction are known only when all Spanish
source copies agree; absent fields or disagreement remain unknown. Any deleted
NPC copy makes its attributes unknown rather than guessing a load-order winner.
Empty faction means no membership, unlike an unrestricted dialogue filter.

The writer replay now reports only ancestros elfos; the corrected verifier has
zero findings. Both retain the two suppressed candidates and Athellor's profile
for review. Evidence is appended to the existing diagnostic review. This is
still optional, read-only and approximate: quest/script eligibility and engine
matching semantics are not implemented, and NPC sex is not inferred. Broader
sample review is the next step before considering further rules or enforcement.


## 115. Broader missing-link review: actor kinds before runtime rules (2026-09-08)

A 123-target sample from completed runs 38-43 produced ten candidates. All
sampled final text still equals current Spanish. Nine candidates concern Dulk
or Krish, who are Creature records absent from the NPC profile index. OpenMW's
explicit creature speaker-ID rule settles these as false positives. The tenth,
Korst's necromancy mention, leads only to a generic Tashpi response restricted
to Maar Gan and unrelated quest/local conditions. It does not establish a
missing link in Korst's normal quest context.

The next bounded refinement is conservative actor-kind recognition and the
explicit creature speaker-ID rule, followed by the same replay. Do not infer
race/class/faction for creatures, compare static spawn cells as runtime proof,
or add general script evaluation. Keep the diagnostic advisory. Full target
inventory, primary engine references and validation are in
scratch/20260908-missing-topic-links-review.md. No translation change follows
from this sample, and no new implementation is included in this review.


## 116. Known creatures require explicitly addressed topic responses (2026-09-08)

The broader sample's nine creature false positives are addressed by recognizing
Npc versus Creature only when all Spanish source copies agree and none is
deleted. Known creatures require explicit matching speaker IDs on both dialogue
sides. Their NPC-only race/class/faction and sex constraints are ignored, so
valid named creature responses remain candidates. Missing or conflicting kinds
retain the prior approximate comparison; no creature NPC attributes are invented.

The rule was checked against local OpenMW stable commit
f4bec41444214a7903bebd178389ca22ca13f646 in
references/openmw/apps/openmw/mwdialogue/filter.cpp, Filter::testActor.
JSON version 2 exposes actor_profiles with kind and keeps suppressions
inspectable. Old reports are not rewritten. The diagnostic stays advisory;
no runtime cell, quest or script evaluator and no translation edits are added.
See scratch/20260908-missing-topic-links-review.md for the replay and validation.


## 117. Snow-bear custom armor orders and exact snow-topic exception (2026-09-08)

Pass 6 run44 reviews all 26 BM_FurArmor part2 targets independently: seventeen
changes and nine sound run43 companion retentions. Acceptance branches restore
pelts and a medida with exact equipment/laterality; material refusals restore
prices and one custom piece; the menu distinguishes prices and pelt requirements.
English acceptance IDs include 31139237591274818592, 25152127992769625724 and
1959926876901527781; menu4354257353146619625 and full bk_fur_armor/sc_fur_armor
settle the order/material context. The spoken timing stays intact; no scripts
or topic IDs change. Full quest and unfiltered NPC context was independently read.

An exact nieve exception on Spanish menu14142419785319565 permits correcting
malformed Oso de las nieve to oso de las nieves while preserving the full armor
topic. The English names the animal pelts, not weather. Both reviewers read all
five snow responses; a generic Solstheim response exists, so this is a semantic
exception rather than speaker ineligibility. No unrelated prose is inserted to
preserve the accidental singular match.

The advisory diagnostic lists zero paired-topic candidates but 72 unmapped topics,
including nieve. Its clean candidate count is not a full-coverage guarantee.
Keep this case for topic-pairing investigation; do not introduce enforcement.
The run's review and first durable completion bookkeeping are documented in
scratch/20260908-run44-review.md. No new allowance, companion or owner dispute.

## 118. Investigate topic-pairing gaps before expanding recovery (2026-09-08)

The run44 coverage gap contains 72 unpaired names among 2102 live Spanish
topics. Structural fallback first refuses 68 ties, two below-threshold cases
and two without overlap. The frozen pre-structural candidate pool matters:
new structural matches do not remove competitors. Names and paths are separate;
the filename sanitizer is not responsible.

Full snow/nieve response comparison finds five regenerated INFO IDs and three
translated cell filters. Only two signatures match, tied with Captain Carius
and below the 50% threshold. Substituting the three independently observed cell
names in a research-only comparison gives snow a unique 5/5 match. This is
support for exploring validated cell correspondence, not permission to weaken
matching or infer translations from a dictionary. Other gaps remain ambiguous,
including snow bears/snow wolves and custom fur armor with five competitors.

Next expose pairing failure reasons and candidate scores in advisory output;
then evaluate recovery with explicit provenance and ambiguity handling. Preserve
existing pairing behavior and no-enforcement status in this increment. The
tracked audit includes all 72 topics, candidates and decisive snow INFO IDs:
scratch/20260908-topic-pairing-review.md. No code or translations changed;
run44 required-check status remains passing and fresh. The unchanged 293-test
suite was not rerun. Translation queue and completion credit are unchanged.

## 119. Explain advisory pairing failures at the matching decision (2026-09-08)

The existing topic matcher can now collect structural refusal evidence while
returning the same pairs. The diagnostic exposes this as additive JSON v2
pairing_failures alongside unchanged unmapped_topics: reason, signature count,
threshold, best overlap and every positive-overlap remaining English candidate.
Snapshot-local indices distinguish duplicate topic copies; they do not create
stable identities or establish reviewed correspondence. Ties are reported before
threshold failures. The candidate pool remains fixed during structural matching.

Using the original decision point avoids maintaining a second heuristic in the
diagnostic. english_ids now calls pair_topics directly, omitting unused INFO
fallback work while retaining the same topic pairs and identical-name fallback.
Only failures for live names with no origin are exposed. No matching recovery,
cell normalization, translation change or blocking rule is introduced.

All 298 tests pass, including five new behavioral tests for translated-cell
mismatches, ambiguity and duplicate copies, the fixed candidate pool, empty
signatures and report integration. The input-drift fixture accepts the new
optional evidence argument and still verifies refusal. Run44 reproduces the
72-topic audit (68 ties, two below threshold, two without overlap); its findings
and unmapped list are identical to the preceding report. Run39 retains the
single real ancestros elfos defect. Evidence: tmp/topic-pairing-tests.log and
tmp/topic-pairing-run{39,44}.json. Next evaluate validated cell correspondence
with provenance and ambiguity handling; do not assume all gaps share that cause.

All required checks pass in tmp/checks/topic-pairing-diagnostics1/: zero lint
name/prose, type, spelling and variety findings; all four plugins build.

## 120. Keep cell-based pairing proposals separate from established origins (2026-09-08)

Exterior-grid research identifies 93 agreed candidate label correspondences,
38 translated, including two grid witnesses for each of Poblado Skaal,
Fuerte Frostmoth and Roca del Cuervo. In-memory exact speaker_cell substitution
produces seven additional structural topic pairs, including nieve/snow. Bear
and wolf topics still tie at 5/5; custom fur armor retains six candidates.

The same global normalization changes peregrinaje from pligrimage to pilgrimage.
The shared INFO 389879302635925829 has identical English prose in both topics,
but only pilgrimage shares Spanish's additional NotFaction Ashlanders filter.
Accounting for Puerta Espiritual/Ghostgate settles that structural counterpart;
no Spanish prose correction is needed. Preserve this evidence for an alignment
fix rather than silently changing established origins in a diagnostic increment.

Next implement separate advisory cell-based suggestions with grid/source
witnesses, before/after scores and explicit existing-pair replacements. Keep
normal origins/findings and unmapped-topic coverage unchanged until recovery
is separately vetted. Exact exterior labels only: engine cell filters use
prefix matching, so grid correspondence does not prove complete filter reach.
Retain ambiguity and conflicting/deleted/missing-copy uncertainty.

No production code or translations changed. The tracked review contains the
seven proposals, snow grid witnesses, pilgrimage comparison and local stable
OpenMW evidence: scratch/20260908-cell-pairing-review.md. Required-check status
remains passing with no stale inputs or changed logs; the unchanged 298-test
suite was not rerun. Research hashes all source/master inputs and confirms
unchanged bytes. Translation queue and completed-unit count remain unchanged.

## 121. Report exterior-cell proposals without changing normal pairing (2026-09-08)

missing-topic-links now adds cell_pairing evidence to its advisory JSON v2.
Exact exterior labels require agreement across observed grid/source copies;
missing, deleted, conflicting or malformed copies and ambiguous reverse names
prevent correspondence. Accepted and rejected witnesses remain inspectable.
Interior cells are excluded using tes3conv's IS_INTERIOR flag. No dictionary,
interior-name or prefix equivalence is inferred.

A separate in-memory pairing comparison reports per-copy candidates,
replacements, lost pairs and remaining unpaired copies with old/proposed topic
indices, established origins, substituted labels and before/after overlap.
The whole comparison's grid evidence is retained because global competition
can affect topics without their own substitution. Normal origins, findings,
unmapped_topics and pairing_failures remain unchanged. No recovery is promoted
into alignment or link detection and nothing writes source or alignment files.

All 305 tests pass, including seven new tests for grid/source witnesses,
uncertain copies, reverse ambiguity, actual interior flags, exact labels,
snow recovery, surviving bear/wolf ties, the reused-ID pilgrimage replacement,
unchanged findings and cell-input drift refusal. An initial fixture used
INTERIOR instead of the actual IS_INTERIOR and the first corpus replay exposed
interior inclusion; the parser and fixture were corrected before final replay.
The initial run/check evidence is superseded by the final artifacts below.

The final run44 replay preserves all normal findings and coverage exactly.
It exposes 93 agreed exterior labels, ten per-copy candidates (seven names
previously unmapped; three other names already have an origin from another
copy), one peregrinaje replacement and eight remaining unpaired copies.
Run39 still detects its one real ancestros elfos defect. Final evidence:
tmp/cell-pairing-run{39,44}-final.json and tmp/cell-pairing-tests.log.
Next independently inspect full source context for proposed pairs before
promoting any recovery. No translation, queue or unit credit changed.

Final required checks pass in tmp/checks/cell-pairing2/: zero lint name/prose,
type, spell and variety findings; all four plugins build. The cell-pairing1
receipt detected the parser change during execution and is invalidated.

## 122. Confirm cell-based topic identity without approving its prose (2026-09-08)

Full-topic review confirms Glaciar de Mortrag/Mortrag Glacier, Imperial @ley#/
Imperial law (Bloodmoon Skaal response only), lago Fjalding/Lake Fjalding,
hombres lobo/werewolves, alcohol/booze, nieve/snow and lobos/wolves, plus the
peregrinaje replacement with pilgrimage. Every one of the 78 selected Spanish
INFOs has a unique normalized-signature counterpart. Preserve English master,
topic and INFO provenance: the Imperial law match must not import its unclaimed
Artisa Arelas continuation or conflate it with Morrowind's whole topic.

The root read the seven smaller correspondences; an independent direct agent
read all 43 alcohol pairs. Its twelve script differences are translated Choice
labels with unchanged branch numbers/mechanics, and one _note records the
upstream grief/greef typo. The pilgrimage Ashlanders filter confirms the
replacement despite the two English spellings having identical prose.

This approves correspondence only. Clear existing prose findings remain
with their queued quest reviews: glacier ES222958101825330773 /
EN26098147251684223764 changes reported collapse news into direct hearing
(BM_WildHunt, bm-quest-37..39); alcohol ES23081155911142610798 /
EN12337293053027529039 reverses the no-more-alcohol negation (BM_Morale,
bm-quest-21..24). No owner taste decision is needed; use full branch context
and independent prose verification when applying their corrections.
The alcohol review also records the lost alcoholic sense of spirits in
ES3002219667257447001 / EN2662419136307604715 and repeated calques/typos;
carry the linked audit into the same BM_Morale review.

Next enable bounded advisory recovery for currently unmapped names only when
one candidate supplies a unique counterpart for every live Spanish INFO after
witnessed cell normalization. Keep source/copy boundaries, partial-topic
membership and ambiguity explicit. Do not silently apply existing-origin
replacements, merge topic names, globally rewrite alignment or enable blocking.

Tracked evidence: scratch/20260908-cell-pairing-context-review.md; full snapshots,
record pairs and unchanged source/master hashes: tmp/cell-pairing-context/.
No production code or translations changed. Required-check status remains
passing and fresh; the unchanged 305-test suite was not rerun. No unit credit.

## 123. Recover only structurally unique unmapped topic names (2026-09-09)

The read-only missing-link diagnostic now promotes nominated cell-based
candidates only when every live Spanish Topic copy has a witnessed exact-cell
substitution, every Spanish INFO has a distinct normalized signature, and
exactly one English Topic copy supplies one unique response per signature.
Search all live English copies, including copies claimed by normal alignment;
all Spanish copies must qualify and agree on the English name. Existing origins
and replacement suggestions are never changed. Retain source paths, topic/INFO
positions, paired IDs/signatures, cell witnesses and unclaimed English responses.
Only the actual Spanish responses participate in speaker eligibility. Scripts
and prose still need contextual review; structural identity is advisory.

Five names qualify: alcohol, Glaciar de Mortrag, hombres lobo, lago Fjalding and
lobos. The stricter all-copy search exposes complete competitors excluded from
the original structural matcher's candidate pool: nieve matches both snow and
Thirsk; Imperial @ley# matches both Imperial law and Apelles Matius. DECISIONS
122 settled their contextual identities, but that review is not encoded as
input-bound machine evidence. Keep both unresolved rather than weakening the
uniqueness test. Reused-ID peregrinaje remains an explicit replacement only.

Reports preserve the normal unmapped_topics (72) and pairing_failures, add
cell_recovery evidence and diagnostic_unmapped_topics (67), and include recovered
names in advisory findings. Replay run44 checks 26 targets with zero findings,
without claiming snow coverage; run39 checks 14 and retains the real ancestry
link defect. No new findings or translation changes. Evidence:
tmp/cell-recovery-run{39,44}.json. All 308 tests pass, covering recovery and source
provenance, partial membership without importing English responses, incomplete
or duplicate INFO matching, claimed English competitors, incomplete Spanish
copies, existing-origin protection, replacement exclusion and input drift.
All required checks pass: tmp/checks/cell-recovery1/. No frozen-unit credit changes.

Next consider explicit input-bound reviewed correspondences for the two settled
but structurally ambiguous names. The diagnostic remains nonblocking and does
not modify alignment or authorize translation application.

## 124. Bind contextual topic choices to their complete source evidence (2026-09-09)

The CLI loads topic-pairings.json to choose among complete but structurally
ambiguous candidates after contextual review. Each choice binds all refused
candidate copies and INFO membership, cell witnesses, and full bytes of the
participating source files using repository-relative paths. Prose, scripts,
changed cell evidence, or changed candidate/copy inventory invalidate it.
A stale or inapplicable choice is reported and remains unresolved; malformed or
duplicate entries fail inspection. The review file joins the input hash/drift
check. Review references are human evidence, not machine proof of review.

A choice must select exactly one complete candidate in every Spanish copy.
It cannot replace established origins, import unclaimed English responses,
resolve partial matches or distinguish duplicate English copies by name.
Normal alignment is untouched; accepted choices only feed advisory detection.
No automatic refresh: recheck changed context before renewing the evidence hash.
Full-file binding is deliberately conservative, even for unrelated master edits.

The DECISIONS 122 review's recorded source/master hashes were rechecked unchanged.
Its nieve/snow and Imperial @ley#/Imperial law choices are now recorded with
reasons and the tracked context audit. Both accept on the corpus, reducing the
diagnostic gap from 67 to 65 (normal alignment remains at 72). Run39 still finds
the real ancestry defect. Run44 now finds 17 snow mentions in armor/pelt species
references. All preserve oso de las nieves, where the singular nieve does not
match. The eight equipment acceptances, eight pelt refusals and menu were already
reviewed with complete BM_FurArmor, Brynjolfr, both price books and the snow topic.
No weather clause or prose edit is justified; the exact menu exception remains
valid. These are incidental word matches, not evidence of a lost intended topic.
All show already_missing relative to today's applied source, not pre-run44 text.

Evidence: tmp/reviewed-pairing-run{39,44}.json and the tracked replay audit
scratch/20260909-reviewed-pairing-replay.md. All 315 tests pass, including stale
source bytes/cells/copies, protected existing origins, incomplete or duplicate
candidates, invalid manifests, newly enabled findings and review-file drift.
All required checks pass: tmp/checks/reviewed-pairing1/. No translations or unit credit
changed. Next resume run45, bm-quest-15, using advisory findings with context;
retain the remaining coverage gap and avoid turning incidental matches into a
blocking translation requirement.

## 125. Ingmar's rite and Thirsk's restored dialogue (2026-09-09)

Run 45 covers bm-quest-15 plus three explicitly prepared companions: two Ingmar
journal entries repeating the same mistranslation and Svenja's exact victory
twin. Both roles independently read full quest journals, unfiltered character
dialogue, all three Thirsk histories and the relevant NPC/script mechanics.
The original preparation is research only; run45-expanded binds all 40 targets.

Single-handedly means without help, not with one hand. English Valbrandr draugr
627514773120215849 / 28754201552050312126, BM_Ingmar's alternate branches and
ValbrandrDraugr establish that Ingmar attacks while the player only distracts.
Correct dialogue 85462554531125202 and journals 292571872914728085 and
258263071952125877 together. Restore the player as the target of his accusation,
the player as decoy, and helping yourself as taking the offered treasure.
Untested in 15915104702809517947 means he never proved his valor in the rite,
not merely that he lacks experience. Svenja's gender, lone defense of Thirsk,
advisory role, hope for the hall and seven-day shipment timing follow the full
source. Jastal's works are books and his revised-history gifts are first copies.

The advisory diagnostic identifies three existing exact-topic gaps: English
heart mentions in Greetings 45853406240032362, 129751035215718132 and
332313450127732401 include the Udyrfrykte; Spanish del Udyrfrykte loses the
article-bearing topic el Udyrfrykte. Same-speaker post-kill responses are
available in these quest branches. Both roles confirm the real counterpart
access. The verifier restores the exact name with a local question/apposition;
descriptive heart wording does not rename the Ingredient or change mechanics.
The final spoken diagnostic reports zero findings across 38 targets, with
65 diagnostic mapping gaps still explicit. Journal companions are excluded
from this spoken-only command, which rejects them if supplied directly.

Two exact exceptions remove unrelated protections: reclamado from Svenja's
trophy request 22619176112669910646 (the topic is Caius's recall to the capital),
and trabajos from Jastal's book offer 9924196552157422842 (the topic requires
Thieves Guild quest givers/faction). Both are source-settled, with live response
filters and full context reviewed. A separate journal text amendment retains
the standalone draugr mention after the longer draugr de Valbrandr phrase;
the original English repeats it, avoiding another exception.

Review: 36 accepted, four corrected, zero disputes, followed by that one exact
text amendment and two link decisions. Application 4 changes 38 text fields in
six files and keeps two barks. Earlier preflight failures wrote no source.
No spelling allowances, terms or implementation changes. Evidence:
scratch/20260909-run45-review.md and tmp/runs/run45-expanded/.

All required checks and complete-run pass with application4/checks1: zero lint
name/prose, type, spell and variety findings; all four plugins build. The
immutable completion ledger credits one bound unit, bringing required progress
to 720/1456, with 736 remaining and 189 optional. Next: bm-quest-16, run46.

## 126. Thirsk's hunting orders and species wording (2026-09-09)

Run46 reviews bm-quest-16 plus its explicit unfiltered menu companion, five
targets in asuntos del Salón del Aguamiel. Both roles independently read the
full relevant journals, unfiltered Svenja dialogue, NPC flags and hunting/trophy
mechanics. Four proposals are accepted; the verifier retains gender-independent
mi señoría in the menu, which has no player-sex filter. Svenja's own role becomes
segunda al mando, supported by both NPC records and BM_MeadHall stage 100.

English 139422788656786719 says another hunt would be useless, not unnecessary:
ES 17202201501848429139 now preserves that distinction and the elusive animals.
The other responses clarify wilderness, obtained pelts and mounted hunting
trophies. The completion script gives five of each unique pelt and advances
BM_MeadHall_c to 20; meadhallhead enables the two plaque Activators then.
The prose retains the original vague timing and omits unstated reward counts.
The shared day counter and dispatch script do not support adding an exact
five-day promise. Full source IDs and evidence: scratch/20260909-run46-review.md.

Two exact source-settled lobos exceptions, at 17202201501848429139 and
24230310401350118095, allow consistent lobos de la nieve species wording.
The longer topic consumes the generic match in longest-first protection.
The specific Thirsk response discusses Ondjage; generic Solstheim responses
also exist, so their supposed ineligibility is not the rationale. No topic
rename or artificial extra generic-wolf sentence is needed. These English
lines use singular snow wolf pelts; do not call this a diagnosed lost plural
English topic link. Baseline advisory findings are two incidental snow/nieve
species matches. The final combined scan checks all five with zero findings,
while retaining 65 diagnostic mapping gaps and all eligibility limitations.

Application1 changes exactly five text fields in one file, with scripts and
filters unchanged. No terms, spelling allowances or implementation changed.
Operative evidence: tmp/runs/run46-expanded/. All required checks and complete-run
pass with application1/checks1: zero lint name/prose, type, spelling and variety
findings; all four plugins build. Durable credit brings required progress to
721/1456, with 735 remaining and 189 optional. Next: bm-quest-17, run47.

## 127. Mirisa's disappearance and the Thirsk witnesses (2026-09-09)

Run47 reviews bm-quest-17, the first BM_Missionary dialogue batch: 28 targets,
all independently accepted, 22 changes and six retentions in three files.
Both roles read the full quest, unfiltered character dialogue, farewell note
and relevant rescue/death scripts. Five empty aligned English fields are
manually matched by full topic context and conditions; the exact counterparts
are documented in scratch/20260909-run47-review.md. No alignment change.

English 119216989599615869 describes frozen wastes, not ruins, and an absence
of over a month. Jeleen's missionary program is suspended, not permanently
cancelled (16965120772667329718). Erich's ongoing abuse in 6391326961312014944
is restored from the inherited past tense, and his self-righteous accusation
in 16851108133131815789 becomes santurrona rather than honesta. His feigned
crying in 1554930775122174012 survives as Bua, bua. Jeleen's overdue expectation
in 919225818719726697 is no longer a claim that Mirisa probably returned.
The branches preserve his hesitant affection, Svenja's clan loyalty and her
uncertainty about Mirisa's destination. Brandr describes a woman, not a literal
thing; de raza guardia rojo preserves the existing race topic naturally.

Two explicit spelling allowances precede review registration and application:
bua for Erich's mock sobbing (ES 2045531024130495343), and fulanita, the
contemptuous diminutive of fulana, for little tramp (ES 2943756913043310634).
The verifier accepts both against their English and character context. Final
writer and verifier spelling checks each pass with zero unknowns. No terms
or implementation changes, and no lost-topic exceptions or companions.

The baseline advisory sacarme/get me out finding is non-actionable. All seven
generic responses require prisonerFreed, a local absent from MirisaFollow;
OpenMW rejects that missing local, while remaining responses name other NPCs.
The final natural request happens to contain sacarme but does not repair a
usable topic link. Final diagnostic: 23 checked, five manually researched
missing-English skips, zero findings, 65 mapping gaps still explicit.

The BM_Missionary journal remains queued in bm-journal-08. Its masculine title
El misionero perdido conflicts with the female Mirisa; review it alongside
the journal's elapsed-time and safe-return details. No journal credit here.
Operative run evidence: tmp/runs/run47/application1/ and the tracked audit.

All required checks and complete-run pass with application1/checks1: zero
lint name/prose, type, spelling and variety findings; all four plugins build.
Durable completion credits one frozen unit, bringing required progress to
722/1456, with 734 remaining and 189 optional. Next: run48, bm-quest-18,
BM_Missionary part 2 (27 targets).
