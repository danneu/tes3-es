# Decisions

<!-- history-note -->
> This file holds only what is in force. Superseded entries and older
> wording are deleted; git keeps them. Find an entry with
> `git log -S DEC-0417`, a run with `git log --grep RUN-A385`, and old
> wording with `git log -S "<phrase>" -- <file>`. Commits before
> DEC-0447 spell these `## 417.`, `DECISIONS 417` and `A385`.
<!-- /history-note -->

The choices that shape the translation and are still in force, one entry
per decision, newest last (DEC-0447). Record a decision here when it
covers more than one record; a reason for one term goes in its term row
under `layers/core/terms/`, and a reason for one record in that record's
`"_note"`. A new decision that replaces an entry deletes it in the same
commit; git keeps the old text. Entries older than DEC-0447 keep their old
shape until the compaction of plan/261022-1259 rewrites them.
Tooling decisions live in TOOLING.md; the two files share one numbering
sequence, so a number missing here is there or was deleted. An entry is
cited by its token, `DEC-NNNN` (sub-item `DEC-NNNN(2)`), and `just cites`
fails any other spelling.

Template:

    ## DEC-NNNN. Title (YYYY-MM-DD)
    Rule: what holds, in one to three sentences.
    Why: the reason, in one to three sentences.
    Rejected: each option turned down, one line each.

## DEC-0001. Keep Spain Spanish and tú (2026-09-03)
Context: upstream uses vosotros (421), coger (343), "vale" (70); tú 766 vs usted 6.
Decision: keep castellano and tú; do not introduce usted or Latin American forms.
Consequences: GUIDELINES "Variety" section.
Status: superseded by DEC-0039.

## DEC-0002. Keep upstream Title Case in names until a dedicated pass (2026-09-03)
Context: 94% of multiword names are Title Case ("Cofre de Madera"); standard Spanish and Bethesda's official localizations use sentence case. Switching touches 4812 name rows and needs a proper-noun table.
Decision: match the upstream for now; sentence case is ROADMAP pass 6, one mechanical commit.
Consequences: case-only fixes in earlier passes normalize toward Title Case, not away from it.
Status: superseded by DEC-0026.

## DEC-0003. Deliberate misspellings are protected by a list, not by judgment per run (2026-09-03)
Context: illiterate letters, drunk slurring, hissing daedra and seseo dialect would be "corrected" by any scripted pass.
Decision: `spell-nofix.txt` names the records; every scripted pass skips them; they are edited by hand only, and each carries a `_note`.
Consequences: 27 records; hand review done against the English (ee14d04).
Status: applied (d9fcd0e).

## DEC-0004. Topic ids are renamed only through a tool (2026-09-03)
Context: the engine links a topic when its id appears verbatim, accent-sensitive, in dialogue text. Fixing a misspelled word in text silently breaks the link unless the topic id changes with it.
Decision: `scripts/rename_topic.py` is the only way to rename a topic; it updates AddTopic refs and the topic file. Filters that name a class/race/faction are left alone (f6df938).
Consequences: 11 topic renames in the spelling pass; more in pass 2.
Status: applied.

## DEC-0005. Script text is authoritative; OpenMW compiles it (2026-09-03)
Context: tes3conv preserves compiled script bytecode and never recompiles, so a text edit does not change what the vanilla engine runs. OpenMW compiles every script from source at load time.
Decision: this project targets OpenMW; editing MessageBox/Choice literals and cell/topic names in `Script.text` is enough. Tools print a notice; `rename_cell.py --no-scripts` exists for vanilla targets.
Consequences: GUIDELINES "What never changes".
Status: applied (3f6155a).

## DEC-0006. Translator notes live in the JSON as "_note" (2026-09-03)
Context: rationale was scattered in scratch files and commit messages; front matter was considered.
Decision: any key starting with "_" on a record is editor-only; `just build` strips it. Free text for people, not read by scripts.
Consequences: `split.py` strips in dump and join; `just unpack` drops notes, so never re-unpack over an edited src/.
Status: applied (bae2d43).

## DEC-0007. yurt -> yurta (2026-09-03)
Context: hunspell flagged 128 uses; RAE spelling is yurta; 54 Spanish cell names carry the word.
Decision: yurta everywhere, cell names included. The 54 deleted English-named cell records keep their names, since the engine needs them to match the originals it removes.
Consequences: `scripts/rename_cell.py` written for this; yurta in spell-allow (hunspell lacks it); glossary line.
Status: applied (30e0d58).

## DEC-0008. Miner Arobar is a given name (2026-09-03)
Context: the inventory read "Miner" as a Redoran rank and proposed "Minero Arobar".
Decision: Miner is the councilor's first name (NPC id "miner arobar"); kept as in English, like other proper names.
Consequences: Miner in the permanent allowlist; glossary line; one journal title corrected back (266edc6).
Status: applied (448d9fd).

## DEC-0009. "lords" as a common noun is "señores" (2026-09-03)
Context: 39 records used "lords" inside Spanish sentences ("los Lords Daédricos"); the rest of the corpus says señores.
Decision: señores/Señores wherever lords is a Spanish plural noun. "Lord" as a title before a name (Lord Vivec) stays, as upstream does. Señores vs Príncipes Daedra for the plural-of-title is open for pass 3.
Consequences: topic "Lords Daedra" -> "Señores Daedra"; 46 replacements; 6 lint rows for "los Lord Daedra".
Status: applied (e81a271).

## DEC-0010. Chest, Crate, Jug and Common are pass 3 term decisions, not pass 2 errors (2026-09-03)
Context: the glossary report listed "Arcón" for Crate and "Botella" for Jug among errors, but each is a term with several live renderings (Cofre/Baúl/Arcón is a three-way tie).
Decision: pass 2 fixes only what the English alone settles; contested terms wait for pass 3 so one decision drives one rename pass.
Consequences: ROADMAP pass 3 items.
Status: applied (e73e745).

## DEC-0011. Plugin copies of one record carry the same Spanish (2026-09-03)
Context: several journal entries and GameSettings existed with English or divergent Spanish in the Bloodmoon plugin, which loads last and therefore overrode the translated text.
Decision: when the same record id exists in more than one plugin, all copies get the best text; a fix is not done until every copy agrees.
Consequences: `just en <id>` without a type shows every copy; sWerewolf* settings, six journal titles and two entries unified.
Status: applied (3fb0648, 4aaf332, dfa4f18).

## DEC-0012. Deliberately English strings are allowlisted with a reason, never translated (2026-09-03)
Context: sMagicBound*ID and atronach-id GameSettings are engine record ids (translating them breaks summons); key-name captions, in-world languages, developer test records and Argonian names like On-Wan are English on purpose.
Decision: those words live in permanent sections of `spell-allow.txt` with a reason per line; the "untranslated" section is only for work still to do and must trend to empty.
Consequences: 19 words moved; the untranslated section is pruned after every batch.
Status: applied (448d9fd).

## DEC-0013. English loanwords in Spanish prose are translated, with two exceptions (2026-09-03)
Context: warlock, drakes, Master/Mistress, Manor, Emperor, Friar, Chaplain, Shaman, Coven, Scarab, River, Monarch and similar appeared inside Spanish sentences.
Decision: Brujo, draques, Maestro/Maestra, Mansión, Emperador, Fraile, Capellán, Chamán, Aquelarre, Escarabajo, Río, Monarca, following the majority form already in src. Kept: "phenomena/noumena" (philosophical Latin) and Cell names upstream left English.
Consequences: glossary lines per term; Buoyant Armiger -> Boyante Armiger across the corpus.
Status: applied (03b2502, d735200).

## DEC-0014. Manor follows the cell name, not one word (2026-09-03)
Context: entry DEC-0013 said Manor -> Mansión. The live cells say "Ald-ruhn, Feudo Sarethi" (every Ald-ruhn manor is Feudo) and "Mournhold, Mansión Velas".
Decision: prose naming a manor uses the word its cell uses; the glossary line lists both. Corrects entry DEC-0013 for this term only.
Consequences: "Feudo Sarethi", "Mansión Velas" in dialogue; glossary variants.
Status: applied (03b2502).

## DEC-0015. Quality adjectives on potion names agree with the implied "Poción" (2026-09-04)
Context: "Fortalecer Agilidad Barato" and 16 siblings had a masculine adjective; "Restaurar Salud Barata", "Resistencia al Fuego Barata" and every "Poción de X <adj>" name were feminine. The quality-graded Fortify names drop "Poción" because the full name exceeds the 31-character limit.
Decision: the quality adjective (Barata, Normal, Exclusiva, ...) is feminine in every potion name, agreeing with the implied Poción rather than the nearest noun.
Consequences: 17 Alchemy renames; `_note` on p_fortify_agility_c; `scripts/typecheck.py` accepts the "Poción"-less names.
Status: applied.

## DEC-0016. "Chest" is Cofre, and the mesh-family split goes (2026-09-04)
Context: 468 name rows contain Chest, split Cofre 216 / Baúl 118 / Arcón 108 / Cómoda 25. The split is not random -- upstream gave each mesh its own word (com_chest_02 = Baúl, de_p_chest_02 = Arcón, de_r_chest_01 = Cofre) -- but the English calls all of them "Chest", so the distinction is invented.
Decision: Cofre for Chest and every compound (Wooden, Small, Large, Old, Ancient, Ornate Dwemer, Salyn Sarethi's). Chest of Drawers stays Cómoda, and the Armor "Chest of Fire" stays Peto de Fuego because its English deliberately says Chest, not Cuirass.
Consequences: 226 records renamed; glossary variants Cómoda, Pecho (the body sense) and Peto keep the two exceptions quiet. One name passed 31 characters and was shortened by hand (see entry DEC-0025).
Status: applied.

## DEC-0017. "Common" is the quality tier Común, not Normal (2026-09-04)
Context: the clothing tier reads Común 51 / Normal 59 across names. The 21 Common Ring and Common Amulet records were uniformly Común and had never been in the glossary, so "Normal" was only ever the clothing half of the tier.
Decision: Común for every Common item, agreeing in number (Camisa Común, Pantalones Comunes). Normal is freed for the potion grade, where entry DEC-0015 already uses it.
Consequences: 52 clothing renames; the jewellery is untouched; five glossary lines flipped and Common Ring / Amulet / Belt / Left Glove / Right Glove added.
Status: applied.

## DEC-0018. Armour head nouns: Casco, Grebas, Guantelete, Brazal (2026-09-04)
Context: four slots had two live words each. Helm/Helmet: Casco 46 / Yelmo 25 names. Greaves: Grebas 15 (base game) / Canilleras 12 (expansions). Gauntlet: Guantelete 21 / Guante 22 -- but Guante is Glove, 27 Clothing records, so "Guante Izq. del Puño Óseo" named both. Bracer: Muñequera 25 / Brazal 2, and a muñequera is a sports wristband.
Decision: Casco (both English words; the Helm/Helmet split is editorial, not a distinction), Grebas, Guantelete, Brazal. Cuirass stays Coraza, which was already uniform.
Consequences: 25 + 12 + 22 + 25 renames. Guantelete is four characters longer than Guante, so seven names use the upstream abbreviation "Guant."; Brazal is three shorter than Muñequera and un-abbreviates four names. Slave's Bracer stays Esposa, a deliberate shackle pun, as a glossary variant.
Status: applied.

## DEC-0019. Claymore is Mandoble (2026-09-04)
Context: six claymores were left as "Claymore" and five were called "Espada Larga", which is Longsword -- ten other weapons already use that name.
Decision: Mandoble, the Spanish greatsword word and Bethesda's in Skyrim. Ice Blade of the Monarch keeps Espada de Hielo, being a name rather than a kind.
Consequences: 11 renames; the Longsword collision is gone. typecheck.py already accepted mandoble for the "sword" kind.
Status: applied.

## DEC-0020. Belt is Cinturón; Cinto is the length variant (2026-09-04)
Context: Cinturón 55 names / Cinto 11. The 11 are one set -- the ten Sanguine belts and Linus Iulus's -- and six of them pass the 31-character limit as Cinturón ("Cinturón Artes Marciales Sanguíneo" is 34), so upstream's shorter word was deliberate.
Decision: Cinturón is canonical and is what prose uses; Cinto is an accepted variant, used only where 31 characters bite, and the Sanguine set stays uniformly Cinto rather than splitting mid-set.
Consequences: zero renames; the glossary line carries Cinto as a variant so the checker stays quiet. Any future name that overflows may reach for the same variant.
Status: applied.

## DEC-0021. "Sanguíneo" agrees with the effect, not the item (2026-09-04)
Context: the 54 Sanguine items are named "Belt of Sanguine Denial" in English: the adjective belongs to the effect, which is itself a Spell name. Five Spanish names agreed with the item instead ("Zapatos de Salto Sanguíneos").
Decision: the adjective agrees with the effect noun, so the item name contains the Spell name verbatim, as the English does.
Consequences: five renames; one of them, "Cinto Artes Marciales Sanguíneas", is 32 characters and was abbreviated by hand (see entry DEC-0025). The rule is not expressible in glossary.tsv, so it lives here.
Status: applied.

## DEC-0022. Daedra Lord and Daedric Prince are rendered 1:1 (2026-09-04)
Context: the English itself uses both, about 70 Lord to 30 Prince. The Spanish had "Lord(s) Daedra" 49 (English word left in), Señor(es) Daedra 12, Príncipe(s) Daedra 26. Entry DEC-0009 settled the plural common noun but left the singular title open.
Decision: Daedra Lord -> Señor Daedra, Daedric/Daedra Prince -> Príncipe Daedra, feminine where the prince is ("la Señora Daedra Azura"). No unification onto one word: the English distinction is carried, not erased.
Consequences: glossary lines added now; the 49 "Lord Daedra" rows are prose and are rewritten in pass 5, not here.
Status: proposed; applied in pass 5.

## DEC-0023. Rusted is Oxidado, correcting the glossary (2026-09-04)
Context: the glossary said Rusted -> Herrumbrado, a word the corpus uses twice against Oxidado's 39 names and 4 prose uses. The wrong line produced 30 of the lint rows on its own.
Decision: Oxidado. Corrects the glossary line, not the translation.
Consequences: two renames (Rusty Dwemer Key, Rusted Riekling Blade); 30 lint rows resolved.
Status: applied.

## DEC-0024. Goldbrand and Eltonbrand are a matched pair, pending a better one (2026-09-04)
Context: "brand" here is the archaic word for a blade, so neither Marca (a cattle brand) nor upstream's Estigma (a stigma) is right; the two names existed in both renderings and did not match each other.
Decision: Marca Dorada and Marca de Elton for pass 3, so the pair is consistent and one word governs both. A truer rendering goes on the pass-5 artifact list.
Consequences: two renames; glossary line for Eltonbrand added.
Status: applied; revisit in pass 6.

## DEC-0025. A name that passes 31 characters is abbreviated, never re-worded (2026-09-04)
Context: the engine shows 31 characters of an item name, and entries DEC-0016, DEC-0017, DEC-0018, DEC-0019 lengthened four head nouns (Cofre, Guantelete, Mandoble) while shortening two (Grebas, Brazal). Eight names came out over the limit, and eight abbreviated ones now fit unabbreviated.
Decision: keep the decided word and shorten the rest of the name the way upstream already does -- the "Guant." abbreviation for Guantelete, dropping a preposition ("Cofre Abastos Gremio de Magos"), never by picking a different head noun. Where the decided word is shorter, the abbreviation is undone.
Consequences: `glossary.py fix` skips and lists any name it would push over 31 instead of writing it. Seven gauntlets took "Guant."; the Mages' Guild supply chest dropped its "de"; four bracers and three Sanguine rings were un-abbreviated. Each carries a `_note` where the choice is not obvious.
Status: applied.

## DEC-0026. Sentence case for names, run right after pass 3 (2026-09-04)
Context: entry DEC-0002 kept upstream Title Case ("Zapato Común") and deferred sentence case to the last pass. With the term pass done and lint clean on names, the prose passes are next, and they quote item names; writing them against final casing avoids a second correction round.
Decision: names switch to standard Spanish sentence case ("Zapato común", "Espada de hierro") as ROADMAP pass 4, one mechanical commit driven by a proper-noun table, before any prose work. glossary.tsv converts in the same commit.
Consequences: ROADMAP passes renumbered (prose is 5, flavor is 6); GUIDELINES "Names" to be rewritten when the pass lands; the "Deferred convention changes" section is folded into pass 4.
Status: applied (286ea7a, f8841de), with the demonym half decided by entry DEC-0030.

## DEC-0027. Nordic Fur is Piel Nórdica (2026-09-04)
Context: upstream named nine pieces of the set "de Cuero Nórdico" and the left gauntlet "de Piel Nórdica"; pass 3 had matched the odd one to the majority.
Decision: the set is fur, the winter base of Solstheim, so Fur -> Piel and all ten pieces say "Piel Nórdica". Cuero stays for leather (Netch Leather).
Consequences: 10 Armor renames; glossary line "Nordic Fur".
Status: applied.

## DEC-0028. Terms are checked against the English, not the majority (2026-09-04)
Context: entry DEC-0027 fixed "Nordic Fur" only after noticing that pass 3 had settled it on a 9-to-1 count instead of on the English word. A re-read of every glossary line and every settled term against what the English says (scratch/20260904-majority-sweep.md) turned up seventeen more that the majority rule would never have caught, because the wrong rendering was the only one live.
Decision: the English settles a term; the corpus count only breaks a tie between renderings that are both defensible. Applied: Colovian Fur Helm -> Casco de Piel Coloviano (fur, not cuero); Bloodworm Helm -> Casco del Gusano de Sangre (a bloodworm is a worm, not worm's blood); Her Hand's ... -> de Su Mano (Almalexia's title is singular, as Spell:her_hand already said); Peach Glass Pot/Bowl -> Cristal Melocotón (peach is a colour, not brown); Spell "Hide" -> Ocultarse (the verb, not a hiding place); Dreugh Wax -> Cera de Dreugh (cerumen is earwax); Bonemeal -> Harina de Hueso (meal is ground bone, and Pasta de Hueso is Bonemold); Scuttle kept as the English word (barrena is a drill bit, read off the nautical verb); Horn Lily (Bulb) -> Lirio Cornudo (a lily is a lirio, not a lila); Holly Berries -> Bayas de Acebo (bare Bayas dropped the holly and collided with Comberry); Fearsome Grahl -> Grahl Temible (miedoso means frightened); Corky -> the guar's pet name, kept as in English; Dwemer Coherer -> Cohesor Dwemer, matching its Powered sibling; Beaker -> Probeta (Jarra is Mug); Cup (misc_com_wood_cup_01) -> Taza; Rusty Dwemer Key -> Llave Oxidada Dwemer (entry DEC-0023 said this was applied; it was not); and Gateway -> Portal (entry DEC-0029).
Consequences: 17 terms, about 250 name and text fields, 7 topic renames and 4 cell renames; glossary lines added or corrected for each, including a "Rusty" line, since the "Rusted" line alone never matched it. Wickwheat ("Maíz torcido" for a wheat) was left for the owner. The sweep's ASK list -- Bonemold, Goblet/Cup, Bolt, Fabricant, the plant ingredients, the faction ranks and a dozen more -- is untouched and stays open.
Status: applied (cb3905b, 4e27f70, 75c2a13).

## DEC-0029. Gateway is Portal, and the inn's cells and topics move with it (2026-09-04)
Context: "Pasarela" (a catwalk or footbridge) rendered Gateway in 68 rows: the Sadrith Mora inn, its haunt, "Gateway to Morrowind" at Seyda Neen and "gateway to Bal Ur" at Suran. Unlike the rest of the sweep this one was not a name-field edit: the word is a Cell name and two topic ids, so the engine's identifiers had to move with the prose.
Decision: Portal. Gateway Inn -> Posada del Portal, Gateway Haunt -> Aparición del Portal (matching the topic, which is what the surrounding prose already says), Gateway to Morrowind -> Portal a Morrowind.
Consequences: 4 Cell renames through rename_cell.py (8 door destinations, 4 path grids, 7 info cell filters, 2 Cell/NotCell filter ids) and 2 topic renames through rename_topic.py; 110 text and name occurrences rewritten so every mention spells the topic ids exactly. Four prose uses of "portal" elsewhere (a Bloodmoon maze gate, a portal to Sovngarde, one to Mournhold, one in a Skull Crusher legend) will now hyperlink to the inn's topic once the player knows it; judged acceptable, as the previous id was never a common word.
Status: applied (75c2a13).

## DEC-0030. Sentence case is applied, and demonyms are lower case everywhere (2026-09-04)
Context: entry DEC-0026 settled sentence case for names but left four questions open: the demonyms and race adjectives (36 rows of the proper-noun table, worth 125 more names), "Sanguíneo/a" (33 names, the Daedric Prince's name used as a brand), the four Temple ranks the table protected as titles, and the 44 rows the groundwork marked AMBIGUOUS. The prose capitalizes the demonyms thousands of times, so deciding them for names alone would have split the corpus.
Decision: names convert to sentence case, and demonyms and race adjectives are lower case in names AND in prose, as standard Spanish writes them ("espada dwemer", "casco nórdico"). Spanish lowercases nationality nouns too ("los daneses"), so a race name used for a people follows the rule ("los dunmer", "un nórdico"); a race word inside an organization's name keeps its capital through that phrase ("Legión Imperial", "Culto Imperial", "Ciudad Imperial"), not through the word. "Sanguíneo/a" lowercases with them. The Temple ranks used adjectivally (Apóstol, Templar, Templares, Inquisidor) leave the protected table: ranks and offices are common nouns. Of the AMBIGUOUS rows, Norte/Sur/Este/Oeste, Propylon, Santo, Ordenanza and Skaal lowercase (prose already writes all of them lower case, except Ordenanza, which follows the ranks); San/Santa, Casa, Imperio, Gremio, Templo, Legión, Consejo, Ministerio, Censo, Morag/Tong, Almsivi, Ysmir, Armiger, Wyrd, Nerevarine, Nirn, Anuad, Molagmer, Ícaro, Aegis, Stalhrim and the roman numerals keep their capital.
Consequences: 4625 name and rank_name fields and 101 glossary.tsv rows converted, then 21 more names and 12 hand corrections after review; 8312 prose replacements in 4441 records through the new scripts/demonyms.py. GUIDELINES "Names" rewritten; the proper-noun and exception tables carry the decision, so both scripts are idempotent. No topic was renamed: the engine matches a topic id in text case-insensitively, so a casing pass breaks no link. 126 topic ids still spell a demonym with a capital ("cultura Imperial", "ruinas Dwemer"); making them match the prose is cosmetic and was left for the owner.
Status: applied.

## DEC-0031. Sweep leftovers decided with the owner (2026-09-04)
Context: the majority sweep (entry DEC-0028) left ASK items where the English did not settle the term alone. Reviewed one at a time.
Decision: Wickwheat -> Trigo de mecha (wick is mecha; upstream "Maíz torcido" was corn). Fabricant -> Fabricado (a thing fabricated; "Fabricante" is a manufacturer); Hulking -> descomunal. Whimsy rule: match the English register; translate the sense of transparent compounds, keep opaque coinages and proper names, and leave bolder renderings to pass 6.
Consequences: topic "maíz torcido" -> "trigo de mecha"; 14 Creature, 2 Alchemy, 1 Spell and ~9 prose rows for Fabricant; glossary lines. Further items append to this entry's successors.
Status: applied.

## DEC-0032. Bonemold is "de hueso" in names and "pasta de hueso" in prose (2026-09-04)
Context: 22 armor pieces said "de hueso", the bow, arrow and bolt "de pasta de hueso"; the truer form overflows 31 characters on four names, and prose already calls the material "pasta de hueso" 17 times.
Decision: item names use "de hueso"; prose discussing the material keeps "pasta de hueso". A documented split, not a rename.
Consequences: 3 Weapon renames; glossary line with the prose variant.
Status: applied.

## DEC-0033. Coined names use Spanish word formation (2026-09-04)
Context: reviewing Marshmerrow, Wolfsbane and Heartwood raised the fairness question: the English gets one-word coinages and the Spanish was degrading to "X de Y" glosses ("Perdición de lobos", "Corazón de la madera") or a wrong real word ("Malvavisco", the candy).
Decision: the rule now in GUIDELINES "Names": real word -> real word; transparent coinage -> Spanish coinage by a native pattern (verb+noun, -era plant suffix); "X de Y" as last resort; opaque coinages kept. Dialect-neutral words preferred (Pantanera, not Marismera, for a Mexican reader). Bonemold (entry DEC-0032) and Wickwheat ("Trigo de mecha", a crop-name shape) stand; Wickwheat may become "Trigomecha" in pass 6.
Consequences: Marshmerrow -> Pantanera (5 names, topic, 47 prose uses with article agreement), Wolfsbane -> Matalobos (2 names, 12 prose), Heartwood -> Corazón de madera (1 name, 1 prose); glossary lines.
Status: applied.

## DEC-0034. Four faction ranks corrected against their sense (2026-09-04)
Context: the majority sweep flagged rank names never scoped by pass 3: Primate rendered Cardenal while dialogue said Primado; Gallant as Galán (a ladies' man); Ringleader and Mastermind swapped on the Thieves Guild ladder.
Decision: Primate -> Primado, Gallant -> Gallardo, Ringleader -> Cabecilla, Mastermind -> Cerebro.
Consequences: 4 rank_names in 04_Faction.json; 4 Imperial Cult ladder lines and 1 Thieves Guild line in dialogue; glossary lines.
Status: applied.

## DEC-0035. Five sweep ASK items settled: Virote, ínfima, Veta, muerto, Cuchilla evasiva (2026-09-04)
Context: five entries from the ASK list of `scratch/20260904-majority-sweep.md`, each one where the corpus said a term two ways or said it with a word that means something else. Bolt was "Saeta" on 18 weapons and "Virote" on one (bm huntsmanbolt), with 16 dialogue rows calling crossbow ammunition "saetas"; Petty Soul Gem was "banal" against a tier ladder of menor/común/mayor/grande; Raw Adamantium was "Adamantio crudo" on 14 mineable rocks while the Raw Ebony and Raw Glass rocks are "Veta de X"; the Raw Ebony rocks themselves split 7 "Veta de ébano" against 5 `_colony` copies saying "Ébano en bruto"; Dead Rat/Scamp/Guar were "Mortecino" while Dead Adventurer/Hero/Smuggler are "muerto"; and Jinkblade was "Cuchilla evasiva" twice, "Espada evasiva" once and dropped entirely on adamantium_shortsword_db.
Decision: Bolt -> Virote (the exact word for crossbow ammunition; saeta is an arrow, and Dart keeps Dardo), with masculine agreement, so "Saeta horrenda" becomes "Virote horrendo" and "Saeta orca" becomes "Virote orco". Petty Soul Gem -> "Gema de alma ínfima", the smallest rung of ínfima/menor/común/mayor/grande, since banal means trivial rather than small. Raw Adamantium -> "Veta de adamantio", following the rock-container pattern of Raw Ebony and Raw Glass; "en bruto" stays the Ingredient form, and adamantium has no ingredient. The five `_colony` Raw Ebony rocks join the other seven as "Veta de ébano". Dead -> muerto/muerta with agreement: "Rata muerta", "Bribón muerto", "Guar muerto". Jinkblade -> "Cuchilla evasiva" everywhere, matching the silver family, where every "-blade" is a Cuchilla; Jinksword stays "Espada evasiva".
Consequences: 44 name fields (18 Weapon bolts, 1 MiscItem, 14 + 5 Container rocks, 4 Creature, 2 Weapon jinkblades) and 16 DialogueInfo text rows ("saetas" -> "virotes", "una saeta" -> "un virote"). glossary.tsv gains Bolt, Petty Soul Gem, Raw Adamantium, Dead Rat/Scamp/Guar and Jinkblade lines; the Flamebolt, Viperbolt, Dart of Judgment and Raw Ebony lines were corrected to match. "Adamantium Jinkblade of Wounds" is 40 characters spelled out, so it is abbreviated to "Cuchilla evasiva adam. heridas" (30) per entry DEC-0025; "adam" needs a spell-allow.txt line the way "Guant" has one. `just lint` reports no name-field divergences; the new Bolt line adds 18 prose rows to the report, where books use "bolt" for an arrow or a door latch, the same noise the Master, Staff and Chest lines already produce.
Status: applied.

## DEC-0036. Cliff Racer -> Riscazor, Berserker kept as a loanword (2026-09-04)
Context: upstream invented "Guñazú" (59 uses) with no link to the English, and rendered Berserker as "Luchador Salvaje", losing the rage sense. Bethesda's Spanish for Online and Legends uses "Asolador de acantilados", which overflows 31 characters on the blighted variant; the owner prefers a good short coinage over copying other games.
Decision: Cliff Racer -> Riscazor (risco + azor, by the entry DEC-0033 rule), plural riscazores. Berserker -> "berserker", the loanword Spanish fantasy already uses, invariable in gender; Denmother -> "Matriarca berserker"; the Orc power Berserk -> "Frenesí".
Consequences: topics "guñazú", "plumas de guñazú", "luchadores salvajes" renamed; 3 Creature + 1 Ingredient + 1 Clothing names and 52 prose uses for Riscazor; 9 Npc, 3 Creature, 2 Weapon, 1 Spell names and 15 prose uses for berserker; both words allowlisted.
Status: applied.

## DEC-0037. The remaining plants read off the English get coinages (2026-09-04)
Context: after entry DEC-0033, five plants still carried a wrong real word or a gloss. Reviewed one at a time with the owner.
Decision: Scathecraw -> Quemabuche (quema + buche, the plant that scathes the craw). Roobrush -> Zarzarrú (zarza + a Spanish-spelled roo; Bermejal and Matarroja were rejected, the first because Mexicans do not know bermejo, the second because it would read as a sibling of Matalobos; ESO's "Rastrojo" was considered and rejected as a basic dictionary word, though its "-rojo" is a happy accident). Kreshweed / Kresh Fiber -> Hierba kresh / Fibra de kresh (the opaque half stays, as in the English; upstream "Jaramago" was hedge mustard). Hackle-lo stays "Palma-lo": upstream already coined it by our rule. Fire Petal -> Pétalo de fuego (1:1; the English settled it, no question asked).
Consequences: topic "ulcera" -> "quemabuche"; 1 Ingredient, 2 Container names, 1 prose use; glossary and allowlist lines.
Status: applied.

## DEC-0038. Other Spanish translations are consulted, never copied (2026-09-04)
Context: Bethesda's Spanish for Online, Skyrim and Legends, and the Spanish fandom wiki, settle many of the same terms ("Asolador de acantilados" for Cliff Racer, "Rastrojo" for Roobrush, "Ira del berserker"). They are useful for seeing how a term was read and what a Spanish player may already know.
Decision: those sources are informative only. A term is decided by this project's rules (entries DEC-0028 and DEC-0033): match the English register, prefer a Spanish coinage where the English has a unique or playful word, and never settle for a basic dictionary word just because another game did. Agreement with them is a bonus, not a goal; a rejected official term is noted in the glossary line so nobody re-proposes it.
Consequences: GUIDELINES "Names" bullet; Riscazor and Zarzarrú stand over the official forms.
Status: applied.

## DEC-0039. Target variety is neutral Latin American Spanish, Mexican tie-break (2026-09-04)
Context: entry DEC-0001 kept the upstream's castellano (vosotros 421, coger 343, "vale" 70) because no pass had reached prose yet. The owner's readers are Latin American, Mexican first. Naturalness (the prose pass) is dialect-relative: "coge el dinero, vale" is natural castellano and unnatural for a Mexican, so every prose rewrite done under the old target would be touched twice.
Decision: the target is "español latino neutro", the dubbing and game-localization standard: Latin American Spanish that avoids regionalisms, with Mexican usage as the tie-breaker when varieties disagree. Not Mexican slang. Concretely: ustedes replaces vosotros (with the verb moving to third person plural), the peninsular lexicon is replaced (coger -> tomar/agarrar, vale -> "está bien"/"de acuerdo", and the rest of `variety-lexicon.tsv`), tú stays as the informal address (entry DEC-0001's second half stands; usted for particular formal speakers is a flavor choice for the whimsy pass, not a migration item). The present perfect for recent past and leísmo are NOT migrated globally: both are understood everywhere and a blanket rewrite would do more harm; the prose pass handles a line only when it sounds off.
Vosotros and the reverential vos ("vos sois", "vuestra merced") keep one deliberate use: as the archaic or sacred register that Latin American readers know from the Bible and dubbed period drama. They are allowed where the English itself marks register (thee, thou, ye, sermon voice): the 36 Lessons, Tribunal and Daedric speech, prophecies, ancient books. They are not used to mark foreigners or Imperials: that would split shared guard and greeting lines by race, be impossible to keep consistent, and carry overtones the project does not want. The migration must otherwise be complete, since a stray vosotros in a guard's line reads as a bug, not flavor.
Consequences: new ROADMAP pass 5 "Variety", before prose; the old passes 5 and 6 become 6 and 7 (earlier entries that say "pass 5" mean prose and "pass 6" mean whimsy). `scripts/variety.py` and `just variety` report peninsular usages; `variety-lexicon.tsv` holds the word list; `variety-keep.txt` lists the records that keep the archaic register, in the format of `spell-nofix.txt`, each with a reason, and every scripted pass skips them. GUIDELINES "Variety" rewritten. Names get the same lexicon sweep (few hits expected); the whimsy pass already follows the Mexican tie-break (entry DEC-0033).
Status: applied (pass 5 closed 2026-09-04: 665 dialogue lines, 67 script records, 147 mixed items, 135 books and the follow-up batches through the reviewed-batch workflow; entries DEC-0040 to 42 record what the pass taught).

## DEC-0040. Calques are errors; a fix may restructure its clause (2026-09-04)
Context: the variety pilot (30 dialogue lines, Sonnet writes, Opus verifies) produced a dispute over "Fuimos tomados totalmente por sorpresa" (minimal edit, English passive kept) against "Nos tomaron totalmente por sorpresa"; the brief said to change only what the flag forced, which protected the calque. The owner: avoiding calques is a top-level rule for all translation work, not a prose-pass nicety.
Decision: a calque (English word order, passive, possessive, article, literal idiom or verb-for-verb rendering) is an error even when every word is correct. Any pass that touches a line may restructure the clause it sits in to remove one; "minimal change" never means keeping the English shape. Untouched lines are still the prose pass's job (ROADMAP 6), so a pass does not go hunting for calques outside the lines it edits.
Consequences: GUIDELINES gets a "No calques" section above everything else; the variety brief says a flagged fix may de-passivize or reorder its clause; pilot disputes 2 and 3 resolved for the restructured reading. Pilot outcome: 25 accepted, 2 corrected, 3 disputed, so Sonnet-first with Opus verification is the workflow for pass 5.
Status: applied.

## DEC-0041. Disputes are decided by a full-line review, and the rules learn from them (2026-09-04)
Context: the dialogue variety pass (665 lines) left 38 disputes between writer and reviewer. A Fable subagent re-read every disputed line with its English and full context, free of the brief's default tables. Result: writer 0, reviewer 12, third rendering 26. Twenty-four lines carried a second defect both models had seen and left alone because the brief said "change the flag and nothing else": mistranslations ("te lo recordaré" for "I'll remember you", "reponer" for "spare", "te olvidará" for "forgive"), gender slips, dropped words.
Decision: the 38 decisions applied as written, except three where the chosen wording dropped a live topic link ("beneficio", "mi amigo", "enfermedad"), where the link phrase was kept and the rest of the decision stands; "arena" was an incidental match and was forced. Rules changed: (1) GUIDELINES "No calques": a meaning error is never out of scope; an agent rewriting a clause fixes every error in that clause and notes errors elsewhere in the line. (2) Brief coger table by sense: bare "Toma"/"Ten" for something handed over, quitarle for taking off a person, sacar for taking ore or goods out, llevarse or quedarse con for carrying off or keeping; tomar only for routes and payment. (3) Brief vale table by discourse function: "está bien" concession, "bueno" recap or opening, "bien"/"listo" completion, "¿verdad?"/"¿no?" for the tag "right?". (4) Lexicon: coste, camarero, cuneta, "ir a por", "hasta que no", "una vez" without "que". (5) GUIDELINES "Variety": a rank vocative does not switch to usted. About 30 of the 38 disputes would not recur under these rules; the rest are line-level taste, and the reviewer reporting them is the intended outcome.
Consequences: 40 records (twins included); `scratch/20260904-dialogue-disputes.md` holds every decision with its justification; `just ctx` built so reviewers get English, speaker, filters, journal, neighbours, twins and protected phrases in one call.
Status: applied.

## DEC-0042. Address inside books follows the characters; usted upward (2026-09-04)
Context: the book pass (135 books) left 13 disputes; seven turned on how characters address each other. Entry DEC-0039 said "do not introduce usted", a rule written for NPCs speaking to the player, and the writers applied it inside novels, producing "su majestad, ¿estás en lo cierto?", a contradiction to a Mexican ear. Two Barenziah volumes had already gone to usted, so the corpus was split.
Decision: the tú rule is about the player: NPC lines and letters to the player stay tú everywhere. Between characters in a book, address follows the relationship and the register the English marks: tú between equals, kin, friends and downward; usted upward where the English is deferential; vos/vosotros only in the archaic register. Honorifics are the fossilized "Su Majestad" / "Su Alteza" / "Su Excelencia" / "Su Señoría" or bare "Majestad", always with third-person agreement, never "Vuestra Majestad" outside the archaic register. One form per ordered pair per book, and a fix that changes a pair's address brings the pair's other lines along. Also decided: the 13 disputes as reviewed (6 writer, 1 reviewer, 6 third rendering; `scratch/20260904-book-disputes.md`); "haber de" for obligation, "llevar razón" and "atracar" for a hold-up join the lexicon; the topic-link check no longer runs on books, since books are never hyperlinked and the pronoun "vos" matched the town of Vos in 26 chunks.
Consequences: GUIDELINES "Variety" bullet; a sweep over the books this pass had migrated to tú-plus-honorific (the 2920 series, heavy armor 4, speechcraft 4, hand to hand 5, marksman 4, Conjuration 3 leaves the keep list); a "haber de" batch of about 120 records.
Status: applied.

## DEC-0043. Verminous Fabricant is "Fabricado verminoso" (2026-09-04)
Context: all nine uses of "abichado" translate Verminous Fabricant: seven
Creature names, one Alchemy name and one MagicEffect description. "Abichado"
is a regionally marked adjective for an animal or wound infested with
parasites. The record contexts contain no infestation. Later lore identifies
the Verminous as an extinct reptilian creature that Sotha Sil recreated with
flesh and metal. Later Spanish Elder Scrolls material independently uses
"verminoso"; this is informative under entry DEC-0038 rather than controlling.
Decision: Verminous Fabricant -> Fabricado verminoso. "Verminoso" preserves
the extinct creature's name and the unusual register of the English.
"Fabricado" remains as settled in entry DEC-0031.
Consequences: 7 Creature names, 1 Alchemy name and 1 MagicEffect description;
glossary and glossary-fix entries updated; "verminoso" allowlisted because
hunspell es_ES does not recognize the species epithet.
Status: applied.

## DEC-0044. Headings inside book text follow the names' sentence case (2026-09-04)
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

## DEC-0045. DialogueInfo records are keyed by topic; duplicated vanilla ids are real (2026-09-04)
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

## DEC-0046. Ranks, offices and member nouns are common nouns in prose (2026-09-04)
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

## DEC-0047. Leísmo is normalized: lo/la for direct objects, le for the indirect (2026-09-04)
Context: entry DEC-0039 left leísmo alone as "understood everywhere". A count over the whole corpus (`scratch/20260904-leismo.md`) found 5389 le/les occurrences: 2944 genuine datives, 677 le for a masculine person object, 502 le/les for a feminine or plural object, 929 with a verb that takes both objects. For the very verbs concerned the corpus already writes lo/la/los/las 2315 times against le/les 1223, so the leísta lines are a minority inside a corpus that is otherwise etymological, and a Mexican reader hears "matarle" as bookish or peninsular.
Decision: direct objects take lo/la/los/las, indirect objects le/les, in every record. Verbs that admit both (ayudar, seguir, obedecer, creer, escuchar, oír, llevar, dejar, hacer) convert by default and keep le only where the English shows an indirect object. le stays in genuine datives, datives of possession ("le salvó la vida"), impersonal "se le / se les", fixed expressions ("le va bien", "le tengo miedo") and llamar in the naming sense ("se le llama Stalhrim"). Leísmo de cortesía does not arise: NPCs speak tú. Rejected: entry DEC-0039's "only when it sounds off", which spreads the same defect over every prose batch with no written criterion.
Consequences: `scripts/leismo.py` (modelled on ranks.py) reports every candidate with a class; `--apply` rewrites the unambiguous class, the rest goes to `scratch/20260904-leismo-check.tsv` and the prose batches finish it inside their lines. Records in spell-nofix.txt and variety-keep.txt are untouched. The rule joins the prose brief.
Status: applied (see git log for the scripted commit).

## DEC-0048. Pass 6 is batched by journal quest, then by topic, one book per unit (2026-09-04)
Context: the first pass 6 item asked for a batching unit. A survey (`scratch/20260904-batching.md`) counted 34471 DialogueInfo (6609 journal entries, 27857 spoken lines, of which 9501 attach to one of 668 quests through their filters and 18356 to no quest) and 579 distinct books. 77% of quests span more than one topic and 950 of 2191 spoken topics mix lines of two or more quests.
Decision: a quest's spoken lines and journal entries form one unit; the lines that attach to no quest are grouped by Dialogue topic; every book is its own unit; a unit over 40 records is split into ordered parts of 25 to 40. That gives about 1645 units covering every record once. Order of work: Morrowind main quest, Morrowind side quests, generic Morrowind topics, Tribunal, Bloodmoon, Correccion journals, books; Voice barks (about 190 units) go last and may be deferred. One unit is one chunk of the `translate-batches` workflow; Sonnet writes dialogue and journal units, Opus writes books, Opus verifies everything (entry DEC-0040). Rejected: pure topic units, same cost, but no reviewer would see a storyline whole.
Consequences: `scripts/prose_report.py` (`just prose-report`) emits the variety-style report a unit needs and `--write-plan` the full plan; `batch.py extract` chunks it as before. The brief is `scratch/20260904-prose-brief.md`.
Status: applied.

## DEC-0049. Prose style rulings for pass 6 (2026-09-04)
Context: the calque inventories (`scratch/20260904-calques-dialogue.md`, `scratch/20260904-calques-books.md`) raised choices the brief must settle before the first batch.
Decision: (1) Dialogue inside books uses the raya (U+2014) with Spanish punctuation placement and the speech tag outside the quote; quoted speech inside NPC lines uses double straight quotes, never single quotes (579 records to convert). (2) "el Nerevarine" carries the article in third-person reference and none in the vocative. (3) Fillers that track the English token for token (realmente, por supuesto, sentence-initial "Así que", "Oh,") are thinned to at most one per paragraph and never two in a row; a speaker whose English is fussy keeps the tic. (4) Removing a progressive or a passive may restructure the whole sentence (entry DEC-0040). (5) Carried English capitalization in dialogue is a scripted casing pass (`scripts/dialogue_case.py`, `scratch/20260904-dialogue-case.md`), not writers' work: a cited record name follows its name field, an explicit list of common nouns lowercases in prose, a journal quest name is a title in sentence case with a capital after the colon, and the proper-noun table gains the person and place names pass 4 never saw because they only occur in prose. "Casas", "Grandes Casas", "Tribunal" and "Nueve Divinos" keep their capitals as decided names; "dios", "dioses" and "disidentes" beside a lowercase head noun lose theirs. (6) "solo" and the demonstratives carry no accent (2010 orthography), in books too. (7) "DOLOR SOBRE TI" (and Bloodmoon's "CALAMIDAD SOBRE TI") in the scroll incantation for "WOE UPON YOU" becomes "¡AY DE TI!", in capitals like every other Daedric-font inscription: 83 records. (8) Interior section headings in books follow sentence case (entry DEC-0044 extended); a book title cited inside prose follows the book's name field verbatim. (9) Left as is: the era format "426 3E"; verse keeps literal fidelity and takes rhyme only when it comes free. Rejected: quotation marks in fiction (the most visible anglicism in the corpus), deleting fillers whenever deletable (flattens fussy speakers), rewriting rhyme at the cost of meaning.
Consequences: all of it is written into the prose brief; (5), (6) and (7) run as scripted commits before the first batch.
Status: applied.

## DEC-0050. Glossary follow-ups the prose divergences exposed (2026-09-04)
Context: fixing the 684 prose glossary divergences (ten commits, see git log; `prose-ok.tsv` records 238 reviewed sense splits) left a few splits between item names and prose that the glossary could not settle by itself.
Decision: glass the material is "vidrio" everywhere (the armor and ore items already say vidrio; "cristal" was the prose form), swept over names and prose together; "Tower Shield" is "Escudo torre" without the upstream hyphen; the creature "Kwama Queen" is "Reina kwama", the head first, and prose keeps "reina kwama"; "Bittergreen Plant" is "Planta de verdeamarga"; "6th bell hammer" is "Martillo campanero Sexta Casa" (the inventory shows 31 characters); "Holly Bush" is "Arbusto de acebo". The two artifact-list books with identical English (`bk_Yagrum's_Book`, `bk_Artifacts_Tamriel`) share one Spanish text for the artifact list, the Morrowind one (entry DEC-0011); each keeps its own intro paragraph, since the English intros differ. "Lame Corprus" ("Cojitranco corprus") waits for the whimsy pass. Also: Mournhold's "Recusador" for Ordinator is unified on "ordenanza" (entry DEC-0046).
Consequences: glossary.tsv rows updated; `scripts/glossary.py check` now reads `prose-ok.tsv` and matches terms across escaped newlines.
Status: applied.

## DEC-0051. Opus writes the prose batches; Sonnet does not (2026-09-04)
Context: entry DEC-0040 chose Sonnet as writer and Opus as verifier on a 30-line variety pilot (25 accepted, 2 corrected, 3 disputed). Pass 6 gives the writer every sentence of the item, not a flagged word. Run 1 of the Morrowind main quest (Sonnet): 201 accepted, 175 corrected, 10 disputed; most corrections were items returned unchanged, a defect of the workflow prompt, which still carried the pass 5 scope. Run 2 (Sonnet, prompt fixed): 228 accepted, 122 corrected, 14 disputed; the corrections were false friends, peninsular idioms and meaning drift. Run 3 (Opus): 342 accepted, 37 corrected, 11 disputed, for fewer total tokens than either Sonnet run, since the verifier rewrote less.
Decision: Opus writes every prose batch, dialogue and books alike; Opus verifies. A verifier's correction is text nobody checks, so a third of the corpus rewritten by the verifier is the outcome to avoid, not the token bill. Sonnet stays the writer only for flag-driven passes (entry DEC-0040 stands for those).
Consequences: `translate-batches.js` is run with `writer: "opus"` for pass 6; its `whenToUse` note says so. Chunks are extracted immediately before their run, never earlier, so twins rewritten by the previous run are current. Disputes are decided per run in `scratch/20260904-prose-disputes.md`.
Status: applied from run 4 onward (run 3 was the comparison).

## DEC-0052. Terms the main-quest batches settled: maestro supremo, Felicidades, Imperio, yurta (2026-09-04)
Context: the first five pass 6 runs (Morrowind main quest, units 1 to 70) raised disputes that were corpus splits rather than line-level taste, listed in `scratch/20260904-prose-disputes.md`.
Decision: (1) Archmagister is "maestro supremo" everywhere: the Faction rank and most prose already said so, the topic "maestro mayor" was the divergence; renamed with `rename_topic.py`, glossary row added. (2) "Enhorabuena" is peninsular: "Felicidades", "dar la enhorabuena" -> "felicitar"; lexicon row, 21 records swept. (3) The topic "el Imperio" is renamed "Imperio" so the link no longer forces the ungrammatical "a el Imperio" (48 occurrences became "al / del Imperio"). (4) "yurta" is feminine; 33 masculine articles swept. (5) "por libre" is peninsular: "por cuenta propia"; lexicon row, topic renamed. (6) Cited item names follow their name field even against the proper-noun table ("Corazón de fuego de Sanit-Kil"). (7) A repeated emphatic in the English ("what really happened ... what really happened") is parallelism, not filler; the brief's quota does not delete it.
Consequences: glossary.tsv, variety-lexicon.tsv and the brief updated; each sweep rides in the commit of the run that raised it.
Status: applied.

## DEC-0053. Crassius Curio's pet names and the "join X" topic ids (2026-09-04)
Context: the run 8 review raised two corpus splits. (a) Curio calls the player "dumpling" (31 lines), "pudding" (18) and "honey" (11); the Spanish had "bola de carne" for both dumpling and pudding, plus "masa de carne", "budín", "pastelito" and the calque "miel". "Bola de carne" reads as an insult, not an endearment. (b) Seven join topics were preposition-initial ids ("al Templo", "al Consejo", "al Gremio de Luchadores", "al Gremio de Magos", "al Culto Imperial", "a la Morag Tong", "a la Casa Redoran"). The engine links the longest id found in a line, so every "ve al Templo" in unrelated dialogue linked the join topic, and writers had to phrase around 250-odd incidental matches.
Decision: (a) One Spanish word per English word, chosen by the English of each record: dumpling -> "bomboncito", pudding -> "pastelito", honey -> "cariño". The four idle lines "Ummm... pudding!" are food and keep "pudin". Rejected: keeping "bola de carne" as a grotesque tic; the English tic is saccharine, not grotesque. (b) The seven ids are renamed to "unirte a X", the form the NPC lines already use ("si quieres unirte al Templo"), with `rename_topic.py`. "a nuestra causa" stays: it almost never appears incidentally. Lines that say "unirme a" or "unirse a" lose the inline link but keep the topic through the result scripts; they are not rewritten.
Consequences: 50 Curio records swept by id (`tmp/curio.py`); seven topic files renamed; "bomboncito" in spell-allow.txt. Writers no longer need to avoid "al Templo" and the like; the brief's protect list is unchanged because the topic ids are still matched verbatim.
Status: applied.

## DEC-0054. Órdenes, etapa, guarnecer (2026-09-05)
Context: pass 6 run 10 (Morrowind side quests, Redoran and Telvanni strongholds). The topic id "Ordenes" had no accent, and because the engine matches ids verbatim the writers kept "las ordenes" misspelled on every line that touched it: about 245 occurrences corpus-wide, all forced by one id. The stronghold quests split "stage" between "etapa" (journal) and "fase" (dialogue), and "garrison" between "guarnecer" and "guarnicionar".
Decision: (1) The topics are renamed "Órdenes" and "órdenes selladas" with `rename_topic.py`; 276 topic files already carry accented ids, so matching is not at risk. The noun is swept to "órdenes" everywhere, verb forms ("que me ordenes") kept. A misspelled topic id is a bug in the id, never a constraint on prose. (2) Stronghold construction "stage" is "etapa" throughout; quest-internal terms follow the journal entry, which the player rereads. (3) "garrison" as a verb is "guarnecer"; "guarnicionar" swept (16 forms). The noun "guarnición" stays. (4) An accidental topic link (a common word that happens to be a topic id, such as "prueba" or "suerte") never outranks fidelity: the line is applied with `--force` and the dispute file notes it.
Consequences: three topic files renamed; 259 occurrences swept for the accent, 16 for the verb; the brief's protect rule is read as protecting the ids the English line actually links, not every id the old Spanish happened to contain.
Status: applied.

## DEC-0055. Correction to 53: Curio never says "honey" (2026-09-05)
Context: entry DEC-0053 took the run 8 review's claim that Curio calls the player "honey" in 11 lines and rendered it "cariño". The 11 English hits for "honey" are literal honey: the Bloodmoon mead lines ("honey wine", "fermented honey") and the "honey jar" idle lines. The sweep matched them by the English word and changed "vino de miel" to "vino de cariño".
Decision: those 11 lines are back to "miel". Curio's pet names are only dumpling -> "bomboncito" and pudding -> "pastelito". A sweep keyed on an English word must check the speaker, not just the word; the owner's question caught this one.
Consequences: 11 records restored; the Curio sweep touched 39 records, not 50.
Status: applied.

## DEC-0056. Run 11 twin sweeps: me hablas, Aquí te espero, Fondo de Viudas y Huérfanos (2026-09-05)
Context: pass 6 run 11 (Imperial Cult and Fighters Guild side quests) improved lines whose identical-English twins sit outside the batch, and one twin pair was rewritten differently by two units of the same run.
Decision: (1) "I don't know what you're talking about" is "No sé de qué me hablas" (11 lines), the fixed formula, not estar+gerundio. (2) "I'll be waiting" as a farewell is "Aquí te espero" (5 lines). (3) The Widows and Orphans Fund is "Fondo de Viudas y Huérfanos", the majority form (5 minority lines swept). (4) When a twin set outside the batch already reads well, the writer matches it even where the brief maps the English phrase differently ("Very well. Continue." stays "Muy bien. Continúa."). (5) Unit extraction now drops a record that an earlier unit of the same run already carries, so two units cannot rewrite one record two ways.
Consequences: replace.py sweeps in the run 11 commit; `tmp/dedupe_units.py` runs inside `tmp/make_units.sh`.
Status: applied.

## DEC-0057. Tradehouse is "taberna" (2026-09-05)
Context: "tradehouse" was "tienda" in 94 dialogue lines, 8 books, 5 signs, a key and 9 cell names ("Seyda Neen, Tienda de Arrille"). A Morrowind tradehouse rents beds, serves drink and trades a few goods over the counter; its keeper is a publican. Lines such as "recorre las tiendas y clubes y pregunta a los cantineros" made no sense with "tienda", and run 11 raised it.
Decision: Tradehouse -> "taberna", owner's call. The nine cells are renamed with `rename_cell.py` ("Seyda Neen, Taberna de Arrille", "Vos, Almacén de la Taberna de Varo", ...), and every record whose English says tradehouse follows: signs, the key, the tradehouse notice, prose. "Tienda" stays for shop and store, so "Houses, shops, and tradehouses" is "Casas, tiendas y tabernas"; "Mournhold, Tienda de Magia" is a shop and is untouched. Rejected: "casa de comercio" (a calque nobody says) and "posada" (loses the trade counter).
Consequences: glossary row; 9 cells, 108 fields swept by `tmp/tradehouse.py`; the "Tienda de Arrile" misspelling went with it.
Status: applied.

## DEC-0058. "To the death!" is "¡A muerte!" (2026-09-05)
Context: the combat bark "To the death!" was "¡A morir!" in three Attack lines; pass 6 run 12 rewrote one as "¡A muerte!", the idiom, and the verifier flagged the split.
Decision: "¡A muerte!" everywhere; the two remaining barks swept. Also restated from runs 9 and 12: an English one-line misspelling of an NPC name ("Tuveso Beloth", "Aurius Rulician") follows the NPC record, because the player has to find that NPC.
Consequences: two records swept in the run 12 commit.
Status: applied.

## DEC-0059. "Ya te di", and Mephala is always the Tejedora de Telarañas (2026-09-05)
Context: pass 6 run 13 (Mages Guild, Morag Tong). (1) The Morag Tong masters say "I have already given you this writ" in 32 twin lines; the writer put nine of them in the preterite, "Ya te di este escrito", and the verifier asked for a project decision rather than a split. (2) "Threads of the Webspinner" and Mephala's epithet were "Tejedora de Telarañas" in 63 prose lines and bare "Tejedora" in 57, inside the same topic files.
Decision: (1) "Ya + present perfect" is the peninsular pattern the variety pass targets; with "ya" the preterite is the Latin American form. Every "Ya te he dado" becomes "Ya te di" (9 in the batch, 24 swept). GUIDELINES' caution against rewriting the present perfect in bulk still stands for perfects without "ya". (2) The epithet is "Tejedora de Telarañas" everywhere, as the proper-noun table already said; bare "Tejedora" swept (55 lines).
Consequences: two replace.py sweeps in the run 13 commit.
Status: applied.

## DEC-0060. Journal sweeps: N de oro, noreste, consejero, Santa dorada (2026-09-05)
Context: pass 6 run 17 rewrote the 41 side-quest journal units of Morrowind (1242 accepted, 119 corrected, 34 disputed; the review is in `scratch/20260904-prose-disputes.md`). Four of its disputes were corpus splits.
Decision: (1) English "gold" as a sum is "N de oro" (corpus 289 to 111 against "N monedas de oro"); "draques" stays reserved for English "drake"; "septims" stays "septims". (2) "northeast" is "noreste", the Mexican tie-break (84 prose lines and the cell "Tel Vos, Torre del Noreste" swept; "nordeste" is gone). (3) Councilman of a Great House is "consejero" in prose and in the Faction rank label alike: prose already said "consejero" 38 times, only the two rank labels and 21 prose lines said "concejal"; glossary row added. (4) Golden Saint takes the feminine "Santa dorada" for named Aureals such as Staada; glossary variants added. (5) The cornerclub is "Las Flores de Oro", after its cell name.
Consequences: sweeps ride in the run 17 commit; `04_Faction.json` rank labels renamed; glossary rows Councilman and Golden Saint.
Status: applied.

## DEC-0061. FG_AlofsFarm: the missing index-15 journal entry (2026-09-05)
Context: the run 17 review found that the Spanish journal FG_AlofsFarm has four entries where the English has five. The Spanish record with id 53567799791415 sits at index 10 and carries the text of the English index-10 entry (id 33331678365682641); the English index-15 entry ("Alof was our source of information on this, and he's dead", the id 53567799791415 proper) is missing, so a player who finds Alof dead never gets that entry.
Decision: the id chain is restored to the English one. The index-10 record takes its true id 33331678365682641; a new record 53567799791415 at index 15 is inserted with a fresh translation and the prev/next links of the English; the index-30 record's prev_id follows. This is a structural fix, kept in its own commit so it is easy to audit.
Consequences: one file, `31_Dialogue/0413_FG_AlofsFarm.json`; `just typecheck` and `just build` confirm the chain.
Status: applied.

## DEC-0062. Greeting sweeps: "se ha alzado", "sentencia", the caravaners' "O si" (2026-09-05)
Context: pass 6 run 18 rewrote the 54 greeting units of Morrowind (1357 accepted, 98 corrected, 49 disputed; the review is in `scratch/20260904-prose-disputes.md`). Three of its decisions reach identical twins outside the batch.
Decision: (1) The Dagoth greeting "The Sixth House has risen" is "La Sexta Casa se ha alzado" (47 twins; "ha emergido" was a calque of the surface sense). (2) In the same twin set "the verdict is death" is "su sentencia es la muerte" (15 twins); a verdict that kills is a sentence in Spanish. (3) The caravaners' greetings list alternatives with a repeated English "Or"; that is content, so the Spanish repeats "O si", not "Y si" (3 occurrences in two records). (4) Three greetings drop an accidental topic link to keep fidelity: "oportunidades" (Vistha-Kai, "take your chances with me" is "arriesgarte conmigo"), and the feminine "esclava" and "patrona" where the speaker is a woman, applied with `--force` under entry DEC-0054.
Consequences: one sweep script in the run 18 commit; no glossary change.
Status: applied.

## DEC-0063. Topic sweeps: "Te expulsaron", "Ve a expiar tus culpas", "mujer sabia" casing (2026-09-05)
Context: pass 6 run 19 rewrote the first 50 generic-topic units of Morrowind (1394 accepted, 119 corrected, 40 disputed; the review is in `scratch/20260904-prose-disputes.md`). Two decisions reach identical twins outside the batch, one settles a casing question.
Decision: (1) The Imperial Legion expulsion line "You have been expelled, but you may be able to rejoin" is "Te expulsaron, pero quizá puedas volver a unirte a la Legión Imperial." (agentless passive stays impersonal, no gender mark; 16 twins). (2) The "make amends" instruction is "Ve a expiar tus culpas" wherever the English is the bare imperative "Make amends" (19 twins had "Consigue expiar tus culpas", which is not a Spanish collocation); the many variants that translate a different English shape ("until you make amends", "you must make amends") stay as they are. (3) "wise woman" follows the English's own case: lowercase where the English is lowercase ("the wise woman"), capitals where the English capitalizes the office; the proper-nouns table does not force capitals on the generic use. The corpus (91 lowercase, 41 capitalized) is swept in a later pass. (4) Two accidental links are dropped under entry DEC-0054: "contrato" (English "a contact", a mistranslation) and "anillo" ("the ring of truth" is "suena a verdad").
Consequences: one sweep script in the run 19 commit; three prose-ok rows for "worshipper" as a verb, a generic "common amulet" and "manor houses".
Status: applied; the wise-woman sweep is pending.

## DEC-0064. Topic ids that are Spanish words: "Vas" becomes "ruinas de Vas" (2026-09-05)
Context: the engine hyperlinks a topic id wherever it occurs whole-word, case-insensitively, in a line whose speaker has a response on that topic. Some translated ids are ordinary Spanish words. The Dwemer ruin "Vas" is answered by Percius Mercius and Ulyne Henim, so every generic "vas a" line either of them can speak linked to the ruin. English never has this problem, and a data-driven check is needed because Tamriel Rebuilt will add topics of its own.
Decision: (1) `just topic-collisions` (scripts/topic_collisions.py) reports these lines for every single-word topic id that hunspell accepts as a Spanish word; accepted rows go in `topic-collisions-ok.tsv`. It is a review list, not a zero-target lint: links to the topic's own concept (guardia, bendición, magia) are fine. (2) A common-word topic that names a place or item gets a qualified id: "Vas" is now "ruinas de Vas"; the cell keeps its name, the journal keeps the bare name, and the eight dialogue lines whose English names the ruin say "las ruinas de Vas" so they keep linking (the topic has no AddTopic script and is learned only through Percius's Órdenes line). (3) The other common-word topics are triaged in their own pass under this policy: proper names and items get a qualifier, verb or function-word topics take a noun form when the English allows, content words are accepted.
Consequences: `scripts/rename_topic.py` for the id, one prose script for the eight lines; `topic-collisions` drops from 56 Vas rows to 0.
Status: applied for Vas; the triage of the remaining topics is pending.

## DEC-0065. Forastero is the Outlander; stranger takes a palette; steward is administrador (2026-09-05)
Context: the run 18 review raised "stranger" and "steward"; the owner then reopened "Outlander", which the corpus rendered with the flat "extranjero" (a passport word) and which also lost the distinction the English keeps between outlander and stranger. Other Spanish translations were not consulted (there was no official Spanish Morrowind).
Decision: (1) "Outlander" is "forastero/forastera": a local's word for someone not from these parts, with the hint of suspicion the Dunmer put in it, and neutral across regions. The topic id is now "forastero" (file 3021_forastero.json). The word is RESERVED for Outlander: `reserved.tsv` lists it and `just lint` reports any Spanish field that uses a forastero form while its English does not say outlander. (2) "extranjero" is therefore free and is the word for "foreigner/foreign"; the topics "foreigners" and "Ashlanders hate foreigners" are now "extranjeros" and "Ashlanders odian a los extranjeros" (they had been built on forastero and would have swallowed the Outlander prose as accidental links). "outsider(s)" takes "de fuera" or "ajeno". (3) The vocative "stranger" is never "extraño" (a dubbing calque: the adjective sense dominates and nobody addresses a person that way) and never "forastero" (reserved). The writer chooses from a palette by speaker and setting: "viajero/a" as the default, "caminante" on roads and in the wilderness, "peregrino/a" around temples and shrines, "desconocido/a" for a wary speaker, "amigo/a" for a warm one, or no vocative when the sentence reads better without it; twins with identical English and filters get identical Spanish. The third-person noun ("a stranger came asking") keeps "un extraño" or "un desconocido". (4) "steward" as a guild or House office is "administrador/administradora", gender from the person named (several upstream lines had the wrong gender for Eydis Fire-Eye, Ranis Athrys, Edwinna Elbert and others); the East Empire Company rank "Steward" is "Administrador"; the household steward of a castle in the skill books stays "mayordomo" (prose-ok rows). "sobrecargo" is gone: to a Mexican reader it is a flight attendant or a ship's purser.
Consequences: 731 Outlander records, 138 stranger vocatives (viajero 79, desconocido 24, caminante 19, amigo 9, peregrino 6), 70 steward records, about 100 foreigner/outsider records, three topic renames; glossary rows Outlander and Steward; `reserved.tsv` and the reverse check in `scripts/glossary.py`; the brief for later runs cites this entry for stranger.
Status: applied.

## DEC-0066. Run 20 sweeps: Bretón, espectros del Corazón, "Modérate", the expulsion twins (2026-09-05)
Context: pass 6 run 20 rewrote generic-topic units 051-100 of Morrowind (1519 accepted, 137 corrected, 50 disputed; the review is in `scratch/20260904-prose-disputes.md`). Four decisions reach beyond the batch.
Decision: (1) The race topic "Breton" kept the English spelling, so prose had to misspell the demonym to link it. The id is now "Bretón", capitalized like its siblings "Nórdico" and "Orco", and the 13 prose mentions read "bretón" (links are case-insensitive). (2) "Heartwight", Dagoth Ur's brothers bound to the Heart, is "espectro del Corazón" (glossary row); "criatura sobrenatural" lost the undead sense. Three dialogue lines carry it; the two books that paraphrase it are prose-ok until the book pass. (3) "Tone down your act, settle your debts" is "Modérate un poco, salda tus deudas" (7 twins; "Cálmate" is calm down). (4) The "First make amends" twins of the Fighters Guild expulsion line read "Primero ve a expiar tus culpas", matching entry DEC-0063(2); "Habasi ha oído que rompiste nuestro acuerdo. Habasi no quiere hablar contigo ahora." for Habasi's line; "¿Sí? ¿Qué pasa?" for a curt "Yes? What is it?". (5) Housekeeping from the lint: "outland" joins "outlander" as a source of "forastero" in `reserved.tsv`; "brave and gallant" is "valiente y gallardo" (the glossary word; "galante" is courtly); "el Profetizado" joins the proper-nouns table beside "el Encarnado".
Consequences: `scripts/rename_topic.py` for Bretón, one sweep script, glossary row Heartwight, prose-ok rows for river basins, manor houses, the verb recall and the two heartwight books.
Status: applied.

## DEC-0067. Run 21 sweeps: asesinato vil, gremio de oficios, la señora daedra Azura (2026-09-05)
Context: pass 6 run 21 rewrote generic-topic units 101-150 of Morrowind (1489 accepted, 126 corrected, 42 disputed; the review is in `scratch/20260904-prose-disputes.md`). Two owner calls and two sweeps reach beyond the batch.
Decision: (1) "Foul Murder", the Ashlanders' name for the killing of Nerevar, is "asesinato vil" (glossary row; the corpus was split 28 "sucio asesinato" to 10 "asesinato vil", and "sucio" fronted a descriptive adjective). (2) "trade guild" is "gremio de oficios" (glossary row): the English glosses it as an organization of craftsmen and professionals, so the book's "gremio comercial" read the phrase as commerce and is aligned. (3) Azura takes the feminine "la señora daedra Azura" everywhere (glossary row 73 already had it; 6 twins outside the batch fixed). (4) Thirteen records drop a protected phrase under entry DEC-0054 with a speaker test added to the rule: a topic that no possible speaker of the line answers never links, so "necesidad" (Sul-Matuul only), "escrito" (Morag Tong only) and "tanto" (the Akaviri dagger) stop forcing stiff Spanish; and the seven "conjuration spells" records repair a vanilla copy-paste slip ("four classes of restoration spells" heading a list of conjuration classes) instead of reproducing it, which drops the accidental link to "hechizos de restauración".
Consequences: one sweep script in the run 21 commit; two glossary rows; "tanto" is a candidate for a qualified topic id under entry DEC-0064(3).
Status: applied.

## DEC-0068. Run 22 (mw-topic-151..175): Addhiranirr's refusal, Mephala's dark name, the "yield" topic (2026-09-05)

Decision: (1) Addhiranirr's "is not talking about this with you" is a present refusal, "Addhiranirr no habla de esto contigo" (9 records across 5 topics, the greeting included); the female referent takes "la distrae", not the leísmo "le distrae". (2) "in Mephala's dark name" attaches "dark" to the name: "en el oscuro nombre de Mephala" (5 twins); "return to us one by one" stays "vuelven a nosotros uno por uno" (5 twins; "a nuestras manos" invented content). (3) Casing rules already settled are restated for writers new to the project: demonyms lower case in prose (ashlanders, dwemer, DEC-0030), faction and House names upper case (cruzados Redoran, altos Telvanni), item names in sentence case even when a topic id capitalizes them (links are case-insensitive), the epithet "Demonio Dagoth Ur" as in proper-nouns.tsv. (4) "both illegal and utterly evil" is a plain "y" (no "no solo... sino"); "when he brought Tsiya these things" takes the subjunctive "cuando le trajera" because Ernil died before delivering; the malformed "if he got lost interest, or got eaten" is repaired as three outcomes under the slip-repair rule of entry DEC-0067. (5) "Rolf the Uber" is "Rolf el Uber": an opaque coinage paired with the untranslated "Im-Leet"; "el Súper" would strand half the joke. (6) "You have been expelled from the Temple" keeps the impersonal "Te han expulsado del Temple" shared by 15 records; a rewrite naming the Temple as agent invents one. (7) "let us show this witch the way to her grave" is "enseñémosle juntos a esta bruja el camino a su tumba" (twin of run 21 realigned). (8) Bolvyn Venim's duel line drops the accidental link to the topic "ceder" (English "yield", answered by Venim alone, never in a Tel Branora filter: speaker test of entry DEC-0067); "ceder" joins "tanto" as a candidate for a noun-form id under entry DEC-0064(3). (9) Process: this run's writer was the Codex CLI with the Opus verifier unchanged, as an experiment to save Claude tokens. Codex needed correcting three times as often as the Opus writer (23% vs 8%), mostly explicitation (naming withheld referents, adding causal links, flattening hedges) and trimmed carriers ("So", "aquí", modals); the owner retired the Codex path the same day. The verified lines stand: every item passed the same Opus verification and dispute review as runs 1-21.
Consequences: 27 chunks, 760 items (555 accepted, 177 corrected, 28 disputed); one forced apply (mw-topic-175.000); three sweeps (Addhiranirr x9, la distrae x1, bruja x1); spell-allow rows Uber, sudoriental, extático and six regular enclitics; five prose-ok rows (River x3 geography, Crate figure, master verb). Codex tooling removed in the following commit.

## DEC-0069. Run 23a (mw-topic-176..200): "Start small", "Talk around", the rats, "el Gremio" (2026-09-05)

Decision: (1) "Start small" is "Empieza con poco" (7 twins): "empieza por poco" collides with the fixed phrase "por poco" (almost). (2) "Talk around" in the Thieves Guild advice is "Habla por ahí;" (7 twins): the collective "la gente" cannot take plural clitics, and the topic word "Habla" keeps its link. (3) "retrace the holy steps of the saints" follows the pilgrim book's "volver sobre los pasos de los Santos" (4 twins); "recorrer" does not collocate with "gestas". (4) The Hlaalu rumor "would much rather have the Caldera charter" is "preferiríamos tener la cédula de Caldera" (batch item plus the two "últimos rumores" twins in Morrowind and Tribunal); "tendría que tener" is "should have". (5) Creature names in prose follow the creature records: glossary rows Waste Rat "rata de los yermos", Rust Rat "rata de herrumbre", Nix-Hound "sabueso de la nada", with their plurals as variants. The predator line's vanilla slip ("the cave rat and the rust rat" as relatives of the cave rat) is repaired in the waste-rat twin under entry DEC-0067, and left as the English has it in the twin that says "the rat". (6) "el Gremio" standing for the named guild keeps its capital, "los miembros del Gremio" included; lower case is for a guild in general. (7) "well-spoken" is "bien hablado" ("de buen hablar" is not current); "join a guild" is "unirte a un gremio" ("entrar en" is peninsular). (8) Boderi Farano's line drops the accidental link to "quería saber" (a topic she alone answers, under a journal filter the apothecary lines never share: speaker test of entry DEC-0067). (9) Open: the Great House rank "Retainer" is "Simpatizante" upstream, which means sympathizer. The reviewer recommends "Servidor" for the faction record and the ~24 prose mentions in one commit; the two prose lines of this run keep "simpatizante" so rank and prose do not split mid-pass. Owner call, listed in STATUS.md.
Consequences: 27 chunks, 832 items (750 accepted, 60 corrected, 22 disputed); one forced apply (mw-topic-179.000); one sweep (2 records); three glossary rows; two prose-ok rows (Associate as colleague, Hide as verb); nine spell-allow rows.

## DEC-0070. Run 23b (mw-topic-201..225): the sanguine items, "dioses-reyes", Mephala's blessing (2026-09-05)

Decision: (1) The Tribunal are "dioses-reyes" (glossary row God-King, variants for case and number): the English puts god first, so "reyes-dioses" inverts the compound; 13 out-of-batch records in the Vivec, Templo, Almalexia and Sotha Sil topics swept. (2) "Mephala's skill" is "la destreza de Mephala", and the Threads reward line reads "Mephala te bendecirá con su destreza" (corpus 17 to 1 for destreza over habilidad; the sanguine-topic twins swept). (3) The Threads of the Webspinner lines keep "vuelven a nosotros uno por uno" (entry DEC-0068) and "¿Devolverás este Hilo?", the reading shared by all copies; the writer's "¿Vas a devolver...?" also injected "Vas", a topic id (entry DEC-0064). "Shall it be returned to Mephala's dark hands?" keeps the deontic without "haber de" (a pass 5 usage): "¿Hay que devolverlo a las manos negras de Mephala?" (4) Sanguine item lines name the item the English names, in sentence case, with the protected topic phrase intact; five records where the writer pasted a sibling item's name were restored by the verifier. (5) "head of House X" is "líder de la Casa X" everywhere (3 twins aligned with Venim, Gothren and Dagoth Ur); "led the Dunmer out of the Summerset Isles" keeps the place-to-place movement: "sacó a los dunmer de la Isla Summerset, su decadente tierra natal, y los llevó a la tierra prometida de Morrowind" (4 twins). (6) Golden Saints are "hembras" where the English says "females" (creature records, clinical noun; 2 twins); "guar fetcher" stays "pastor de guars" (fetcher is an expletive, not a term; "entrometido de guars" is not Spanish). (7) "wise women" follows the English's lower case (entry DEC-0063); "Fuera de mi vista" for "Get out of my sight"; "alguien nuevo en escena" for "a new face". (8) Two Pauper lines drop the accidental link to "necesidad" under the speaker test of entry DEC-0067 (Sul-Matuul alone answers it).
Consequences: 32 chunks, 884 items (806 accepted, 62 corrected, 16 disputed); one forced apply (mw-topic-208.000); one sweep (dioses-reyes, 13 records; every copy of the Mephala line was in the batch); one glossary row; the Thieves Guild line aligned to "gremio de oficios" (entry DEC-0067); prose-ok rows for three books that say "reyes-dioses" until the book pass and for "puzzle out" as a verb; eight spell-allow rows.

## DEC-0071. The Great House rank ladder: Servidor, Juramentado, Letrado, Archimagíster (2026-09-06)

Context: the open call from entry DEC-0069 ("Retainer" was "Simpatizante", sympathizer) widened into a look at the whole ladder shared by Hlaalu, Redoran and Telvanni. The owner weighed each rank against the flavor of the English.
Decision: (1) Hireling stays "Secuaz" (rejected: Jornalero, a field hand; Asalariado, flat). (2) Retainer is "Servidor" (rejected: Paniaguado, the exact historical word but a crony in modern ears; Allegado; Protegido). (3) Oathman is "Juramentado", one word for the sworn member (rejected: the calque "Hombre de juramento", gendered and six syllables on a badge). (4) Lawman is "Letrado": the rank is a member versed in House law, not an enforcer, and letrado is the Castilian term for a lord's law-learned counselors (rejected: "Hombre de ley", which means an honest man; "Hombre de leyes", a lawyer's shingle; Alguacil, an enforcer; Legista). (5) Mouth stays "Vocal", a voting member of a board (rejected: Portavoz). (6) The Telvanni Archmagister is "Archimagíster", formed like archimago; it had collided with Redoran's Archmaster "Maestro supremo", which stays, as does the Mages Guild Archmagister "maestro supremo" of the histories (entry DEC-0052). Topic ids "maestro supremo" and "maestro supremo Gothren" renamed through scripts/rename_topic.py; the HT_Archmagister journal name reads "Archimagíster Gothren" in all four plugin trees. (7) The rank greetings and mentions that rendered these ranks with other words are aligned: "Empleado de la Casa X" and "un empleado Hlaalu" to Servidor, "Hombre de Palabra de la Casa X" to Juramentado, "Ley de la Casa X" to Letrado. (8) Where the English says kin, not retainer, the guidebooks say "parientes"; "simpatizante" survives only where the English says sympathizer (Dagoth Ur's plans, Barenziah's cronies); the Direnni retainer in Talmarog's researches and Nerevar's rephrased aside are prose-ok, not ranks.
Consequences: the three faction records; 119 prose occurrences across 32 files plus 37 rank greetings (logs in tmp/rank-applied.tsv and tmp/rank-greetings.tsv, untracked); one script Choice literal; glossary rows Retainer, Oathman, Lawman and a rewritten Archmagister row; two prose-ok rows; spell-allow Archimagíster.
Status: applied.

## DEC-0072. The rank ladders reimagined, and the upstream text loses its authority (2026-09-06)

Context: the Retainer call of entry DEC-0071 led the owner to review every faction's rank ladder against the English. The upstream Spanish was one person's forum work; the owner ruled that the project is not anchored to it and that any term may be replaced by a better ideal (GUIDELINES.md opening, rewritten in this commit). Ranks are the first sweep under that rule.
Decision: (1) Cross-cutting: "Master X" is "X maestro" on the pattern of llave maestra (Mago maestro, Ladrón maestro, Asesino maestro); Spymaster is "Maestro de espías", Grand Spymaster "Gran maestro de espías"; "archi-" where Spanish has the word (Archimago, Archimagíster) and "supremo" where it does not (Maestro supremo stays for the Redoran Archmaster, and for nothing else: the six Mages Guild histories now say archimagíster for Galerion's title); "Operative" is "Operativo" (Operario is a factory hand); "Associate" is "Asociado" in all three guilds; "Clerk" is "Escribiente" (Escribano is a notary); no English word survives on a badge (the vampire Lord is Señor); English ranks that differ take different Spanish (Rastreador for the Blades' Finder against the Census Inspector, Custodio for the Knights' Keeper against the Fighters' Guardian, Guía for the Ashlander Guide against the House Councilman, Artífice for the Telvanni Spellwright against the Mages Guild Magician "Hechicero" and the Sorcerer class). (2) Per faction: Thieves Guild Mocoso (Wet Ear: "wet behind the ears", the calque "Oreja mojada" meant nothing), Salteador (Footpad, the dictionary sense; Bandolero stepped on Bandit), Encapuchado (Blackcap; Compinche is a crony); Camonna Tong Malandro (Thug; Gamberro is Spain slang), Quitavidas (Lifetaker, a coinage formed like quitamanchas; Asesino collided with Assassin), Enterrador (Chiller; Verdugo is the Brotherhood's Executioner), El Viejo, Cacique (Strongman, the Mexican word); Morag Tong Conocedor (Knower, keeping the Thinker/Knower oddity) and Maestro excelso (Exalted Master; "exaltado" is hot-headed); Temple Augur (Diviner; Adivino is a fair-ground fortune-teller); Imperial Cult Teúrgo (Theurgist; Taumaturgo is a thaumaturge); Knights Doncel (Gallant, the medieval word for the unknighted noble) and Custodio; Legion Caballero andante and Caballero novel (the Spanish terms for knight-errant and the newly dubbed knight; "licenciado" is a graduate), and the order names capitalized (Guirnalda, Dragón Imperial); Ashlanders Amigo del clan and Miembro del clan (the project says clan for clan and tribu for tribe, and the English distinguishes them in one line), Amigo del hogar (Hearthfriend), Vidente (Farseer; a visionario is an idealist; Haema Farseer is "Haema la Vidente"); vampire clans Acechador (Stalker; Cazador is a hunter) and Consanguíneo (Bloodkin); East Empire Company Gestor (Fixer, the Mexican word) and Delegado (Deputy). (3) Kept on purpose: Secuaz, Vocal (entry DEC-0071), Esclavo for the Morag Tong thrall (Siervo would be better but belongs to the vampires' Servant; the owner declined the swap), Segador for Reaver, Clérigo for Curate, Patrón, Sicario, Fámulo. (4) Repairs the sweep forced: the Telvanni Wizard greetings said "Hechicero de la Casa Telvanni" and now say "Mago" (the English is Wizard); "El Acosador de Berwen" is "El acechador de Berwen" (the corprus stalker); the CO_13 line said Comisionado where the English says Factor; Addhiranirr as an "operative" in lower case is "agente", never the rank. Bolvyn Venim called "Archmagister" in one English line stays "maestro supremo": the English slipped, he is the Redoran Archmaster.
Consequences: 44 rank names in the three faction files; 200 prose records in 95 files (224 occurrences, log in tmp/rank2-applied.tsv, untracked); four topic ids renamed through scripts/rename_topic.py ("archimago", "ladrón maestro", "amigo del clan", "ascendido a Operativo"); 33 glossary rows added and 5 rewritten, with no Guide or Lord row because both words are almost always the common noun; 10 prose-ok rows; 6 spell-allow rows; GUIDELINES.md opening paragraph.
Status: applied.

## DEC-0073. Run 24 (mw-topic-226..255): carterismo, "distrito de Vvardenfell", Grey, the ash vampires (2026-09-06)

Decision: (1) "pickpocketing" is "el carterismo" and "pickpocket" is "carterista" (glossary row; the corpus already said carterista in the Thief class, the Sneak skill and two Thieves Guild lines, and "robar bolsillos" was a calque; five records aligned, one outside the batch). (2) An administrative district is "el distrito de X" in lower case: the head noun is generic and the name sits in the "de" complement (entry DEC-0046); 71 mid-sentence occurrences swept, sentence-initial ones and the topic label "Distrito de Vvardenfell" keep their capital (links are case-insensitive), the two cell names that contain Distrito are untouched. One upstream "Vvardenfel" typo repaired in the sweep. (3) When an English line names an NPC by editor id and the Npc record shows a different name, the Spanish uses the name the player sees: the bandit "Herd" is "Grey" (rumor twins in Morrowind and Tribunal). (4) The topic id "vampiro de ceniza" is singular while the English prose is always plural ("ash vampires" contains the English id "ash vampire"; "vampiros de ceniza" does not contain the Spanish one). Holding position for this run: the plural is carried by the determiner, "los vampiro de ceniza", never respelled and never padded with "los llamados". The rename to a plural id is an owner call (STATUS.md): 12 plural against 50 singular mentions, a dozen of them the invariable form. (5) Line calls: "Worshipper" is "devoto" (glossary), not "fiel"; "often" is "suele", not "casi siempre"; "Work hard" is effort, "esfuérzate", not "haz bien tu trabajo"; "the Mage's Oath" is "el Juramento del mago" (rite capital, office lower, matching the record's own Choice button); an opening "Oh," is dropped (brief rule 8); "¡Qué decepción, %PCName!" takes its marks (twin swept). (6) "You are now a member" keeps "Ahora eres miembro" against the sibling "You are already a member" = "Ya eres miembro" (three join lines restored by the verifier); the epithet "Demonio Dagoth Ur" keeps its capital (entry DEC-0003); "Legión Imperial" is a proper noun; "levantar el campamento" means to break camp, so "build our camps" is "montamos nuestros campamentos"; "se torció" and "en horizontal" are peninsular and were replaced.
Consequences: 33 chunks, 897 items (821 accepted, 61 corrected, 15 disputed); four dispute sweeps (carterismo, the exclamation twin, the Grey rumor, a Lord's Mail colon); the district sweep (71 occurrences, 13 files); one glossary row; one prose-ok row (the restoration skill book paraphrases the pickpocket until the book pass); six spell-allow rows (carterismo, S'wit, bocón, castigarlas, paquetitos, problemita).
Status: applied.

## DEC-0074. Run 25 (mw-persuasion-01..16): the persuasion barks (2026-09-06)

Decision: (1) "Get lost" from a blunt speaker is "Lárgate." (brief, Register); the two Hello twins that still said "Piérdete." are aligned so one English bark reads one way. (2) "When we're better friends, ask again" is the plain "Cuando seamos más amigos, vuelve a preguntar." for a generic NPC; "haya más amistad entre nosotros" is bookish, and "mejores amigos" would read as best friends. (3) "I hear you" after a successful bribe stays "Te escucho, %PCName.": the money buys attention, which is what the line says; "Entiendo" is the flatter reading. (4) Verifier rulings restated: the flirtation-rejection line at the top of the ladder is "¡Cómo! Y yo que creía que nos íbamos acercando." (romantic approach, not friendship); "how artlessly self-serving" is "qué poco disimulan tu interés", not the qué + -mente + adjective calque; every exclamative clause takes its opening mark ("¡Qué lástima!", "¡qué detalle!"); a line filtered on class alone is spoken by women too, so it takes no masculine adjective ("no sé si deba hablar de eso"); "Just take it easy" from an NPC backing down is "Cálmate"; "acechador corprus" is lower case (glossary).
Consequences: 16 chunks, 459 items (445 accepted, 11 corrected, 3 disputed); one sweep (2 records); no glossary, prose-ok or spell-allow rows. With this run the Morrowind generic topics, greetings and persuasion block is complete and its ROADMAP item is ticked.
Status: applied.

## DEC-0075. Run 26 (tr-quest-01..24): buenos daedra, chupascribs, the armor price twins (2026-09-06)

Decision: (1) "the three Good Daedra" is "los tres buenos daedra", lower case and adjective first: only that order carries the live topic id "buenos daedra" (one Tribunal twin swept). (2) "scrib-sucking" is the solid compound "chupascribs", on the chupasangre pattern (four records; spell-allow row). (3) "OUT! Now!" is "¡FUERA! ¡Ahora!": the capitals go on the word that means out (two Hello twins swept). (4) The armor-smith families of Bols Indalen: "armor requirements and prices" is "requisitos y precios de las armaduras" in both the ebony and the adamantium lines (16 adamantium records aligned to the ebony wording); "raw ebony" is "el mineral de ébano" because "ébano en bruto" is itself a topic id and swallows the link to "ébano" (rule: a topic id that is a prefix of a longer id loses its link inside it; the batch checker's failure is the signal). A second split in the same families ("forjar una armadura sin el material necesario" against "hacer una armadura sin los materiales necesarios") is noted for the next Tribunal run. (5) A topic id fixes the term over the better dictionary word: the MS_BadPets pets stay "scribs y ratas entrenadas", not "amaestradas". (6) An insult aimed at the player takes no gender when a neutral rendering is free ("Mientes... robas"); the barbarian's verbless "Dilborn back!" stays verbless ("¡Dilborn de vuelta!"); "Oh, no" is dismay, "¡Ay, no!"; "that lizard worm" is the binominal "Ese gusano de lagarto"; "often" is "a menudo", the word every dialect knows, over the Mexican tie-break "seguido". (7) Verifier rulings restated: "Healer" is "sanador" (class record); the Mournhold district is "Patio del Templo" with its capital (cell name); the Wood Elf slur is "elfitos del bosque", never "enanos" (dwemer); "I won't forget you" as a threat is "No me voy a olvidar de ti"; the possessive calque "arruinando mis asuntos" takes the dative "arruinándome los asuntos"; the "asistir" topic word stays in the Warlords greeting because it advances the quest.
Consequences: 24 chunks, 690 items (624 accepted, 47 corrected, 19 disputed); three sweeps (3 records); five spell-allow rows (chupascribs, elfitos, Pobrecita, rarísimos, Desactívamelos) and one spell-nofix row for a drunk stutter; no glossary or prose-ok rows. Owner calls declined as recommended by the reviewer: both "ébano" and "ébano en bruto" stay as ids, "entrenadas" stays.
Status: applied.

## DEC-0076. Run 27 (tr-quest-25..48): autómatas, desprenderse, la señora Barenziah (2026-09-06)

Decision: (1) A Dwemer or Sotha Sil "construct" is "autómata" (glossary row): "construcción" reads as a building and "constructo" is RPG jargon; the phrase keeps the topic id "los dwemer" whole ("autómatas de los dwemer") where the link is live; one Bamz-Amschend journal twin swept. (2) "to part with" a valued object is "desprenderse de", never "deshacerse de" (the museum lines; one Symmachus dagger twin swept). (3) "Lady Barenziah" is "la señora Barenziah", as "la señora Almalexia" in the same chain and the direction of entry DEC-0065; entry DEC-0046's licence for "Lady" is not used for her. (4) Prices are bare digits ("10000 de oro"): the brief converts an English thousands comma and there is none. (5) The speaker test of entry DEC-0067(4) covers a dropped link, not only an accidental one: Barenziah's line loses the "brandy" link either way (Ra'Tesh alone answers the topic), so the drink takes the alchemy record's name "brandy cyrodílico" and unit 40 was force-applied; unit 45 was force-applied for the upstream mistranslation "tormenta de arena" ("ashstorm", now "tormenta de ceniza"), which had linked the deleted topic "Arena" by accident. (6) "vague falsehoods" is "falsedades vagas" in all four Common Tongue records; "improper" from a formal speaker is "No es correcto"; "seen the world" is "he visto mundo"; the ghost's "Bad place, that" keeps its article-less dislocation "Mal lugar, ese."; "depths" is "profundidades", not "honduras", which reads as the country. (7) Verifier rulings restated: "not the brightest star" is "No es ninguna lumbrera"; "entrar a" (not "en") a guard or a sewer, Mexican tie-break; "report back to me" is "ven a informarme" ("vuelve a informarme" means inform me again); lines with no speaker sex take no gendered adjective; "Ice Blade of the Monarch" is the glossary's "Espada de hielo del monarca" even when the protected topic word "sable" must also appear; "a mano limpia" for unarmed, not "a manos limpias".
Consequences: 24 chunks, 583 items (539 accepted, 29 corrected, 15 disputed); two forced applies (tr-quest-40.000, tr-quest-45.000); three sweeps (3 records, the third a Morrowind Mages Guild line found by the new glossary row); one glossary row keyed "Dwemer construct" because the checker matches "construct" inside the verb; three spell-allow rows (faltarte, queridísimo, rumora).
Status: applied.

## DEC-0077. Run 28 (tr-topic-01..24): museum families, Denegor's bark, el Mecánico (2026-09-07)

Decision: (1) Torasa Aram catching the thief is one Spanish line in all twenty records: "¿Qué? ¿Cómo es que tienes esto? ¡Eso formaba parte de la colección del museo! ¡GUARDIAS!" ("formar parte de" is the collocation a collection takes; "eso" points at the object in the player's hands). (2) The museum donation thanks is "Sí, gracias por permitirnos agregarlo a nuestra colección.", the clitic agreeing with the artifact's Spanish name; the inherited "dejar que lo agreguemos" carried no authority and six of the seven swept twins had a gender slip. (3) Denegor's bark is "Sí, sí, claro. Ya te oí la p-p-primera vez." in all twenty-four records: the brief's filler rule (drop a sentence-initial "Oh,") beats the twins rule when the twins are untouched upstream, because the twins rule is about matching a twin that has been through the pass. (4) Bols Indalen's made-to-order armor has one delivery sentence and one "isn't ready yet" sentence across all twenty-seven records: "hecho a mano por este servidor", "Seguro que quedará a tu gusto" (the item as subject, so no adjective genders the player), "y vuelve si quieres hacer otro encargo" (keeps the protected "encargo" occurrence), "Tu X todavía no está listo/lista"; this closes the split noted in entry DEC-0075(4). (5) "the Tinkerer" is "el Mecánico" (glossary and proper-nouns rows): "el Constructor" is the Builder's word in four Temple shrine literals, and "Rey Mecánico" is already Sotha Sil's epithet, so the short form names the same god. (6) The speaker test (entries DEC-0067(4), DEC-0076(5)) is now the routine tool for a disputed link: "Encargo" is answered only by Sharn gra-Muzgob and "sable" only by Garothmuk gro-Muzgub, both Vvardenfell NPCs, so neither link fires for Bols Indalen, Torasa Aram or Gaenor; five records forced. (7) A vocative that genders the player is replaced when a neutral one is free: a priestess's "my child" is "criatura", not "hijo mío"; extends entries DEC-0074 and DEC-0075(6) from adjectives and epithets to vocatives. (8) "to part with" stays "desprenderse de" (entry DEC-0076(2)) against a run-27 Chrysamere record that said "venderla", swept; museum prices stay bare digits (entry DEC-0076(4)), one "10.000" regression repaired. (9) The oracle's "twilight wings" phrase is "alas de penumbra" wherever the sage quotes it (one Morrowind greeting swept; the Bloodmoon copy waits for its own run). (10) The elliptical "el Museo" stays lower case for now: the corpus short form is lower case about five to one and "la colección del museo" is lower case in the English too; capitalizing it corpus-wide is an open owner call in STATUS.md.
Consequences: 24 chunks, 749 items (677 accepted, 48 corrected, 24 disputed: 10 writer, 4 verifier, 10 third, most of the third rulings run-level unifications of the four families above); three forced applies (tr-topic-07.000, -19.000, -20.000) for the dead "Encargo" and "sable" links; six sweeps touching 28 records; one glossary row (Tinkerer) and one proper-nouns row (Mecánico); four spell-allow rows (durísimo, malísimos, reforjada, untártelo).
Status: applied.

## DEC-0078. Run 29 (tr-topic-25..48): dead topics, mistranslation-born links, "Ese soy yo" (2026-09-08)

Decision: (1) A topic whose Dialogue record is DELETED ("saber", "Nords") carries no link: the protect check's failure on it is noise, so brief rule 9's "avísame" for "let me know" and the demonym "nórdicos" apply with nothing on the other side. This is the limit case of the speaker test (entries DEC-0067(4), DEC-0076(5), DEC-0077(6)): no speaker answers a topic that does not exist. Eight records forced, one swept. (2) A protected phrase that entered the Spanish only through an upstream mistranslation does not outrank the English, even when the topic is live and the speaker answers it, because keeping it costs invented content: "eres el Elegido" in Galms Seles' shell game ("That's not the one"), "trabajos" in Fons Beren's line, "extranjeros" for "outlanders" in the Balmora rumor, which now says "forasteros" and so links the right topic "forastero" instead. Three forced. (3) Galms Seles' shell game is one family: "Let me know if you want to..." is "Avísame si quieres..." in all six records. (4) "That's me." is "Ese soy yo." or "Esa soy yo.", gender from the speaker, in all nine records; five swept. (5) The elliptical "el museo" stays lower case, closing entry DEC-0077(10): "Museo de los Artefactos" keeps its capitals as the full name and a cell name; three run records harmonized, one against a correction that had restored the capital. (6) "algún que otro" is peninsular; the neutral form is "uno que otro" (variety-lexicon row; 16 inherited occurrences swept, the Barenziah book in variety-keep left alone). (7) "the Dwemer table set" is tableware, "vajilla de los dwemer" (glossary row), not "juego de mesa". (8) The museum-GUARDS deictics of entry DEC-0077(1) hold in the present-tense sibling too ("¡Eso forma parte...!"). (9) "Pandilla del dardo negro" stays lower case, the run-24 district shape. (10) Verifier rulings restated: Helseth's "our mother" recovered from the English as "nuestra madre"; "Fair enough" accepting a refusal is "Está bien"; "for a while" of mourning is "por un buen tiempo", not "un buen rato"; "a city of two minds" is "una ciudad dividida en dos"; a shopkeeper's uno/una for the animal on sale carries the choice filter and stays; Holmar's "hits the ssssspot" is "eso sí que sssssienta bien".
Consequences: 24 chunks, 757 items (687 accepted, 47 corrected, 23 disputed: 3 writer, 17 verifier, 3 third); four forced applies (tr-topic-26, -30, -37, -45) for eleven dead or mistranslation-born links; three sweeps (7 records) plus the variety sweep (16 records); one glossary row, one variety-lexicon row, three prose-ok rows ("diamond pattern" is "estampado de rombos" twice; "an old man" about the dead king), eight spell-allow rows. Open owner call in STATUS.md: whether scripts/protect.py should skip DELETED topics (recommended yes).
Status: applied.

## DEC-0081. Reconcile the exposed Bloodmoon journal-title copies (2026-09-08)

Context: provenance-aware alignment exposed nine term findings in eight live
Bloodmoon journal titles that previously disappeared behind other plugin
copies. The owner approved the established Spanish terms after reviewing
the English, old wording and recommended forms.
Decision: apply pantanera, Medallón de Hlervu, acechador, portal, ladrón
maestro, bastón and bastón de Magnus to these titles. Each Bloodmoon title
now agrees with its live Tribunal counterpart, following entry DEC-0011.
"Gateway Ghost" is "El fantasma del portal", not a ghostly entrance.
The two Marshmerrow titles share "Culto Imperial: Recogiendo pantanera".
Consequences: one text field in each of IC1_marshmerrow,
IC1_marshmerrow_not, TG_SS_Generosity1, FG_CorprusStalker, town_Sadrith,
FG_BigBosses, TG_EbonyStaff and MG_StaffMagnus is corrected. The corresponding
old Correccion Quests records are DELETED and remain untouched. No record,
topic or cell identifiers change. This applies the existing term definitions;
it does not change matching rules or add exceptions.
Status: applied.

## DEC-0082. Gather full context before title and sense decisions (2026-09-08)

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

## DEC-0083. Run 30: Tribunal greetings and journals, Trueflame (2026-09-08)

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
(3) The owner-approved Gaenor title is "El afortunado" (entry DEC-0082).
(4) False links introduced by mistranslation yield to the English under
entry DEC-0078(2): "report to" the plaza is "presentarse", date outcomes do not
invent "trabajo", and "reported as a crime" does not invent a written
"informe". Five records across three chunks need these reviewed overrides.
(5) Almalexia's praise and Gaenor's sarcastic affection are recast without
male player agreement; Fons Beren's greeting drops the male vocative.
(6) "Entrar a" follows entry DEC-0076(7) in both Holmar outcomes. "Arena robot"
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

## DEC-0084. Run 30 preflight and validation follow-ups (2026-09-08)

(translation part) Accept 21811258015411882 dropping "diamante" for the
fabric's "estampado de rombos", and 168302404413426767 replacing "juego de
mesa ... enano" with "vajilla dwemer", consistent with Detritus's dialogue and
entry DEC-0078. Add one exact Diamond forward exception for the fabric-pattern
journal entry; do not weaken the gemstone rule elsewhere. Normalize "Insulté"
in 1624416215278124343 to composed Unicode so the Windows-1252 ESP encoder can
write it. The tooling half of this entry is in TOOLING.md.
Status: applied.

## DEC-0086. Run 31: Louis Beauchamp context and narrow application exceptions (2026-09-08)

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

## DEC-0090. Ristaag dialogue context and name references (2026-09-08)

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

## DEC-0091. Ristaag completion, hunt language and invitation twins (2026-09-08)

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

## DEC-0093. Ulfgar's quest context and cured-werewolf dialogue (2026-09-08)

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

## DEC-0095. Carius disappearance dialogue in full quest context (2026-09-08)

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

## DEC-0097. Ristaag preparations and the cursed captain (2026-09-08)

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

## DEC-0099. Aesliip and the test of strength (2026-09-08)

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

## DEC-0103. Aesliip's account and strength-test completion (2026-09-08)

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

## DEC-0104. Athellor's research, hiring and ancestry links (2026-09-08)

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

## DEC-0105. Castle Karstaag investigation and prophecy branches (2026-09-08)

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

## DEC-0107. Castle Karstaag loyalty, takeover and red moon (2026-09-08)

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

## DEC-0108. Castle Karstaag siege and dead horkers (2026-09-08)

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

## DEC-0109. Brynjolfr's custom armor orders and shared refusals (2026-09-08)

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

## DEC-0117. Snow-bear custom armor orders and exact snow-topic exception (2026-09-08)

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

## DEC-0122. Confirm cell-based topic identity without approving its prose (2026-09-08)

(translation part) Full-topic review confirms the topic correspondences
Glaciar de Mortrag/Mortrag Glacier, Imperial @ley#/Imperial law (Bloodmoon
Skaal response only), lago Fjalding/Lake Fjalding, hombres lobo/werewolves,
alcohol/booze, nieve/snow and lobos/wolves, plus peregrinaje/pilgrimage. This
approves correspondence only, not the prose. Two prose defects stay queued with
their quest reviews: the glacier line ES222958101825330773 turns reported
collapse news into direct hearing (BM_WildHunt, bm-quest-37..39), and the
alcohol line ES23081155911142610798 reverses the no-more-alcohol negation
(BM_Morale, bm-quest-21..24). ES3002219667257447001 loses the alcoholic sense
of "spirits"; carry that audit into the same BM_Morale review. One `_note`
records the upstream grief/greef typo. No owner taste decision is needed.
The tooling half of this entry is in TOOLING.md.

## DEC-0124. Bind contextual topic choices to their complete source evidence (2026-09-09)

(translation part) Run 44's 17 snow mentions are armor/pelt species references
and incidental word matches, not a lost topic link: "oso de las nieves" stands,
the singular "nieve" does not match it, and no weather clause or prose edit is
justified. The exact menu exception remains valid. The tooling half of this
entry is in TOOLING.md.

## DEC-0125. Ingmar's rite and Thirsk's restored dialogue (2026-09-09)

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

## DEC-0126. Thirsk's hunting orders and species wording (2026-09-09)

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

## DEC-0127. Mirisa's disappearance and the Thirsk witnesses (2026-09-09)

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

## DEC-0128. Run 48 (bm-quest-18..41): red de contrabando, líder de Thirsk, Templo del Culto Imperial (2026-09-09)

Decision: (1) A "smuggling ring" is "una red de contrabando": the upstream "anillo de contrabando" was a mistranslation whose only effect was an accidental link to Fargoth's ring topic (entry DEC-0078(2) plus the speaker test); fifteen records forced across bm-quest-28 and -30. (2) The Thirsk "chieftain" is "el líder" (term row): "cabecilla" is pejorative and belongs to bandit ringleaders, and "jefe" fails in the vocatives ("mi líder", "gran líder"); extends the wording of entries DEC-0125 and DEC-0126. Two records swept now, the fourteen untouched upstream ones surface through lint in their queued Thirsk units; the Snow Prince book's "chieftain Ingjaldr" is a war-chief outside this scope. (3) Dialogue naming the Fort Frostmoth "Imperial Cult Shrine" uses the cell label "Templo del Culto Imperial" (term row), not "Altar del Culto Imperial", which is the Activator "Imperial cult altar" (second term row, lower case); entry DEC-0108's rule applied to a second Bloodmoon cell. Fifteen records in the run, nine swept. Whether the cell itself should say "Santuario" for "Shrine" is an open owner call in STATUS.md. (4) "atone" in the Skaal loyalty quest is "compensar" (term row), the verb of the live topic id "mucho que compensar" (entry DEC-0075(5)); one journal swept. (5) "Templo" is a live topic id for the Tribunal Temple and is not introduced into Imperial Cult prose except when naming that cell; "servicios del santuario" stays the corpus phrase for shrine services. (6) The speaker test now covers a topic whose every info carries a speaker id, faction or cell the line's own speaker cannot satisfy: seven Vvardenfell and Mournhold topics were cleared this way for Solstheim speakers ("anillo", "trabajo", "trabajos", "esta materia", "asistir", "ocupado", "otros problemas"). (7) Verifier rulings restated: "Iba rumbo a Thirsk", not "camino de"; "en el Fuerte Frostmoth" for "at"; "spirits of the gods" in a drunk's line is "licores", not "espíritus"; "pero igual te hablo" (Rioplatense "igual", Mexican "te hablo" = phone) is "pero de todos modos hablo contigo"; "cursed with" is "padecer la maldición de"; "Something very cloudy" is "borroso", not "turbio"; "no longer shadows your soul" is "ya no ensombrece tu alma"; a hedged "kind of spiteful" stays hedged; an agentless "has been brought to justice" stays agentless ("ya está ante la justicia"). (8) Engar's judge line is "¿qué quieres de mí?" in both twins.
Consequences: 24 chunks, 669 items (593 accepted, 54 corrected, 22 disputed: 14 writer, 5 verifier, 3 third; thirteen of the writer rulings were dead-link records where only the drop was disputed); two forced applies (bm-quest-28, -30; 15 records); four sweeps (13 records); one term entry ("chieftain of Thirsk" -> "líder de Thirsk", keyed on the phrase because bare "chieftain" also names war-chiefs in the books; the shrine, altar and "atone" rules stay in this entry only, since the store's legacy matcher would flag every generic Imperial cult shrine and every "Do you wish to atone?" in the guild-expulsion lines) plus a mechanical sweep of "jefe/cabecilla de Thirsk" in eight queued Bloodmoon records; seven spell-allow rows (quie, for the interrupted "¿Qué quie..." of the drunk soldiers, and six enclitics).
Status: applied.

## DEC-0129. The Fort Frostmoth shrine is "Santuario del Culto Imperial" (2026-09-09)

Decision: The cell "Fort Frostmoth, Imperial Cult Shrine" is "Fuerte Frostmoth, Santuario del Culto Imperial", replacing the upstream "Templo del Culto Imperial". "Shrine" is not "Temple", and "Templo" is the live topic id of the Tribunal Temple, so every line naming the room linked the wrong topic. "Santuario" is already the corpus word for Imperial Cult shrines ("los servicios del santuario del culto imperial"). The owner chose the rename over the reviewer's keep-it position of entry DEC-0128(3). Prose naming the room follows the cell label, entry DEC-0108's rule.
Consequences: one cell renamed with scripts/rename_cell.py (1 cell record, 3 door destinations, 1 path grid, 2 info cell filters, 3 Script literals); 32 prose mentions in Bloodmoon dialogue and journals swept to "Santuario del Culto Imperial"; entry DEC-0128(3) and its sweep of nine records are superseded by this wording.
Status: applied.

## DEC-0131. The ash vampire topic id is plural, "vampiros de ceniza" (2026-09-09)

Decision: The topic id "vampiro de ceniza" is renamed "vampiros de ceniza" (scripts/rename_topic.py), closing the holding position of entry DEC-0073(4). The English id "ash vampire" links inside "ash vampires" because the singular is a prefix of the plural; Spanish cannot do that, and the English prose is plural nearly everywhere. Where the English is plural the Spanish now says the natural plural with normal agreement ("los vampiros de ceniza", "sus parientes vampiros de ceniza", "a los que llaman vampiros de ceniza"); the topic's own two description lines become plural too. Where the English names one being ("Dagoth Uthol the Ash Vampire", "an Ash Vampire lair", the creature list "the ash ghoul, the ascended sleeper, and the ash vampire", the scholar's quoted singular term in Vampires of Vvardenfell) the singular stays and no longer links, which is accepted. Term entry "ash vampire" -> "vampiro de ceniza", plural "vampiros de ceniza".
Consequences: one topic record and file renamed; 30 dialogue records swept to the plural (one also repairs a number disagreement, "lo sirven los de su estirpe"); 16 singular occurrences kept in 14 records and 3 books. Casing of the epithet ("el Vampiro de Ceniza" for Dagoth Uthol against lower case for his six brothers) is left to the casing pass.
Status: applied.

## DEC-0132. Run 49 (bm-quest-42..65): the "slaughter" topic is "matanza"; "Muy bien. Aquí tienes." (2026-09-09)

Context: pass 6 run 49 rewrote Bloodmoon quest units bm-quest-42..65 (615 accepted, 39 corrected, 8 disputed; the review is in `scratch/20260904-prose-disputes.md`). Two decisions reach beyond the batch.
Decision: (1) The Bloodmoon topic "slaughter" (Carnius Magius's "drastic measures" plan) was translated as the verb phrase "matarme", an upstream misreading ("if the native Nords slaughter all of the colonists" became "quisieran matarme a mi y a todos los colonos"); the id also merged in game with the vanilla Morrowind topic "matarme" ("kill me", Tongue-Toad), so the two plugins shared one topic. Under entry DEC-0064(3) the id takes the noun form "matanza" (scripts/rename_topic.py, Bloodmoon tree only). The three Carnius lines that carry it say "una matanza de todos los colonos" and "al margen de la matanza" so the link survives; the Morrowind "matarme" topic is untouched. (2) "Very well. Here you are.", Carnius's answer when he buys a stock certificate, keeps "Muy bien. Aquí tienes." across all 17 twins: "Muy bien" is native acquiescence to a Mexican ear, not a calque, and the brief's "De acuerdo/Está bien" mapping for "Very well" is a palette for calques, not a ban; the one twin that read "De acuerdo" is aligned. (3) Under entry DEC-0078(1), links born of typos are dropped without rewording: "bloqueo de hielo" for "block of ice" linked the Block skill in three Carnius lines, which now say "bloque". (4) "He's of no consequence" about Graring is "No es nadie importante": the null-subject "No tiene ninguna importancia" reads as the impersonal "it does not matter". (5) "your factor-ness" is the coinage "su factorencia" (spell-allow).
Consequences: 24 chunks; three forced applies (bm-quest-49, 60, 62); one topic renamed with its file (0823_matanza.json); one sweep script (`tmp/run49-sweep.py`: the "medidas drásticas" opening line and the "De acuerdo" twin); one variety fix ("Hasta que tengas"); seven spell-allow rows.
Status: applied.

## DEC-0133. Run 50 (bm-journal-01..34): quest titles, el dador del lobo, brandy añejo, Juicedaw (2026-09-09)

Context: pass 6 run 50 rewrote the 34 Bloodmoon journal units (1033 accepted, 51 corrected, 44 disputed; the review is in `scratch/20260904-prose-disputes.md`). Journal batches carry quest-name records, whose conventions had never been written down, and several term calls reach beyond the batch.
Decision: (1) Quest titles: an English gerund or imperative title is a Spanish infinitive ("Gathering Scrib Jelly" is "Recoger jalea de scrib", never "Recolectando..."); "Hortator" retires from the titles as it did from prose (entry DEC-0046), so the 35 copies read "Adalid Redoran/Hlaalu/Telvanni" and "Adalid y Nerevarine"; the tribe titles are "Nerevarine Ahemmusa/Erabenimsun/Urshilaku/Zainab", the bare form the live topic ids use, not "Nerevarine de los X"; the Imperial Cult alms titles keep "Misión" capitalized, as the live topic ids "Misión de Skyrim" and "Misión argoniana" and the Ebonheart cells do. A quest name is never hyperlinked in game (OpenMW renders quest names as plain strings and parses hypertext only in entry bodies), so a protect failure on a Name record is a checker artifact and never a reason to keep a mistranslated title. (2) "Wolf Giver", the rite that passes the player's lycanthropy on (paired with the "Wolf Ender" scroll), is "el dador del lobo"; "benefactor de los lobos" was a misreading. Term entry. (3) "guile", Hircine's aspect, is "engaño", pinned by the aspect creature name and the Say line of `hircine2Script`; "astucia" would have the player press one word and read another. Term entry. (4) "retribution" in BM_Retribution is the wergild the player collects, "compensación", not "castigo". (5) "vintage brandy" is "brandy añejo", not "brandy clásico": the potion, the topic id ("Brandy Añejo", renamed with scripts/rename_topic.py) and its ten dialogue lines follow. Term entry. (6) "Juicedaw" is an opaque coinage (a bird, as the spell "Ulms's Juicedaw's Feather" shows) and stays untranslated: the ring is "Anillo de Juicedaw", the topic id likewise (entry DEC-0064(3); the old "Anillo de Extracto de Plumas" read juice + daw as a plant extract), and the five lines that name it are reworded to keep the link. Term entry. (7) Proper nouns: "Misión de Skyrim" and "El Lord Loco" (de Leche) join proper-nouns.tsv; "Viejo aleta azul" follows the creature record's casing. (8) Journal tense: log events take the preterite ("Maté a X"), as in runs 30 and 49; the present perfect stays only where it reads as a current state. (9) Under entries DEC-0067(4), DEC-0076(5-7), 78(1-2) and DEC-0132(3), links dropped in this run are links born of mistranslations or typos, common-word accidents, or ids now subsumed by a longer live topic ("adalid y Nerevarine" over "Nerevarine", "Compañía del Imperio del Este" over "Imperio", "cazavampiros" over "vampiros"); the reviewer's list is in the disputes log.
Consequences: 34 chunks; 20 forced applies; one sweep agent for the ten out-of-batch families (Wolf Giver x10, Cave of the Hidden Music script literal, stock certificate book, 16 Correccion tribe titles, 15 "Recoger" twins, 10 alms-title capitals, Old Blue Fin x3, Mad Lord twin, brandy añejo x12, Juicedaw x7); two topic renames; four term entries; two proper-noun rows. The open Bloodmoon item pair "Daga de plata wolfgiver" / "Pergamino del Finalizador de Lobos" is deferred to the item-name pass.
Status: applied.

## DEC-0135. The game opening speaks with one voice (2026-09-09)

Context: the owner asked for the whole opening (Jiub's four lines, the prison-ship crew and guards, the census clerk and Sellus Gravius) to be translated as one unit, since it is the first Spanish every player hears and the upstream lines mixed registers ("Les oí decir", "Será mejter que hagas", "Aquí es donde te requieren") and gendered the player ("¿Sí, confundido?"). The 18 CharGen Script records and 20 census-office dialogue lines were extracted as one hand-built batch (`tmp/opening.tsv`, brief `scratch/20260909-opening-brief.md`); the batch tooling carries Script records whole and rescans only their MessageBox/Say literals.
Decision: (1) Jiub is plain and tired: "Levántate. Eso es. Estabas soñando. ¿Cómo te llamas?", "Pues ni siquiera la tormenta de anoche pudo despertarte. Oí que decían que llegamos a Morrowind. Seguro nos dejan salir.", "Silencio, ahí viene el guardia.", "Más te vale hacer lo que te digan." (2) Guards and crew are curt: "A cubierta, prisionero.", "Aquí te bajas. Ven conmigo.", "Aquí es donde te esperan." ("te quieren" read as affection), "No pasas de aquí sin tus papeles." (3) The player is never gendered by the crew: "Yes, confused?" is "¿Sí? ¿No entiendes algo? Todos estamos esperando." (4) Tutorial messages use Latin American input words: "presiona", "haz clic", "gatillo", "palanca izquierda/derecha"; the controller and keyboard variants are translated on their own terms. (5) Say subtitles keep one sentence per English sentence so subtitle and audio end together. (6) "release fee" is money the player receives ("te darán el dinero de tu liberación"); "recorded" is the census register ("Hay que registrarte").
Consequences: 33 records written (18 scripts, 15 dialogue lines; 5 lines already matched); no topic ids or cell names changed. The voiced lines are the reference for the owner's re-recorded Spanish audio under data/Sound.
Status: applied.

## DEC-0136. Run 51 (bm-topic, bm-greeting, bm-persuasion): el Aquelarre, the Company Hall is "Salón" (2026-09-09)

Context: pass 6 run 51 rewrote the last 29 Bloodmoon dialogue units, the generic topics, greetings and persuasion lines (761 accepted, 63 corrected, 7 disputed; the review is in `scratch/20260904-prose-disputes.md`). Bloodmoon dialogue is complete with this run.
Decision: (1) "the Coven", the Glenmoril Wyrd as an organization, is capitalized "el Aquelarre" like the other faction names (entry DEC-0068(3)); the common noun stays lower case. The witch's note is aligned. (2) "East Empire Company Hall" in directions is "Salón de la Compañía del Imperio del Este", the cell label the player reads on the door (entry DEC-0108); the four prose records that said "Pabellón" are swept. (3) "I won't be holdin' that little scuffle against yeh" is "no te guardo rencor por aquel pleito a puño limpio": the fight was bare-fisted (journal CO_2 40-50), the inherited "ese hierro" was a mistranslation, and its link to the Iron merchandise topic, answered only by the smith Garothmuk gro-Muzgub, fails the speaker test (entry DEC-0067(4)). (4) "Rieklings indeed!" from the sneering Athellor is "¡Rieklings, por favor!"; "nada menos" reads as admiration after his genuine praise of the tome. (5) Bergljot's slur is kept wherever the English slurs ("Eshtá muerto, ¿verdad?"; spell-allow row rather than a spell-nofix row, so the record stays editable). (6) "free from the laws of the Skaal" is the collective singular "libre de la ley de los skaal": OpenMW's keyword search checks only the boundary before a match, so "leyes" would underline half a word. (7) "Fell creatures!" is "¡Criaturas feroces!"; the epithet "el Lobo Cruel" for Ondjage, the Fell Wolf, is unaffected.
Consequences: 29 chunks; one forced apply (bm-greeting-04); one sweep script (`tmp/run51-sweep.py`: Salón x4, Aquelarre x1); twelve spell-allow rows.
Status: applied.

## DEC-0139. The Morrowind.ini strings: class quiz and level-up messages (2026-09-09)

Context: the 10 class-quiz questions with their 30 answers and the 20 level-up messages live in Morrowind.ini and reach OpenMW as fallback settings (TOOL-0137, TOOL-0138). They had never been through a pass: upstream carried "coges", "saldaréis", "las prisas", "fardo", "tridente" for pitchfork, "embarazoso" for embarrassing, "sólo" throughout, spelling slips ("familía", "Actuas", "y y le"), and gendered the player in eight strings ("Muy contento", "más despierto", "sé tú mismo", "Eres realmente bueno", "lleno de energía"). The unit ran as one batch through an Opus writer and an Opus verifier against `scratch/20260909-ini-brief.md` (`tmp/batches/ini.000.review.md` holds the review: 53 accepted, 7 corrected).
Decision: (1) The quiz keeps the English shape: a present-tense scene in tú, then answers that are questions with their opening "¿" where the English answer is one, statements where it is one (Questions 3 and 4); each answer stands alone because OpenMW shuffles the three (`apps/openmw/mwgui/charactercreation.cpp`, sGenerateClassSteps). (2) The player is never gendered, extending entries DEC-0072, DEC-0074, DEC-0075(6), DEC-0077(7) to text the game itself addresses to the player: nouns, impersonals and common-gender words replace the agreeing adjectives ("Solo hay que volverse -- un poco loco" is impersonal; "Eres de lo mejor"). (3) "sweetroll" is "panecillo dulce" on first mention and "panecillo" after, provisional: no term exists and the word occurs nowhere else in the corpus; a term entry is an open owner call. (4) "pitchfork" is "trinche" (Mexican tie-break; upstream "tridente" was wrong), "clawsnare" is "la trampa de un cazador", "Telepaths" is lower-case "telépatas" (spell-allow rows), "embarrassing" is "vergonzoso". (5) Level 5 and level 9 share one English text and one Spanish text. (6) Verifier rulings: the English "yes" in level 8 keeps its own position ("parece ser el trabajo duro, sí, pero"); "but rather" is contrastive "sino que"; "bloody him" keeps the blood ("lo harás sangrar"); "knowing that ... anyway" is "sabiendo que de todos modos", parallel to the sibling answers; "las prisas" is peninsular, "la prisa"; "timbre de honor" is "motivo de orgullo". Left as is: level 13's mysteries/masteries pun (no Spanish pair without inventing content), level 17's "meaner" as "en crueldad" (the noun list is what keeps the line ungendered).
Consequences: 58 of 60 `Ini` records rewritten in `ini/Morrowind.json` (Question 8 AnswerTwo and level 8 already matched after the verifier's correction); `data/Morrowind.ini` repacked by `just build`; `just release` rebuilt; variety 0 on ini/, spell 0 with two allow rows, lint name rows 0, typecheck 0, 144 tests pass.
Status: applied.

## DEC-0140. Sweetroll is "pan dulce" (2026-09-09)

Context: entry DEC-0139(3) left "sweetroll" provisional as "panecillo dulce" then "panecillo". To a Mexican reader "panecillo" is a plain bread roll, not a sweet; the Skyrim localization's "rollo dulce" reads as translated.
Decision: "sweetroll" is "pan dulce", the generic Mexican word for anything sweet from a panadería, used on every mention (the English is equally generic). Term entry in terms/core; the four Question 9 strings updated.
Consequences: three `Ini` records changed (`ini/Morrowind.json`, repacked into data/Morrowind.ini); the Idle line "Do I drop the sweetroll" ("la rosquilla") swept to "el pan dulce"; Crassius Curio's "my little sweetroll" is a pet name for the player and keeps "mi pastelito" (term exception); the open owner call in STATUS.md is closed.
Status: applied.

## DEC-0141. Run 52 (cq-journal-01..44): Cordón de Zainab, la carne restaurada, brocado, kagoutis (2026-09-09)

Context: pass 6 run 52 rewrote the 44 Correccion journal units, the Morrowind quest journals (1368 accepted, 62 corrected, 23 disputed; the review is in `scratch/20260904-prose-disputes.md`). Three item names settled by the English need the item, the topic id and the prose to move together, and the run confirms several conventions.
Decision: (1) "Thong of Zainab" is a cord, not a whip: the Clothing record is "Cordón de Zainab" and the two dialogue lines and the journal that name it follow (no topic carries the item); "Azote Zainab" was a misreading. Term entry. (2) "Amulet of Flesh Made Whole" is "Amuleto de la carne restaurada"; the topic id "Completo de Carne" becomes "carne restaurada" (entry DEC-0064(3), scripts/rename_topic.py), the quest title "Casa Telvanni: La carne restaurada", and the lines that name the amulet are reworded to keep the link. Term entry. (3) "Brocade Shirt" is "Camisa de brocado", not bordada: the Clothing record and its 18 prose mentions are renamed. (4) "kagouti" pluralizes as "kagoutis" (the corpus was split 119 invariable to 33 with -s; Spanish loanwords ending in a vowel take -s). Term entry; invariable plurals swept. (5) The topic id "centurión araña" becomes "centuriones araña" under entries DEC-0064(3) and DEC-0131: the English id links inside its plural, Spanish cannot, and the prose is plural nearly everywhere. (6) Proper nouns: "Final de la Cosecha" (the festival) and "Mina de Huevos" (the cell label, entries DEC-0108 and DEC-0133(1)) join proper-nouns.tsv; the seven Gateway titles read "El fantasma del Portal". (7) Vanilla copy-paste slips in journals are repaired, not reproduced (entry DEC-0067(4)): the Mages Guild potion entry names Edwinna, whose script sets it, not Neminda; the Morag Tong writ against Mathyn Bemis loses its "Gremio de Magos" prefix. (8) Links dropped in this run (16 forced files) are the sanctioned kinds: common-word accidents ("asesinado", "preparado", "prueba", "esclavo"), links born of mistranslations ("informe", "fondo" for the Buckmoth alms, "entrega", "símbolos"), ids subsumed by a longer live topic ("fe" under "La Pasión y la Fe", "retorta" under "Retorta de gran maestro"), quest-name records (entry DEC-0133(1)), and two checker artifacts noted in TOOL-0142. (9) "me agradeció que" and "me dio las gracias por" are both idiomatic; neither is swept. Prophecy-trial casing ("Cuarta Prueba", "Siete Pruebas") waits for the casing pass.
Consequences: 44 chunks; 16 forced applies; one sweep agent for the out-of-batch families (title fixes, IC11 Harvest's End copies, Gateway titles, kagoutis, "He matado" preterites) and the three item renames; two topic renames (carne restaurada, centuriones araña); three term entries; two proper-noun rows.
Status: applied.


## DEC-0143. Books run 01: the books brief, the Tamrielic months, Caída de la Escarcha (2026-09-09)

Context: pass 6 reaches the 579 book units. A books brief (`scratch/20260909-books-brief.md`, supplementing the prose brief) settles the calls the earlier book pass left open, and the first run rewrote the 24 Bloodmoon books at the head of the plan (14 accepted, 9 corrected, 2 disputed; the review is in `scratch/20260904-prose-disputes.md`).
Decision: (1) The twelve month names are proper names of the Tamrielic calendar and take the capitals the game's own date display uses (the `sMonth*` GameSettings): Lucero del Alba, Aurora del Sol, Primera Semilla, Mano de la Lluvia, Segunda Semilla, Año Medio, Apogeo del Sol, Última Semilla, Fuego del Hogar, Caída de la Escarcha, Ocaso del Sol, Estrella Vespertina. They join proper-nouns.tsv, so the twelve 2920 book names ("2920, Lucero del Alba") and every dateline inside a book follow; pass 4's sentence case had split the corpus about half and half. (2) "Frostfall" is "Caída de la Escarcha": the inherited "Deshielo" is a thaw, the opposite season. The GameSetting, the book name "2920, Caída de la Escarcha" and the nine prose mentions change together. (3) A book addressed to the player never genders the player, as dialogue and the ini strings already do not (entries DEC-0074, DEC-0075(6), DEC-0077(7), DEC-0135(3), DEC-0139(2)): the fur-armor flyer reads "Dices que sabes cazar; ahora demuéstralo" and "¿Serás tú quien lo consiga?"; the sibling flyers follow when they reach a batch. (4) A book name abbreviated to fit the 31-character NAME field ("Caída del Prínc. de las Nieves") is expanded in the title line inside the text, as the dialogue cites it. (5) Twins with identical English get identical Spanish apart from what the English changes: the two revised Thirsk histories, rewritten independently, were unified from one text and the female version derived by gender alone; the restored closing section adds the placeholders and tags the truncated Spanish had lost. (6) Verifier rulings carried into the brief: "magicka" is "magia"; "penoso" for tedious reads as embarrassing, "pesado"; "al uso", "ni de lejos" and "las más de las veces" are peninsular; "Salón del Aguamiel" capitalized for the definite reference to Thirsk's hall; "welcome back" is "bien recibidos", not "bienvenidos de vuelta"; "la Isla Summerset" keeps its article; the incantation "I AM THAT IS AND ALWAYS WAS" is "SOY LO QUE ES Y SIEMPRE FUE" (matching sc_restoration); the stock certificate's legal terms are rendered by sense ("acciones ordinarias", "liberadas", "escritura de constitución", "En fe de lo cual") and its lost witness paragraph restored.
Consequences: 24 chunks, 22 applied by the script, the two Thirsk histories forced; `tmp/books01-sweep.py` (12 book names, 15 book texts, 1 GameSetting); 12 proper-noun rows; the books brief amended on truncated names and player gender.
Status: applied.

## DEC-0144. Books run 02: Torre Adamantina, Dualidad Hendida, gormanzanas (2026-09-09)

Context: pass 6 books run 02 rewrote plan units 25-48, the remaining Bloodmoon scrolls and notes and the first fourteen skill-book novels and sermons (8 accepted, 15 corrected, 4 disputed; the review is in `scratch/20260904-prose-disputes.md`). Three disputes are terms with no entry that two records each render two ways.
Decision: (1) "Adamantine Tower" is "Torre Adamantina": "Adamantine" is an ordinary adjective, and the inherited "Torre Adamantine" (BookSkill_Alteration5) and "Torreón de Adamantino" (bk_mysteriousakavir) are replaced. Term entry. (2) "Cloven Duality" is "Dualidad Hendida": "sesgada" is slanted, "cloven" is split in two. BookSkill_Alteration5 is written; BookSkill_Block5 sits in variety-keep.txt and follows when the 36 Lessons are raised (ROADMAP 7). Term entry. (3) "gorapple", a hapax in the Helseth dinner letter, is coined as "gormanzana" by the pattern of wickwheat and bittergreen; an English word in the Spanish text was the alternative. Term entry. (4) "the mercy seat" keeps "el asiento de la misericordia" (BookSkill_Alteration4); the sibling BookSkill_Athletics5 ("la silla de la misericordia") is in variety-keep.txt and aligns with the 36 Lessons raise. (5) The lycanthropy-cure scroll reads "¡TEMIDO LOBO, FUERA!": a vocative epithet in an incantation fronts its adjective, the evaluative reading the prose brief exempts. (6) Verifier rulings carried into the run: "AETHER" in the Savage Tyranny scroll is "ÉTER" and its twin sc_icarianflight is matched; "la Morag Tong" is feminine; "gilled" is "branquias", not "agallas"; the raya opens a speech line, and a speech embedded at the tail of a narrative paragraph takes straight double quotes when no paragraph break can be added; the sermons' closing line is "El final de las palabras es ALMSIVI" in every volume.
Consequences: 24 chunks, 23 applied (sc_hiddenkiller already matched); one sweep (bk_mysteriousakavir); three term entries; two 36 Lessons alignments deferred to ROADMAP 7 in STATUS.
Status: applied.

## DEC-0145. The engine UI is not bound to the neutral LatAm target; the line is drawn by file location (2026-09-09)

Context: the OpenMW Options menu shows Spanish and English side by side. The Spanish ("Menú de Opciones", "Nivel de Detalle", "Activo") comes from GameSettings in `src/`; the English ("Water", "Lights", "Window Mode", "Post Processing", both "Hint:" blocks) comes from OpenMW's own message bundles, which ship translations for de, fr, pl, ru and sv and none for Spanish (openmw tag `openmw-0.51.0`, commit f4bec41, `files/data/l10n/OMWEngine/en.yaml`, 177 keys; 456 across the eight contexts). No pass can reach that English, because it is not in any content file. Writing Spanish for it raised the dialect question: entry DEC-0039's target is game prose written for Latin American readers, and a graphics options menu is not game prose.
Decision: (1) The engine UI is exempt from the neutral LatAm target: its strings take whatever is most common and familiar in Spanish software and game menus, peninsular forms included. GUIDELINES "Variety" is unchanged for everything else. (2) The exemption is drawn by file location, not by function: everything in `src/` stays under "Variety" without exception, and the exemption covers only the new `data/l10n/` files. Exempting UI strings wherever they live was rejected: Morrowind's GameSettings are one undifferentiated pile (menu labels, combat messages, the class quiz) with no marker separating UI from prose, so it would have meant inventing that category, teaching `scripts/variety.py` to skip it, and reopening a pass this file closed, to settle an accent mark. The accepted cost is that one tab can show a neutral GameSetting beside a peninsular-tolerant YAML string; the disputed words are "video" against "vídeo", not register. (3) A survey of the five shipped translations settles what stays in English: HUD and Shaders, kept by all five; VSync and Post Processing are split (de and fr keep VSync, pl and ru translate it; de and pl keep Post Processing, fr, ru and sv translate it) and are translated here. Everything else is translated, as all five do. (4) The renderings are in `scratch/20260909-l10n-term-table.md`, 34 terms with the option rejected and why: "Sincronización vertical", "Modo de ventana", "Pantalla completa en ventana", "Posprocesado", "Campo de visión", "Distancia de visión", "Filtrado de texturas", "Iluminación por píxel", "Atenuación clásica", "Punto de mira", "Mando", "Captura de pantalla". (5) The table lives in the l10n brief, not in `terms/core/collection.json`: engine UI vocabulary is not Morrowind vocabulary and must not compete with it in `just term` lookups. A `terms/ui` collection was rejected as more machinery than 40 terms justify. (6) Where a label is shared across l10n contexts, agreement follows the shared string, not the local one: `OMWEngine:VSyncAdaptive` is "Adaptativo", masculine, because it sits in a combo box with `Interface:On`/`Interface:Off` ("Activo"/"Inactivo"), which every toggle in the menu shares and which cannot be feminized for one setting. (7) "vídeo" is peninsular and joins `variety-lexicon.tsv`; the two GameSettings that carry it (`01_GameSetting.json`, the "Vídeo" tab and the resolution warning) are ordinary pass 5 escapes and are fixed. The warning also carries a calque, "La Resolución elegida no es soportada por la tarjeta de vídeo", which entry DEC-0040 makes an error independently of dialect: "La tarjeta de video no admite la resolución elegida."
Consequences: the term table in `scratch/`; a brief before the writing pass; the two GameSetting fixes and one lexicon row; TOOL-0146 for where the files live and what does not check them.
Status: proposed; the GameSetting fixes and the lexicon row applied first, the l10n files to follow.

## DEC-0147. The engine UI is written: eight contexts, and what the writing pass settled (2026-09-09)

Context: entry DEC-0145 settled the dialect and the terms; this is the writing of the files themselves. All eight l10n contexts are now in `data/l10n/<Context>/es.yaml` -- OMWEngine (177 keys), OMWControls (97), Interface (58), OMWShaders (39), OMWCamera (36), Calendar (35), OMWCombat (9), OMWMusic (5), 456 keys, of which 127 are covered by `files/data-mw/l10n/*/gmst.yaml` and 329 are written. The calls below are the ones that reach more than one key or more than one file.
Decision: (1) A GMST-covered key copies the exact Spanish of the GameSetting it is mapped to, Title Case and all, so that flipping "Strings From ESM Files Have Priority" never changes a word on screen; the brief's sentence-case rule governs only the keys that are ours. Two keys cannot be byte-identical and are the only exceptions: `OMWEngine:AskLoadLastSave` takes `{save}` where `sLoadLastSaveMsg` has `%s`, which is what the mapping's `variables` list exists for. (2) Where one of our keys sits beside a GMST-covered sibling, it matches the sibling rather than the rule: `OMWEngine:InvertXAxis` reads "Invertir Eje X" because `InvertYAxis` is mapped to `sMouseFlip`, "Invertir Eje Y", and the two are one above the other. (3) OMWControls has no GMST mapping, but Morrowind's own key-binding menu names the same actions, so its `*_name` keys take that vocabulary sentence-cased: Correr, Saltar, Sigilo (`sCrouch_Sneak`), Arma preparada, Magia preparada, Cambiar vista (`sTogglePOVCmd`), Tecla rápida 1..9 (`sQuick1Cmd`..), Carga rápida, Guardado rápido, Acción (`sActivate`). The two lists are separate screens, so the casing does not clash. (4) The thirteen not-yet-dehardcoded triggers get human labels ("Magia anterior", "Arma siguiente", "Menú del juego"), not their identifiers; only Polish ships this block and does the same. Their descriptions keep `input.ACTIONS.<Name>` verbatim -- it is an API path, not prose. (5) Calendar: `monthInGenitive1..12` repeat the twelve Tamrielic month names of entry DEC-0143, because Spanish does not inflect them, and `dateFormat` frames them Spanish-fashion, "{day} de {monthInGenitive} de {year}". `weekday1..7` are the Tamrielic days -- Sundas, Morndas, Tirdas, Middas, Turdas, Fredas, Loredas -- not Sunday..Saturday: Morrowind has no weekday GameSetting for the mapping to reach, the books already use these names untranslated, and `openmw_aux/calendar` exposes them to scripts as in-world dates. (6) `Interface:NotAvailableShort` is "N/D"; the four duration abbreviations (`d`, `h`, `min`, `s`) stay as they are, because they are the same in Spanish, and so do "Shaders", "Bloom", "Gamma", "Simple", "Scripts" and the `r` key hint in OMWShaders. Those are the file's nine standing "identical to the English" warnings and all nine are correct. (7) `OMWEngine:Difficulty`, `DifficultyEasy` and `DifficultyHard` map to `sDifficulty`, `sEasy` and `sHard`, which the official patch added and the Spanish Morrowind.esm does not carry; OpenMW's `esmfallbacks.lua` then invents them in English and the GameSetting outranks `es.yaml`, so that row of the menu is English whatever we write. Fixing it needs three new records in `src/`, which is a change to what the ESP is, so it is an open owner call in STATUS, not a correction. (8) The release ships the tree: `data/l10n` joins `Bookart Sound Textures` in the `release` recipe's `git ls-files`.
Consequences: seven new `es.yaml` files (OMWMusic was written with the tooling); `just l10n` reports 0 errors and 10 warnings, each accounted for above; the Language dropdown now offers "español", because `settingswindow.cpp` builds it by walking the VFS for `l10n/**/*.yaml`. Not done: nothing ships a `preferred locales = es,en`, so a player selects the language in Options once; and the Video tab's 200px combo boxes want one screenshot to confirm "Pantalla completa en ventana" fits.
Status: applied.

## DEC-0148. The two open calls of the l10n pass: the missing Difficulty GameSettings, and "Ventana sin bordes" (2026-09-09)

Context: entry DEC-0147 left two things for the owner. Both are now decided and the pass is closed.
Decision: (1) `sDifficulty`, `sEasy` and `sHard` are added to `src/Espanol - Morrowind/01_GameSetting.json` as "Dificultad", "Fácil" and "Difícil", in their ASCII-sorted position. The official patch added these three and the Spanish Morrowind.esm does not carry them, so `files/data-mw/scripts/omw/esmfallbacks.lua` invented them in English and, because a GameSetting outranks `es.yaml`, the Difficulty row of the Options menu was English whatever `OMWEngine:Difficulty` said. Rejected: leaving them, to keep the plugin a record-for-record overlay of `original/`. The cost of adding is smaller than it first looked -- `just check` already reports differences against `original/` because changing text is the whole project, and `just unpack` destroys every edit in `src/` regardless, so the only real loss is that the plugin's record *set* now differs from upstream's by three. The three words are dialect-neutral, so pass 5 stays closed. (2) `OMWEngine:WindowModeWindowedFullscreen` is "Ventana sin bordes", not the literal "Pantalla completa en ventana" that entry DEC-0145(4) proposed, and `WindowModeHint` follows. The Video tab's combo boxes are a fixed 200px (`openmw_settings_window.layout` lines 283, 293); the literal rendering is 28 characters against a longest-shipped-upstream of 24 (German's "Fenster in Vollbildgröße"), while "Ventana sin bordes" is 18. The term table had rejected it for having no precedent, which was wrong: ru ships "Оконный без полей", the same construction. Measuring the five translations replaced the screenshot the brief asked for. The accepted cost is that "Ventana sin bordes" sits two rows from the "Borde de la ventana" toggle and could read as a duplicate of it; ru ships that same adjacency.
Consequences: three GameSetting records added (1494 -> 1497); two OMWEngine values changed; the term table's "Windowed Fullscreen" row and its closing constraint section revised, and its "no precedent" claim corrected; the brief's screenshot step replaced by the character count, and its inaccurate note on `\n` escapes in double-quoted scalars fixed. `just l10n` still reports 0 errors, and the three Difficulty keys no longer warn, which confirms the new GameSettings resolve.
Status: applied. The l10n pass is closed.

## DEC-0150. The inverted-mark link audit: 147 lines reworded so their topics link (2026-09-09)

Context: entry TOOL-0142 (TOOLING) found that "¿Drulene Falen sigue teniendo un problema con bandidos?" never links the name, because OpenMW's keyword walk only starts a match after one of eight separator bytes and "¿"/"¡" are not among them; the player learns topics from what NPCs say, so a quest can stall on a line like that. `just links` (TOOL-0149) listed 162 such (line, topic) pairs in 152 records; four Opus agents decided them against `scratch/20260909-links-brief.md`, and `tmp/link-audit/apply.py` verified every rewrite before writing it (the topic now links whole-word after a separator, no link or cell name the old text had is lost unless a longer topic containing it now links instead, placeholders and line breaks unchanged, twins identical).
Decision: (1) The fix is wording, never punctuation: no space after the mark, no dropped mark, no zero-width character. Spanish makes it natural: verb first ("¿Sigue Drulene Falen teniendo un problema con bandidos?", "¿Se escaparon Bedal Alen y Hloggar el Sangriento?", "¿Está muerta Ulyne Henim?"), a lead-in inside the question ("¿Hablas de Marena Gilnith?", "¿Te refieres a Sunel Hlas?", "¿Cómo que asesinado?", "¿Acaso te conozco?"), a vocative moved ("¡Ah, Dilborn!"), or a reported clause for a rumour ("¿Ya te enteraste? Dicen que son siete víctimas.", the twenty Vivec twins). (2) A question-shaped topic id keeps its plain form and is reached with a lead-in ("¿Y quién eres tú?"): renaming "quién eres tú" or "te conozco" to carry the mark was rejected because other lines use the phrase mid-sentence and would stop linking. (3) A homonym is left alone with a keep row: "Habla" (the Ashlander Talk) as the imperative, "lanza" (the Spear skill) as the verb, "preparado" (the Bloodmoon ready to go), "matarme", "ir contigo", "necesitas ayuda" where the English line links nothing, and "tanto" where the adverb is not the Akaviri dagger; a line whose own result script adds the topic (Ahnassi, addtopic "curar al adicto al skooma") is kept too. (4) The verb "vas" that "¡Es maravilloso que Vivec te haya proclamado su campeón y vas..." linked to the Dwemer ruin was an accidental link and the rewrite dropped it on purpose. (5) Elone's greeting turns five questions into one list ("¿A Pelagiad, Balmora, Caldera, Ebonheart o Vivec?"), which links all five; the Gnisis greeting and Dagoth Ulen's "¿Qué quieres? ¿Acaso te conozco? ¿Y bien? ¡Un pez carnicero!" were merged by hand from two rows' rewrites. (6) A rewrite may not put another topic behind the mark: "¿Preguntas por Kogoruhn?" hid "preguntas" and became "¿Hablas de Kogoruhn?".
Consequences: 147 records rewritten in 60 files (145 by the script, the two Kogoruhn twins by hand), 10 keep rows in `link-keep.tsv`, `just links` 0; the STATUS deferred item is closed. Open for a later rename pass: the homonym topic ids ("preparado", "lanza", "Habla", "tanto", "matarme", "preguntas") will keep tripping the check and the collision check alike; "listo para partir" for "preparado" is the agents' suggestion.
Status: applied.

## DEC-0151. The deferred dialogue items: closed, with two topic renames and the N de oro sweep finished (2026-09-09)

Context: with the books deferred in favour of what the player sees most, the STATUS deferred list was worked through. Three Opus agents reviewed the items that needed judgment; the rest were mechanical.
Decision: (1) CharGenWoman1 reads "Entre más pronto te vayas, más pronto podremos seguir" (DEC-0135), and the one other correlative "Cuanto antes ..., antes ..." (Maar Gan, 5047145472968829961) follows; `variety-lexicon.tsv` gains that correlative only, because bare "cuanto antes" and "cuanto más ..., más ..." are universal Spanish and stay. (2) The cursed captain topics are renamed through `rename_topic.py`: "eterno despertar" -> "desvelo eterno" (English "eternal wakefulness": Thormoor cannot sleep, 31268104452642012994, 3077212374232484619, journal 12062275342203125141; "vigilia eterna" rejected as a wake, "insomnio eterno" as clinical) and "mi único amigo" -> "mi única amiga" (Oddfrid White-Lip, a female skull, 20888149043190219153); 10 records reworded so the new ids link, and the rename also removes two accidental links English never had (Baro Egnatius 304917567221853653, Teris Raledran 3113587232413124358, left as they are). (3) The cell-pairing review's three Bloodmoon prose flags (DEC-0122: Mortrag collapse, the Morale refusal, "spirits") and the two journal flags (DEC-0127 BM_Missionary title, DEC-0104 BM_Falmer100 attribution) were all already fixed by runs 48 and 50; the review ran against ce3a0aef, which predates those commits. Its remaining alcohol notes are stale for the same reason and are not queued. (4) DEC-0060's "N de oro" had not held: 130 numeric "N monedas de oro" / "N piezas de oro" remained in dialogue, journal and Choice strings; swept to "N de oro" (skipping the never-edit lists). Books keep their ~40 for the books pass, where the register may want "monedas".
Consequences: 1 script line, 1 lexicon row, 2 topic renames with 10 reworded records, 130 gold sums in 58 files; five deferred items closed. Checks all pass.
Status: applied.

## DEC-0152. Pass 7 spell names: 205 renamed by family, 7 disease topics renamed, 11 coinages (2026-09-10)

Context: ROADMAP pass 7 opens with the Spell records. 858 of the 1065 names (everything but the plain effect names) were reviewed in six alphabetical slices by Opus agents against `scratch/20260909-spells-brief.md`, then reconciled into one list where the slices disagreed on a family (the rulings are in `tmp/pass7/family-rulings.md`, not tracked). Twins living among the 207 mechanical names followed their flavor twins.
Decision: (1) Fidelity first, flavor in the wording: a real English word gets the real Spanish word, a coinage a Spanish verb+noun coinage (Bebehechizos for Spelldrinker, Pellizcalmas for Soulpinch, Guardamagia, Trabapuertas, Cazahechizos, Sorbeseso for Witbane, Curaplagas, Contraplaga, Comearmaduras, Pudrehuesos, Temblequera for Collywobbles), never a real-world diagnosis: Swamp Fever is "Fiebre de pantano", not "Malaria"; Chills is "Escalofríos", not "Fiebres"; Droops "Blanduras", not "Declive" (whose accidental link from "el declive del Imperio" is gone with it); Brown Rot "Podredumbre parda"; Hemofilia porfírica and Demencia serpiginosa take the real medical adjectives. (2) One family, one word: Wild is "desatado/a" everywhere (26 "Aumento audaz: X" became "Hab. desatada: X", the Shrine family's shape); the Assured rung is the bare family name, Masterful "magistral", Surpassing "insuperable"; Sureflight is "Tiro firme" (the Assured rung already said it), Leaping "Salto", Heal Companion "Sanar compañero", Weary "Agotamiento", Grace "Gracia de X" against Blessing "Bendición" (which also splits Almalexia's Blessing from Almalexia's Grace), -bloom "Brote de X", Flay/Gash Spirit verb+object ("Desollar espíritu"), Spell Points "magia", Burden "Sobrecarga", Reflect "Reflejo", Dire "horrendo", Great/Greater "mayor", the Ogrul restore spells "X recobrada de Ogrul". (3) Effect vocabulary rules the effect-built names: every Resist name drops its article ("Resistir fuego", as `sEffectResistFire`), and the "Resist Corpus Disease" trio keeps the vanilla misspelling verbatim so it stays distinct from its Corprus twin. (4) Proper nouns and lore: the birthsign powers follow the birthsign records (Tower Key "Llave de la Torre", Warwyrd "Hado de guerra", Trollkin, La Doncella and El Amante capitalized); Juicedaw stays untranslated (entry DEC-0133(6)); race words are adjectives ("Fuerza orca", and the Skaal belt with it). (5) Two vanilla data bugs are exceptions to the twin rule: "hand of azura" carries the English name "Hand of Dagoth" and keeps "Mano de Azura"; the two "Surpassing Sunlight" records are a sunlight and a sureflight spell and keep different names; the sureflight one is "Tiro insuperable" rather than the family's "Tiro firme insuperable" because the migrated term for Surpassing Sunlight accepts only that form and `tests/test_term_migration.py` freezes migrated terms (a tooling question for the owner). (6) Names kept on purpose: leading-article names ("El beso de Vivec", 34 of them) are house style; Fuddle "Embriaguez", Powerwell "Pozo de magia", Dampworm "Gusano húmedo", Crimson Plague, Mooncalf "Becerro lunar", Rallying Touch (the effect vocabulary's own error, out of scope).
Consequences: 205 Spell names; 256 field sweeps in dialogue, books and the Clothing/Weapon names that quote a spell (the Sanguine Sureflight items, the Jack of Trades belt, the Doorjam and Hawkshaw rings, Tevral's scroll); 7 topic ids renamed through `scripts/rename_topic.py` (Malaria, Fiebres, Declive, Dolores de Estómago, Putrefacción Marrón, Chancro Herrumbrado, Demencia serpigínea); 205 `terms/core` entries with this number; 17 spell-allow lines (the coinages, "corpus", "Inhabitación", porfírica and serpiginosa replacing the old adjectives). The scroll "Ondusi's Unhinging" and its dialogue mention stay for the book-title item; the Assured/Masterful/Surpassing armor names ("Armadura media/ligera") and the six "Protección contra X" guard spells were judged uniform enough to keep.
Status: applied.

## DEC-0153. The remaining deferred items close in pass 7: wolfgiver pair, homonym topics, Blue Fin casing, book gold sums (2026-09-10)

Context: STATUS carried five deferred items from entries DEC-0060, DEC-0133, DEC-0150 and DEC-0151, all naming work.
Decision: (1) The Bloodmoon pair follows entry DEC-0133(2): the dagger is "Daga de plata dador del lobo" (the preposition dropped under entry DEC-0025, 32 characters otherwise) and the scroll "Pergamino del fin del lobo", with the witch's note and the cure journal reworded to match; "quitalobos" was rejected as too close to Matalobos. (2) Homonym topic ids, researched by resolving each topic's responders to the actual NPCs: "preparado" becomes "listo para partir" (Gidar Verothan's escort, two greetings reworded), "tanto" becomes "tanto akaviriano" (the seven "espadas cortas" twins name it; the weapon lists keep the bare word and reach the topic through Garothmuk's chain), "Habla" becomes "habla conmigo" (three Urshilaku greetings; the old id hijacked "habla con Sul-Matuul" in the prophecy lines). Multi-word ids are lower case like their siblings. "preguntas", "lanza" and "matarme" are kept under entry DEC-0064(3): they link their own concept, and the handful of verb hits went to `topic-collisions-ok.tsv`; four link-keep rows retired. (3) "Viejo aleta azul" everywhere, topic id included (entry DEC-0133(7)). (4) Book gold sums follow entry DEC-0060 where the English says bare "gold" (the two Bloodmoon armor price lists and the pilgrim's path, 41 sums); "3645 gold pieces" in the Valvius note keeps "piezas de oro". (5) Bloodmoon cell 0098 "Solstheim, Cave of Hidden Music" is an empty interior (no references, grid 0,0) that the English master does not have, left behind when the upstream renamed the cell; nothing references it, so its file is to be deleted.
Consequences: 2 item names, 3 prose lines, 3 topic renames with 12 grant lines, 4 casing lines and one topic rename, 41 book sums, 4 topic-collisions-ok rows, link-keep down to 6 rows.
Status: applied except the cell file, which the owner removes.

## DEC-0154. Pass 7 creature names: 396 records reviewed, 36 renamed by family, 13 held behind the legacy freeze (2026-09-10)

Context: ROADMAP pass 7, second item. Three Opus reviewers read all 396 Creature records against `scratch/20260910-creatures-brief.md` (the spell brief of entry DEC-0152 adapted: faithful in sense, the English register, no calques, one family one pattern, terms stay unless the English shows them wrong); the orchestrator reconciled the cross-slice families. 225 distinct English names, about half of them proper names (the Dagoth kin, unique NPC creatures, gods) that stay.
Decision: (1) Sense corrections from the corpus: Game Rat is "Rata de pelea" (Yngling breeds and trains them for the Arena and people bet on them, DialogueInfo 17500308341805313254, 18822218122226213824; "de juego" read game as a pastime); Pack Guar "Guar de carga" and Pack Rat "Rata de carga" (the prose had already settled "de carga" in every row; "porteador" and "de manada" were the two stragglers); Ash Slave "Esclavo de ceniza" (a real word for a real word; "siervo" is servant, and the bestiary renders "servants" as "lacayos"); Dreugh Warlord "Caudillo dreugh" ("comandante" is a commander, "Jefe de guerra" stays for Warchief); Crippled Skeleton "Esqueleto lisiado" ("anquilosado" is stiff-jointed); Goblin Bruiser "Matón goblin", Goblin Handler "Adiestrador goblin" (the durzog line calls the beasts "bien adiestradas"). (2) Calques straightened: Spirit Bear "Oso espíritu", Skeletal Corpse "Cadáver esquelético", Spider Centurion "Centurión araña" (Tribunal's name for Morrowind's Centurion Spider: one machine, one Spanish name, the same accepted exception as Centurion Sphere / Sphere Centurion), Dwarven Spectre "Espectro enano" (the adjective pattern of "Manivela enana"), Hircine's Aspect of Speed loses its invented colon and takes the siblings' shape "Aspecto de velocidad de Hircine" (31, article dropped under entry DEC-0025). (3) The Ancestor family takes the adjective: "Fantasma ancestral", "Guardián ancestral", "Fantasma ancestral mayor" ("Antepasado guardián" made the guardian the ancestor's attribute; "Gran fantasma del ancestro" broke the family and the ladder). The spell Ancestor Guardian, the summon spell and effect text, the GameSetting and the topic id "fantasmas antepasados" (now "fantasmas ancestrales") follow. (4) Ladders and lords follow entry DEC-0152: Greater is "mayor" after the head ("Esqueleto campeón mayor"), Dire is "horrendo" ("Atronach de hielo horrendo": "Atronach congelado" lost the Frost family word and read as frozen), and "-lord" is "Señor" before the species ("Señor dremora", "Señor draugr Aesliip"), as Bonelord "Señor esqueleto" already was; "Lord Dregas Volar" keeps the personal title. (5) Register: Betty Netch is "Netch vaca", the folksy female counterpart of "Netch toro" on a ranched animal ("hembra" was clinical; topic id renamed); Plague Bear/Wolf are "apestado" (bare "plagado" is not an adjective in this corpus, and it stays distinct from infestado, enfermo and infectado); Lightkeeper Grahl is "Grahl guardaluz" and Riekling Boarmaster "Riekling domajabalíes" (coinages for English compounds, entry DEC-0033; the ingredient "Flaming Eye of the Lightkeeper" follows as "Ojo llameante del guardaluz"); "Menta Na" recovers its capital. (6) Tusked Bristleback is "Jabalí colmilludo": the topic id, its two descriptions and the Riekling line already said so, and the creature record, the Riekling letter and the ingredient were the only "bristleback" holdouts; a bristleback is Solstheim's boar, so the plain word is faithful and the domajabalíes coinage reads against it. (7) Held for the owner, in `tmp/pass7/creatures-held.json`, because `tests/test_term_migration.py` freezes the migrated terms' forms (entry DEC-0152(5)): Bonewalker "Andahuesos" (the reviewer's evidence: bk_legionsofthedead explains that what the West calls zombies Morrowind calls bonewalkers, which "muerto viviente" cannot say; second choice "Hueso andante"), with Greater/Lesser "mayor/menor" and Bonelord "Señor de los huesos" following the family word; Nix-Hound "Sabueso nix" ("de la nada" reads nix as nothing; the legacy note itself calls nix an untranslatable coinage); Lame Corprus "Tullido corprus" ("cojitranco" is a rare peninsular colloquialism for a plain English word). If the owner lifts the freeze, the held file applies through `tmp/pass7/apply_names.py`. Meanwhile `bonewalker_summon`, whose English is plain Bonewalker, drops the Greater name it carried. (8) Kept on purpose, with the reviewers' flags: Kwama Forager "Explorador kwama" (the bestiary says it scouts for colony sites), Grizzly "Oso grizzly" (allowlisted loan), Golden Saint "Santo dorado" (the English is ungendered; one line says "la santa dorada Staada"), Hunger "Devorador" (established in the Daedra bestiary; "Hambre" over a creature's head is worse), Creeper "Trepador" (a unique creature's given name with no prose reach), Beldoh "el inmortal", Cave Rat "Rata de gruta", Hircine's Aspect of Guile "engaño" (entry DEC-0133(3)), Goblin Footsoldier "Soldado de a pie goblin", Skeleton Pirate Captain "Esqueleto capitán pirata". "The Good Beast" is "La bestia buena" on the record and "la Buena Bestia" in four dialogue lines; it waits for the NPC epithets item.
Consequences: 36 Creature names (34 through the apply step, the bristleback and the bonewalker twin by hand); 103 field sweeps through the apply step plus 43 hand sweeps for the plural and adjective forms (ratas de pelea, fantasmas ancestrales, guardián ancestral, carne de jabalí); 2 Spell names, 1 GameSetting, 1 MagicEffect description, 2 item names; topic ids renamed: netch hembra, siervo de ceniza, ratas de juego, fantasmas antepasados; `terms/core` entries with this number for every changed name plus the corrected ancestor-guardian.spell; 2 spell-allow lines (guardaluz, domajabalíes).
Status: applied except (7), held for the owner.

## DEC-0155. Pass 7 NPC epithets, bynames and labels: 392 records reviewed, 120 renamed by family (2026-09-10)
Context: the 392 Npc records whose Spanish name differs from the English (the other 2649 carry their proper name unchanged) were read in three Opus slices against `scratch/20260910-npcs-brief.md`, the creature brief (entry DEC-0154) adapted to four kinds of row: personal name plus epithet or title, Nord and Skaal bynames, Argonian descriptive names, and generic labels. The sentence-case pass (entries DEC-0026 and DEC-0030) had skipped Npc records on the premise that they were all proper names, so every generic label still carried the upstream's Title Case ("Aventurero Muerto", "Guardia de Élite", "Profeta Soñadora"); several bynames were split into the wrong words ("Crin-Bien Vendido" for Sold Fine-Hair, where Sold is the given name), several epithets had the wrong sense ("el Sello" for the Seal, "el Grajo" for the Crow, "el Candil" for the Candle, "Aliento-Veloz" for Fly-Breath), and the Black Dart gang was calqued in English order ("Dardo Negro Adren").
Decision, by rule: (1) Generic labels take sentence case like every other name: the Dead X set (Aventurero muerto, Héroe muerto, Ordenanza de élite muerto, Contrabandista muerto, Brujo muerto, Soñador muerto, Caballero recién muerto), the Dreamer set (Guardia soñador, Profeta soñadora, Trabajador soñador), the Guard set (Guardia de élite, Guardia del duque, Guardia ordenanza, Guardia de honor skaal, Capitán de la guardia for Guard Captain, which read as a guard named Captain), Cazador skaal, Rastreador skaal, Arquero imperial, Inocente imperial / nórdica (head noun first), Aprendiz de nigromante, Bruja del hielo / del viento, Contrabandista sospechoso, Capitán de barco, Gran inquisidor, and "El tipo súper probador de Todd". Skaal lowercases with the peoples (entry DEC-0030; the prose says "los skaal" 141 times). (2) Sense: Ranmir la Foca, Hrargal el Cuervo, Hakar la Vela, Raflod el Fanfarrón (braggart), Hrondar el Montañés, Itar el Amable, Gudling el Bribón, Hreirek la Enjuta, Forstaag el Sofocado (to swelter is to suffer heat), Hylf el Hostigador (a Fighters Guild barbarian, the harassing sense), Nelix Aliento-de-Mosca (his script is Sound_Flies), Fanar Barba-Partida, Godrod Calzas-Peludas (breeks are breeches, as in Ragnar Calzas Peludas), Hisin Consejo-Profundo (raed is counsel), Horstar Rompe-Hogares, Onmi Boca-Dura, Grerid Mujer-del-Hacha, Skjoldr Corre-con-Lobos, Sold Cabello-Hermoso, Bathmar Laúd-Osado (a lute; "toca su laúd" in his dialogue), Hlormar Borracho-de-Vino (both halves of the byname), Tern-Feather -> Pluma-de-Charrán (a tern is a seabird), Cola-de-Caracol, Peakstar -> Estrella de la Cumbre (topic renamed), Used Clutter Salesman -> Vendedor de trastos usados ("Vendedor Confuso" said confused), Rogue Necromancer -> Nigromante renegado, Wandering Idiot -> Idiota vagabundo (the head noun stays the head, as in its siblings), Gibbering Lunatic -> Lunático farfullante (an adjective, like its siblings), Big Head -> Cabezón (the Argonian madman of the Sheogorath quest). (3) Word order: a gang byname or nickname follows the name (Adren Dardo Negro, Arantamo Piernas-Locas, Granius el Nevado); a personal epithet keeps its capitals and takes the article ("Bronrod el Rugiente", not "El Rugiente"). (4) Families: Sharpshooter is one word, francotirador, for the three houses (Guardia francotirador Hlaalu / Redoran, Francotirador Telvanni); "Tirador de 1ª" was a marksmanship grade with a trailing space. Egg Miner is Minero de huevos (the prose already says so, and bare Minero collided with the four "Miner X" personal names), and the dead ones follow. Fryse Hag is Arpía glacial, the word the prose already uses (Bloodmoon Greeting 1); bruja stays Witch's word. Ulfgar the Unending is Ulfgar el Eterno so that "Fantasma de Ulfgar el Eterno" keeps its preposition within 31 characters. The Dark Brotherhood Punisher rank drops the article to fit ("Castigador de Hermandad Oscura") rather than abbreviate. (5) Proper names restored: Broder Garil (Broder is a Dunmer given name, not Brother), Mebestian Ence (the English record says Mebestian and its 13 dialogue and sign lines say Mebestien; the record name wins and the Spanish says Mebestian throughout, including the Activator sign and the Spanish cell name), Herd (the bandit named in three dialogue lines, which upstream rendered as "Grey"), Star (a placed Nord spellsword, not a dev record), and the -Lei Argonians lose the accent that turned them into the verb leí (entry DEC-0012). "Solo-Él-Permanece-Allí" drops the accent the journals already dropped. (6) Gender follows the record flag: Kili la Larga, Olfeigr la Bella, Vagabunda loca (both Insane Wanderers), Jefa de contrabandistas, Trabajadora de Thirsk (one of three); Fjori is male in the data and keeps "el Recio". (7) The viciously clawed dead smuggler keeps "Contrabandista muerto": a distinct label ("Contrabandista desgarrado") was tried, but name fields cannot carry term exceptions and the Dead Smuggler forms are frozen behind the legacy ledger. (8) The Good Beast (creature BM_bear_be_UNIQUE) takes the epithet capitals the journal already uses, "La Buena Bestia", closing the deferred casing item. (9) Kept with flags: 'Diez-Lenguas' Weerhat (alias before the surname is Spanish too), Helende la Grande, Se-Asolea, Lagarto-en-la-Sombra-del-Árbol (eslizón is the precise skink but the name has 25 prose quotes), Viento-en-su-Pelo, Lengua-de-Sapo, Gacha-Simple (Mush-Mere is unresolvable), Bolsillo-Grande, Gran-Corazón, Oculta Sus Ojos / Oculta-Su-Pie (whether "su" is a linker is open), "marcador de diálogo" (an unplaced developer record; entry DEC-0012 would say English).
Rejected: "Herm. Oscura" (abbreviation), "tirador certero" and "tirador de élite" (a grade, and the second shadows Guardia de élite), "Rebaño" for Herd (he is a person), "Cabeza Grande", "Toma-el-Sol", "el Imperecedero" (pushes the ghost twin to 32 characters).
Consequences: 120 Npc names, 1 Creature name, 65 prose and name sweeps, 1 topic rename (Estrella Cúspide -> Estrella de la Cumbre), 85 `.npc` terms (the gendered Dead sets stay on their legacy terms, which already carry both forms; Star and Duke's Guard get no term, being common words elsewhere); `tmp/pass7/apply_names.py` learned to skip name sweeps on twins and on records it already renamed, to skip lines that already carry the new form, and to honour a per-row "sweep": false (Star, whose old name Astro is also Sheogorath's Mad Star).
Status: applied.

## DEC-0156. Pass 7 artifact and unique item names: 809 records reviewed, 175 renamed by family, 8 held behind the legacy freeze (2026-09-10)

Context: ROADMAP pass 7, fourth item. Four Opus reviewers read the 809 Weapon, Armor, Clothing and MiscItem records that are not plain stock (`tmp/pass7/items.tsv`, sorted with the item noun stripped so that families and twins sit together) against `scratch/20260910-items-brief.md`, the NPC brief of entry DEC-0155 adapted for items; the orchestrator reconciled the families that crossed slices (the -eater/-guard/-mirror robes, mole crab, spring dart, Horny Fist, the guard shields, the lockets, the Colovian helms, the Sunder fakes, the Stendarran belt).
Decision: (1) Sense corrections: Sunder is "Quebrantador" (the fakes "* Quebrantador *"; "Divisor" is the arithmetic word beside Keening "Lamento" and Wraithguard "Guardamano Espectral"); Fork of Horripilation is "Tenedor de la horripilación" (a table fork, `da_forkScript`; a horca is a pitchfork or gallows); Barilzar's Mazed Band is "Sortija laberíntica de Barilzar" (a ring on a ring mesh, "a powerful ring" in the dialogue; a cinta is a ribbon); Mace of Slurring "Maza del balbuceo" (Drain Speechcraft: slurred speech, not slander); Mehrunes' Razor "Navaja de Mehrunes"; Bittercup "Copa Amarga" (jícara is a regional gourd cup); Blood Feat Shield "Escudo del festín de sangre" (the id and enchantment say Feast; Absorb Health); Hair Shirt of Saint Aralor "Cilicio de San Aralor"; Boethiah's Walking Stick "Bastón de paseo de Boethiah" (the joke is that it is a walking stick; a cayado is a crook, which Herder's Crook now takes); Delyna's Locket and the Mandas locket "Medallón" like the Hlervu one; Heartstone "Piedra del corazón", Heart Wall "Muro del corazón"; Ancient is "antiguo/a" (ancestral belongs to the Ancestor family, entry DEC-0154); Hawkshaw Ring "Anillo del sabueso" (a hawkshaw is a detective); Icicle "Carámbano" (cerrión is dialectal); Last Rites "Últimos ritos"; St. Sotha's Judgement "Juicio de San Sotha"; Amulet of Shades "Amuleto de ánimas" (it summons a bonewalker; Shadows already owns sombras); Skink's Amulet "Amuleto de Lagarto" after the journals; Juicedaw Feather Ring "Anillo de pluma de Juicedaw" (the feather is the point); Gravedigger "Sepulturero", Clanbringer "Alzaclanes" (Rally Humanoid on the Thirsk chieftain's blade), Enamor stays (the dialogue treats it as a name). (2) Rung and enchantment families follow entry DEC-0152: Wild "desatado/a" and Cruel "cruel" on the rings and blades that still said "indomable" and "brutal"; Dire Flamebolt joins "de llamas"; the four base throwing stars are "Estrella de X" like Flamestar; Wounds is "de heridas" (Helm of Wounding "Casco hiriente" to stay distinct); Spring Dart "Dardo de resorte"; the Sureflight knife "tiro firme"; Horny Fist is "puño córneo" on all twelve gauntlets, bracers and gloves as on every Horny Fist spell (óseo is bone); Hornhand "mano córnea", Icegrip "agarre helado", Hoptoad "sapo saltarín", Night-Eye "visión nocturna", Poisonblooms "brotes venenosos", Frost "hielo", the charms "Fetiche de <spell>" without article, the despair amulets "desesperación de sangre / carmesí / roja" (the first preposition dropped where 31 forces it), the Heart- set without the stray article. (3) Coinages on the verb+noun pattern: the -eater/-guard/-mirror robes are one word each on the Magickguard model ("Túnica tragafuegos / guardafuegos / reflejafuegos", hielos, veneno, electricidad), replacing five different shapes including the pasted spell label "Túnica de resistencia: fuego"; Foe-Grinder "Trituraenemigos", Foe-Quern "Muelenemigos", Foeburner "Quemaenemigos", Spirit-Eater "Devoraespíritus", Temreki "Temreki, Encadenalmas" (Shackler), Clutterbane "Matatrastos", Bonedancer "danzahuesos", Bonebiter "roehuesos", Graveward "guardatumbas", BanHammer "Martillo de baneo", Extra-Comfy Pillow "Almohada requetecómoda"; the glued English compounds Shadowsting, Stormfang and Winterwound open into Spanish ("Aguijón de sombra", "Colmillo de tormenta", "Daga de herida invernal"). (4) Family words: Demon is "demoniaco" and Devil "diabólico" on armor as on weapons (Demon Helm and Devil Helm had collapsed into one name); mole crab is "cangrejo topo" (lunar read mole as a beauty spot); Dust Adept "adepto del polvo"; the three house guard shields "Escudo de guardia <casa>"; Velothian "velothiano" against Velothi's "velothi" (the non-word velothiánico retired); Blood is "de sangre" on the axe; the Berne amulet takes the bare clan name like Aundae and Quarra; Blessed "bendito/a"; Maran, Merisan and Stendarran are devotional adjectives in lower case (entry DEC-0030; the Merisan club's enchantment is `rest of st. merris_en`); the sanguine items recover "de" (a bare "d" is not an entry DEC-0025 abbreviation) and the Balanced Armor belt follows the spell "Armadura media"; the Glory gauntlets un-abbreviate since they fit; the Dark Brotherhood set is one shape with the colon gone; Wolf-Runner's paws follow entry DEC-0155 ("Zarpas del Corre-con-Lobos"); Griss, Graff, Erna and Erur-Dan keep their epithet capitals (entry DEC-0155(3)); Pop Je is a person. (5) Casing registry: "Copa Amarga" replaces "Jícara de la Amargura" and "Temreki, Encadenalmas" is added in `scratch/20260904-case-exceptions.tsv`. (6) Held for the owner behind the legacy-term freeze (`tmp/pass7/items-held.json`): Goldbrand "Tizona Dorada" and Eltonbrand "Tizona de Elton" (the truer word entry DEC-0024 asked for: a tizona is a sword, and the golden katana burns), the Frostguard Robe and Helseth's twin ("Túnica guardahielos", so the robe family is complete), and the three Colovian fur helms ("Casco de piel coloviana", "coloviana rojo", "coloviana blanco": the fur is Colovian, as "piel nórdica" in entry DEC-0027). (7) Kept with flags: Amulet of Light and Light Amulet share "Amuleto de luz" (a forced distinction reads worse); Fat Lute "Laúd grande" (the id says phat, every equivalent is regional slang); Divine Judgement Silver Staff "Bastón plata del juicio divino" (33 characters in full); Gambolpuddy "Batiburrillo"; Madstone "Piedra insana de los Ahemmusa" (family shape and 31); Mephala's Teacher, Magebane, Ring of Khajiit, Widowmaker "Enviudadora", the slave bracers' "esposa" pun (entry DEC-0018); the three "FOR SPELL CASTING" developer bolts stay translated.
Rejected: "Cáliz Amargo" (a cup, not a chalice); "Anillo laberíntico" (sortija keeps "es un anillo poderoso" from repeating); "Guiaclanes"; "Relicario de Delyna" (locket is one word); "Piedra de la locura ahemmusa" (36 characters); "Instructor de Mephala"; "Amuleto de sombras" for Shades; "Cenizas de Lord Brinne" (the corpus lowercases lord before a name); "Cayado de Boethiah"; "Casco de piel coloviano rojo" (the demonym agrees with piel).
Consequences: 175 item names through the apply step (61 Weapon, 72 Clothing, 35 Armor, 7 MiscItem); 83 field sweeps through the apply step plus hand sweeps in the scripts, books and the Correccion Quests plugin (Sunder, Mehrunes' Razor, the Mazed Band, the Fork, the hair shirt, the ancestor ring, the Juicedaw ring, BiPolar, Winterwound); 6 topic ids renamed through `scripts/rename_topic.py` (Espada BiPolar, Horca de la Horripilación, Maza de la Difamación, Anillo de Juicedaw, Cinta Laberíntica de Barilzar, and Armadura Equilibrada sanguínea, which entry DEC-0152's spell rename had left behind); the Hollowed-Out Icicle container follows the weapon ("Carámbano hueco"); scripts/typecheck.py exempts the cilicio; the Dire Flamebolt weapon joins the held rows (flamebolt.legacy pins "Virote horrendo de fuego") and the base throwing-star, Juicedaw, Detect Enchantment and Dire Flamebolt terms were dropped as substrings of other names; `terms/core` entries with this number for every changed name, juicedaw-ring.item updated; 21 spell-allow lines (the coinages, baneo, requetecómoda); 2 casing registry rows; `tmp/pass7/apply_names.py` unchanged apart from the twin-exceptions entry for the Velothian shield.
Status: applied except (6) and the Dire Flamebolt row, held for the owner.

## DEC-0157. Pass 7 book titles: 635 records reviewed, 234 renamed by kind and series, 17 rows held behind the legacy freeze; Oblivion is Oblivion (2026-09-10)
Context: the Book `name` field is what the player sees in inventories, shop lists, journal entries and dialogue that names a book, and pass 7's item names (entry DEC-0156) left the titles as the last untouched name class. Four Opus reviewers read the 635 rows (`scratch/20260910-books-brief.md`; scrolls in one slice, the rest alphabetically) and read any book whose title alone did not settle its sense. The inherited titles mixed wrong senses ("Sobre la inconsciencia" for On Oblivion, "Legiones de la muerte", "El despertar de Hanin" for a funeral wake, "Espinillas mustias" for Withershins, "Pergamino de pocilga de Elevram" for a stye on the eye, "Pergamino de tétano de Nerusi" for Silence), calques ("Una hipotética traición", "El retaguardia", "Sovngarde, una reexaminación"), five numbering shapes across the series ("v 1", "v. I", "tomo I", ": v. I", no separator; the 36 sermons had a comma on 1-9 and none on 10-36) and "d" for "de" wherever 31 characters bit.
Decision: (1) Sense from the book: "Sobre Oblivion" and "Las aguas de Oblivion"; "Legiones de muertos"; "El velorio de Hanin"; "Aferrar la fortuna" (the text grasps fortune by the forelocks); "Libro de alcoba de Boethiah" (a pillow book is erotica); "Libro de planos de Kagrenac"; "El fuego y la fe de Nchunak"; "Papeles de hospitalidad" and "Papeles antifantasmas" (a joke certificate, no exorcism); "Una canción menos grosera" (comparative); "La insensatez de Casualidad" (the thief's name); "Hazañas de la acrobacia"; "A contrapelo" for Withershins (the book glosses the word as backwards, its cure is turning a wheel counterclockwise); "El monomito"; "El rescate de Zarek"; "Los consuelos de la oración"; "La proclamación de la Caza"; "Receso del dragón reexaminado" keeps its second half; "Sabiduría tamriélica" as the twin book already said; "Documento de excarcelación" for the census release paper; "Estatutos" for a guild charter; "Escritura" for a deed; "Manifiesto de pedidos"; "Registro de envíos del almacén"; "Cómo encontrar a Caius Cosades"; "Fórmula de poción de disipación" and the potion "Poción de disipación" after the spell "Disipar" (entry DEC-0152). (2) Scrolls: a scroll whose enchantment exists as a Spell record carries that spell's name (entry DEC-0152) after "Pergamino de"; the others follow the same rules, real word for real word and a coinage for a coinage: "pudrealmas" (Soulrot), "rompecerrojos" (Lock Splitter), "cebagemas" (Gem-Feeder, it feeds the gem) beside "devoramentes" (Mind Feeder, it feeds on minds), "buscabestias", "trabamandíbulas" (Lockjaw is Silence, not tetanus), "tragahechizos"/"cazahechizos"/"torcehechizos" for Tranasa's Spellmire/Spelltrap/Spelltwist, "tragaleguas" (Leaguestep is Recall), "trotavientos" (Windwalker), "arrebatamagia" (Manarape, Absorb Magicka), "Desquiciamiento de Ondusi" (unhinging a door and a mind, the pun kept), "orzuelo" (Sty is Blind), "escarmiento" (Chastening is shock damage), "perdición ígnea/gélida/eléctrica" for the -bane scrolls (Weakness, a curse), "amparo" for a ward, "el asado feroz" for the developer's Fiercely Roasting. (3) Series and numbering: the title, a comma, and the numbering word in lower case as the English has it ("cap.", "volumen", "vol." for "v", "parte", "libro", "entrada"); when the comma form of the longest member passes 31 characters the whole series drops the comma before abbreviating a title word: "36 lecciones de Vivec sermón 10", "Biografía de Barenziah vol. III", "La auténtica Barenziah vol. IV", "Vampiros de Vvardenfell vol. II", "Preparación de cadáver vol. III", "Historia del Imperio de Odral 1"; "Breve hist. del Imperio, vol. 1" keeps the comma at the price of one word. "36 lecciones" is lower case as the dialogue and the sermon headings already had it. (4) One shape per document kind: "Nota de X" / "Nota para X" / "Nota de X para Y", "Carta de/para", "Diario de X", "Escritura de X" for every deed (the Ascadian Isles, Indrele's house, Odral, the Rethan manor, widow Vabdas), "Libro de cuentas de X" for a ledger and "Cuentas de X" where the full shape overflows (the three House vaults are "Cuentas del Banco Hlaalu/Redoran/Telvanni", the cell name's word), "Estatutos: Gremio de Luchadores" beside "Estatutos del Gremio de Magos", "Manuscrito: sermones de Saryoni". The three riddle books are "Libro <color> de los acertijos"; the three House yearbooks "Libro <color> del año 426 3E" in the corpus date order (entry DEC-0047(9)); "Legiones de muertos" and "Legiones de muertos de Sharn"; the two Bloodmoon songs drop the article ("Canción del Tío Repartedulces" was 32). (5) 31 characters, the rungs in order: full form; "vol."/"cap."; drop the article; drop the comma; "Pergamino: X" for "Pergamino de X"; "Perg." or one abbreviated title word ("hist."). A family takes the shape its longest member needs, so the 21 Black/Grey/Red scrolls are all "Pergamino: <noun> <color>", the summons "Perg. invocar ...", the guards "Perg. protección: fuego/hielo/electricidad", the bursts "Perg. explosión: ...". Never "d" for "de", never "Per.", never a mangled spell name; where even that fails the possessive "de" before the owner's name goes ("Perg. huésped invernal Drathis", "Perg. laberinto ocular Golnara"). (6) Casing: sentence case with proper names and decided names capitalized ("Las Grandes Casas de Morrowind", "Cuentas del Banco Hlaalu", "La proclamación de la Caza", "El Azote legendario" for the mace's name); a title the English leaves in lower case stays so ("paquete descodificado", "aviso de taberna"); shouting stays ("Notas privadas -- NO LEER"). (7) Oblivion, the plane, is "Oblivion" throughout: "la Inconsciencia" (96 uses in books, magic-effect descriptions and dialogue) was the old Spanish edition's word for a state of mind, and Tribunal already said Oblivion; "al borde de la inconsciencia debido a la fatiga" and Vivec's "volver a la inconsciencia" (a lower-case "return to oblivion") stay. (8) Held for the owner behind the legacy-term freeze (`tmp/pass7/books-held.json`): the 16 Honorable Writs of Execution as "Mandato honorable de ejecución", so that the Royal and Honorable writs are one document type ("Mandato real de ejecución" already), and the Reynos' Beast Finder scroll as "Perg. buscabestias de Reynos" (finder.legacy pins "Rastreador"). (9) Kept with flags: "Guía del palito de pescado" drops the Capn (nothing keeps both inside 31); "Confesiones: adicta al skooma" (the heading inside says "de una dunmer adicta al skooma"); "Homilías de Bendita Almalexia" (the article is the 32nd character; Bendita reads as the honorific it is); "Álbum de maderas de No-h" for the picture book of wood; "Tácticas de unidades mixtas v1" keeps the English's own "v1"; "Espíritu de Nirn" stays without its subtitle (38 in full); "Palabras de la madre Ahnissi" loses "del clan" (37 in full); "¿Dónde estabas... el Receso?" asks one person; "aviso de taberna" follows the English label, not the licence inside.
Rejected: "serm." and "Biog." (an abbreviated title word before a dropped comma); "Cuentas de la bóveda X" (the corpus calls the vaults "Banco X"); "Preparar el cadáver" (an infinitive for a noun title); "Libro ilustr. de madera de No-h"; "Contrasol" for Withershins (not a word); "Legiones de los muertos" (32 with "de Sharn"); "tétano", "pocilga", "día abrasador", "peatón del viento", "buen mago" for Mageweal (weal is prosperity: "bonanza del mago"); "Mi adicción al skooma" (a paraphrase); "Pergamino de convocar esqueleto" (the spell verb is invocar); "Salvoconducto" (a safe-conduct is a re-wording).
Consequences: 234 Book names through the apply step; 96 field sweeps through the apply step plus hand sweeps in the Correccion Quests plugin and Bloodmoon journal names (Withershins, the Pillow Book, the Planbook, Legions, Nchunak, Sovngarde), the two dialogue lines that cite "Annotated Anuad" without the article, the Hospitality Papers capital in ten lines, the Ondusi vendor line and the Settler's Corpse container ("Cadáver de colono"); 4 topic ids renamed through `scripts/rename_topic.py` (Agenda de Kagrenac, Espinillas Mustias, Libro del Apoyo de Boethiah, Sovngarde, una Reexaminación); the Oblivion sweep over 10 files; the title lines inside the renamed books follow the new names in the full form the English text has (entry DEC-0148(4)) and the four books whose body plays on the title (Withershins, Realizations of Acrobacy, Grasping Fortune, Hanin's Wake) were re-read as wholes; the Alchemy record `p_dispel_s` and its two dialogue lines; `terms/core` entries with this number for every changed name; spell-allow lines for the coinages.
Status: applied except (8), held for the owner.

## DEC-0158. Pass 7 sermon register: the 36 Lessons speak in one voice, the Barenziah incantation raised, sermon 6 corrected (2026-09-10)

Context: entry DEC-0033 reserves vosotros and the reverential vos for the sacred and archaic register, the 36 Lessons of Vivec first among them. 22 volumes sat in `variety-keep.txt` and kept that register through pass 5; the other 15 had been left to the neutral migration, so the series spoke in two voices. ROADMAP pass 7 asked for the 15 to be raised, and for the quoted blessing and incantation in The Real Barenziah 1 and 4 to be raised by hand. Three Opus writers read the four model volumes (sermons 5, 10, 30, 34) and each of the 15 against its English.

Decision: (1) The convention the 22 already follow is written down and applied to the 15: a group addressed directly takes vosotros ("Caminad a través de los labios de Dios", "no os preocupéis, vosotros que camináis conmigo", "Buscadme sin esfuerzos", "Yo os doy esto como Vivec"); a god or lord addressed by an inferior takes the reverential vos ("El amor responde solo a vuestra voluntad", the eastern wizard's "¡Mirad la que habéis montado, tonto Triuno!"); a superior speaking down to a mortal, and equals (Vivec and Molag Bal, Vivec and Ayem, Vivec and Old Bone), keep tú. "Thou" is singular and mostly plain in these texts, so it is not a reason for vos by itself. (2) Under that convention only seven of the 15 change, seven lines in all: sermons 13 and 18 only align their closing formula to entry DEC-0144 ("El final de las palabras es ALMSIVI"; sermon 18's variant "El final del mundo es ALMSIVI" keeps its "world"), sermons 17, 25, 26, 33 and 36 raise one address each; sermons 1, 2, 4, 6, 9, 12, 19 and 29 contain no group and no inferior-to-superior address and stand. All 15 join `variety-keep.txt`, so the 37 records are one block. (3) The two alignments entry DEC-0144 deferred are made: "Dualidad Hendida" in sermon 32, "el asiento de la misericordia" in sermon 31. (4) The Real Barenziah 1's blessing was already raised (entry DEC-0033's list); The Real Barenziah 4's incantation to the god Ephen now reads in the reverential vos ("¡os ordeno que despertéis! ... partícipe de vuestra sangre ... entregadme la recompensa que custodiáis! ¡Os lo ordeno ahora: golpead!"), with its inverted mark and "at Morrowind's last need ... of their selves and souls" restored; the record joins `variety-keep.txt`. (5) Errors met on the way are fixed against the English: sermon 6's "Proceed only with the simplest terms, for all others are enemies" ("Procede ... pues"), "Through me you are desired" ("A través de mí eres deseado"), "the first sentence of the world" ("la primera oración del mundo", not "condena"), "the savage, which we needed to remove ourselves from the Altmer" ("que necesitábamos para apartarnos de los altmer"); sermon 25's "worry not ye who walk with me" and "They add new doors to me" (a false imperative).

Rejected: vos for the Daedric spirits bringing gifts to the egg in sermon 2 (the English is plain "I bring you", and the spirits are not the egg's inferiors); vos for Vivec's replies to Ayem in sermon 18 (the Triune are peers); tú for the insolent wizard in sermon 26 (insolence with vos is the period-drama norm, and the wizard knows whom he addresses); a lexical sweep of the 22 kept volumes (out of scope, and `variety-keep.txt` records are never edited by a script).

Consequences: 7 sermon texts through `tmp/pass7/sermons/apply.py`, sermon 6 and the two entry DEC-0144 alignments and the Barenziah incantation by hand, all in `src/Espanol - Morrowind/28_Book.json`; 16 rows added to `variety-keep.txt`; brief `scratch/20260910-sermons-brief.md`; writer output in `tmp/pass7/sermons/`. Open for the owner: sermon 13 wraps the sermon in straight double quotes where every other volume uses the single quote (punctuation, not register; a separate sweep).

Status: applied.

## DEC-0159. Pass 7 closing: every pass 7 name change is in `terms/` or named here; the legacy freeze and whole-word matching set the limits (2026-09-10)

Context: ROADMAP pass 7 closes with "each change recorded in `terms/` with decision references; `just lint` clean after". The apply step (`tmp/pass7/apply_names.py`) appended one `terms/core` entry per changed English name, but skipped a slug it found taken and was not used for the hand-applied changes. A check of every renamed English name in `tmp/pass7/*-final*.json` against the collection found 22 without a term carrying the pass's decision, and no term for the entry DEC-0153 names or the entry DEC-0158 alignment.

Decision: (1) Terms added with the decision that made them: entry DEC-0152's Resist Frost/Magicka/Shock "Resistir hielo/magia/electricidad" (the frost term also accepts the potion noun "Resistencia al hielo"); entry DEC-0155's Herd and Star kept as personal names, and the developer label "Viciously clawed dead smuggler" as "Contrabandista muerto"; entry DEC-0156's Detect Enchantment Ring "Anillo detectar encantamiento", the three base throwing stars "Estrella de esquirlas / rayos / víbora" (each also accepting its Cruel rung), and the Sunder fakes "* Quebrantador *" (`sunder-fake.weapon`, the `sunder.weapon` slug being the artifact's). (2) Entry DEC-0153's names get terms: Wolfgiver Silver Dagger "Daga de plata dador del lobo", Scroll of the Wolf Ender "Pergamino del fin del lobo", Old Blue Fin "Viejo aleta azul". (3) Entry DEC-0158's alignment gets a lore term: "mercy seat" is "el asiento de la misericordia" (sermons 31 and 32; "la silla de la misericordia" rejected); sermon 30's "en ellas reside la piedad" is a deferred exception, the volume being one of the 22 kept ones. (4) Seven renamed names are recorded here and not as terms, because `just lint` matches a term's English as a whole word inside every name and line: Star and Herd (personal names kept in English, entry DEC-0155; "Star" sits inside Azura's Star, the throwing stars and 120 prose lines), Reflect "Reflejo", Wither "Marchitez", Woe "Aflicción" (entry DEC-0152; common words, their rungs Strong Reflect and Witchwither carry the family), Tower Key "Llave de la Torre" (entry DEC-0152; inside the Pelagiad Guard Tower Key) and Duke's Guard "Guardia del duque" (entry DEC-0155; inside the Duke's Guard Silver Cuirass, whose name is a different shape). (5) Five renamed English names own a `.legacy` term whose accepted forms the migration ledger pins (`tests/test_term_migration.py`), so their pass 7 forms cannot be recorded as forward forms: Resist Fire "Resistir fuego" (records renamed in entry DEC-0152; the term is not enforced, provenance partial), Surpassing Sunlight (the Sureflight twin, still "Tiro insuperable"), and the feminine Dead Adventurer / Dead Hero / Dead Smuggler labels on FEMALE-flagged records ("Aventurera muerta", "Heroína muerta", "Contrabandista muerta", entry DEC-0155). Those five keep their archived forms and carry the pass 7 decision in `decision_refs` with a rationale saying what the records say; they join the legacy-freeze owner call, as does Dire Flamebolt (entry DEC-0156(6), held). (6) Five dialogue lines that say "un anillo de Detectar encantamiento" for the English's "a Detect Enchantment ring" are accepted exceptions: running prose keeps the preposition the 31-character name drops. (7) `terms/decisions.md` regenerated (`just term-index`); the entry DEC-0157 anchor it carried was stale.

Rejected: a second core term beside each frozen `.legacy` entry (the same English form owned by two terms makes every match ambiguous in `just lint`); editing the migration ledger (the owner's call, entries DEC-0152(5) and DEC-0154(7)); name exceptions for the seven common-word terms (the store forbids exempting names, and prose exceptions would run to hundreds).

Consequences: 13 terms added, 5 legacy terms annotated, 6 exceptions (5 accepted, 1 deferred), `terms/core/collection.json` at 1012 terms; index regenerated; script `tmp/pass7/close_terms.py` (untracked). `just lint` name rows 0 before and after.

Status: applied; the six frozen names wait with the legacy-freeze call.

## DEC-0161. The held pass 7 rows applied: the legacy freeze is paid off (2026-09-10)

Context: TOOL-0160 demoted the migration ledger to provenance, so a `.legacy` term now changes under the normal rule. Waiting behind the old freeze were the rows pass 7 reviewed and held: 13 creatures (entry DEC-0154(7)), 9 items (entry DEC-0156(6)), 17 books (entry DEC-0157(8)), and the five names entry DEC-0159(5) could only annotate.

Decision: every held row is applied as reviewed, and the legacy term that pinned it takes the new form with the old one in `rejected`: Bonewalker "Andahuesos" (Greater "Andahuesos mayor"), Bonelord "Señor de los huesos", Nix-Hound "Sabueso nix" (Blighted "Sabueso nix infestado"), Lame Corprus "Tullido corprus"; Goldbrand "Tizona Dorada", Eltonbrand "Tizona de Elton", the Frostguard Robe pair "Túnica guardahielos", the three Colovian fur helms "Casco de piel coloviana" (rojo, blanco), Dire Flamebolt "Virote horrendo de llamas"; the 16 Honorable Writs "Mandato honorable de ejecución", the Reynos scroll "Perg. buscabestias de Reynos"; Resist Fire "Resistir fuego" (the records already said it), Surpassing Sunlight "Tiro firme insuperable", and the feminine Dead Adventurer / Dead Hero / Dead Smuggler forms accepted beside the masculine. Prose that quotes the old names is swept; a topic whose id is an old name is renamed through `scripts/rename_topic.py`.

Rejected: keeping any held row under its old form for consistency with the ledger (the ledger is history now); retiring the `.legacy` ids (294 exceptions and the index reference them).

Consequences: 40 record names (13 Creature, 9 Armor/Weapon/Clothing, 17 Book, the Sureflight Spell), 143 field sweeps through `tmp/pass7/apply_names.py` plus 82 through `tmp/pass7/held_prose_sweep.py` (plurals, the Scripts, the GameSetting summon labels, the MagicEffect descriptions, the Correccion overlay copies); 8 topics renamed (Andahuesos, Sabueso nix, Tizona Dorada, andahuesos mayores, señores de los huesos, sabuesos nix salvajes, jauría de sabuesos nix, tullido corprus); 12 `.legacy` terms retargeted through `tmp/pass7/held_terms.py`, the three feminine Dead X forms accepted as alternatives, 8 duplicate core terms removed, rung forms added where a family word sits inside a longer name; 4 words in `spell-allow.txt` (Andahuesos, andahuesos, guardahielos, buscabestias); brief `scratch/20260910-held-rows-brief.md`, report `tmp/pass7/held-apply-report.md`. Noticed, not done: three lines render a bare "Writ of execution" as "escrito de ejecución" beside the topic id "escrito" (a link question, deferred); the base Flamebolt "Virote de fuego" and Flamearrow "Flecha de fuego" stand while every Cruel and Dire rung says "de llamas" (a family call for a later sweep).

Status: applied.

## DEC-0162. Cells 0098 and 0917 are deletion records, not orphans; nothing to remove (2026-09-10)

Context: entry DEC-0153(5) called `src/Espanol - Bloodmoon/23_Cell/0098_Solstheim_Cave_of_Hidden_Music.json` an empty interior the English master lacks, and STATUS carried `src/Espanol - Morrowind/30_Cell/0917_Pelagiad_Mebestien_Ence_Trader.json` as an English-named duplicate of the Pelagiad trader cell; both waited for the owner's `git rm`. Before deleting, the two were read against `tmp/en/*.json` and the rest of `src/*/*_Cell/`.

Finding: both records carry the record-level `DELETED` flag with the English master's cell name. That is how the plugin retires a master interior so its Spanish-named twin replaces it: 1196 of the English-named cell files under `src/` are such deletion records (1147 also list the master's references as deleted, 49 list none), against 92 English-named cells that still carry content and 17 empty ones without the flag. The English master has both cells: "Solstheim, Cave of Hidden Music" with 239 references, twin `0191_Solstheim_Cueva_de_la_Música_Escondida.json`; "Pelagiad, Mebestien Ence: Trader" with 215 references, twin `1788_Pelagiad_Mebestian_Ence_Mercader.json`, whose 215 references 0917 lists as deleted. Removing either file would bring the English cell back into the game beside the Spanish one.

Decision: both files stay; entry DEC-0153(5) and the STATUS item are withdrawn. A cell file named after an English master cell is presumed to be a deletion record until its flags say otherwise; the 92 English-named cells with content and the 17 empty ones without the flag are the ones worth a look, in the cell-name pass if one comes.

Consequences: no file change; two deferred items removed from STATUS.

Status: applied.

## DEC-0163. Topic-collision triage: 24 topic ids renamed, the rest fixed line by line, and the report becomes a gate (2026-09-10)

Context: `just topic-collisions` (entry DEC-0064) reported 2819 dialogue lines on 175 topics whose Spanish id is an ordinary word the engine hyperlinks by accident. An Opus triage (`scratch/20260910-topic-triage-brief.md`, `tmp/triage/topics.tsv`) sorted the topics; the orchestrator then costed every proposed rename by the deliberate links it breaks (a line that links the topic in English must contain the new id verbatim in Spanish, or `just links` fails). The owner asked for the ideal fix over the cheap one: the Spanish topic graph must equal the English one, no missing link and no stray link.

Decision: (1) A topic id is renamed when the id itself is the problem: a proper name or item that is a common word, a bare verb, participle or adjective, or a weak rendering. 24 ids: Fondo -> Trasfondo (Background; the Morrowind sibling already said so), Fuertes -> fuertes de la Legión, Favor -> un favor ("favores" rejected: keeps none of the real links; "un favor" keeps 43 of 96 and ends every "por favor" link), prueba -> pruebas, picos -> picos de minero, Encargo -> encargo de Sharn, Lamento -> hoja Lamento (Keening), perdido -> esposo desaparecido, asesinado -> asesinato de Falco, robado -> pieles de guar robadas, encanta -> encantar, sacarme -> liberarme, entrega -> rendición, ceder -> rendirse (entry DEC-0068(8)), reclamado -> regreso de Caius, inestable -> el Mecánico inestable, Nórdica -> armas nórdicas, bailar -> el baile, someto -> quiero ser vampiro, Consejo -> tu consejo (Counsel; 209 strays from "Gran Consejo" and "Consejo Telvanni"), Manos -> Sus Manos (Hands; "las Manos" rejected, 21 strays left), escrito -> mandato (Writ; "escrito" is a document, not an order, and the books already say "Mandato honorable de ejecución"), recompensa -> precio por tu cabeza (bounty; "recompensa" stays the word for a reward), magia -> magicka (entry DEC-0164). Every line that links the topic in English is rewritten to carry the new id. (2) A topic id is kept when the English over-links the same way, and only the lines whose English lacks the word are reworded: Imperial, Órdenes, esclavo, Portal, ocupado, asuntos, fortuna, destino, lanza, escritura, beneficio, sagrado, Espadas, Disculpas, trabajos ("trabajos forzados" becomes "trabajo forzado") and the 15 topics the triage marked for rewording. A stray that hides a weak rendering is fixed as a rendering ("pulpa" for the ingredient Bloat). (3) Two collisions are accepted: "guardia" inside "Guardia rojo", the race name (127 lines, one note in `topic-collisions-ok.tsv`; renaming the race rejected), and content nouns that link their own concept (the 119 ACCEPT topics), which are not exceptions at all: the English links them too. (4) The report joins `just lint` and the check set with `topic-collisions-ok.tsv` as the only exception list, and a topic-record count per plugin against the English (TOOLING entry to follow).

Rejected: renaming by cost alone (Imperial to "Imperiales" would break about 970 real links for 16 strays; kept ids with line rewrites are the ideal there); "magika"; "Manos de la señora", "precio por su cabeza" (the corpus addresses the player as tú).

Consequences (renames, this entry's commit): 23 topic ids renamed through `scripts/rename_topic.py`; 235 records rewritten so their links survive (188 of them the Writ lines, 230 plugin copies); GameSetting `sBounty` "Precio por tu cabeza"; terms `writ.concept` and `bounty.crime` added (the bounty term matches only "bounty on her head": bare "bounty" is the reward sense in 97 prose lines); the two archaic "writ" participles in `bookskill_destruction5` are term exceptions. Eight ids differ from the list above because the decided phrase could not occur in the one line the player learns the topic from (none of these topics has an AddTopic call, so an unsayable id is an unlearnable topic): Encargo -> un encargo (Sharn cannot name herself), robado -> mis pieles de guar, reclamado -> regreso a la Ciudad Imperial, inestable -> el Mecánico se ha vuelto inestable, Nórdica -> acero nórdico (the response is about steel; the weapon lines are feminine), someto -> me someto a tu voluntad, Consejo -> mi consejo (every linking line says my/her counsel), recompensa -> precio a su cabeza (Pemenie's topic; "su" is Pemenie). Eleven English links are left unlinked on purpose, each with its reason in `tmp/triage/renames-report.md` (a fort that is not the Legion's, Falco's own lines about his assassination, "I will not yield on this"), and the ~40 English "bounty" lines in the reward sense stay unlinked: the English topic has two unfiltered responses, so English over-links them. Collision report 2819 hits on 175 topics -> 1943 on 156. Decisions (2) to (4) are applied by their own entries.

Status: (1) applied; (2) to (4) follow.

## DEC-0164. "Magicka" is a loanword in Spanish too: the pool is "magicka", the craft stays "magia" (2026-09-10)

Context: the upstream renders both English words as "magia": the stat label, "Restaurar magia" potions, "Resistir magia" spells, "Magia extra" (Fortify Magicka), the magicka topic and every dialogue line about the pool. The English coins "Magicka" precisely to keep the pool apart from magic, and the collapse makes "Resistir magia" ambiguous and links every Mages Guild line about learning magic to the stat's topic (83 strays in the triage of entry DEC-0163).

Decision: "magicka" (feminine, "la magicka", no plural) wherever the English says Magicka: the attribute, its game-setting labels and descriptions, potion, spell and item names, effect descriptions, the topic id and dialogue and book lines. "Magia" stays wherever the English says magic. Sense is decided line by line against the English. A term `magicka.attribute` records both, with "magia" as a rejected form for the pool; `spell-allow.txt` gets the word.

Rejected: "magika" (a spelling no edition of the series uses; a player from any other language would not recognize it); keeping "magia" for both (the defect above).

Consequences: 177 fields in 181 record copies (DialogueInfo 87, Book 33 including the *Vagaries* title, Spell 18, Alchemy 15, GameSetting 14, MagicEffect 10) plus the topic rename magia -> magicka; the English topic's DELETED stub `31_Dialogue/3379_magicka.json` removed, since with the Spanish id now equal to the English one it would delete the live topic. Term `magicka.attribute` added; `resist-magicka.spell`, `variable-resist-magicka.spell` and the three Curse: Spell Points terms move off "magia" (the Spell Points spells go with the family: DEC-0152 rendered them as the pool). Sense calls: "Schools of Magicka" in `bookskill_destruction2` is "Escuelas de Magicka"; the English misspellings "magica" (21 vulnerability and attribute lines) and "Magika" (`sSpellmakingHelp2`) are the pool; two mixed lines keep both words; Powerwell, Magickguard, Manarape, War Magic, the NPC Severa Magia, archaic "magick" and "restore spell points" ("puntos de hechizo") stay. Names: "Debilidad horrenda a la magicka" sits on the 31-character limit; the Magicka Resistance potions drop "a la" like the shock family ("Resistencia magicka asequible"). Open: the mysticism lists say "purge magicka" while the Spell record `purge magic` is "Purgar magia"; the line follows its English and the spell keeps its own. Collision report 1943 -> 1860 hits, the 83 predicted.

Status: applied.

## DEC-0173. The topic graph is at zero: 1503 dialogue lines rewritten, 2451 English links accepted as accidents, the rest by hand (2026-09-10)

Context: entry DEC-0163(2) and (3), with `just topic-graph` (TOOL-0167) as the measure: after the 24 renames and the magicka run it reported 2046 missing and 1995 stray rows on 3507 dialogue lines. The lines went through the reviewed-batch workflow in 92 chunks against `scratch/20260910-graph-brief.md`, an Opus writer and an Opus verifier per chunk; the spend limit cut the first run short and the resume re-ran finished chunks, so the last 11 verifications and one rewrite ran as direct agents on the same prompts (`tmp/triage/verify-prompt.md`, `write-prompt.md`). The verifiers corrected about a hundred lines and raised forty disputes, thirty-four of them in the workflow's own report.

Decision: (1) 1503 lines rewritten so the Spanish links exactly what the English links; 2004 lines returned unchanged with a note. (2) The notes become the exception rows: 1728 missing links accepted as English accidents (a common word in another sense: Talk, need, business, Daedric, Mouth, bounty, guard...) or as inflections no Spanish line can carry (a feminine or plural race name against a singular masculine id) in `topic-graph-keep.tsv`; 723 stray links accepted as the same concept the line is about, or "guardia" inside the race name, in `topic-collisions-ok.tsv`; the two accepted "lanza" rows of entry DEC-0064 no longer match and are removed. (3) Disputes settled by the English: the five "business" lines in the trade sense say "negocio" and stop linking the Tribunal "asuntos" topic (the writer and verifier agreed, the batch's protection had blocked it); "Delinquir no paga" for "Crime doesn't pay" over "El delito no paga"; the rest keep the writer's version as the verifier left it. (4) Corrections the run exposed outside its rows: the Hands topic had been renamed to "Sus Manos" in entry DEC-0163, the id the Her Hands topic already owned, so two topics shared an id; it is "las Manos" now, and the seven lines where ordinary "las manos" then linked it are reworded closer to the English ("Cortamos la mano que roba", "si le depilaras las palmas"); Bulfim's "¡Las manos!" is a `link-keep.tsv` row, the English linking Hands by the same accident. The NPC "Gudling el Bribón" is "Gudling el Granuja" (Bribón is the Scamp), term updated. "el cilicio" is masculine in the Hair Shirt lines (five corrected). "close combat" is "combate cercano" (three lines; "cuerpo a cuerpo" stays the Hand-to-hand topic), recorded as a term. Twenty-four residue rows after the apply were settled by hand: twelve lines edited, twelve rows accepted with their reason. (5) The check joins `just lint` and the check set at 0 missing and 0 stray (TOOL-0174).

Rejected: per-topic `*` rules for the big accidents (Talk 662 rows): a row per line is exact, and a rewritten line drops out of the file as stale instead of hiding behind a wildcard; a second full run for the residue (24 rows, all decidable by reading).

Consequences: `just topic-graph` 0 missing, 0 stray, 2451 kept; `topic-collisions` reports nothing new either. Open from the run's notes, for later passes: `Lanza de la Piedad Amarga` should be renamed to match the weapon record and term; the Spell "armor eater" as "Comearmaduras" beside "Devorador de armas"; the TT_HairShirt journal entries still say "la cilicio"; "the one-time pledge of 50 gold" rendered "la única fianza" (DialogueInfo 25257250481672719256); "taken their toll on you" as "la ha tomado contigo" (12088220111058631751); the `Hands` English topic pairs to nothing while both Spanish ids exist; the topics `luchar contra mi` and `Ultimo enano Vivo` carry missing accents in their ids; `espada corta` is both the weapon topic and the skill label.

Status: applied.

## DEC-0176. The topic registry's residue: nine pairings settled, three journal ids unmangled (2026-09-10)

Context: TOOL-0175 seeded `topics.tsv` from the heuristic pairing and left nine Spanish topics without an English one, and three Spanish `Journal` records under ids that an old "sure" -> "claro" replace had mangled (`HH_SunkenTreaClaro`, `HH_BuriedTreaClaro`).

Decision: (1) Six rows are ordinary pairs the stages could not see (`latest rumors`, `Boots of the Apostle`, `Forts`, `Fort Frostmoth`, `Dissident Priests`, `Services`); where the Spanish record has fewer entries, the remainder are Morrowind-master infos the Morrowind layer already translates, and the row's note says so. (2) `Risi Ice-Mane` was an untranslated leftover holding the one entry `Risi Melena-Helada` lacked: folded in, record deleted. `armadura de Stalhrim` and `proteger a Barenziah` each had a second record whose info carried the English id and an English prev/next chain the Spanish topic does not contain: merged into the chained record (Stalhrim's lost `speaker_id` restored from the twin), so each topic is one record with every entry. (3) Two Tribunal `Services` entries (2853524411223339493, 25770154614365306) were in no Spanish file; translated, keeping the English ids. (4) A Spanish plugin overrides a master's Journal `Name` by reusing the English info id (the shape of the Bloodmoon journals and of `IL_TalosTreason`), so the two Tribunal records were rebuilt that way as well as renamed; the Correccion Quests duplicate, whose `Name` the plugin's own `HH_SunkenTreasure` record already supplies, was deleted. (5) The links the new pairs exposed were settled per DEC-0173: seven lines rewritten, among them "bandidos" -> "Reavers" in three rumours, the word the `Reavers` topic itself uses, and four keep/ok rows.

Rejected: renaming the mangled ids without restoring the info ids (the record would add a second Name entry instead of overriding one); renaming the Correccion Quests duplicate (two Dialogue records with one id in one plugin); keeping the English-id twins and dropping the chained entries.

Consequences: registry 2195 -> 2183 rows, 1 without an English topic (`Tumbas de Skaalara`) and 33 without a Spanish one; `just topics` 0 problems, one heuristic warning (`pequeño secreto`, where the stages guess wrong and the row is right); `tmp/aligned.tsv` +111/-1 rows, no previously aligned row changed partner; topic-graph 0/0; 320 tests. `topics.py seed` now keeps the note of every row, paired or not. Open: the Bloodmoon topic `Reavers` keeps the English id, so its links can only be written with the English word (STATUS deferred).

## DEC-0178. The unpaired remainder was mostly a plugin that adds instead of overriding (2026-09-11)

Context: TOOL-0177's first coverage reading was 122 en-only and 46 es-only. The en-only side was a translation run; the es-only side was assumed to be pairing residue.

Decision: (1) The 121 untranslated English records are translated in place: 21 GameSettings (the persuasion and refusal window titles OpenMW builds as "s" + topic id, the save and loading messages, the launcher leftovers), 73 Voice grunts, 9 vampire Greeting 2 lines with their Spanish cell filters, 16 Topic and Journal lines. A grunt keeps its onomatopoeia and translates its stage direction, the convention the same topics already follow. (2) The es-only side was not residue: a Spanish record that gives an info a new id adds a second line to the topic instead of overriding the master's, so the player gets the line twice, once untranslated. The Spanish Tribunal `últimos rumores` record did this 311 times; the 266 that re-translate Morrowind rumours the Spanish Morrowind plugin already overrides are deleted, the 45 Tribunal-only ones take the English ids. Four Correccion Quests duplicates go the same way. A live twin beside a DELETED stub of the master id is not a duplicate but that plugin's correction shape (OpenMW drops deleted infos in `Dialogue::postLoad`, so the `Name` flag must sit on the live twin); such twins keep their ids and take the wording the Tribunal and Bloodmoon plugins use for the same entry. (3) A Spanish text found sitting on its neighbour's id is restored to its English original, filter and result script included, and the displaced line is translated: `archimagíster` choices 3/4, `profecías Nerevarine`, `lugar específico`. (4) `just coverage` joins the `lint` line and the check set.

Rejected: exception rows for the duplicated rumours (they are a bug, not a note); keeping the invented ids and only translating the 29 the pairing missed; leaving the choice-3/4 swap to a later pass (the English Choice prompt settles it).

Consequences: aligned.tsv 45645 -> 45534 rows, 173 keys added, 284 removed, 2 corrected, no row changed partner; five stale term exceptions retired; coverage 0/0/0 with the two kept rows unchanged; topic-graph 0/0 after three accepted English-accident rows and 42 stale exception rows re-keyed or dropped; 7 spell-allow words; 337 tests. Open: the same invented-id shape survives in the Spanish Bloodmoon rumours (33), the two museum blade records (8 each) and, far wider, 335 renamed topics whose English original the Tribunal and Bloodmoon plugins never delete (STATUS deferred); the next check covers both. The 21 new GameSetting strings are sentence case while their upstream neighbours are Title Case; the sweep is a separate decision.

## DEC-0180. A renamed topic must delete the English one, and an added line must take its id (2026-09-11)

Context: TOOL-0179's first reading was 7 duplicate lines and 335 registry rows whose English topic is still live. The player gets those lines twice, once untranslated, and sees both topic names in the same conversation.

Decision: (1) The 7 lines take the English ids. The six Spanish `berserkers` entries translate the English topic one for one in order, so each takes its counterpart's id, prev/next chain and filter list and keeps the Spanish text and the translated cell names; the `Greeting 5` Dram Bero line takes 25222165362837925006, and its neighbours, which carried that id one link further down the chain, are re-linked to the master's. (2) The English original of a renamed topic is deleted: one DELETED Dialogue record per English topic id, in the Spanish plugin that translates the master owning the topic -- 175 Tribunal, 152 Bloodmoon, 6 Morrowind, 333 files for the 335 rows because `Favor` and `guard` carry a row per master. A deletion file holds that one record and nothing else: the engine sends an INFO following a DELETED DIAL into the previous topic. The files are numbered after the last file of their `NN_Dialogue` directory, so no existing file moves. (3) A topic is only erased once every English info of it is confirmed present under the Spanish partner topic, and only when no Spanish plugin declares that id itself.

Rejected: exception rows for the renamed topics (a second live topic is a bug, not a note); renumbering the Dialogue directories so the deletions sit beside the topics they erase (it would rewrite three thousand paths to save nothing); keeping the invented ids and deleting the English infos one by one (a record per line where a record per topic does).

Consequences: `just dupes` 0/0/0, aligned.tsv unchanged at 45534 rows (7 keys added, 7 removed, none changed partner), the `ropa` stray exception re-keyed to the new `berserkers` id, topic-graph 0/0, coverage 0/0/0, 359 tests. The build round trip finds 1662 DELETED Dialogue records in the four plugins and none followed by an info. What stays by design: the 559 Correccion Quests twins that sit beside a DELETED stub of the master's id, and the 3073 entries of renamed topics whose English original is now erased.


## DEC-0183. The flame ammunition family says "de llamas" on every rung (2026-09-11)

Context: DEC-0156(2) and DEC-0161 moved the Cruel, Dire and Wild rungs of the Flame weapons to "de llamas" and noted that the three base records still said "de fuego": Flame Bolt "Virote de fuego", Flame Arrow "Flecha de fuego", Flamestar "Estrella de fuego". Nine records said one thing and three the other.

Decision: the base rungs follow the family: "Virote de llamas", "Flecha de llamas", "Estrella de llamas". The English keeps Flame and Fire apart, and so does the Spanish: Fireblade stays "Cuchilla de fuego". The Spell `flamebolt` "Llamarada" and the three Flamebolt rings that cast it are a different family (entry DEC-0035) and stay.

Rejected: moving every rung to "de fuego" (three records against nine, and it would erase the Flame/Fire distinction the English draws).

Consequences: 3 Weapon names in `14_Weapon.json` plus the `_note` on `flame_bolt`; `flamebolt.legacy` accepts "Virote de llamas" and rejects "Virote de fuego"; the one prose hit, "hechizos de flecha de fuego de Barenziah" in the Barenziah biography, is a spell in a story and stays; lint name rows 0, checks green; the deferred item is closed.

## DEC-0184. GameSetting string values take sentence case (2026-09-11)

Context: pass 4 (entry DEC-0026) converted every `name` field from upstream Title Case to sentence case but never walked the GameSetting `value.data` strings, whose exception-table row said they needed their own review. Some 318 labels of menus, buttons, stat screens and magic effects still read "Clase de Armadura", "Correr Siempre", "Escudo de Hielo", beside the 21 settings translated on 2026-09-10 in sentence case and the spell names that entry DEC-0152 already lowercased.

Decision: interface labels are ordinary Spanish and follow the names rule: the first word of each sentence and proper nouns keep their capital, nothing else. `scripts/gmst_case.py` runs them through pass 4's `convert` with the same proper-noun and exception tables, splitting a value into sentences and lines first so every sentence keeps its first word, lowercasing capitalized articles and prepositions mid-sentence, and casing hyphenated compounds part by part. Two families are kept by a new `gmst` exception kind (a regex over the setting id): the 142 `sKeyName_` key caps, which are what is printed on a key, and `sStartCell`/`sStartCellError`, which carry the cell name "Caverna del Encarnado" verbatim. `sDefaultCellname` "Tierra salvaje" is a common noun phrase, not a place name. Skill, attribute and effect names are recased, not reworded. Xbox and Warnings (the file name Warnings.txt) join the proper-noun table.

Rejected: rewording while recasing ("Fuerza de voluntad", "Editar nota" for the untranslated sEditNote, "Habilidades mayores/menores"): each is a separate wording call, listed in STATUS; recasing the five topic ids that quote a converted label (`Intervención Divina`, `Armadura Ligera sanguínea`, ...): a `rename_topic.py` decision, deferred with the 11 lines and one AddTopic that keep the old casing to keep the link alive.

Consequences: 318 strings (314 Morrowind, 4 Bloodmoon); 13 prose quotations that pass 4 had left in Title Case fixed (6 skill descriptions, 6 book lines, 1 class description); the exception table's policy row flipped to convert; `tests/test_gmst_case.py` (17 tests, 406 in all); a second dry run reports 0; lint name rows 0, checks green.

## DEC-0185. Topic-id cleanup: casing, accents, the spear, Reavers "Asoladores", Skaalara kept (2026-09-11)

Context: entries DEC-0173 and DEC-0184 left a cluster of topic-id items in STATUS: five ids that quote a label in Title Case, two ids without accents, the spear topic that did not match its weapon, the Bloodmoon `Reavers` topic on its English id, and the Spanish-only `Tumbas de Skaalara`.

Decision: (1) Topic ids take sentence case and follow the English id's own first capital: `pociones de restaurar salud`, `poción de curar enfermedad común`, `pergaminos de intervención divina`, `Intervención divina`, `Armadura ligera sanguínea`, `luchar contra mí`, `Último enano vivo`; `Lanza de la Piedad Amarga` becomes `Lanza de la amarga piedad`, the weapon's name. (2) Reavers, the Bloodmoon out-islander faction, is "Asoladores" (owner's word: less literal than the corpus's "asaltantes", and it keeps the menace); the six `bm_reaver_*` NPCs are "Asolador"; the gloss line says the word means 'saqueadores'. The vampire clan rank Reaver stays "Segador", a different sense, recorded as a qualified alternative on `reaver.npc`; the generic "old sea reaver" lines keep their pirate wording. The English `Reavers` topic is erased by a one-record DELETED Dialogue file (entry DEC-0180). (3) `Tumbas de Skaalara` stays as a Spanish-only topic with a registry note. (4) The `Hands` item was already closed by run C03 (`las Manos`).

Rejected: "Asaltantes" for Reavers (literal, already the raider word, and the gloss became its own topic id); recasing the topic ids by hand (every rename goes through `rename_topic.py`).

Consequences: 9 renames through `scripts/rename_topic.py`, 9 registry rows, 3 AddTopic call sites, 21 dialogue lines recased or reworded plus the gloss line; `topic-graph-keep.tsv` loses the `Last Living Dwarf` row and `topic-collisions-ok.tsv` the two `lanza` rows, the Reavers row re-keyed; new term `reaver.npc`; topic-graph 0/0, topics 0 problems, dupes 0/0/0, coverage 0/0/0, 406 tests.

## DEC-0186. Small wording cleanup: willpower, major and minor skills, wise women, the cilicio, two mistranslations, Sermon 13 (2026-09-11)

Context: owner calls collected during the GameSetting casing sweep (entry DEC-0184) and the leftovers of entries DEC-0063(3) and DEC-0173.

Decision: (1) Willpower is "Fuerza de voluntad" (the label had dropped the preposition; the effect descriptions already had it); sEditNote, still English, is "Editar nota"; Major and Minor Skills are "Habilidades mayores" and "menores" on the four labels and the two slot-assignment messages, the usual Spanish pair, replacing "primarias/secundarias". (2) "mujer sabia" follows the English's own case per line, as entry DEC-0063(3) said: 13 records lowercased where the English writes "wise woman", one of them a line that mixes both. The other direction is empty: every lowercase Spanish line has a lowercase English one, and the two Class records stay "Mujer sabia" as class names in sentence case. The item is closed. (3) Cilicio is masculine: "el cilicio de San Aralor" in the three TT_HairShirt journal lines. (4) "The one-time pledge of 50 gold" is "el donativo único de 50 de oro", matching the sibling line; "taken their toll on you" is "te ha pasado factura" on the line and its identical twin. (5) Sermon 13 takes the single-quote shape of the other 36 Lessons volumes (entry DEC-0158); the edit was made by hand because the sermons sit in `variety-keep.txt`. (6) The "armor eater" item was stale: the spell is already "Comearmaduras" (entry DEC-0152).

Rejected: keeping "primarias/secundarias" for consistency with the old labels (the wording was upstream's, not a decision); rewording "Fuerza voluntad" to a one-word attribute (nothing natural exists).

Consequences: 31 field edits in 16 files (8 GameSettings, 14 wise-woman lines across Morrowind and Correccion Quests, 5 cilicio lines, 3 mistranslation lines, 1 book); no term edits; checks green.

## DEC-0187. The English-named cells that are not deletion records are all correct: 92 door overrides and 17 no-op headers (2026-09-11)

Context: DEC-0162 established that 1196 English-named cell files under
`src/*/*_Cell/` are DELETED deletion records -- the mechanism that retires an
English master interior so a Spanish-named twin replaces it -- and left the
other two groups for a cell-name pass: 92 English-named cells that still carry
references and 17 empty ones without the flag. Both were recomputed against
`tmp/en/*.json` (1423 named master cells, 2813 Spanish Cell records) and the
counts reproduce exactly.

Finding: (1) Every one of the 92 is a cell whose name is a proper place name
identical in Spanish -- 67 named exterior squares (Balmora, Vivec, Sadrith
Mora, Seyda Neen, Ald-ruhn...) and 25 ruin interiors (Ainab, Tukushapal,
Corprusarium, Norenen-dur...). They carry content because they are partial
overrides that retarget doors: 84 hold nothing but references whose only
difference from the master's is `destination.cell`, now naming the
Spanish-renamed interior behind the door ("Ainab, Shrine" ->
"Ainab, Santuario"), and the remaining 8 add a position nudge on a stronghold
door (Marandus, Hlormaren) or doors the master keeps in a neighbouring square
of the same named exterior (Ebonheart, Ald-ruhn, Seyda Neen, Khuul). Deleting
or renaming any of them would unhook the Spanish interiors from their doors.
(2) The 17 empty files are header-only overrides of cells the tree never
renamed, so no twin exists for them to retire: 12 Bloodmoon interiors with
bare Nordic names (Benkongerike, Bjorn, Fjell, Frossel, Frykte, Gronn, Legge,
Rimhull, Sjobal, Skygge, Solvjord, Thirsk -- the Solstheim cells whose English
name has a generic head noun did get translated, "Solstheim, Túmulo
Bloodskal"), the two developer cells `Draugr Test` and `Mark's Script Testing
Cell`, and the three vanilla dummies `Solstheim`, `Mournhold` and
`Sotha Sil,`. 15 restate the master's header byte for byte; the two Tribunal
dummies differ only in the unused interior grid field. They change nothing in
game: `Store<ESM::Cell>::load` overwrites only `mName` and `mData` on an
existing cell and `Cell::postLoad` appends the plugin's reference context to
`mContextList`, so an override with no references adds none and hides none
(`apps/openmw/mwworld/store.cpp:643-693`,
`components/esm3/loadcell.cpp:187-192`, openmw-0.51.0 f4bec414). (3) There is
no stray live duplicate: no exterior grid carries two live cell names, and no
live English-named interior shares references with a Spanish-named one. (4) A
sweep of all 1326 live cell names for English words returns only Spanish false
positives (Interior, Exterior, Plaza, Canal), so no cell name in the tree is
left untranslated.

Decision: no cell is renamed and no deletion record is added; the 92 and the
17 stay exactly as they are, and DEC-0162's two open groups are closed.
A cell whose English name is a bare proper noun (a Nordic barrow, a Dunmer
ruin, a settlement) keeps that name in Spanish; only a name with a generic
head noun is translated. Separately, the casing item recorded in run 21 is
settled by the tree's own convention: cell names are title case and the
`de(l) + title-holder` shape keeps its capital (`del Ashkhan`, `del
Gobernador`, `del Rey`, `del Canónigo`), so the cell stays "Vivec, Oficinas
del Canónigo" and the seven prose lines that named it in lower case now carry
it verbatim.

Rejected: deleting the 17 empty overrides as no-ops (the same tidying
DEC-0162 withdrew for the deletion records, and an unverifiable change to
the plugin's record set for no player-visible gain); lowercasing the cell to
"Vivec, Oficinas del canónigo" to match the prose (it would put cell names on
the prose register and break with every other title-holder cell name);
recasing "las oficinas del Censo e Impuestos" in two Seyda Neen lines to match
its cell (the English prose is plural and lower case there too, so the Spanish
is following its original).

Consequences: 7 dialogue fields edited in 2 files
(`31_Dialogue/2882_Mehra_Milo.json` x6, `31_Dialogue/2063_pequeño_consejo.json`
x1); no cell record touched, `rename_cell.py` not needed. Two STATUS deferred
items removed ("English-named cell files", "Cell casing"). Evidence in
`tmp/cells/` and `scratch/20260911-cells-report.md`.
`sh scripts/pass6/checks.sh` all passed.

Status: applied.

## DEC-0188. The September 4 book notes are closed into the books brief (2026-09-11)

Context: the two notes of the September 4 book pass
(`scratch/20260904-book-disputes.md`, `scratch/20260904-book-oneoffs.md`)
were the last thing the STATUS "Books" deferred bullet pointed at. Their
13 disputes and 67 corrections were applied under entry DEC-0042, and the three
scripted one-offs under entry DEC-0049 (6), (7) and (8), but six items were
explicitly parked "for the books batch" and had no home once books run 03
resumed: the invoice and recipe list lines (owner question 3), the two
deferred Heartwight `prose-ok` rows, the rank residue in
`bk_a1_1_packagedecoded`, a month residue, two recorded-but-unfixed
meaning errors, and the unfinished `bk_Artifacts_Tamriel` /
`bk_Yagrum's_Book` unification.

Decision: the six become rules of `scratch/20260909-books-brief.md`
("Carried over from the September 4 pass"), each naming the records that
carry it, and are fixed as those records reach a run. Two of them settle a
rule rather than a record: a list line in an invoice, contract or recipe
is not a heading, so the item part follows the item record's name verbatim
and the rest of the line is sentence case (9 books, 28 lines); and the
`bk_Artifacts_Tamriel` / `bk_Yagrum's_Book` pair shares one text only from
the artifact list on, the two intro paragraphs staying different as entry
DEC-0050 wrote, so the brief's blanket "identical Spanish" is corrected. The
`atracar` -> `asaltar` lexicon row entry DEC-0042 announced is dropped: the one
robbery use was fixed by hand and the six survivors are all the nautical
sense. Triage in `scratch/20260911-book-notes-triage.md`.

Rejected: leaving the notes as the standing reference, which had a
resuming run read two September 4 working files to find six live rules;
and adding the `atracar` row for symmetry with entry DEC-0042, which would flag
six correct sentences and nothing else.

Consequences: `scratch/20260909-books-brief.md` gains one section; the
STATUS "Books" deferred bullet shrinks to the two open owner calls
("glorifica" versus "honra", and `bk_vivecs_plan`'s keep-listed Heartwight
row); `scratch/20260904-book-disputes.md` and
`scratch/20260904-book-oneoffs.md` are history, not a queue.


Status: applied (brief and STATUS); the record fixes land with their runs.

## DEC-0189. "killing" is not "asesinato": matar and dar muerte for the neutral verbs, asesinato for murder (2026-09-11)

Context: Run 21 deferred a note that the Redoran, Hlaalu and Temple lines
about law and honor rendered plain English "killing" as `asesinato`. A sweep
of `tmp/aligned.tsv` found the conflation was general: 224 rows said
`asesin*` where the English said no "murder", and 34 said `matar` where the
English said "murder". The English is careful about the difference, and the
game's law turns on it: the player kills Bolvyn Venim in a legal duel, the
Morag Tong kills under a writ for honorable execution, the Redoran rules
forbid murdering a kinsman but not fighting one, and a Redoran councilor says
"I do not care if it was a fair fight or foul" in the same breath as
"You have killed".

Decision: "Murder" and "assassin*" are `asesinato` / `asesinar` /
`asesino`. Plain "kill", "killed", "slay", "slain" is `matar` in the plain
register, `dar muerte` in the formal one (councilors, priests, the writ
journals), and `murió` / `muerto a manos de` where the English is passive and
the agent is incidental. A Morag Tong writ killing is an execution, never an
`asesinato`. Where the English word is "kill" but the narrated deed is plainly
a criminal murder -- the Vivec seven-victims quest, the Black Dart Gang, the
murder of Nerevar, Almalexia's killing of Sotha Sil, Llethan's death --
`asesinato` stays: the register, not the dictionary, decides. Agent nouns are
an exception in the other direction: Spanish has no neutral counterpart to
"killer", so `asesino` renders it wherever the speaker is condemning the
killing. 92 strings rewritten, 153 fields across 68 files.

Rejected: (1) Rendering every "kill" as `matar` mechanically: it would
have flattened the Vivec murder mystery and the Nerevar betrayal in the other
direction, and Spanish `matar` in "vengar su muerte" is weaker than what those
lines carry. (2) Renaming the topic ids that encode the old reading
(`Drerel fue asesinado`, `asesinado por los de tu clase`, `alguien
asesinado`): a topic rename rewrites every line that links it and is a
separate piece of work; the ids stay verbatim and the lines that carry them
stay in class (a). (3) Renaming the 12 `-slayer` weapon names in this run
(a naming-pass item, now in STATUS deferred).

Consequences: `matar` / `dar muerte` / `morir` is the default for the
English's neutral verbs; a reviewer who sees `asesinato` for a plain "kill"
should read the surrounding English before accepting it. The Morag Tong writ
journals now read "Le di muerte a X conforme al mandato de ejecución
honorable", first person like the rest of the entry. The three topic ids above
remain the one place the tree still says `asesinado` for `killed`.

Status: applied.

## DEC-0192. "fetcher" is "recadero", "s'wit" stays "s'wit": the Dunmer slurs settled (2026-09-11)

Context: "fetcher" is the Morrowind slur for a lackey, someone who fetches for their betters. The Spanish rendered it "entrometido" (a meddler, the wrong insult) in 29 records and as five other words elsewhere ("desgraciados", "bastardos", "bastardo barato", "idiota", "estúpido"). "s'wit" (Dunmeris for fool) was rendered five ways across 8 records ("S'wit", "villano", "inútil", "botarate", and dropped from both Dunmer "This is the end of you, s'wit" attack lines). "n'wah" was already verbatim in all 86 records. The owner raised the fetcher sense while reviewing the Argonian hit barks.

Decision: (1) "fetcher" is "recadero" (recadera, recaderos, recaderas) wherever it is a noun or a bark: an ordinary job word hurled as an insult, the way the English works, keeping the fetch-and-carry sense. 36 records swept, sentences re-read so the new word sits naturally ("ese recadero tacaño", "¡Estúpido recadero!"); where the current line had dropped the insult it is restored. "guar fetcher" stays "pastor de guars" (entry 508 point 6; term exception). (2) "s'wit" is kept verbatim, lower-case mid-sentence: it is Dunmeris vocabulary, not English, so like n'wah it reads as exotic, not untranslated. 7 records; the attack twins get their vocative back ("Este es tu fin, s'wit."). (3) In-world vocabulary carries no marker: no italics (nothing in the pipeline renders them), no asterisks (they would show in the UI and be spoken by the voice synthesis), no quotes. Terms `fetcher.slur` and `swit.slur`.

Rejected: "lacayo" (correct but a stock insult with no charm); "mandadero" (Mexican regionalism); "recadero" was kept although a Mexican reader may not know it, since the alternatives are regional too and the word is transparent in context; keeping "fetcher" untranslated (an English word would read as a translation gap, unlike n'wah); "entrometido" (meddler is a different insult).

Consequences: 43 records changed in 21 files (dialogue, one book, one Tribunal idle); 18 voiced clips need regenerating (Atk_DM005, DF005, DM003, DF003, RF004, WM002, WF002; Hlo_DM027, DF027; Hit_KF003, KM003, IF003, OM009, OF003, HF003, BM003, AF003; tIdl_DF013), tracked by `just voice-stale`.

## DEC-0194. Voice lines, mechanical pass: barks are sounds, onomatopoeia is Spanish, punctuation and accents settled (2026-09-11)

Context: a twelve-agent review of the 6002 voiced dialogue lines (greetings, attack, hit, flee, idle, thief and service barks; findings in `scratch/voice-review/`) flagged 729 rows. The 105 rows that need no translation judgment were applied first, on Sonnet: stage directions where a sound belongs ("Gemido.", "Gruñido.", "Tos.", "Silbido.", "Olfateo.", "Se aclara la garganta."), onomatopoeia that means something else in Spanish ("¡Ha!" with a silent h, "Hmmm" as pondering for a contemptuous "Hmph", Khajiit and vampire hisses rendered as grunts or laughter, "Oh-oh" for an assenting "Uh-huh", the sneeze as "CHHHÍSSSS"), and mechanics (missing accents, stray capitals after commas, ¿¡ opening the wrong clause, doubled spaces, "deber de" for obligation in the 18 Orc "Why should I speak with you, X?" greetings, gender slips on female speakers).

Decision: (1) A bark is something a mouth can shout. The English "Groan.", "Grunt.", "Cough.", "Whistle.", "Sniff.", "Clears throat." are Bethesda's script directions for the actor; the Spanish carries the sound the clip makes ("¡Nnngh!", "¡Ugh!", "¡Cof, cof!", "¡Fiu, fiu!", "¡Snif!", "Ejem."), varied across sibling records rather than one spelling for all. (2) Onomatopoeia is Spanish onomatopoeia: laughter is "ja", a hiss is "fsss" or "sssss", a sneeze is "¡Ah... ah... AH... ACHÍS!" in every one of its twins, contempt is "¡Bah!", assent is "Ajá.", pain is "¡Ay!". Grunts carried over as-is ("¡Ungh!", "¡Umph!") stay. (3) "deber de" marks supposition; obligation takes plain "deber" (18 records). (4) A tag question opens its own marks: "Buen tiempo, ¿verdad?". (5) "achís" joins the vosotros stop list in `scripts/variety.py`, which read the -ís ending as a verb.

Rejected: the reviewer's "¡Sssss!" for Hlo_AM021 (the owner chose "¡Hiss!" the same day, matching two Argonian siblings); "¡Grrr!" for two Khajiit growls (the settled term is "Grrrr"); "Venga" for "Come on then" (peninsular; "Vamos").

Consequences: 166 records changed in 7 files; 18 onomatopoeia added to `spell-allow.txt`; 9 rows found already fixed by another pass and skipped; the clips of every changed voiced record are stale (`just voice-stale`). The remaining 624 findings (sense, meaning, twin divergence, dialect) go through the batch loop with an Opus writer under `scratch/voice-review/judgment-brief.md`.

## DEC-0195. Voice lines, judgment pass: 964 flagged records rewritten to the ideal line, twelve disputes settled (2026-09-11)

Context: the review behind entry DEC-0194 left 624 findings that need translation judgment: wrong sense of an idiom ("On your way" as "Como quieras", "rough spell" as "duro ataque", "care for" as worry, "take a toll" as "tenerla tomada con"), dropped or replaced meaning ("You're trouble" as "Tienes problemas", "the lot of you" gone, the Sweetshare song with its candy turned into affection and its pronouns flipped), male/female twin pairs where one side was wrong, and peninsular forms ("¿De qué va esto?", "detened", "tener morro", "de esa guisa", leísmo). With twins, 964 records. The owner set the bar: the ideal line, not the least change that makes the upstream Spanish acceptable.

Decision: (1) The pass ran through the saved `translate-batches` workflow with an Opus writer and Opus verifier under `scratch/voice-review/judgment-brief.md`; the reviewer's proposal rode in each item's flags as the starting point, to be accepted, improved or replaced, never abandoned for the old line. 908 accepted, 44 corrected by the verifier (proper nouns restored: "Salón del Aguamiel", "Día de Santa Abundancia"; "pudín" to the dictionary "pudin"; dropped pronouns restored where the joke needs the referent; three out-of-scope restyles reverted), 12 disputed and settled by the owner: "artilugios" over "chismes" (gossip to a Mexican ear); "desdichados" over "miserables" (false friend); "Congélate el trasero" with a spell-allow line; "Una historia enredada acaba mal."; "Último enano vivo" keeps its capital as a topic id; "Largo de aquí, señora." because the line's filter is a female player and the Spanish clip will be voiced from our text; "¡Snif!" as in entry DEC-0194; "Abuelo Cabra" as a coined name; "Andando." for the Legion's "On your way."; the bacon twins aligned to "Tengo este pedazo de tocino atorado justo aquí, entre los dientes."; "No admitas debilidad ni falta." for the Ordinator precept. (2) Bethesda's own "Thirshk" in eight Nord lines is carried over, not corrected.

Rejected: keeping a current line because it was defensible (the owner's bar); the verifier's "Continúa tu camino" (longer than the bark, and "sigue tu camino" is a topic id); proposals that introduced peninsular forms ("a por", "cansino", "ojo avizor", "Venga"), replaced with neutral wording by the writer.

Consequences: 883 records changed in 12 files (81 no-ops where the proposal matched the live text); every changed voiced record's clip is stale, 14 of them already generated (`just voice-stale`). The voice review is closed: 729 findings, three commits (192 slurs, 194 mechanical, 195 judgment). Working files in `scratch/voice-review/` move to `scratch/archive/` with the next tidy.

## DEC-0200. The Morrowind layer carries every base-game record in its last expansion shape (2026-09-11)

Context: an ESP loads after every ESM. `Espanol - Morrowind.esp` re-declared 112 base-game records in their `Morrowind.esm` shape, and Tribunal.esm or Bloodmoon.esm had patched each of them since, so the plugin silently undid the patch: 39 silver weapons lost Bloodmoon's `SILVER` flag (they did not count as silver against werewolves), 17 summoned creatures lost their sound, six scripts lost expansion fixes (`CavernIncarnateDoor`'s journal gate, `CharGen_ring_keley`'s button wait, `VampireCheck`'s werewolf guards, `treboniusScript`'s rank, `Float`/`SignRotate`'s `SetAtStart`), 34 werewolf GameSettings, three female cuirass parts, NPC inventories, lights, containers, a door and a relic. The same mechanism wipes the journal titles and finished flags that Correccion Quests restores (research note of 2026-09-09, section 3).

Decision: (1) Every record the Morrowind layer overrides starts from the last-loaded master's version and carries only the translation on top: names, text, script strings, translated cell names in scripts. Non-text fields take the expansion value verbatim. (2) `scripts/check_esm_reverts.py` is the gate: it compares each non-Dialogue record against the last-loaded master and fails on any field that matches an earlier master instead; it skips Cell, PathGrid and Landscape, whose references merge additively. (3) The six placeholder GameSettings Bloodmoon fills in are settled with it: `sMagicCreature01-03ID` take the creature ids, `sEffectSummonCreature01-03` are translated in the file's `Invocar`/`Llamar` style, and `sEffectSummonFabricant`, the same placeholder shape from Tribunal, becomes "Invocar fabricado". (4) Compiled bytecode is not touched: tes3conv never recompiles and OpenMW compiles from the source text.

Rejected: dropping the reverted records from the plugin (most carry a Spanish name and must stay); recompiling bytecode by hand; "correcting" Tribunal's duplicate `PCRaiseRank` in `treboniusScript` (vanilla with the expansions runs it, faithfulness wins).

Consequences: 125 fields in 10 files of `src/Espanol - Morrowind/`, 0 reverts in all four plugins, silver dagger `IGNORES_NORMAL_WEAPON_RESISTANCE | SILVER`. Left as text divergences to judge separately: `DetectAnimal`'s long description (Bloodmoon shortens it), six Dwemer activators whose name Bloodmoon blanks and we keep, `sLoadingMessage2/3` ("Cargando interior/exterior" against "Loading Area"), and `LorkhanHeart`'s missing `CellChanged` wrappers, which no master explains. STATUS run E01.

## DEC-0202. Correccion Quests is folded into the three plugins and retired (2026-09-11)

Context: the fourth plugin was not a quest-text mod. Morrowind.esm carries no journal metadata; Tribunal.esm and Bloodmoon.esm re-save the whole base-game journal to add quest titles and Finished flags, and `Espanol - Morrowind.esp`, loading after every ESM, overrode those journal entries in the flagless Morrowind.esm shape and wiped them. Correccion Quests put them back: 888 overrides restoring `quest_state` and the journal index, 558 deletions of the vanilla-id title record the Bloodmoon plugin carries plus 558 titles re-added under its own ids, and one new entry. All 559 topics are base-game quests. The two copies of each title had drifted 32 ways (entry DEC-0081 was this surfacing on 8 of them).

Decision: (1) The overrides are applied to the record that already carries the id in the parent plugin (885 Morrowind, 1 Tribunal, 1 Bloodmoon; `DA_Mephala` 2039573792836428252, declared only by Bloodmoon.esm, is added to the Bloodmoon plugin). Every non-title info id that was live stays live under the same id: saved games look journal entries up by id (`apps/openmw/mwdialogue/quest.cpp:70-80`, `journalentry.cpp:42`, f4bec414). The A1_6_AddhiranirrInformant twin at index 45 moves to the Morrowind plugin as it is. (2) Titles go on the vanilla-id Name record in both the Tribunal and the Bloodmoon plugin, so an install with either expansion keeps them; a title is found by its flag, not its id (`quest.cpp:35-45`), so the 558 CQ ids are dropped with the 558 deletions. Where the copies disagreed the live (CQ) text wins, with one exception: `MV_MissingCompanion` keeps "sabuesos nix", the current `nix-hound` term (entry DEC-0161), not CQ's pre-161 "sabuesos de la nada". `VA_VampChild`, whose title record is flagless even in the English masters, gets its Name flag back instead of a delete-and-re-add. (3) The plugin, its release content line, and every script path that existed only for its shape go: `align.rename_stubs` and `PATCH` (proven to change no aligned.tsv row), the patch-plugin branches in `topics.py`, the `cq-journal` units in `prose_report.py`.

Rejected: keeping the titles in Bloodmoon.esp only (a Tribunal-only install would lose them); parking the A1_6 twin in the Bloodmoon plugin to avoid a coverage-keep row (it is a Morrowind quest).

Consequences: proof by replay, `scratch/archive/20260911-cq-fold-replay.py`: the per-topic live title text and every live non-title entry (id, state, index, filters, text) are identical before and after, diff empty. aligned.tsv 45533 -> 44971 (559 CQ-only keys gone, 33 rows changed text: the 32 titles and `VA_VampCountess`), topics.tsv unchanged, all gates 0, 421 tests. Three plugins ship. STATUS run E02.

## DEC-0203. A renamed cell is emptied by its deleted references, and the Bloodmoon plugin now does that (2026-09-11)

Context: the ESM format keys a cell by name, so a Spanish name means a DELETED English cell record next to a Spanish clone. The Morrowind plugin deletes each of its 1021 renamed interiors with one DELETED reference per vanilla object (147194 of them). The Bloodmoon plugin deleted its 49 renamed interiors bare, with no reference list. Under OpenMW that empties nothing: `Store<ESM::Cell>` never overrides `eraseStatic` (`apps/openmw/mwworld/store.hpp:74`, class at `store.hpp:357`) and `Store<ESM::Cell>::load` (`store.cpp:652-726`) has inserted the cell and merged its references before the deleted flag is read (f4bec414). So 47 English-named interiors (Castle Karstaag's Banquet Hall, Hrothmund's Barrow, the Caves of Fjalding, Fort Frostmoth's Supply Room...) were live with 5281 vanilla objects in them, reachable by `coc`, Mark and Recall and any positioning script, and one Captain Carius line was filtered on the English "Fort Frostmoth, Supply Room" and could never fire.

Decision: (1) Every DELETED cell record carries the vanilla reference list in the Morrowind plugin's shape: the vanilla reference object, `deleted: true`, position and rotation zeroed, `mast_index` remapped to the plugin's own master list. The two Vor Lair cells are empty in vanilla and stay bare. (2) The Carius line filters on "Fuerte Frostmoth, Almacén". (3) The deleted reference lists are load-bearing and are never stripped for size; the research pass of 2026-09-09 that proposed stripping Morrowind's was wrong on this point and is recorded as such in its note.

Rejected: leaving the ghost cells because no door reaches them (scripts and console do); extending `rename_cell.py` for this one-off (it renames, it does not depopulate; a future rename of an expansion cell should be checked against this entry).

Consequences: 47 Cell files in `src/Espanol - Bloodmoon/23_Cell/` and one DialogueInfo; the built plugin's deleted-reference count equals the vanilla count for all 49 cells; a scan of speaker cells, `Cell`/`NotCell` filters, scripts, door destinations and pathgrids in all three plugins finds no other live use of the 49 English names. STATUS run E03. Not done, deferred with its reason in STATUS.md: dropping the 4574 records byte-identical to their last English master (1M of 43M) breaks `just coverage`, whose field pairing reads a missing Spanish record as 2727 untranslated fields, and making the gate accept absence would also hide real gaps.

## DEC-0204. A base-game record lives in the Morrowind plugin only; the no-op copies stay until coverage is closed (2026-09-11)

Context: the Tribunal plugin carried 42 records that vanilla defines only in Morrowind.esm (25 MiscItem, 7 Light, 6 Container, 4 Activator: bottles, goblets, candles, a pantry key) and the Bloodmoon plugin carried `sDefaultCellname`. Every one duplicated a byte-identical record in the Morrowind plugin, so they translated nothing and were one more copy that could drift (entry DEC-0202's 32 title divergences were that pattern). Separately, the research of 2026-09-09 counted 4574 records in the three plugins byte-identical to their last English master.

Decision: (1) A record vanilla defines only in Morrowind.esm is overridden only by the Morrowind plugin; the 43 expansion copies are deleted. The 76 expansion-only GameSettings the Morrowind plugin carries (werewolf stats, companion share, summons) stay where they are: that plugin masters Morrowind.esm alone but a GameSetting needs no master, and moving them buys nothing. (2) The 4574 no-op records stay in place until the coverage pass (item 1 of the format review, "is everything translated") is closed. Deleting them fails `just coverage` with 2727 en-only fields because the gate pairs records field by field, and a gate that accepted absence would also stop seeing an untranslated name that happens to be absent. Revisit once coverage is settled on other evidence. Owner's call, 2026-09-11.

Rejected: teaching `coverage.py` that a record identical to its last master needs no override (loses the gate's only view of untranslated proper names); a reviewed-identical list (thousands of rows to say what the copies already say).

Consequences: 5 files, 43 records removed, no shadowed copy with differing text remains in the three plugins, `check_esm_reverts.py` 0, all gates 0, 421 tests. STATUS run E04. This closes the seven-step format review: 1 (entry DEC-0200), 2 (202), 3 (203), 4 (180), 6 (this entry), 7 (TOOL-0201) done; 5 deferred here.

## DEC-0205. The last master is the source on the text side too: DetectAnimal, the Dwemer sound props, LorkhanHeart (2026-09-11)

Context: entry DEC-0200 rebased the data fields of 112 records onto their last expansion shape and left three text-side divergences to judge. `DetectAnimal`'s description translated Morrowind.esm's wrong list (humanoids, plants, vampires) that Bloodmoon.esm cut to "all classes of monsters". Six Dwemer machinery activators (`furn_dwrv_*`, `a_light_dw_neon`) kept "Extraño aparato de vapor" and the like although Tribunal.esm blanks their names: they are script props that only carry `Sound_Machinery`, `Sound_Steam` or `TelVosTeleport1`, and an unnamed activator shows no tooltip or crosshair highlight, which is what Bethesda wanted once the same props filled Bamz-Amschend. `LorkhanHeart` had lost the three `if ( CellChanged == 0 )` guards every master wraps around `PlayLoopSound3D`, since the initial import; without them the heart's loop can restart on the frame the player enters the chamber. The two loading messages Bloodmoon collapses to "Loading Area" are not read by OpenMW at all and stay "Cargando interior/exterior".

Decision: the description translates the Bloodmoon sentence; the six names are blank; the script is the Bloodmoon text with the five Say lines and "Cámara de Akulakhan" ported into it, bytecode untouched. Rule for the future: when a master rewrites a text we translated, the rewrite is the source; when a master blanks a name, ours is blank.

Rejected: keeping the fuller DetectAnimal text (it describes the effect wrongly); keeping the six tooltips as a courtesy (vanilla with the expansions has none, and no player with Tribunal can see ours).

Consequences: 3 files, 8 fields; `check_esm_reverts.py` 0, all gates 0, 421 tests. STATUS run E05.

## DEC-0206. Prefix links: five topic ids renamed, two verbs reworded, five content words accepted (2026-09-11)

Context: entry DEC-0064 settled the common-word topic ids the old whole-word scan could see. TOOL-0201 made `topic_collisions.py` model the engine (a topic paints wherever it starts a word, nothing required after), which exposed a second class: `deber` inside "deberías", `fe` inside "feliz", `lanza` inside "lanzar", `salud` inside "Saludos". Parity against the English masters holds (18.9% of engine hits are prefix links in Spanish, 15.5% in English), so the class as a whole is engine behaviour, but eight ids ran far above their English partner. Two engine facts sized the fix: a topic paints only in the window of an NPC who answers it (`apps/openmw/mwdialogue/dialoguemanagerimp.cpp:344-412`, f4bec414), so `deber` reaches one speaker, Sul-Matuul; and the same scan teaches the topic (`dialoguemanagerimp.cpp:117-125`), so a false hit hands the player a topic, which is why confined ids still matter.

Decision, under entry DEC-0064's policy. (1) Verb and short-word topics take the noun or qualified form the English allows, through `rename_topic.py`: `deber` -> `deberes`, `servir` -> `servir a Lord Dagoth` (the topic is Dagoth Ur's offer), `fe` -> `fe verdadera` (the Ordinators' "Tres dioses, Una Fe Verdadera"), `plan` -> `mi plan`, `autor` -> `un autor`. Each new id scores zero prefix hits over the corpus, and the lines its responders speak carry it verbatim so it is still learnable: Sul-Matuul's four duty lines say "deberes", Dagoth Odros's two lines "servir a Lord Dagoth", the Ordinator response "Ten fe verdadera en la ley", Tashpi Ashibael's line "Tal vez mi plan sirva...", Barenziah's line already said "Un autor". Journal and cell text keep the bare words. (2) Where the collision is the verb `lanzar` or `encantar` and never the topic, the line is reworded: 19 records ("un mago del Gremio de Magos" for "lanzador de hechizos", "conjurar" for "lanzar hechizos", "a quien los invoca" for "al lanzador", "Con mucho gusto" for "Me encantaría"). Lines where the word is the concept ("Entre las lanzas..."; the enchanter's "encantarlo") stay. (3) `guardia`, `salud`, `fuerza`, `ley`, `vocal`, `forastero`, `mercader`, `Imperial`, `sanador`, `mandato`, `pergamino`, `Orco`, `enfermedad` are accepted: their prefix hits are inflections of their own concept, or, for `salud`, a link from "Saludos" to the health stat that costs a rare misclick against six attribute lists made worse by "puntos de salud". Owner's call, 2026-09-11. No exception rows for them: `just topic-collisions` is a review list (entry DEC-0064), and `topic-collisions-ok.tsv` belongs to the `topic-graph` gate, where a row that excuses nothing is stale.

Rejected: rewording the 59 "deberías" strings instead of renaming `deber`; `la fe` and `la ley` (they prefix "la feria" and "la leyenda"); renaming `encantar` to `encantamiento` (85 prefix hits of its own); sweeping "lanzador" out of skill descriptions and lines no `lanza` responder can speak.

Consequences: `just topic-collisions` 2478 hits on 100 topics -> 1551 on 95; `topic-graph` 0/0 with five `*` keep rows for the English ids that keep linking where the Spanish no longer does (duty, faith, to serve, plan, author) and four stray rows; `plan` needed a DELETED stub for the English topic of the same name, which `rename_topic.py` did not emit (tooling follow-up). STATUS run E06.

## DEC-0208. The folded journal flags reviewed against the English: four fixed, nine kept (2026-09-11)

Context: entry DEC-0202 folded the upstream author's journal corrections into the plugins without judging the 69 that differ from vanilla. A replay of the load order against the last English master finds 14 live journal entries whose quest state or index differs (`scratch/archive/20260911-journal-flags-review.md`). The engine resolves a journal index to the first entry that carries it (`apps/openmw/mwdialogue/journalentry.cpp:87-99`, f4bec414), so a second entry at the same index never fires.

Decision: (1) The A1_6_AddhiranirrInformant twin at index 45 is deleted; it could never fire, so no save can name it, and its coverage-keep row goes with it. The vanilla entry at 45 and the Tribunal copy at 60 take the Finished flag Bloodmoon.esm gives them. (2) MV_AbusedHealer 75 loses the flag the author added on a side note (the quest resolves at 80 or 85). (3) MV_RichTrader 25 regains the flag the author dropped. (4) The nine remaining differences stay: they close a decline branch Bethesda left open (EB_Bone, EB_Invisible, EB_Unrequited, HH_EggMine, MV_BountyHunter), drop a redundant title (HR_Shurinbaal) or add the one VA_VampChild lacked. The 81 quests with no title and the two with two are vanilla's own state and are not touched.

Rejected: reverting all 69 to vanilla (most are real fixes); keeping the twin for save compatibility (it never fired).

Consequences: 4 files, 5 records; 14 -> 9 differences, all listed as kept in the review; gates 0, 426 tests. STATUS run E07.

## DEC-0209. "-slayer" is a weapon shape, "honors" is honrar, the Heartwight rows close (2026-09-11)

Context: the 12 `iron|silver|steel flameslayer|shardslayer|sparkslayer|viperslayer` weapons were "Asesina de ...", the kill/murder conflation of entry DEC-0188 carried into names. In the enchanted iron/silver/steel family the suffix names the weapon shape (Flamesword, Flameblade, Flamecleaver, Flameskewer, Flamemauler, Flameslayer), and every other member already reads "<weapon noun> de <material> <element>". The slayers are two-handed long blades and claymore is "Mandoble" (entry DEC-0019). Separately, 13 Book and Dialogue lines rendered English "honor(s)" with `glorificar`, which is to render glory to a god and inverts the sixth trial ("He honors blood of the tribe unmourned": the Incarnate pays a debt, the tribe is not glorified). And two `prose-ok.tsv` rows held Heartwight open "until the book pass" on records the pass never reaches.

Decision: (1) The slayers are "Mandoble de <material> abrasador / de esquirlas / de rayos" and "Mandoble de víbora de <material>"; term `slayer-weapon-suffix.weapon`. In the same family the silver viper weapons take the "de víbora" word order the iron and steel ones already had, `iron shardcleaver` becomes Partidora like every other cleaver, and `iron flamemauler` Almaina like every other mauler. `silver shardskewer` keeps its vanilla-typo English name. (2) Where the English says honor/honors/honored the Spanish says honrar; `glorificar` stays only for glorify/exalt/glory. "Unmourned" is "no llorada". `bk_fellowshiptemple`'s "bring luster to the Temple" is "dar lustre al Templo". (3) `bk_vivecs_plan` takes "cualquier espectro del Corazón que sobreviva" by hand, its `variety-keep.txt` row untouched; `bk_dagoth_urs_plans` names heartwights twice as a noun, so "seres del corazón" becomes "espectros del Corazón". Both prose-ok rows go.

Rejected: a Matalobos-style coinage (Mataserpientes, Matachispas); Viperslayer is a poison-enchanted blade, not a snake killer. Keeping `glorifica` for consistency with the one dialogue line that was itself deferred to this decision. Pulling `bk_vivecs_plan` off the keep list so a books run reaches it, which would hand Vivec's voice to a full rewrite for one phrase.

Consequences: 18 Weapon names, 9 Book records, 1 DialogueInfo (13 honors changed, 8 glorify kept), 1 term, 2 prose-ok rows; no prose quoted the old names; gates 0. STATUS run W01.

## DEC-0214. The 50 ratcheted glossary divergences in prose closed (2026-09-11)

Context: `just lint` reports a prose field whose Spanish does not use the decided Spanish form of an English term the field contains. The report was never gated (only name rows are) and `ratchet.tsv` pinned the backlog at 50 so it could not grow. The 50 were three different things wearing one shape: prose that genuinely missed a decided rendering, prose that was right because the English word was not the term, and prose that was right because the name it quotes is a width-forced abbreviation.

Decision: each of the 50 is closed by exactly one of three moves, chosen on the English. (1) 17 lines take the decided form: the hammer Sunder in `bk_fivesongsofkingwulfharth` (a `variety-keep.txt` record, one phrase edited by hand), the book titles quoted inside `bk_postingofthehunt` and `bk_fellowshiptemple`, the two Temple blessings in `bk_consolationsofprayer`, three Bloodmoon lines where the English says *magicka* and the Spanish said "magia" (entry DEC-0164), `nightblade`'s "close combat" ("cuerpo a cuerpo" belongs to the Hand-to-hand skill), and seven item or NPC names the prose paraphrased. (2) 29 scoped term exceptions record a divergence that is right: the English word in another sense (the verbs *sunder*, *hide*, *chills*; "on Morrowind"; the Great Houses as prose; lower-case *ship captain* and *guard captain*), an inventory-width abbreviation that prose spells out (the sanguine belts, the intervention scrolls, the Snow Prince's spear, Maryon's staff, the Fighters Guild charter), the three in-book title lines entry DEC-0157 already said would keep the full form their 31-character names dropped, and one structural case: `Karstangz-Bcharn` must keep the topic id "los dwemer" verbatim for the hyperlink the English offers (entry DEC-0163). (3) Where the only difference was number, the term gains the plural Spanish form rather than an exception per record: "Fantasmas ancestrales" and "Centuriones araña", the forms the corpus already uses.

Rejected: one exception per inflected plural, which would record nothing and go stale as soon as the singular appeared. Contracting "el cohesor de los dwemer" to the name "Cohesor dwemer", which reads better and silently drops a link the English makes. Rewriting the three in-book title lines to the shortened names, which would make the book read worse to satisfy a check that measures a width limit, not a translation.

Consequences: 17 prose fields in 13 `src/` files, 29 exceptions and 2 plural forms in `terms/core/collection.json`; `lint` 50 divergences -> 0 and `ratchet.tsv` lint.prose_issues 50 -> 0, so the metric is now a floor at zero; gates 0. STATUS run L02.

## DEC-0215. The Vivec district signs carry their cells' names (2026-09-23)

Context: the cleanup audit (`scratch/2026-09-23-cleanup-audit.md`, class 1) found three Vivec sign activators whose names differed from the cells they mark, so the player read one name on the sign and another on entering.

Decision: a sign names its cell verbatim (entry DEC-0014): `Ex_V_sign_fq_01` "Cuartel Extranjero", `Ex_V_sign_hallj_01` "Sala de la Justicia", `Ex_V_sign_hallw_01` "Sala de la Sabiduría". Owner's call, 2026-09-23.

Rejected: "Barrio extranjero", "Sala de justicia", "Sala de sabiduría" (they break the sign-to-cell match); the audit's "Cantón Extranjero", a misreading of the cell name.

Consequences: 3 Activator names. STATUS run RUN-A11.

## DEC-0216. The Lord birthsign is "El Señor" (2026-09-23)

Context: the Trollkin birthsign was "El Lord", an untranslated English word on the character-creation screen every player sees.

Decision: the birthsign's name and description and its mentions in `bk_firmament` say "El Señor" ("el Corcel y el Señor", "La Estación del Señor"). "Lord" as a title of rank (Lord Dagoth, the Lord of a house) is a different word and is not touched by this entry. Owner's call, 2026-09-23.

Rejected: "El Lord".

Consequences: 1 Birthsign, 1 Book. STATUS run RUN-A12.

## DEC-0217. Thousands follow the RAE rule, with a plain space (2026-09-23)

Context: about 85 amounts mixed "1.000", "2000" and "10000", sometimes within one quest family. The target is Latin American Spanish in general, where the point and the comma each mislead half the readers.

Decision: up to four digits take no separator ("1000 septims"); five or more are grouped in threes with a space ("30 000 de oro"). The RAE prefers a no-break space, but OpenMW's bitmap-font loader reports U+00A0 unavailable in the Morrowind .fnt fonts (`components/fontloader/fontloader.cpp:550`, f4bec41), so a plain space is used. Years and era dates ("3E 427"), ids, colour codes and script code are never changed. Owner's call, 2026-09-23.

Rejected: the point ("30.000", Spain and the Southern Cone); the comma ("30,000", Mexico and Central America); U+00A0 (not drawn by the font).

Consequences: 80 dialogue and journal lines, 5 books. STATUS runs RUN-A30, RUN-A31.

## DEC-0218. A record's name follows its cited name when topic and prose agree (2026-09-23)

Context: a handful of item names differed from the name every quest line, journal entry and topic used for them, so the player carried "Manto de aflicción" while the quest asked for "Manto de la tragedia".

Decision: where the topic and the prose agree, the record follows them (the inverse of entry DEC-0052(6), which covers prose that strays from a settled record). Mantle of Woe is "Manto de la tragedia"; Pyroil Tar "Alquitrán de Pyroil"; the Mage and Thief rings "Anillo de mago" / "Anillo de ladrón", matching "Anillo de luchador" ("del mago" read as one particular mage's ring). The Telvanni Sorcerer banner is "Hechicero Telvanni": Sorcerer is the class Hechicero, and brujo is the Mages Guild Warlock rank.

Rejected: rewording six to twenty-seven prose lines and a topic to match one record.

Consequences: 5 names. STATUS runs RUN-A25, RUN-A26, RUN-A27, RUN-A28.

## DEC-0219. Rank greetings use the Faction record's rank (2026-09-23)

Context: about 50 rank greetings, mostly in Tribunal's Hello topic, named ranks the Faction records do not have ("Archimaestro", "Siervo", "Sapo") or swapped two ("mago"/"hechicero").

Decision: a greeting names the Faction record's rank, lower case after a comma and capitalised only at the start of a sentence. The Morag Tong is feminine throughout ("la Morag Tong"). Redoran's House Father, Brother and Cousin are "Padre/Hermano/Primo de la Casa de Redoran", because "Casa Redoran" would link the House Redoran topic in greetings whose speakers do not answer it. The Morag Tong thralls are "esclavo", "esclavo blanco", "esclavo ciego" (entry DEC-0072(3)); where that links Falura Llervu's "esclavo" topic, the three lines are listed in `topic-collisions-ok.tsv` (orchestrator-accepted: the rank word is the concept).

Rejected: keeping "Siervo" to dodge the link, which would reopen the rank-name split this entry closes.

Consequences: 53 DialogueInfo lines, 3 exception rows. STATUS runs RUN-A20, RUN-A21, RUN-A22, RUN-A23.

## DEC-0220. Anareren's quest blade is "Tanto diabólico de Anareren" (2026-09-23)

Context: the owner first chose "Tanto maligno" for the Devil Tanto to match its topic. The sweep found "Tanto maligno" is already the Fiend Tanto, and the topic names the quest item `devil_tanto_tgamg`, not the generic weapon.

Decision: Devil is "diabólico" and Fiend is "maligno" throughout. The topic becomes "Tanto diabólico de Anareren" and its quest lines and journal follow; `devil tanto` stays "Tanto diabólico", `fiend tanto` stays "Tanto maligno". Owner's call, 2026-09-23, replacing the first one.

Rejected: renaming only the quest item to "Tanto maligno de Anareren", which puts the Fiend word on a Devil weapon.

Consequences: 1 topic, 9 lines. STATUS run RUN-A35.

## DEC-0221. The Enchant skill is "Encantamiento" (2026-09-23)

Context: GMST `sSkillEnchant` was the verb "Encantar" while every other skill name is a noun and six spells already said "encantamiento".

Decision: the skill is "Encantamiento". The Enchanting menu title (`sEnchanting`) stays "Encantar", an action. Prose naming the skill follows, except where the verb is the hyperlink to the topic `encantar` (the skill lists in Requisitos and disciplinas de mago) and the four "tu habilidad de encantar" lines, where "encantamiento" would add a link the English lacks; the verb reads correctly there. Owner's call, 2026-09-23 (the exceptions are the orchestrator's, on topic-graph evidence).

Rejected: the six spells to "encantar" ("Fortalecer hab. encantar").

Consequences: 1 GMST, 1 topic line. STATUS run RUN-A36.

## DEC-0222. Rally is "Envalentonar" (2026-09-23)

Context: Rally Creature/Humanoid was "Tranquilizar", a near synonym of Calm's "Calmar", for an effect that does the opposite (it lowers the target's flee rating).

Decision: "Envalentonar criatura", "Envalentonar humanoide", "Envalentonar bestia" in the GMSTs, spells and prose listing the effects; the spell "Rallying Touch" is "Toque envalentonador". Owner's call, 2026-09-23.

Rejected: "Enardecer" (too close to Frenzy's "Enfurecer"); keeping "Tranquilizar".

Consequences: 2 GMSTs, 3 spells, 7 lines. STATUS run RUN-A37.

## DEC-0224. Rogue Telvanni are "Telvanni renegados"; the Archcanon is "el canónigo supremo" (2026-09-23)

Context: review R3 found "pícaros Telvanni" in about 25 lines and a topic; every English use means the chartless settlements, and "pícaro" reads as a trickster or the Rogue class (the precedent is `rogue-necromancer.npc`, "Nigromante renegado"). Review R4 found Tribunal's "señor Archcanon" untranslated in 17 lines and a cell, while Morrowind says "canónigo supremo" more than 60 times.

Decision: (1) "Rogue Telvanni" is "Telvanni renegados", topic and prose; the real rogue sense ("the most subtle rogue") keeps "pícaro". (2) The Archcanon is "el canónigo supremo", lower case in prose, with no "señor"; his office cell is "Templo de Mournhold: Oficina del canónigo supremo" (entry DEC-0072: no English word survives in a title). (3) Topics that reached their prose only through a different name take the prose's settled form: "bit of misinformation" is "información errónea" (it meant a lack of information), the disease topics are "Articulación pétrea" and "Sorbeseso" (entry DEC-0158), "San Llothis" (a typo), "El fuego y la fe" (entry DEC-0157), "Mina de Dissapla" and "Mina de Elith-Pal" (their cells, entry DEC-0014), "Tribu no llorada" (entry DEC-0209).

Rejected: "pícaros Telvanni"; "señor canónigo supremo" (Saryoni is never "señor").

Consequences: 8 topic renames, 1 cell, about 90 lines; 17 topic-graph-keep rows retired as the links returned. STATUS runs RUN-A43, RUN-A44, RUN-A45, RUN-A46, RUN-A47, RUN-A48, RUN-A49, RUN-A50.

## DEC-0225. Potion names within 31 characters (2026-09-23)

Context: 40 potion names were cut mid-word ("asequibl", "exclu"), elided "de" to "d", or named the wrong effect ("Escudo de luz" for Lightning Shield).

Decision: a potion names its GMST effect ("Escudo eléctrico", "Visión nocturna"). When a family overflows, it drops "Poción de" for the whole family (Fortify and Restore already did); the shield families then take masculine grade words agreeing with escudo ("Escudo de fuego barato"). If a family still overflows, only the grade word is abbreviated, with the forms the family already used ("aseq.", "excl.", "calid."). Never "d" for "de", never a word cut mid-way.

Rejected: keeping "Poción de" and abbreviating the effect.

Consequences: 40 Alchemy names. STATUS run RUN-A45.

## DEC-0227. "General Quarters" is where people sleep, not a headquarters (2026-09-23)

Context: "Cuarteles Generales" (headquarters) rendered English "General Quarters" in two places: Tel Naga's shared rooms in Sadrith Mora and Fort Frostmoth's soldiers' quarters.

Decision: the rendering follows what the room is. Tel Naga's is "Aposentos Comunes", like the project's other living-quarters cells; Fort Frostmoth's, the garrison's sleeping hall, is "Barracones", like "Vivec, Barracones de Ordenanzas". Cells change through `rename_cell.py`; prose that names them follows.

Rejected: "Cuarteles Generales", a false friend.

Consequences: Tel Naga 1 cell, 3 filters, 2 lines (STATUS run RUN-A54); Fort Frostmoth in a later run.

## DEC-0233. Every arch- title takes "archi-": archicanónigo, archimaestro, arcipreste, archiordenanza (2026-09-23)

Context: entry DEC-0072(1) used "archi-" where Spanish has the word (Archimago, Archimagíster) and "supremo" where it does not, so the Redoran Archmaster stayed "Maestro supremo"; entry DEC-0224 settled the Archcanon as "el canónigo supremo". One English family, arch-, had two Spanish shapes: the Archcanon "canónigo supremo" (about 110 places, a cell and a topic), the Archmaster "maestro supremo" (23), the Archordinator "ordenanza supremo", the archpriest "sumo sacerdote" or "sacerdote supremo". Owner, Q8 of 2026-09-23.

Decision: (1) Every English "arch-" title takes "archi-"; Spanish's historical fused forms stay where they exist. Archcanon is "archicanónigo" (plural "archicanónigos"); Archmaster is "archimaestro", with "Archimaestro" as the Redoran rank name; Archordinator is "archiordenanza"; archpriest is "arcipreste"; Archbishop "arzobispo", Archmage "archimago" and Archmagister "Archimagíster" (plural "archimagísteres") stay. (2) Titles are lower case in running prose ("el archicanónigo Saryoni", "del archimaestro"), capitalized only at a sentence or line start or on a faction badge that follows its file's convention; no "señor" (entry DEC-0224). (3) "supremo" renders only an English "supreme", "chief" or "High" (dios supremo, consejo supremo, "gran consejero supremo" for Lord High Councilor), never an arch- title. (4) The office cell is "Templo de Mournhold: Oficina del archicanónigo" and the topic "meet the archcanon" is "reunirte con el archicanónigo", both through their rename scripts. This refines entry DEC-0072(1) and replaces entry DEC-0224(2)'s "canónigo supremo". (5) "Buoyant Armiger" keeps the corpus form "Boyantes Armiger" (66 uses against 2).

Rejected: "supremo" for arch-: an adjective of degree that reads "most exalted"; the upstream text's familiarity counts for less than keeping the English family together. The hybrid keeping "maestro supremo" for the Redoran Archmaster alone. "arzo-" coinages ("arzocanónigo"): a fossil form that survives only in arzobispo and is not productive.

Consequences: Archcanon 93 fields / 110 occurrences (4 variety-keep books by hand), 1 cell (1 path grid, 3 doors), 1 topic rename; Archmaster 21 records / 23 occurrences, including the Redoran rank name and the terms exception on 313688206680526677; archpriest 10 occurrences in 5 books; Archordinator 1; the Mages Guild "seis maestros supremos" missed by entry DEC-0072 is "archimagísteres". Spell-allow gains archicanónigo(s), archimaestro, archiordenanza, archimagísteres. 13 split files whose names outlived their cell or topic renames are renamed with git mv (built plugins byte-identical). STATUS runs RUN-A66, RUN-A67, RUN-A68, RUN-A69, RUN-A70.

## DEC-0235. Stray Mara and guar links: reword only where the line paints (2026-09-23)

Context: OpenMW links a topic id wherever it starts a word, case-insensitively, with no end-of-word check (`apps/openmw/mwdialogue/keywordsearch.cpp:36-63`, openmw f4bec414), and only in the window of an NPC who answers the topic (entry DEC-0206). So "Mara" paints "maravilla", "maravilloso" and "guar" paints "guarnición", "guarda", "guarida". The recount (scratch/20260923-topic-recount.md) found 86 Mara and 92 guar Spanish-only strays, but `topic_collisions.compatible` compares filters, not actors: a line with only a race filter counts as compatible with a faction-filtered response. Owner, Q1 of 2026-09-23.

Decision: (1) A Spanish-only stray is reworded only when an actual NPC can both say the line and answer the topic: English NPC race, class, faction, sex and placement cell tested against the line's filters and every response's filters (scratch/20260923-t47-resolve.py). Mara is answered by 16 Imperial Cult healers, monks and priests; guar by Llovyn Andus, Gudling the Rascal and Briring. (2) Voice lines (Hello, Idle, Attack, ...) never paint: the engine shows them as a subtitle message box (`apps/openmw/mwdialogue/dialoguemanagerimp.cpp:655-656`), not in the dialogue window. (3) The reword is a natural synonym for the context: "maravilloso" -> "magnífico"; "guarnición" -> "tropas", "cuartel", "destacamento", "puesto fronterizo"; "Guarda las distancias" -> "Mantén la distancia". (4) Lines that cannot paint, lines whose English links the same id as a prefix ("guard", "guars", "Maran", "Marayn") and protected names stay as they are.

Rejected: rewording all 178 Spanish-only strays: most never paint, and "maravilla" and "guarnición" are the right words there. Renaming the topics: "Mara" and "guar" are the English names. Reviewed ok rows for the remaining lines: `topic-graph` does not see prefix strays, so the rows would be stale.

Consequences: 13 lines, 15 edits; `just topic-collisions` 1949 -> 1937. Open: the cell "Ebonheart, Guarnición de la Legión Hawkmoth" still paints guar for Briring in 3 lines (160421721681293499, 243872450548217434, 716021976685527181); renaming it is an owner call. STATUS run RUN-A75.

## DEC-0236. Vivec canton interiors are "Vivec, <Cantón>, <Lugar>" (2026-09-23)

Context: a dialogue cell filter matches any cell whose name starts with it (`apps/openmw/mwdialogue/filter.cpp:196-203`, `ciStartsWith`, openmw f4bec414), and so does GetPCCell. In English "Vivec, Hlaalu" covers "Vivec, Hlaalu Treasury" and every other Hlaalu interior; the Spanish names put the canton last ("Vivec, Tesorería Hlaalu"), so the Spanish filter "Vivec, Hlaalu" fired only on the exterior canton. The same held for Redoran, Telvanni, San Delyn, San Olms and three Coliseo cells, and the Spanish "Vivec, Templo" wrongly covered "Vivec, Templo Hlaalu", "Templo Telvanni" and "Templo de San Olms". Found in audit T42 (RUN-A41). Owner, Q6 of 2026-09-23.

Decision: (1) A Vivec interior whose English name starts with a canton ("Hlaalu", "Redoran", "Telvanni", "St. Delyn", "St. Olms", "Arena", "Foreign Quarter") is named "Vivec, <Cantón>, <Lugar>", with the canton dropped from the place: "Vivec, Hlaalu, Tesorería", "Vivec, San Olms, Planta Central", "Vivec, Coliseo, Foso". This is the shape "Vivec, Coliseo, ..." and "Vivec, Cuartel Extranjero, ..." already had. (2) A sub-room follows its parent under the parent's filter: "Vivec, San Olms, Feudo Yngling, Sótano". (3) Interiors whose English name does not start with a canton keep their names ("Vivec, Albergue Temporal Telvanni", "Vivec, La Abadía de San Delyn el Sabio"). (4) Prose and signs that name a place ("la Tesorería Hlaalu") are not cell ids and keep the natural order.

Rejected: prefix-shaped Spanish names such as "Vivec, Hlaalu Tesorería": not Spanish word order. Widening the filters one by one: a filter cannot list several cells, and doing so would need one info per cell.

Consequences: 90 cells through `rename_cell.py --map` (scratch/20260923-t48-renames.tsv): 25 info cell filters, 4 Cell/NotCell ids, 21 Script literals, 2 AI packages, 286 door destinations, 90 path grids; 89 split files renamed with `git mv`. scratch/20260923-t48-parity.py reports no Vivec losses or gains. Open, the same bug outside Vivec (owner call): "Mournhold" (551 infos) misses the seven "Templo de Mournhold..." cells, "Caldera" misses "Mina de Caldera", "Ebonheart, Cámaras del Gran Consejo" misses its Torre, "Mournhold, Palacio Real" misses "Salón del Trono del Palacio Real". STATUS run RUN-A76.

## DEC-0237. The topic "Argonian" is "Argoniano" (2026-09-23)

Context: the race topic had kept its English id "Argonian", which Spanish prose never spells, so the link was lost in every line and eight keep rows said the rename was a topic-level decision (RUN-A49). The engine links an id where it starts a word, with no end check (`apps/openmw/mwdialogue/keywordsearch.cpp:36-63`), so "argoniano" links it, while "argoniana(s)" does not, and "argonianos" links the longer topic "Argonianos" (Argonians) first. Owner, Q7 of 2026-09-23.

Decision: (1) The topic is "Argoniano", renamed with rename_topic.py, with a DELETED stub for the English id (entry DEC-0180). It is capitalized like the other race topics (Bretón, Nórdico, Orco, Khajiita, Argonianos); entry DEC-0030's lower case is for demonyms in prose, and the engine matches ids case-insensitively. (2) A line is reworded to the singular where the singular is natural: "la población argoniana" -> "el pueblo argoniano", "los derechos de los argonianos" -> "los derechos del pueblo argoniano". (3) The feminine and plural lines stay and take keep rows: Okur is a woman ("la argoniana"), "las razas khajiita y argoniana" agrees with "razas", the title "La lujuriosa criada argoniana" is not reworded, and a plural "argonianos" links "Argonianos", which is what those sentences mean.

Rejected: rewording every line to the singular: it would misgender Okur and turn plurals into generic singulars no Spanish speaker uses. Keeping the English id: it links nowhere.

Consequences: 1 topic, 8 lines reworded (two twin groups), 3 stale keep rows deleted, 8 keep rows added, 5 kept rows re-noted. STATUS run RUN-A77.

## DEC-0239. Cell ids keep the English prefix coverage outside Vivec; the Hawkmoth garrison is a "Cuartel" (2026-09-23)

Context: a dialogue cell filter matches any cell whose name starts with it, case-insensitively (`apps/openmw/mwdialogue/filter.cpp:196-203`, `ciStartsWith`, openmw f4bec414), and GetPCCell does the same (`apps/openmw/mwscript/cellextensions.cpp:175`, `ciCompareLen` over the literal's length). Entry DEC-0236 gave the Vivec canton interiors the shape "Vivec, <Cantón>, <Lugar>" and left the same bug outside Vivec open: the English "Mournhold" (551 infos) covers the seven "Mournhold Temple..." cells, "Caldera" covers "Caldera Mine", "Ebonheart, Grand Council Chambers" covers its Tower, "Mournhold, Royal Palace" covers its Throne Room, and the English script devalFollow's `GetPCCell "Koal Cave"` covers "Koal Cave Entrance"; the Spanish names put the qualifier first ("Templo de Mournhold", "Mina de Caldera", "Entrada Cueva Koal"...), so the Spanish filters and literals missed them. Separately, the cell "Ebonheart, Guarnición de la Legión Hawkmoth" painted the topic guar for Briring in three lines (entry DEC-0235, Consequences). Owner, Q11 and Q12 of 2026-09-23.

Decision: (1) Entry DEC-0236's rule holds for every cell id: when an English filter or GetPCCell literal covers a cell by prefix, the Spanish id starts with the Spanish of that prefix, followed by ", <Parte>": "Mournhold, Templo" and "Mournhold, Templo, <Sala>" (Sótano, Salón de los Ministros, Capilla Magna, Enfermería, Oficina del archicanónigo, Recepción), "Caldera, Mina", "Ebonheart, Cámaras del Gran Consejo, Torre", "Mournhold, Palacio Real, Salón del Trono", "Cueva Koal, Entrada". This refines entry DEC-0236 and replaces entry DEC-0233(4)'s office cell name "Templo de Mournhold: Oficina del archicanónigo". (2) A Spanish filter or literal covers exactly the cells its English covers: a script whose English literal names a wider prefix keeps it wide ("Vivec, Arena" is "Vivec, Coliseo", not "Vivec, Coliseo, Foso"). Parity is checked by scratch/20260923-t52-parity.py (dialogue filters and every GetPCCell literal in Script text and result scripts). (3) The Hawkmoth Legion Garrison is "Ebonheart, Cuartel de la Legión Hawkmoth"; prose that names the place says "el cuartel de la Legión Hawkmoth", lower case. The verb phrase "tiene guarnición" (English "is garrisoned") is not the place and stays. (4) Prose, books and signs that name a place keep natural word order (entry DEC-0236(4)); only cell ids change shape, and prose that quotes the Temple office keeps natural Spanish.

Rejected: keeping "Templo de Mournhold: <Sala>" (entry DEC-0233(4)) and widening the filters instead: a filter names one prefix, and "Mournhold" answers 551 infos. Prefix-shaped Spanish such as "Mournhold Templo": not Spanish word order. "Guarnición" with a reworded line around it: the cell name itself is what paints, in lines Briring speaks.

Consequences: 11 cells for (1) through `rename_cell.py --map scratch/20260923-t52-renames.tsv` (57 info cell filters, 20 Cell/NotCell ids, 10 Script and 4 result-script literals, 27 doors, 9 path grids); 1 cell for (3) (6 doors, 7 filters, 2 script literals) and 14 prose records; 3 Script literals for (2); split files renamed with `git mv`. The parity check reports no filter loss or gain and no loss in an overridden script. Open: scripts the Spanish plugins do not override run their English cell literals against the Spanish names, which `cell_refs.py` does not check (DrothPost, IngmarTeleport; scratch/20260923-t52-unoverridden.py lists them). STATUS runs RUN-A79, RUN-A80, RUN-A81.

## DEC-0242. A cell id's separator follows the English; Raven Rock's mine and Nchuleft's ruin keep the English prefix (2026-09-23)

Context: entry DEC-0239(1) gave cells covered by an English prefix the shape "<Prefijo>, <Parte>", and wrote the Mournhold Temple rooms "Mournhold, Templo, <Sala>" and the throne room "Mournhold, Palacio Real, Salón del Trono". The English Temple rooms are "Mournhold Temple: <Room>" and the Palace rooms "Mournhold, Royal Palace: <Room>", and the Spanish Palace siblings were already "Mournhold, Palacio Real: Recepción", so one building's rooms were written two ways. Entry DEC-0239's parity check paired records by id and missed the infos rename_topic.py re-ids (TOOL-0241): the English speaker_cell "Raven Rock, Mine" (topic raíces, 10415180002764717303, 2839827963054421235) covers "Raven Rock, Mine" and "Raven Rock, Mine Entrance", while the Spanish "Roca del Cuervo, Mina" missed "Roca del Cuervo, Entrada a la Mina" and covered "Roca del Cuervo, Mina abandonada" (English "Raven Rock, Abandoned Mine Shaft"). The value-level check then found `ShowMap Nchuleft` (pequeño secreto 118536899228082123), which in English marks the exterior "Nchuleft Ruin" and in Spanish missed "Ruinas de Nchuleft". Orchestrator call on the separator, 2026-09-23.

Decision: (1) Where the English id separates a part with a colon, the Spanish does too: "Mournhold, Templo: <Sala>" (Sótano, Salón de los Ministros, Capilla Magna, Enfermería, Oficina del archicanónigo, Recepción); "Mournhold, Templo" itself stays. The English "Mournhold, Royal Palace Throne Room" has no separator, and Spanish cannot follow it (entry DEC-0239, Rejected); its colon follows its siblings: "Mournhold, Palacio Real: Salón del Trono". Coverage does not change: "Mournhold, Templo" and "Mournhold, Palacio Real" still cover their rooms. (2) Entry DEC-0239(1) holds for the Raven Rock mine: "Roca del Cuervo, Mina, Entrada" and, so that "Roca del Cuervo, Mina" no longer covers it, "Roca del Cuervo, Pozo abandonado" for the shaft. (3) It holds for ShowMap too, which matches named exteriors by prefix (apps/openmw/mwscript/guiextensions.cpp:130-134): "Nchuleft, Ruinas", as the exterior "Cueva Koal, Entrada" before it. (4) Prose, books and signs keep natural word order (entries DEC-0236(4), DEC-0239(4)). This refines entry DEC-0239.

Rejected: keeping the comma in the Temple rooms (the English and the Palace siblings use a colon, and a player sees both buildings' names). "Roca del Cuervo, Mina abandonada" kept with a narrower Spanish filter: a filter names one prefix, and the English covers the entrance. A second `ShowMap "Ruinas de Nchuleft"` line in the Nchuleft result script: it would work in game, but a Spanish map label would still read differently from every other place covered by an English prefix, and the value check would need keep rows.

Consequences: rename_cell.py: 2 cells for (2) (2 path grids, 3 doors, 2 PositionCell literals in ColonyAssassin and ColonyTimer), 7 for (1) (7 path grids, 24 doors, 4 info cell filters, 6 Cell/NotCell ids, 8 Script literals), 1 exterior for (3); 3 split files `git mv`'d. cell-parity 0. STATUS runs RUN-A84, RUN-A85, RUN-A88.

## DEC-0243. Words addressing the player stay masculine; splitting lines by player sex is deferred (2026-09-23)

Context: Spanish marks gender where English does not, so a line that addresses the player with an adjective, participle or noun ("curado", "enfermo", "impuro", "bienvenido", "forastero", "mi amigo") picks one. The lines play for both sexes, and the translation has always used the masculine, without a written rule. On 2026-09-23 the owner chose (Q13) to split these lines by player sex, adding a female info with the PcSex filter before each one. The research (scratch/20260923-t58-gender-research.md, candidates from scratch/20260923-t58-candidates.py) found 2067 such lines (about 2250-2350 in total): Topic 886, Greeting 613, Voice 563, Persuasion 5, across 402 topics. It also found a blocker: a topic link is painted only where the line contains the topic id at the start of a word (keywordsearch.cpp:36-63), and the feminine form often stops matching, e.g. "forastera" does not contain the topic "forastero", which appears in 459 of the lines; "mi amigo", "eres el Elegido" and "ser curado" are affected the same way. Owner, 2026-09-23.

Decision: (1) A word that addresses or describes the player is masculine, the Spanish generic default, in every record type. (2) Splitting lines by player sex is deferred to a future pass (ROADMAP, "Deferred"). That pass must first solve the lost-link problem above before it starts. (3) For that pass, the owner has already ruled on the English "sir" and "brother" addressed to a player of either sex (about 42 lines): the female version uses the female word ("señora", "hermana").

Rejected: splitting now with a silent AddTopic in the female line (the topic stays in the list, but the word in that line cannot be clicked), keeping the masculine topic word only in the linked female lines, and rewording each female line around the topic id. The owner chose to defer the whole split rather than pick among these. A neutral-rewording pass was also rejected: it cannot cover every line, and some rewordings come out stiffer.

Consequences: no record changes. The research file and its candidate script are kept in scratch/.

## DEC-0244. A god's epithet in descriptive apposition is lower case; a byname keeps its capitals (2026-09-23)

Context: the Nine Divines topic lines wrote "Julianos, Dios de la Sabiduría y la Lógica, es..." for English "Julianos, God of Wisdom and Logic, is...", copying the English title case. Spanish capitalizes an epithet only when it stands for the name (RAE, Ortografía 2010, 4.2.4: "el Libertador", "Alfonso X el Sabio"). Owner, decision 4 of 2026-09-23 (lower case in apposition).

Decision: (1) An epithet in descriptive apposition, one that says what the god is, is lower case: "Julianos, dios de la sabiduría y la lógica", "el dios dragón del tiempo", "diosa del amor". (2) A byname or antonomasia that stands for the name keeps its capitals: "la Señora de la Misericordia", "el Dragón del Norte", "el Poeta-Guerrero", "el Dios de la Justicia" standing for Stendarr, "Almalexia la Guardiana". (3) `tables/proper-nouns.tsv` lists bynames only; a descriptive row there is removed. GUIDELINES "Names" says so.

Rejected: keeping the English title case in every epithet (a calque of English capitalization); lower case for bynames too (RAE keeps their capitals).

Consequences: 40 topic lines in STATUS run RUN-A95; Zenithar's "Dios Mercader" and Almalexia's "la Guardiana" follow in R16's fixes. Books are left for the book queue.

## DEC-0246. Dwemer ruin exteriors read "<Nombre>, Ruinas" on the map (2026-09-23)

Context: entry DEC-0242(3) renamed the exterior "Ruinas de Nchuleft" (English "Nchuleft Ruin") to "Nchuleft, Ruinas" so that `ShowMap Nchuleft` marks it. Two sibling Dwemer ruin exteriors kept the other shape, "Ruinas de Mzahnch" (English "Mzahnch Ruin") and "Ruinas de Mzuleft" (English "Mzuleft Ruin"), so the world map labelled three ruins of the same kind two ways. No English prefix literal was broken for them (the Mzuleft result scripts name the whole cell, `ShowMap "Mzuleft Ruin"`), so this is about a uniform map label, not coverage. Orchestrator call, 2026-09-23.

Decision: (1) The two exteriors are "Mzahnch, Ruinas" and "Mzuleft, Ruinas", the shape of "Nchuleft, Ruinas" and of the other "<Lugar>, <Parte>" cell ids (entry DEC-0239(1)). (2) Prose, books and signs keep natural word order: "las ruinas de Mzuleft" stays (entries DEC-0236(4), DEC-0239(4), DEC-0242(4)).

Rejected: reverting Nchuleft to "Ruinas de Nchuleft" for uniformity (it would lose `ShowMap Nchuleft`, entry DEC-0242(3)). Leaving the two as they were (three Dwemer ruins labelled two ways on one map).

Consequences: rename_cell.py --map scratch/20260923-writer13-t3-renames.tsv: 2 exterior cells, 2 result-script `ShowMap` literals (lugares dwemer, anteproyectos); 2 split files `git mv`'d. cell-parity 0, cell-refs 0. STATUS run RUN-A99.

## DEC-0247. The class Enforcer is "Matón" (2026-09-23)

Context: the NPC class Enforcer was "Forzador" (Class name and description, RUN-A90), and the Nightblade description ("thieves, enforcers, assassins") and two lines followed it: Ienith 360515014277765678 ("their best enforcers") and mi oficio 63852583145327472 ("I am an enforcer. There are rules. The boss makes the rules. I enforce them."). "Forzador" is built on forzar, which in Spanish also means to rape, and a player reads that sense first. The other lines about the same people (TG_KillIenith 1212811031122027163 and 1448579441840710326, últimos rumores 2755722079225508269, trabajos 499230085676914328, English "the Camonna Tong's best enforcers") already said "los mejores matones de la Camonna Tong". Owner, 2026-09-23.

Decision: (1) The class is "Matón" (description "NPC Matón"); "enforcer" in prose is "matón"/"matones": "Soy matón.", "sus mejores matones", "ladrones, matones, asesinos a sueldo". (2) Term `enforcer.class` in terms/core. The word is shared, knowingly, with the Camonna Tong rank Tough ("Matón", entry DEC-0072) and the prose word for a thug (term thug.legacy): all three name a gang's hired muscle, and the Enforcers the player meets are Camonna Tong.

Rejected: "Forzador" (reads as "rapist"). "Ejecutor" (reads as "executioner", one who carries out death sentences).

Consequences: 4 records (Class Enforcer name and description, Class Nightblade description, 2 dialogue lines); 3 spell-allow rows for forzador(es) removed; "matón" is not a topic id and prefixes none. STATUS run RUN-A100.

## DEC-0248. Topic ids that were broken verb phrases or English-shaped passives become noun phrases where one serves (2026-09-23)

Context: a topic id is linked where a line contains it at the start of a word (apps/openmw/mwdialogue/keywordsearch.cpp:36-63), so a Spanish id that copies an English fragment forces every line that teaches it into the same shape. Five ids did: "malversado fondos" (English "embezzled funds"), a participle with no auxiliary, ungrammatical on its own, which forced "encontrar a quien ha malversado fondos" into Canctunian Ponius's thanks (RUN-A92); and four passives that RUN-A91 had to keep, "esposo fue asesinado" ("husband was murdered", Widow Vabdas), "sido infectado" ("been infected", Korst Wind-Eye), "secuestrada por cultistas" ("taken by cultists", Sason) and "fui expulsado" ("was cast out", Aesliip). Each quest was read in full (IC14 Ponius/Mossanon journals and both pledge topics; IL_WidowLand; Korst's greetings, "proteger a esta gente" and BM_WolfGiver; MV_CultistVictim; Aesliip's "mi historia").

Decision: (1) An id that no Spanish sentence can carry naturally is renamed to the noun phrase the lines can say: "fondos malversados" ("Gracias de nuevo por recuperar nuestros fondos malversados"), "asesinato de mi esposo" ("Si tienes pruebas del asesinato de mi esposo"; "El asesinato de mi esposo lo cometió un legionario"), "infectado" ("Tú, mi amigo, estás infectado"; "Sé que estos hombres lobo te dejaron infectado"). (2) An id that is already idiomatic Spanish stays. "fui expulsado" is how Spanish tells its own expulsion ("fui expulsado del colegio"), and Aesliip's three lines read naturally with it; "secuestrada por cultistas" is the Spanish quest name (MV_CultistVictim 0, "Secuestrada por cultistas", English "Kidnapped by Cultists"), and "¡Mi esposa ha sido secuestrada por cultistas!" is the ordinary Spanish exclamation for a kidnapping, where the agent is the news. (3) A journal line that says the same thing uses the same noun phrase where the English does ("lo encaré por los fondos malversados", "the embezzled funds"); a journal line with the English verb keeps the verb ("ha malversado fondos").

Rejected: "destierro"/"mi destierro" for "was cast out" (the lines would need "me condenó al destierro", heavier than the English). "cultistas" or "unos cultistas" for "taken by cultists" (Sason's own answers say "esos cultistas" and would link where the English does not, and "unos cultistas" is no label). "infección" for "been infected" (Korst's answers say "la infección" where the English does not link). "secuestro de mi esposa" (the greeting cannot carry it without an added sentence).

Consequences: 3 topics renamed with rename_topic.py (no AddTopic, no stubs: none of the old ids was an English id); 14 lines and journals for "fondos malversados" (RUN-A101); 8 for the other two (RUN-A102). topic-graph 0/0/0.

## DEC-0249. Correction to 247: no Enforcer-class NPC is Camonna Tong; "Matón" confirmed (2026-09-23)

Context: entry DEC-0247 says "the Enforcers the player meets are Camonna Tong", and the term `enforcer.class` named Navil and Ranes Ienith. Review R17 found that no NPC of class Enforcer belongs to the Camonna Tong; the Ienith brothers are Agent and Assassin. The 23 Enforcer NPCs in the Morrowind master are Telvanni (aredhel, emelin, endring, estinan, gaelion, katie, nina) and Hlaalu (balen sedrethi, melvona marvayn, omesu hlarys, urven davor) retainers, Clan Berne vampires (raxle berne, the clan's head, and Ildogesto), quarra vampire 4, and unaffiliated NPCs (Bodsa Nothryon, boler bandas, merta and others). The "matones de la Camonna Tong" lines describe the Ienith brothers in prose, not the class. The class name reaches the player only through dialogue text: the Background topic's "%class" lines and the class's own "mi oficio" line, all gated by NotLocal NoLore (openmw f4bec414, apps/openmw/mwdialogue/filter.cpp:230-244, 317-319; the NPC tooltip shows the name only, apps/openmw/mwclass/npc.cpp:1034-1055). Vampire_Berne declares `nolore`, so the Clan Berne vampires never say it. Owner, 2026-09-23, with the corrected facts.

Decision: (1) The class stays "Matón"; the owner confirmed it knowing the Enforcers are house retainers and vampire-clan muscle. It fits the class's one line ("El jefe pone las reglas. Yo hago que se cumplan."). (2) Entry DEC-0247's reason for sharing the word with the Camonna Tong rank Tough is replaced by this one: both name hired muscle, and no Enforcer is in the Camonna Tong, so the two never meet on one NPC. (3) The term's sense is corrected to match.

Rejected: "Ejecutor" and "Esbirro" (henchman, more servile than the English), reconsidered and rejected again.

Consequences: no record changes; `enforcer.class` sense corrected and its decision_refs add 249.

## DEC-0250. A magic school named in prose is a branch of knowledge and takes lower case (2026-09-23)

Context: the English writes "College of Alteration" and "School of Destruction" in title case (about 78 of 90 uses; the rest lower case, "school of restoration"). The Spanish was split: 20 dialogue lines "Escuela de alteración" (only the first word capitalized), the 6 skill descriptions "Escuela de Alteración", and the books mixed ("escuela de Destrucción", "escuela de ilusión"). No rule covered it (writer 14, RUN-A105). In every use the school is a branch of magic, not an institution: "Los estudiantes de la Escuela de Alteración manipulan el mundo físico", "mi entrenamiento principal está en la Escuela de alteración, la de destrucción y la de conjuración", and the Bero books' argument that "la Escuela de Destrucción no es una verdadera escuela". The pan-Hispanic Ortografía (RAE and ASALE, 2010, which the Mexican academy signs) capitalizes institution names ("Escuela Nacional de Bellas Artes") and writes branches of knowledge and schools of thought in lower case ("la física", "la escuela impresionista"). The project's spell topics are already lower case ("hechizos de alteración", "hechizos de misticismo", RUN-A94). Owner, 2026-09-23.

Decision: (1) A magic school named in running text is lower case: "la escuela de alteración", "las escuelas de magia", "un maestro de la ilusión". (2) The capital survives where the word stands alone as a label (the skill list, menus, the MagicEffect school names, GMSTs) and as the first word of a sentence. (3) GUIDELINES "Names" says so.

Rejected: "Escuela de Alteración" as a proper name (the schools are disciplines, not institutions; it would clash with the lower-case spell topics). "escuela de Alteración" (lower escuela, capital skill as a game term: no backing in the Ortografía, and the same clash). Keeping "Escuela de alteración" (a half-capitalized shape Spanish does not use for names).

Consequences: 20 dialogue lines and 6 skill descriptions to change; books follow in the book queue.

## DEC-0253. "Bendita Almalexia" is a devotional title: capital, with the article in prose (2026-09-23)

Context: review R20 of writer 16 found three shapes for the English "Blessed Almalexia": "Bendita Almalexia la Guardiana" in the list of greater saints (santos mayores, 4 twins) and the book title "Homilías de Bendita Almalexia", "la voz de la Bendita Almalexia" (San Felms, 4 twins), and "La bendita Almalexia la Guardiana es uno de..." (Almalexia topic, 4 twins). The sibling lines read "Lord Sotha Sil el Mago" and "Lord Vivec el Poeta". Spanish devotional usage writes a title of this kind with a capital and the article ("la Santísima Virgen"). Owner, 2026-09-23.

Decision: (1) "Bendita" before Almalexia is capitalized as her title. (2) In running prose it takes the article: "La Bendita Almalexia la Guardiana es uno de...", "la voz de la Bendita Almalexia". (3) A list item or a title drops the article: "Bendita Almalexia la Guardiana, San Nerevar el Capitán...", "Homilías de Bendita Almalexia". (4) GUIDELINES "Names" says so.

Rejected: capital with no article everywhere, like "San" and "Lord" ("Bendita Almalexia la Guardiana es..." at a sentence start reads as "Blessed be Almalexia"). Lower case "la bendita Almalexia" as a plain adjective (loses the title reading beside "San" and "Lord", and leaves the book title an exception).

Consequences: the Almalexia topic (4 lines) takes the capital; San Felms is already right; the terms rationale at terms/core/collection.json that says the book heading keeps "Las homilías de la bendita Almalexia" is corrected; book copies go to the book queue.

## DEC-0258. Twin drift swept; two kept groups (2026-09-23)

Context: TOOL-0229 ratcheted `twins groups` at 121 (122 after TOOL-0234,
back to 121 in RUN-A121) with the plan to gate at 0 once swept. Writer 19 swept all
121 groups of scratch/20260923-writer19-twins0.tsv in RUN-A123, RUN-A124, RUN-A125, RUN-A126
(232 records rewritten; choices in scratch/20260923-writer19-targets.py).

Decision: (1) Every copy of a drifting line takes one Spanish, chosen against
the English, the terms and the topic ids each copy must keep, not by majority.
(2) Two groups differ on purpose and stay apart, because each copy must say
something the other must not:

- Eno Hlaalu, English "With this Belt, you have returned all the Threads of
  the Webspinner..." (info 327162818482521907). Bethesda reused one INFO id
  in five Sanguine topics and wrote the item word by hand in each; "Belt" is
  right for Tiro firme sanguíneo (Belt of Sanguine Sure Flight) and wrong for
  Acecho sanguíneo (Shoes of Sanguine Stalking; filter item
  sanguineshoesstalking). The Spanish says "cinto" and "zapatos". "Con esto"
  for both was tried and fails lint: belt.legacy wants "cinto" wherever the
  English says belt. The sibling "With this ring" group was unified on "Con
  esto has devuelto..." (RUN-A124), the wording of the eleven "With this, ..."
  lines, since there the English "ring" also covered a belt (Impacto
  sanguíneo, Belt of Sanguine Smiting) and no term enforces "anillo".
- Vedam Dren, "Once our business is concluded, I will consider your
  advancement." The Morrowind copy 26003290602717310479 (topic Ascenso)
  says "consideraré tu ascenso", which links Ascenso, the Morrowind plugin's
  Advancement topic; the Tribunal copy 26392230222764727173 (topic Avance)
  cannot: there "ascenso" is a topic-graph stray (Tribunal's Advancement is
  "Avance"), so it says "consideraré subirte de rango". Both share "Cuando
  concluyan nuestros asuntos" ("asuntos" is Tribunal's business topic).

Rejected: a keep list for twin_drift.py (the task forbade inventing a
mechanism); renaming the Tribunal topic "Avance" to "Ascenso" to merge the two
(a topic-registry question beyond the sweep, possibly worth an owner look).

Consequences: `twins groups 2` in ratchet.tsv, the note naming both. Gating
twins at 0 needs either an exemption file for twin_drift.py (in the shape of
topic-graph-keep.tsv: speaker, English or id, reason) or the owner accepting 2
as the floor. Two topic-graph-keep.tsv rows added for Bols Indalen's "come
talk to me" twins (27729292201631324256, 9584147022979210220), the English
accident already kept for 2266616290512232662 (RUN-A123).

## DEC-0262. Speakerless twin drift in spoken topics swept to 0 (2026-09-23)

Context: TOOL-0261 counted 25 groups of speakerless lines (one Spanish topic, one English line, said by a population rather than one NPC) whose Spanish copies differ in a spoken topic: 102 records. None differed on purpose once the %Faction article was read as agreement. Writer 20's task 9, 2026-09-23.

Decision: (1) As DEC-0258(1): every copy takes one Spanish, chosen against the English and the topic ids each copy must keep, not by majority; where the old copies addressed the player with a masculine form the English does not mark, the chosen wording is neutral. (2) The choices worth recording: Almalexia topic (6 Mournhold lines, "You are a foreigner, and one must make allowances"): "Eres de fuera, y hay que ser indulgente contigo. Pero hasta alguien de fuera debe saber..." (was "Eres extranjero", masculine). Skaal Greeting 1 ("until then, you are not welcome"): "hasta entonces, no te queremos aquí" (was "no eres bienvenido"). unirte al Culto Imperial ("Welcome, %PCName, to our community, and may your rejoice in its blessings"): "Te damos la bienvenida a nuestra comunidad, %PCName; que su bendición te llene de gozo" (was "Bienvenido"; "bendición" is the Spanish id of the topic "blessings", so the singular stays). pequeño consejo, heavy armor: "No parece que te vayas a desmayar..." (the other copy's "No pareces de los que" was masculine). gentilhombre Jim Stacey ("He's gone, %PCRank."; one copy fires when Stacey is dead, the other when the player holds rank 9): "Ya no está, %PCRank.", true of both, where the copies said "Ya se fue" and "Nos dejó". Service Refusal ("Pity. You're not a member of the %faction"): the Temple and Imperial Cult copies "¡Qué lástima!" -> "Qué lástima.", as the other eight; each keeps the article its faction takes. Service Refusal, skooma: "Deshazte de eso" stays ("Deshazte de él" would link the topic "deshazte de él", "get rid of him"). santos menores: "San Felms el Osado, de carniceros y pescaderos" (one copy added "patrono", which the English list does not say). mi oficio, priest: "Soy sacerdote del Templo del Tribunal" (no article, as "Soy alquimista"). Morag Tong: "se rige por tradiciones ancestrales y estrictos códigos de conducta, y solo recluta a candidatos de probada destreza y honor" (neither old copy: one added a "por lo que" the English does not have, the other dropped the personal "a"). The Twin Lamps rumor: "entiendo por qué estos abolicionistas estarían dispuestos a infringir la ley", lower case as 15 of the tree's 20 uses. ojo de la aguja and dientes del viento: "dos altas rocas en punta", "Estas dos rocas en punta" for Airan's Teeth.

Rejected: keep rows for Jim Stacey's two copies (the filters differ, but one wording fits both, and the English is one line).

Consequences: 71 records rewritten (the rest already read the chosen text); `twins speakerless` 25 -> 0 in ratchet.tsv. Choices in scratch/20260923-writer20-apply.py, filters of every copy in scratch/20260923-writer20-speakerless-filters.txt. topic-graph 0/0/0. STATUS run RUN-A132.

## DEC-0264. The Seven Visions trials are lower case: "la cuarta prueba de las Siete Visiones" (2026-09-23)

Context: review R23 found the trials of the Incarnate split in Spanish, about 57 capitalized ("la Cuarta Prueba") and about 30 lower case. The English capitalizes most dialogue uses (Fifth Trial 31, Fourth Trial 39) but not the early Nibani lines, a journal, the topic ids ("Fifth trial") or bk_a2_1_sevenvisions. tables/proper-nouns.tsv listed "Primera Prueba" to "Séptima Prueba" and "Siete Pruebas" as names. DEC-0141 left this casing to a later pass. Owner, 2026-09-23, asked for the ideal in Latin American and Mexican Spanish.

Decision: (1) An ordinal trial of the prophecy is a numbered step, not a name, and is lower case: "la primera prueba", "la cuarta prueba", "las siete pruebas", as Spanish writes "el séptimo sello", "la quinta plaga" and "los doce trabajos de Hércules". (2) The prophecy's own name keeps its capitals: "las Siete Visiones". (3) Topic ids are unchanged (links ignore case). (4) The "Primera Prueba" to "Séptima Prueba" and "Siete Pruebas" rows leave tables/proper-nouns.tsv. (5) GUIDELINES "Names" says so. Books follow in the book queue.

Rejected: capitals ("la Cuarta Prueba"), which follow the English majority and the old table but read as English-style capitalization to a Mexican reader.

Consequences: about 57 dialogue and journal lines move to lower case; bk_a2_1_sevenvisions is already lower case. Not affected: 75832463172813917 ("third proof"), 17384185671932510007 (the Skaal test), 2799159172401615208 (the Morag Tong's first test).

## DEC-0265. Wording with no gender for the player is allowed when a line is rewritten anyway; corrections to 262 (2026-09-23)

Context: DEC-0243(1) makes words addressed to the player masculine and rejected a pass rewording lines to avoid gender. DEC-0262(1) swept speakerless drift and, where the old copies used a masculine form the English does not mark, chose wording with no gender ("Eres de fuera", "no te queremos aquí", "Te damos la bienvenida", "No parece que te vayas a desmayar"). Review R24 asked whether that conflicts with 243. R24 also recounted the sweep and read the priest line against DEC-0076(7).

Decision: (1) Owner, 2026-09-23: 262's wordings stand. When a line is rewritten for another reason, a wording that leaves the player's gender unmarked is preferred if it reads as naturally and keeps every topic id the line must keep; otherwise the masculine of 243 applies. There is still no pass to seek such lines out. (2) Correction to 262 Consequences: the sweep rewrote 66 records, not 71; the other 36 copies already read the chosen text. (3) Correction to DEC-0262(2), mi oficio, priest (1520227141216505511, 1871324701711131657): the lines have no sex filter and 8 of the 14 Temple priests in Morrowind.esm are women, so "Soy sacerdote" breaks DEC-0076(7). They open "Pertenezco al clero del Templo del Tribunal: intercedo entre Almsivi y sus adoradores, cuido del templo y de los santuarios, y aconsejo y educo a los fieles y a los seglares." and the rest is unchanged.

Rejected: putting 262's four lines back to the masculine (the literal reading of 243), since each rewording was already needed and reads naturally.

Consequences: the priest lines are fixed in the next writer run.

## DEC-0266. The other cross-master topic splits: "mi ocupación" and "Conocimiento de Morrowind" merged; "asuntos" and "reclutar guardias" kept (2026-09-23)

Context: after 267, review R23 asked for the other English topics that topics.tsv gives a different Spanish name in different masters (business, my trade, Morrowind lore, hire guards; "Imperial law" is deliberate per TOOLING and was not reopened). A scan of topics.tsv finds no others. The Morrowind plugin DELETEs every one of these English ids (31_Dialogue/3182_business.json, 3205_my_trade.json, 2135_Morrowind_lore.json, 2805_hire_guards.json), which erases the Tribunal and Bloodmoon English infos with them (267), so the other master's Spanish topic is a topic of its own. OpenMW lists a topic only when the player knows it, through AddTopic or a line said by an actor who has an answer in that topic (openmw apps/openmw/mwdialogue/dialoguemanagerimp.cpp:117-125, 344-372). None of the English ids is taught by AddTopic in any master. For each split: which infos sit in the other topic, whether a line of one of its answerers contains the Spanish id, and whether an NPC answers in both. Evidence: scratch/20260923-writer21-splits.py and its outputs scratch/20260923-writer21-split-{trade,lore,business,hire}.txt. Writer 21, 2026-09-23.

Decision: (1) my trade. Tribunal's "mi ocupación" held the Gardener, Caretaker and Journalist class lines (Mournhold: Gee-Pop Varis, Granny Varis, Narisa and Narissa Adus, Trels Varis), and Bloodmoon's held Erich the Unworthy's. The only Spanish line containing "mi ocupación" is Ten-Tongues Weerhat's (a Pawnbroker, no answer there), so the topic was unreachable, and those NPCs had no answer under "mi oficio". Renamed to "mi oficio" on both trees; Gardener prev_id 773225812415418147 and Journalist next_id 496627295199233926 as the English; Erich keeps the empty prev_id (English too). Ten-Tongues' "los secretos de mi ocupación" (English "my trade secrets", which links my trade) -> "los secretos de mi oficio". (2) Morrowind lore. Tribunal's "Conocimiento de Morrowind" held Holmar's, Denegor's and Salas Valor's refusals and the Mournhold cell line ("Mournhold is built on the site on a much older city..."); no line or AddTopic taught it, so a Mournhold NPC asked "tradiciones de Morrowind" gave a Vvardenfell answer. Renamed to "tradiciones de Morrowind"; Salas Valor's next_id 440036312672719594, the Mournhold line's prev_id 3105320014233258053 and next_id 862322798312026753, as the English. (3) business stays split. Tribunal's "asuntos" holds Dovor Oren's five MS_Warlords lines and nothing else. Dovor's own Greeting 1 line at MS_Warlords 0 ("Aquí no tienes asuntos que discutir") teaches it, and he has an answer there at every stage (14510793294318382 has no filter); MS_Warlords 10 is set from inside "asuntos", so the quest cannot start before the greeting has played. "negocio" has no answer Dovor matches (its generic lines are Hlaalu in Balmora or Vivec), so he shows one topic, and his five lines keep their English relative order. (4) hire guards stays split. "contratar guardias" is Galsa Gindu and Persius Mercius (the Hlaalu stronghold); "reclutar guardias" is the Raven Rock colonists, taught by Falco Galenus and Carnius Magius, who say "reclutar guardias" in asignación while they hold an answer in it. No NPC answers in both, and each topic keeps the English order. The quest title "Contratar guardias" (CO_11) is a journal name, not a link.

Rejected: merging "asuntos" into "negocio" and "reclutar guardias" into "contratar guardias" for one name per English topic (nothing is unreachable or misordered; merging "asuntos" would mean rewording Dovor's greeting around "negocio", and "reclutar" fits a call for volunteers). Teaching the orphaned topics with AddTopic (two names in the list for one English topic).

Consequences: topics.tsv Tribunal and Bloodmoon my trade -> "mi oficio", Tribunal Morrowind lore -> "tradiciones de Morrowind"; the merged topics have 137 and 211 infos, in English order with every English info present (scratch/20260923-writer21-order.py). Not changed and outside this entry: the Bloodmoon "promotion" topic is "ascenso", which merges case-insensitively into Morrowind's "Ascenso" with Carnius Magius's and Falco Galenus's sixteen lines at its head, a speaker-filtered block that answers as the English promotion topic did. STATUS runs RUN-A135, RUN-A136.

## DEC-0267. Tribunal's Advancement topic merges into "Ascenso"; correction to 86 and 258 (2026-09-23)

Context: the Morrowind plugin translates the English topic Advancement as "Ascenso" and DELETEs the English id "Advancement" (src/Espanol - Morrowind/31_Dialogue/2689_Advancement.json). The Spanish plugins load after all three masters, and a DELETED Dialogue erases the merged topic with the infos every master gave it (openmw apps/openmw/mwworld/esmstore.cpp:449-454, Store<ESM::Dialogue>::eraseStatic), so Tribunal's two English Advancement infos for Vedam Dren went with it. Tribunal carried their translations under a topic of its own, "Avance" (26392230222764727173, English 714828109185914298 "Once our business is concluded, I will consider your advancement.", player rank 8; 2805147082959621558, English 1558828954153928039 "Yes, you clearly deserve the rank of %NextPCRank. Congratulations, %PCName.", rank 7 with HH_WinSaryoni >= 100). A topic enters the player's list only through AddTopic or a line of a speaker who has it; no AddTopic names "Avance" and no line Vedam Dren says contains "avance", so neither info could play: a Hlaalu at rank 7 who had won the Saryoni quest never got that congratulation, and at rank 8 Vedam's own line never came up. The same split forced DEC-0258(2) to keep Vedam's rank-7 and rank-8 lines apart ("consideraré tu ascenso" / "consideraré subirte de rango"). Review R23; writer 21, 2026-09-23.

Decision: (1) Tribunal's "Avance" is renamed "Ascenso" (rename_topic.py), so its two infos join the Morrowind plugin's Ascenso, where Vedam Dren's other lines are. (2) Info order: 26392230222764727173 had an empty prev_id, and OpenMW puts an info with an empty prev first in the merged topic (components/esm3/infoorder.hpp:35-42), which would have put the rank-8 line before Vedam's Grandmaster line. Its prev_id is 307481458477726961, the English 714828109185914298's; 2805147082959621558's next_id is 26003290602717310479, as the English 1558828954153928039's. The merged order is the English one: Grandmaster (rank 9), rank 8, rank 7 with the journal, rank 7. (3) The two copies of Vedam's "Once our business is concluded" line read "Cuando concluyan nuestros asuntos, consideraré tu ascenso.", and twins-keep.tsv loses its Vedam Dren row. (4) The Vedam bullet of DEC-0258(2) and its Rejected clause on this rename are superseded; so is the Avance clause of 86 (Caius 7182300462392120168 no longer says "avance", and no Avance topic remains to link). The other "avance" in dialogue ("el avance del brote", Nerile Andaren 19814279753196710524; the HH_Stronghold lines) is ordinary prose and links nothing now.

Rejected: keeping "Avance" and teaching it with an AddTopic in Tribunal (two topics for one English topic in the same list, the same answer asked two ways); adding "avance" to a Vedam line (a link written to rescue a registry split).

Consequences: topics.tsv Tribunal Advancement -> Ascenso; the file is 0859_Ascenso.json. Order checked with scratch/20260923-writer21-order.py (a simulation of infoorder.hpp over the three English masters and the three Spanish plugins, re-created Spanish ids compared at their English partner's place): the merged Ascenso holds 182 infos, 0 pairs out of English order, the English Advancement and Bloodmoon promotion infos all present. twins 0, 0 stale. STATUS run RUN-A134.

## DEC-0268. "pinta" for appearance is rewritten; "tipos de mala pinta" stays (2026-09-23)

Context: "tener buena/mala pinta" and "qué pinta" for "look, appearance" are peninsular in register; a Mexican reader understands them but would say "te ves", "tiene buen aspecto" or "tienes cara de". Review R24 counted 24 such uses in dialogue (TOOL-0263 said 23; últimos rumores has 3: 1638734833268324166, 29868263652563927332, 865122772262155073). "tipos de mala pinta" ("shady-looking types") is common across Latin America. "yegua pinta" (piebald) is another word.

Decision: (1) Owner, 2026-09-23: the uses of "pinta" meaning appearance are rewritten per line with "te ves", "aspecto", "cara de" or a like wording the English supports. (2) "tipos de mala pinta" and its plural and feminine forms stay. (3) variety-lexicon.tsv gains a row for "pinta" in this sense, which lets "de mala pinta" after a noun of persons and "pinta" as the adjective of a horse pass.

Rejected: rewriting "tipos de mala pinta" too ("tipos sospechosos", "con mala facha"); leaving every use, since each reads as Spain to the target reader.

Consequences: about 24 dialogue lines; book uses go to the STATUS book queue.

## DEC-0269. On-Wan's topic is "esclava fugitiva" (2026-09-23)

Context: the Morrowind topic "runaway slave" was "esclavo fugitivo" in Spanish. Only two NPCs answer it, On_Wan and Im_Kilaya, both in the Argonian Mission in Ebonheart (src/Espanol - Morrowind/31_Dialogue/1872_esclava_fugitiva.json), and it is about On-Wan herself: she teaches it in "limosnas para los pobres" (168792232029707820, English "I am a runaway slave. I have nothing...") and Im_Kilaya answers it once the player reports her. On-Wan is female (Npc on_wan), so her line said "Soy un esclavo fugitivo" and the journal IC9_slave_hiding "un esclavo argoniano llamado On-Wan escondido". The owner wanted her line to keep its hyperlink. No AddTopic and no Script names the topic. The other "esclavo fugitivo" lines speak of other slaves (Haj-Ei, J'Saddha, the Twin Lamps rumors, MV_RunawaySlave) and no speaker of theirs answers the topic. Orchestrator, with the owner, 2026-09-23; writer 23.

Decision: (1) The topic is renamed "esclava fugitiva" (rename_topic.py; topics.tsv row). (2) On-Wan's line reads "Soy una esclava fugitiva. No tengo nada. ..." and links the topic as the English does. (3) IC9_slave_hiding: "Encontré a una esclava argoniana llamada On-Wan escondida en una celda..."; its generic "dar refugio a un esclavo fugitivo es un delito" stays. (4) The other "esclavo fugitivo" lines keep the masculine. Two of them change what topic_graph.py sees, though not what the engine does: the Suran line 20208306532946321830 (Haj-Ei) no longer carries the id, and gets a topic-graph-keep.tsv row for "runaway slave" (no Suran NPC answers the topic; the check leaves cells out); its "slave" row is stale and removed, since "esclavo" now links there. The Twin Lamps line 3778278632912118248 now links "esclavo", which the id used to eat, and gets a topic-collisions-ok.tsv row (English "runaway slaves", the plural of the topic "slave").

Rejected: keeping the masculine topic and writing "Soy una esclava fugitiva" (the line would lose its link, and the player could not ask Im_Kilaya). Teaching the topic by AddTopic from On-Wan's line (a second mechanism for a link the text can carry).

Consequences: topic-graph 0 missing, 0 stray, 0 stale; `just links` 0. STATUS run RUN-A139.

## DEC-0270. Corrections to 266 (2026-09-23)

Context: review R25 of writer 21's work (DEC-0266) found two errors of fact.

Decision: (1) 266's Context says "None of the English ids is taught by AddTopic in any master." That is wrong for my trade: the Spanish chargen captain's line (Morrowind 1729913769476329813, topic tareas, speaker chargen captain) runs `addtopic "mi oficio"`, so every player knows "mi oficio" from the start. The conclusion of DEC-0266(1) stands and is stronger: nothing taught "mi ocupación", while "mi oficio" was known, so the Mournhold gardeners, caretaker and journalists and Erich the Unworthy had no answer under the topic every player has. (2) DEC-0266(4) says "contratar guardias" is the Hlaalu stronghold. It is the Redoran stronghold: Galsa Gindu is Redoran and the lines are filtered on HR_Stronghold. The decision to keep "contratar guardias" and "reclutar guardias" apart is unchanged.

Consequences: none on the tree.

## DEC-0273. The book pass resumes before any Voice drift pass (2026-09-24)

Context: the 2026-09-23 polish left two large jobs, both needing the translate-batches workflow: the book pass (ROADMAP 6, 579 units, parked since 2026-09-10), which would also clear the STATUS book queue (about 30 fixes found during the polish), and the Voice-topic twin drift (440 groups, about 1,200 records, reported by twin_drift.py and not ratcheted).

Decision: owner, 2026-09-24: resume the book pass first, with the book queue folded into it. The Voice drift pass waits.

Rejected: both passes in a row (token cost); Voice first (a consistency issue, where the books hold meaning errors); stopping after the polish.

Consequences: ROADMAP 6 is the current pass again; Voice drift stays a reported metric.

## DEC-0274. Class lines of "mi oficio" that describe the speaker are split into Male and Female copies (2026-09-24)

Context: DEC-0076(7) keeps gendered words out of lines with no speaker sex filter. Review R26 (scratch/20260923-review-r26/oficio-gendered.tsv) found about 67 class lines in "mi oficio" that describe the speaker in the masculine ("Soy un esclavo", "Soy hechicero", "Soy ladrón", "Soy ropero") though the class has female members, often most of them. Only Savant already has Male and Female copies. DEC-0265(3) had rewritten the Temple priests without gender ("Pertenezco al clero...").

Decision: (1) Owner, 2026-09-24: the ideal rendering, with no workaround: each such line becomes two infos, the original filtered to Male and a new copy filtered to Female, placed right after it, with the same filters otherwise, as Savant has ("Soy herrero" / "Soy herrera"). (2) Condition: every hyperlink the line carries must survive in both copies. Where the feminine form would lose a topic id (a topic whose id is the masculine word), that line is not split and is reported to the owner. (3) Gendered adjectives about the speaker in these lines ("orgulloso", "ataviado") follow the same split. (4) This supersedes DEC-0265(3) and review R26's proposed Imperial Cult rewording: the Temple and Imperial Cult priest lines return to "Soy sacerdote..." on the Male copy and take "Soy sacerdotisa..." on the Female copy. (5) A line that a sex filter already narrows, or whose class has no female member, is not split.

Rejected: rewording without gender (roundabout next to "Soy herrero", and some classes, such as Slave, have no natural neutral form); keeping the masculine as a generic label (reads as an error in Spanish); a mix of the two.

Consequences: about 67 new Spanish-only infos in "mi oficio", chained in order and accepted by the coverage, dupes, twins and cell-parity tooling the way the Savant pair is.

## DEC-0277. The "mi oficio" Male/Female split: wording of the Female copies (2026-09-24)

Context: DEC-0274 split 70 class lines of "mi oficio" (review R26's 67
and the Temple pair, less the Slave line, plus the two Nightblade lines, which say "cuando me veo
amenazado" of the speaker; plus the Clothier pair writer 24a made). Each
Female copy changes only the words about the speaker; words about the
player (DEC-0243: "TÚ eres forastero", "para que seas mejor ladrón")
and generic ones ("ser minero normalmente significa", "un buen bardo",
"cualquier guerrero ... se hace llamar cruzado", "nosotros somos mineros
peligrosos" for a crew) stay. Writer 24, 2026-09-24; RUN-A145, RUN-A146, RUN-A147.

Decision: (1) Feminine class words: costurera (Clothier; writer 24a's
choice, since "ropera" also reads as a wardrobe), sacerdotisa, noble, una
mercader, herrera, cantinera, tiradora, bruja, Boyante Armiger (epicene),
campeona, plebeya, minera, maestra de armas, cazadora, pastora, granjera,
matona, encantadora, instructora, caravanera, capitana de barco, gondolera,
vendedora de libros, apotecaria, cazadora de brujos, maga (de combate),
sanadora, hechicera, barda, peregrina, monja, ladrona, asesina, pícara,
arquera, exploradora, caballera, cruzada, bárbara, guerrera. "Caballera"
and "barda" are the regular feminines of the class nouns; "barda" is also
a wall in Mexico, but "Soy barda. Como artista, comparto
canciones..." cannot be misread. The Redoran noble is "caballera y campeona
del clan", the Hlaalu one "una princesa de los mercaderes". (2) Where the
feminine would drop a topic id the line must keep, the Female copy is
reworded so the id stays in a masculine or neutral phrase: the Temple
priestess is "cuidadora del templo" ("guardiana" would link "guardia");
healers "para pelear sin armas y con el cuerpo desprotegido" and monks
"Practico la defensa cuerpo a cuerpo y el arte de pelear desprotegido"
(topic "desprotegido", English "unarmored"); crusader and warrior "yo misma
hago de armero" (topic "armero", English "armorer"). (3) Terms: the Warlock
copy says "Soy una bruja", the feminine of Brujo; warlock.legacy gets an
accepted exception for that copy only, since "Bruja" is the Witch class and
cannot be an inflection of Brujo. enforcer.class gains "matona",
"matonas". (4) The Slave line 16121119831397932765 ("Soy un esclavo, sera")
is not split: "esclava" drops the topic "esclavo", which Falura Llervu, a
female Slave, answers (B3_ZainabBride). Owner question.

Rejected: rewording the priestess, healer, monk, crusader and warrior copies
without the topic id (DEC-0274(2)); "dama caballero" (archaic, and a
title rather than a trade); "mercadera" (rare; "la mercader" is the common
feminine).

Consequences: 70 Female infos in the Morrowind "mi oficio"; 0 pairs out of
English order (scratch/20260924-writer24/order.sh); topic-graph 0/0/0,
links 0, twins 0.

## DEC-0279. The topic "slave" is "esclava", Falura Llervu's; the mi oficio Slave line is split (2026-09-24)

Context: the Morrowind topic "slave" was "esclavo" in Spanish. Only Falura
Llervu answers it, a woman (Npc falura llervu, FEMALE), in three infos
filtered on B3_ZainabBride (242353080333663429 at 40-46, 19305127511043825617
at 30-46, 32110160961009722548 at 25-46: "Me llamo Falura Llervu..."). The
three carry only a comment as result script, so the quest advances without
the topic (review R27). No AddTopic and no Script names it. Her first
greeting, "[La esclava mira al suelo esperando a que hables.]" (Greeting 5,
93157056201147893), is the English's link to the topic and did not link
("esclava" is not "esclavo"; topic-graph-keep row), and her own lines
called her "un esclavo" ("mejor que ser un esclavo", "hechizos de esclavo
doméstico", "una vida de esclavo"). For the same reason DEC-0277(4) left
the mi oficio Slave line 16121119831397932765 unsplit: "Soy una esclava"
would have dropped the id. The case is the one DEC-0269 settled for
On-Wan and "esclava fugitiva" (RUN-A139). Orchestrator, 2026-09-24; writer 25, RUN-A150.

Decision: (1) The topic is renamed "esclava" (rename_topic.py; topics.tsv
row). (2) The mi oficio Slave line is split per DEC-0274: the Male
original keeps "Soy un esclavo, sera. ..."; the Female copy
(2038584011611703692) says "Soy una esclava, sera." and the rest unchanged
("Sirvo a mi dueño y señor" speaks of the master, and the English has no
other word about the speaker), so it links the topic, as the English does
for Falura. (3) Falura speaks of herself in the feminine: "mejor que ser
esclava" (9703141368216906), "hechizos de esclava doméstica"
(2691292701868521581), "Antes yo era esclava;" (1608012281368725721, "Before,
I was a slave"). (4) The lines of B3_ZainabBride that mean her, the slave to
be passed off as a Telvanni lady, say "esclava": journal 25 "cómo vestir a
la esclava", 30 "hacer pasar a una esclava", 35 "para vestir a la esclava
Falura Llervu", 45 "mejor que ser esclava"; Savile Imayn 17711726492724879
"¿Necesitas una esclava que se haga pasar...?"; Sonummu Zabamat
1821411532332019224 "necesitas una esclava: una dunmer bonita" (and "mi
amiga, Savile Imayn", who is a woman). (5) Every other "esclavo" stays: the
generic and male slaves of other lines. Their English "slave" links nothing
in the game, since no speaker of theirs answers the topic, so each gets a
topic-graph-keep "slave" row (8 lines, plus the Male Slave copy); the 7
"esclavo" rows of topic-collisions-ok.tsv (plurals that linked "esclavo")
are stale and removed, as is the greeting's keep row.

Rejected: keeping "esclavo" and leaving the Slave line unsplit (DEC-0277(4); the
greeting and her lines would keep the wrong gender or lose the link);
teaching the topic by AddTopic (a second mechanism for a link the text can
carry, as in 269).

Consequences: at B3_ZainabBride 25-39 her first greeting links "esclava"
and she answers it (scratch/20260924-writer25/falura_sim.py); a Female
Slave's mi oficio answer links it too. 71 Female infos in "mi oficio".
topic-graph 0/0/0; `just links` 0.

## DEC-0280. Corrections to 277 (2026-09-24)

Context: review R27 of writer 24's work (DEC-0277) found a miscount in
the Context and a wording in DEC-0277(2) that does not read as Spanish.

Decision: (1) 277's Context says 70 lines were "review R26's 67 and the
Temple pair, less the Slave line, plus the two Nightblade lines ... plus the
Clothier pair writer 24a made". The Clothier pair is already one of R26's
67. The count is 67, less the Slave line, plus the two Temple priests
(which R26 did not count, DEC-0265(3) having made them neutral), plus the two
Nightblades: 70. With the Slave line (279) there are 71. (2) DEC-0277(2)'s
crusader and warrior copies said "yo misma hago de armero", which keeps the
topic "armero" but uses a masculine noun for the speaker. They now say "así
que de las labores de armero me encargo yo misma" (crusader) and "Y como
toda buena guerrera, de las labores de armero me encargo yo misma: no quiero
pelear..." (warrior), where "armero" names the trade. R27's "el trabajo de
armero lo hago yo misma" was not used: "trabajo" is the topic "work" and
linked a stray in both lines. (3) The Master-at-Arms Female copy said
"Estoy dispuesto a entrenarte": now "dispuesta". (4) DEC-0277(4), the Slave line
left unsplit, is superseded by DEC-0279.

Consequences: RUN-A151. topic-graph 0/0/0.

## DEC-0282. Corrections to 279; three more Slave lines split by speaker sex (2026-09-24)

Context: review R28 of writer 25's work (DEC-0279, RUN-A150) found
a miscount, a claim about the game that does not hold, and three sex-Any
lines of slaves that describe the speaker in the masculine though the
population that says them has women in it. Writer 26, 2026-09-24.

Decision: (1) DEC-0279(5) says the generic "esclavo" lines got "8 lines, plus
the Male Slave copy" of topic-graph-keep "slave" rows. There were 7 generic
lines plus the Male Slave copy, 8 rows (RUN-A150 corrected to match).
(2) DEC-0279(2) and its Consequences say the Female mi oficio Slave copy
(2038584011611703692) links "esclava" for Falura, "as the English does".
The text is right and stays, but the link never shows in the game: the
line, like its English, carries the filter NotLocal NoLore == 0, and
Falura's FaluraScript declares `noLore` (0), as slaveScript does for every
scripted slave, so neither she nor any slave with slaveScript is offered
the line; and she is the only speaker who answers the topic. (3) DEC-0279(5)'s
"their English 'slave' links nothing in the game" has one exception, the
Caldera Mine line 25286185281740314077 ("This slave says nothing. Stay
safe? Stay quiet.", smuggling raw ebony, class Slave, cell Caldera Mine,
no sex filter). All four Caldera Mine slaves (Neesha, Khazura, Inorra,
Gilm) are women, so it is split per DEC-0274: the Male original keeps
"Este esclavo no dice nada. ..."; the Female copy 4917644708489080822 says
"Esta esclava no dice nada. ¿Estar a salvo? Guardar silencio." and links
"esclava" as the English links "slave". Falura could meet the line only by
following the player into the mine during B3_ZainabBride (FaluraScript's
follow package), and then the English and the Spanish link alike. The
line's keep row now reads as the Male Slave copy's (inflection, masculine;
the Female copy links). (4) Two more sex-Any Slave lines describe the
speaker, and female slaves say them; both are split per DEC-0274,
which prefers the split for a self-description: "go free" 303214343264320459
(Khajiit, choice 2, "Please do not punish poor %Name"), Male "no castigues
al pobre %Name", Female copy 8321442384934511194 "no castigues a la pobre
%Name"; "Twin Lamps" 11533968133135718 ("%Name was sure..."; its result
script Journal HH_TwinLamps1 5 is copied), Male "%Name estaba seguro...",
Female copy 2425542472785078177 "%Name estaba segura...". (5)
twins-sex-words.tsv gains "este"/"esta" and "al pobre"/"a la pobre", which
gender_only does not read as agreement (-e/-a is not an o/a ending; "al"
against "a la" changes the word count).

Rejected: R28's neutral wordings "%Name lo siente muchísimo. Por favor, ten
piedad de %Name." and "%Name creía que sí..." (each drops a word the
English says of the speaker, "poor" and "sure", where the split keeps it);
leaving the Caldera line masculine because its link is nearly unreachable
(the speakers are all women, which 274 settles by itself).

Consequences: RUN-A153, RUN-A154 and RUN-A155. Info order 0 pairs out of
English order in the three topics; topic-graph 0/0/0, links 0, twins 0.

## DEC-0283. Books run 03: the Great Sage, the potentado, 2920 datelines (2026-09-24)

Context: run B03 (plan units 49-72, the first books run on the combined
brief, DEC-0273) put several volumes of three series through parallel
chunks, and their verified texts disagreed on terms the series shares.
Three disputes and the series pass after the workflow.

Decision: (1) "the Great Sage", the Feyfolken teacher (BookSkill_Enchant1,
BookSkill_Conjuration1 and 2, bookskill_enchant5), is "el gran sabio". The
English says Sage in all four books and he lectures his pupils Taksim and
Vonguldak and never prophesies, so the inherited "el gran vidente" (a seer)
was a meaning error, not a variant; bookskill_enchant5 changes when its unit
comes up. (2) "the Potentate" Versidue-Shaie is an office and lower case,
"el potentado Versidue-Shaie", under GUIDELINES Names (civil titles lower
case even before a personal name, "el emperador Reman III" in the same
book), not a byname standing for the name; BookSkill_Conjuration3 and
BookSkill_Heavy Armor2 write it so, and the other books that capitalize it
follow as their units come up. (3) The 2920 datelines read as Spanish
dates, "10 de Caída de la Escarcha, 2920" (books brief, Calendar), not
"Día 10 de"; the series line stays "2920, El último año de la Primera Era"
as the eleven other volumes have it. (4) "Crimson Plague" in the books is
"la plaga carmesí", lower case, as the Tribunal spell "Plaga carmesí" and
its dialogue say it. (5) "Old Barbyn's Farm" (Conjuration3 and 4) is "la
granja del viejo Barbyn": Old modifies Barbyn in the English pattern, and
the farm is no cell or door (DEC-0236(4)). (6) BookSkill_Destruction5
and BookSkill_Destruction5_open (identical English) carry one text
(DEC-0143(5)), the Destruction5 verified text with five clauses of the
_open one.

Rejected: keeping "gran vidente" for series consistency (the four books are
one series and the English settles it); "el Potentado" as a byname (every
volume says "the Potentate Versidue-Shaie", the office before the name);
"la Vieja Granja de Barbyn" (a coined place name the English does not need).

Consequences: STATUS B03; the STATUS book notes and the addendum's "Series
set by run B03" list the volumes still to follow. Two term calls go to the
owner: "the Heartland" ("el Área Central" kept in Heavy Armor2) and "the
Hist" ("la Arboleda" kept in Axe3).

## DEC-0285. "the Heartland" is "las Tierras Centrales" (2026-09-24)

Context: books run B03 (Heavy Armor2, twice) and other books (Speechcraft3, reflectionsoncultworship, varietiesoffaith) name Cyrodiil's central region "the Heartland"; the Spanish had "el Área Central", which reads as an administrative zone.

Decision: owner, 2026-09-24: "las Tierras Centrales", a region name with capitals, in books and dialogue alike.

Rejected: "el Corazón de Cyrodiil" (longer, names the province each time); keeping "el Área Central".

Consequences: every "Heartland" record is aligned; books outside the remaining plan are fixed in one sweep, those inside it by their run (the brief addendum says so).

## DEC-0286. The Hist are "los Hist" (2026-09-24)

Context: the Hist are the Argonians' sentient sacred trees, named as such in English. The Spanish renders them "la Arboleda" ("the Grove") in dialogue and books, and bk_annotatedanuad and bk_childrensanuad say "los Arboleda". Books run B03 kept "la Arboleda" in Axe3 pending this call.

Decision: owner, 2026-09-24: "los Hist" (plural agreement, "el Hist" for one tree where the English means one), keeping the English name, as the English treats it as a proper name for these beings, not a place. Every "Arboleda" meaning the Hist is rewritten; a topic id that says "Arboleda" is renamed with rename_topic.py and its links checked.

Rejected: "la Arboleda" (a translated name that turns the beings into a place).

Consequences: dialogue, journals and every done book are swept now; remaining books follow the brief addendum.

## DEC-0287. The Hist and Heartland sweep: scope and edge forms (2026-09-24)

Context: writer 27 applied DEC-0285 ("las Tierras Centrales") and 286
("los Hist") to every record. The English has "Hist" in bk_annotatedanuad,
bk_childrensanuad, bk_manyfacesmissinggod (lower-case "the hist"),
BookSkill_Axe3 and two dialogue lines (Trasfondo 18255178579924776,
Reeh-Jah 120501284514593885); "Heartland" in BookSkill_Heavy Armor2 (twice),
bk_arcturianheresy ("the Eastern Heartland"), bk_varietiesoffaithintheempire
("the Valley Heartland"), BookSkill_Speechcraft3 ("this Heartland wood"),
"Heartlanders" six times in bk_reflectionsoncultworship..., and lower-case
"heartland" in bk_provinces_of_tamriel and its five Cyrodiil dialogue copies
("The Imperial City is in the heartland, the fertile Nibenay Valley"),
bk_great_houses ("the heartland of Morrowind"), bookskill_enchant5 ("the
Colovian heartland") and BookSkill_Mysticism4 ("the heartland of Veloth").

Decision: (1) "the Hist tree" is "el árbol Hist"; "Hist sap" is "savia de los
Hist"; the lower-case "hist" of bk_manyfacesmissinggod is the same beings
("los Hist"). Every other "arboleda" in the corpus (Brodir Grove, the
Raven Rock grove, ordinary groves in books) is a real grove and stays.
(2) "the Eastern Heartland" is "las Tierras Centrales del Este", "the Valley
Heartland" "las Tierras Centrales del Valle", "this Heartland wood" "este
bosque de las Tierras Centrales". (3) "Heartlanders" is "los nativos de las
Tierras Centrales"; the same edit fixed the reflectionsoncultworship clause
that said the Heartlanders "respect" the Alessian Order "since time
immemorial" where the English says they "regard [it] as a dark age", and
the garbled "partes menores en los nativos y la historia imperiales"
("minor parts in Heartland and Imperial history"). (4) "The Imperial City is
in the heartland, the fertile Nibenay Valley" names the same central region
of Cyrodiil, so the book and its five dialogue copies say "en las Tierras
Centrales" despite the lower case. (5) A lower-case "heartland" of another
land (Morrowind, Veloth, Colovia) is a plain noun and keeps its rendering;
terms/core `heartland.place` carries three accepted exceptions for them.

Rejected: keeping the Nibenay line generic ("el corazón del país"): it is the
region the owner named, and the term would need five more exceptions to
hide it; aligning the Morrowind and Veloth "heartland" (the region name
belongs to Cyrodiil).

Consequences: terms/core gains `hist.lore` and `heartland.place`, so lint
enforces both; tables/proper-nouns.tsv gains "Hist" and "Tierras Centrales";
the books brief addendum and combined brief state both rules for the
remaining runs.

## DEC-0288. Books run 04: Prince of Plots, tsaesci, the 2920 names (2026-09-24)

Context: run B04 (plan units 73-96) put nine more 2920 volumes, both "Bone"
volumes and the Aedra and Daedra pair through parallel chunks. The
verifiers matched the reviewed siblings, but several names the English
itself spells two ways, and one epithet the corpus renders two ways, need
one form across books.

Decision: (1) Boethiah's "Prince of Plots" is "Príncipe de las
Conspiraciones" in every book (four records already say it; bk_ChangedOnes
"Príncipe de las Intrigas" follows, and bk_darkestdarkness "Father of
Plots" is "Padre de las Conspiraciones"). Its case follows DEC-0244:
capitals where it stands for the name ("el llamado Príncipe de las
Conspiraciones"), lower case in Restoration4's list of descriptive
appositions ("Boethiah, príncipe de las conspiraciones; ... Mehrunes
Dagon, príncipe del desastre"). (2) "Tsaesci" as a people is a race word
and lower case ("los tsaesci de Akavir"; GUIDELINES Names), as Spear2 and
Short Blade3 now write it; bk_AnnotatedAnuad, bk_ChildrensAnuad and
bookskill_long blade3 follow as their units come up; the land Tsaesci
keeps its capital. (3) A name the English misspells once in a series takes
the series form: "Castillo Giovese" (Long Blade2 "Giovesse"), "Paso
Dorsza" (Speechcraft3 "Dozsa"), "Welleg" (Restoration4 "Wellig"), "Rijja"
(Mercantile3 "Raja"), "Gorkith" (Medium Armor2-3 alternate Gorkith and
Gorklith; Gorkith is the form the narrator introduces). Short Blade3's
datelines are Estrella Vespertina, the book's own month, although the
English says Sun's Dusk. (4) bk_AedraAndDaedra and bk_Aedra_Tarer_Unique
(identical English) carry one text, the bk_AedraAndDaedra one with the
English's final break (DEC-0143(5)).

Rejected: "Príncipe de las Intrigas" (one record against four); capitals
for the epithet in a list of descriptive appositions (DEC-0244(1));
"Tsaesci" capitalized as a people (a calque of the English capital, as
"guardias rojos" and "kothringi" are lower case); the English's one-off
spellings (they break the series for no reason the English gives).

Consequences: STATUS B04; the addendum's "Series set by run B04" and its
"Later runs" list the records still to follow.

## DEC-0289. Books run 05: Stormcrown, Straw and Darkmoor, the Barenziah and Ajira headings (2026-09-24)

Context: run B05 (plan units 97-120) reviewed bk_ArcturianHeresy, the
three Biography of Queen Barenziah volumes, both Ajira reports and the
five Beram journals in parallel chunks. Two names had more than one
rendering in the corpus. Stormcrown had three: bk_ArcturianHeresy
"Cúspide de Tormenta" (the run's writer made it "Corona de Tormenta"),
Morrowind dialogue 152371261350415987 "Talos Trueno-de-Tormenta" and
Tribunal 28629211662400720427 and 9380184811501515249 "Talos Stormcrown"
(both Botas del apóstol). Straw and Darkmoor had two: upstream wrote
"Popote" and "Páramo Oscuro" in bk_BiographyBarenziah1-2 (6 uses), but
"Straw" and "Darkmoor" in the five bk_RealBarenziah volumes (about 60
uses; their notes keep Straw on purpose). No terms/ entry or proper-nouns
row covered either name.

Decision: (1) Stormcrown is "Corona de Tormenta" in all three records
("Talos Corona de Tormenta" in the dialogue). The English decides it:
"After their victory, the Nords called Hjalti Talos, or Stormcrown"
glosses the name Talos, so the meaning has to come through, and the same
paragraph gives the image ("a storm that followed just above his head").
(2) Straw (the stable boy) and Darkmoor (Count Sven's county in Skyrim)
stay in English in both Barenziah series. GUIDELINES Names keeps names of
people and places as in English unless the upstream already translated
them. Here the upstream did both, so one English name, one Spanish name
decides it: the English form, which the Real Barenziah books already
use. (3) Every Biography volume's title line repeats its name field
("Biografía de Barenziah vol. I", "vol. II", "vol. III"), as the brief
requires. The English title lines ("Biography of Queen Barenziah, Vol 2")
differ from the English names, but vol. II and III already followed the
names. (4) Both Ajira reports carry the heading "Informe de Ajira para
ascender a oficial" ("Journeyman Report"), and the Beram journals say
"retumbos" for "rumblings" (journals 2 and 4).

Rejected: "Trueno-de-Tormenta" (thunder is not a crown; a sense error);
"Stormcrown" left in English (it drops the gloss the book is making, and
pass 7 translated transparent epithets, DEC-0155); "Popote" (in
Mexico a drinking straw, not the hay a stable boy's name suggests);
"Paja" (a translated name used by 6 records against 60, and a vulgar
reading in several regions); "Páramo Oscuro" (Skyrim's places stay in
English in these books: Whiterun, Rifton, Sunguard); "Biografía de la
reina Barenziah" as vol. I's title line alone (breaks the series).

Consequences: STATUS B05; the addendum's "Series set by run B05".
terms/core gets `stormcrown.epithet` ("Corona de Tormenta"), and
`straw.npc` and `darkmoor.place` (kept in English) once this entry is
appended, because term_store refuses a decision ref it cannot find.

## DEC-0290. "la dinastía Septim", "la familia Septim": lower case before a dynastic name (2026-09-24)

Context: run B06's bk_BriefHistoryEmpire1 verifier disputed the writer's
"la Familia Septim" and "la Dinastía Septim", which copy the capitals of
the English "Septim Family" and "Septim Dynasty". The books wrote the
capital form 14 times against 4 in lower case; the dialogue (topics
Imperio and Uriel Septim) already wrote "dinastía Septim" 11 times.
tables/proper-nouns.tsv protects only "Septim", and no DECISIONS or
GUIDELINES entry settled the case of the common noun.

Decision: (1) The orchestrator ruled that Spanish orthography settles it:
"dinastía" and "familia" before a dynastic name are common nouns and take
lower case ("la dinastía Septim", "la familia Septim", "la familia
Lariat", like "la dinastía Tudor"). The reasoning is DEC-0288(2)'s:
an English capital on a common noun is not copied. (2) The same holds for
a common noun with an adjective or standing alone: "la dinastía
coloviana" (bk_BrothersOfDarkness), "la dinastía cyrodílica de Reman"
(bookskill_enchant5), "la dinastía Anaquinine" and "Su dinastía"
(bk_varietiesoffaithintheempire), and "la familia real" for "the Royal
Family" (bookskill_mystery5, 4 uses). (3) Swept on 2026-09-24 (run B06):
the eight Brief History volumes in the run, plus bk_madnessofpelagius
(2), bk_varietiesoffaithintheempire (3), bookskill_enchant5 (2),
bookskill_mercantile2 (1), bookskill_speechcraft2 (1) and
bookskill_mystery5 (4). No record in spell-nofix.txt or variety-keep.txt
had one. Names that are proper names stay capitalized: "el Imperio
Septim" (the Septim Empire), "la Guerra del Diamante Rojo".

Rejected: the capitals of the English (a calque of English title case,
and against the dialogue's 11 uses); leaving it to each book (the Brief
History series had both forms in one volume).

Consequences: STATUS B06; the addendum's "Series set by run B06". No
terms/core entry: term_store refuses a decision ref it cannot find, and
legacy-v1 matching cannot tell the common noun's case from the name's.

## DEC-0291. Books run 06: the Brief History series, Wrathmen, the Changed Ones (2026-09-24)

Context: run B06 (plan units 121-144) had four books in two copies each
(bk_BriefHistoryEmpire1-4 and their Odral Helvi _oh copies) and the two
copies of No-h's picture book of wood, all verified in parallel chunks,
and three siblings: bk_BookOfLifeAndService and bk_BookOfRestAndEndings,
bk_AnnotatedAnuad (B05) and bk_ChildrensAnuad, bk_CalderaRecordBook1 and 2.
The parallel texts disagreed on the title line ("Una breve historia del
Imperio" in five, "Breve historia del Imperio" in three), the volume word
("volumen", "libro", "tomo"), "the Sage" ("sabio", "vidente", "Místico"),
"Golden Age" (vol. 4 had "Era Dorada") and the Wrathmen ("hombres de ira"
against "los Furias").

Decision: (1) Each Brief History volume and its _oh copy carry one text;
the English differs only in curly against straight quotes (vol. 1, 3, 4)
and final line breaks, which the Spanish follows. Vol. 1 and 3 take the
plain copy's verified text, vol. 2 and 4 the _oh copy's (the verifier
there fixed the calques the other kept). (2) All eight title lines read
"Breve historia del Imperio": the dialogue cites that title (TG_SS_Plutocrats,
libros de historia) and a Spanish title drops the English article; the
next line keeps "Primera parte" .. "Cuarta parte" for "Part One" ..
"Part Four", and the prose says "tomo" for "Volume" throughout. (3) "the
Sage X" is "el sabio X" (Montalius, Eraintine, Ugaridge), lower case as
"el sabio Geocrates"; "Golden Age" is "la Edad Dorada"; "Isla Summerset"
(corpus form) for the English's "Summurset Isle". (4) Wrathmen, Bonemen
and Mistmen are "hombres de ira / de hueso / de bruma", lower case as
ranks of beings, in both Tel Fyr books ("EL RITUAL PARA PONER FIN A LOS
HOMBRES DE IRA"). (5) "the Changed Ones" is "los Transmutados", the name
of bk_ChangedOnes ("Los transmutados", DEC-0157): both Anuad books
change "los Transformados". (6) The two picture books of wood carry one
text and keep "Boat Ack" verbatim (nothing in the game explains it).
(7) bk_CalderaRecordBook2 opens with Record Book 1's sentence ("Este
libro lleva la cuenta del ébano extraído en Caldera y enviado desde
allí.").

Rejected: "Una breve historia del Imperio" (the English article carried
into a Spanish title); "Breve historia del Imperio, volumen N" as the
title line (the English puts the number on its own line); "los Furias"
(a masculine article on a feminine noun, and it drops "men");
"Esqueletos" for Bonemen (the plain creature); "Acuse de Recibo de Barca"
(a guess at "Ack").

Consequences: STATUS B06; the addendum's "Series set by run B06";
bk_varietiesoffaithintheempire (338, B15) has "el Propósito Psijiic" for
the "Psijic Endeavor" that bk_ChangedOnes now calls "el Empeño Psijic".

## DEC-0292. "Sobre Morrowind, la provincia imperial": the subtitle is lower case, and the dialogue cites it that way (2026-09-24)

Context: run B07's bk_OnMorrowind writer lower-cased the subtitle line
"the Imperial Province" ("la provincia imperial"). The verifier agreed but
logged a dispute, because 6 of the 8 dialogue lines that cite the full
title wrote "Sobre Morrowind, la Provincia Imperial" (topic historia de
Morrowind, 1071_historia_de_Morrowind.json: 12474147772691111755,
26641290942936731915, 2824215751328330834, 31831207152653332496,
26431244142805929937, 27365739087626328). The other two (book_history
236713753295718220, book_OnMorrowind 2792793691877310201) were already
lower case. The book's name field is only "Sobre Morrowind" (DEC-0157),
and no entry had settled the subtitle.

Decision: (1) The orchestrator ruled lower case. Spanish titles capitalize
only the first word and proper names, and the subtitle is a descriptive
apposition. It says what Morrowind is, a province of the Empire, and the
book's thesis is Morrowind's "transition from an independent nation to a
province of the Empire". It is not Cyrodiil's byname "the Imperial
Province", which keeps its capitals ("Cyrodiil (also known as the Imperial
Province)"). The reasoning is DEC-0244's split between descriptive
apposition and byname, applied to a title. (2) The book keeps "Sobre
Morrowind<BR>la provincia imperial" as its title lines. The 6 capitalized
dialogue citations now read "Sobre Morrowind, la provincia imperial", so
all 8 citations and the book agree. No other record in src/ cites the
title. None of the 6 lines is in spell-nofix.txt or variety-keep.txt, and
the change of case touches no topic link.

Rejected: "la Provincia Imperial" (the English title case, and the byname
of another province); following the 6-to-2 dialogue majority (a majority
does not settle orthography, DEC-0290).

Consequences: STATUS B07; the addendum's "Series set by run B07". No
terms/core entry, because the title is not a name field and legacy-v1
matching cannot tell case.

## DEC-0293. Books run 07: the House of Troubles pair, its name, and the series forms carried into the run (2026-09-24)

Context: run B07 (plan units 145-168) had one pair with identical English,
bk_HouseOfTroubles_c and _o. They were verified in parallel chunks and
came back with different wordings. Both writers flagged the name field
"La Casa de los problemas": every mention in the body, the Tribunal and
Bloodmoon journals and the dialogue (Malos Daedra, buenos daedra, Cuatro
Esquinas, Hlireni Indavel, the TT_* pilgrimages) writes "la Casa de los
Problemas", and tables/proper-nouns.tsv protects that phrase as a deity
name. bk_ILHermit_Page cited "Una breve historia del Imperio", which B06
had dropped (DEC-0291(2)).

Decision: (1) The two House of Troubles copies carry one text, the _c
verifier's (it restored the impersonal "se le / se les" of DEC-0047,
which the writer had changed to "se lo / se los"). The _o writer's
"dios-rey" for "god-king" is taken into that text, because DEC-0070
and the God-King term put god first. That closes the two deferred
god-king.legacy exceptions, which are removed from terms/core. (2) The
name field of both copies and their title lines become "La Casa de los
Problemas". The House of Troubles is a proper name (the proper-nouns row),
and DEC-0157(6) keeps proper names capitalized inside a sentence-case
title ("Las Grandes Casas de Morrowind"). No dialogue cites the book by
title, and no terms/core entry names it, so lint's name rows stay at 0.
(3) bk_ILHermit_Page cites "Breve historia del Imperio", the title line of
all eight Brief History volumes. (4) bk_OverviewOfGodsAndWorship's
"Associate Scribe" at the Imperial University is "escriba asociado" (the
associate.legacy form), not "escriba adjunto", so the rank word stays one
word across the corpus and needs no exception. (5) Forms the verifiers
confirmed and later books should follow: "Palacio de la Serpiente" for
Tsaesci's "Snake Palace" and "Mil Islas de los Monos" for Tang Mo
(bk_MysteriousAkavir; "snake" is serpiente throughout the book); "Monte
Dagoth-Ur" where the English says "Mount Dagoth-Ur" (bk_PigChildren), but
"el Monte de Dagoth-Ur" where it says "Mount of" (bk_RealBarenziah5);
"magíster del Gremio" for Guildmagister, "el palatino" for Palatinus
(bk_OriginOfTheMagesGuild); "Quebrantador" and "Lamento" for Sunder and
Keening, and "alto señor artesano" (bk_Dagoth_Urs_Plans); Nocturnal's
"la Señora de la Noche" and "mistress" as "señora" (bk_InvocationOfAzura).
bk_NerevarMoonandStar's legend now matches the passage that
bk_A1_7_HuleeyaInformant quotes, word for word ("la gente de las Casas").

Rejected: the _o text as the pair's text (it had "se los" in impersonal
use); "La Casa de los problemas" kept as the name (it lower-cases a
protected proper name); "escriba adjunto" (a second word for the same
English rank, and a term exception).

Consequences: STATUS B07; the addendum's "Series set by run B07";
terms/core: 2 stale god-king.legacy exceptions removed. The same
exception for bk_varietiesoffaithintheempire stays until its unit (338,
B15), which should say "dioses-reyes".

## DEC-0294. Books run 08: the Real Barenziah title lines, the Ring of the Ancestors, the Hunt books, and title lines that are a different English heading (2026-09-24)

Context: run B08 (plan units 169-192) reviewed bk_RealBarenziah5, the
last volume of a series whose other four are queued for run B13, the two
Nerevar books beside the Nerevar dialogue, and two books on Hircine's Hunt.
Vol. V's writer made its title line repeat the name ("La auténtica
Barenziah vol. V"), but vols. 1-4 still said "La auténtica Barenziah,
parte N". bk_SaintNerevar's first paragraph has the same English as two
Nerevar topic lines (166029005404325427, 13394287323155030344), which
wrote "anillo de los antepasados" lower case where the books capitalize
it. A third line, 1346229569436726904, has the English of the legend that
bk_NerevarMoonandStar and bk_A1_7_HuleeyaInformant quote, and still said
"Pueblo de la Casa" for "House People" (a B04 note). bk_Yagrum's_Book and
bk_a1_1_elone_to_Balmora kept title lines that differ from their names.

Decision: (1) All five Real Barenziah title lines repeat their names, "La
auténtica Barenziah vol. I" .. "vol. V". The English line "The Real
Barenziah, Part N" is the same title as the name "The Real Barenziah v N",
so the brief's title rule applies as it did to the Biography volumes
(DEC-0289(3)). Vols. 1-4 were changed by hand in this run (only the
title line; vol. 1 and 4 are in variety-keep). (2) "Ring of the
Ancestors" is "Anillo de los Antepasados", capitalized as the English
capitalizes it, in books and dialogue. The two topic lines take the
capitals, and 1346229569436726904 takes the books' wording word for word
("la gente de las Casas", DEC-0293(5)). (3) The Hunt books agree:
"la Caza", "la Caza Salvaje" (plural "Cazas Salvajes"), "Lanza de la
amarga piedad", "la Piel del salvador"; the ritual roles keep their
capitals (Cazador, Liebre, Presa Inocente) and "el maestro de la Caza" is
an office. (4) When the English title line is a different heading from the
English name, not the same title in another shape, the Spanish title line
follows the English heading: bk_Yagrum's_Book "Artefactos tamriélicos"
("Tamrielic Artifacts", name "Tamrielic Lore", "Sabiduría tamriélica"),
which bk_Artifacts_Tamriel shares, and bk_a1_1_elone_to_Balmora "De Seyda
Neen a Balmora por el camino" ("From Seyda Neen to Balmora by Road", name
"Indicaciones de Elone a Balmora"). The brief's "the name wins" is for a
title line that drifted from the name in translation. (5) Forms the
verifiers confirmed for later books: "servidor" for a Telvanni retainer
(DEC-0071; bk_RealNerevar's retainer.legacy exception removed);
"Final de la Cosecha" for Harvest's End (IC11_shirt); "la Congerie" for
the Congeries (bk_VagariesOfMagica); "Su Soberanísima Majestad",
"caballero andante", "Orden Imperial de los Espadas" and the rank
"novato" in Caius's package; "Banco Redoran", "Banco Telvanni" for the
vaults; "resistir magicka" without the article (resist-magicka.spell).

Rejected: "La auténtica Barenziah, parte N" kept in vols. 1-4 until their
run (the series would show two title shapes until B13); vol. V back to
"parte 5" (against the brief and DEC-0289(3)); "anillo de los
antepasados" lower case (the English capitalizes a named ring, and three
books already do); "Sabiduría tamriélica" as Yagrum's title line (a title
the book's own heading does not say).

Consequences: STATUS B08; the addendum's "Series set by run B08";
terms/core: house-of-troubles.lore (DEC-0293), the bk_realnerevar
retainer.legacy exception removed. bk_Artifacts_Tamriel (558, B24) copies
bk_Yagrum's_Book's B08 text from "Cota de malla del señor" on.

## DEC-0295. "las artes de la necromancia", "nuestro arte": the necromancer's Art is lower case (2026-09-24)

Context: run B09 (plan units 193-216) reviewed the three Corpse
Preparation volumes, whose English capitalizes the author's word for his
discipline throughout: "the Arts of Necromancy", "our Art", "our Arts",
"the study of the Art". The vol. I writers split: the _c copy wrote lower
case, the _o copy kept the capitals, and vol. III's verified text kept
"nuestro Arte". The _o verifier logged the dispute: the capital marks the
author's name for his own craft, and "el estudio del Arte" in lower case
could read as art studies.

Decision: lower case, as DEC-0290 (citing DEC-0288(2)): an English capital
on a common noun is not copied. "las artes de la necromancia", "nuestro
arte", "nuestras artes", and "el estudio de nuestro arte" where the
English "the study of the Art" alone ("el estudio del arte") would read
as the fine arts. Applied to vols. I (_c and _o), II and III. The corpus
already writes "las artes necrománticas" and "las artes oscuras" in lower
case.

Rejected: "Arte/Artes" with the capital (the English typographic habit on
a common noun, which DEC-0290 does not copy); "las Artes de la
necromancia" (mixes the two cases in one phrase).

Consequences: STATUS B09; the addendum's "Series set by run B09".

## DEC-0296. Books run 09: Corpse Preparation, the Bartender's Guide pair, the Stranger verses, the two charters, and "Breve historia de Morrowind" (2026-09-24)

Context: run B09 (plan units 193-216) reviewed the Corpse Preparation
series (bk_corpsepreperation1_c and _o with identical English, 2_c, 3_c),
the two copies of the Bartender's Guide (identical English, written in
parallel chunks with different texts), bk_a2_1_thestranger beside
bk_a1_4_sharnsnotes and Nibani Maesa's recitation (topic "el Extraño"),
the Fighters and Mages Guild charters, bk_darkestdarkness and
bk_a2_1_sevenvisions. bk_ShortHistoryMorrowind, reviewed in B08, still
carried the article DEC-0291(2) dropped from the Brief History.

Decision: (1) Corpse Preparation: vol. I's two copies carry one text (the
_c verifier's, plus the _o verifier's "con solo un pequeño montón de
piedras encima" for "with only a small cairn"); vol. III "Tomo tres" as
vols. I-II write the number ("Volume 3" in the English); "nigromantes"
lower case in all three volumes (a member noun); the title lines keep
"Sobre la preparación del cadáver" / "Tomo N: ..." against the short
names "Preparación de cadáver vol. N" (DEC-0294(4): the English title
line is a different heading). (2) The Bartender's Guide copies carry one
text; each item line takes the item's record name verbatim ("1 parte de
Corazón de daedra", "Pétalos de verdeamarga", "Sales vacuas", "Liquen
verde", "Harina de hueso", "Azúcar lunar", "Flin"); the running prose
follows the English sense in lower case ("el noveno día de duelo", "la
magnificencia que fue Mordrin Hanin", "las fórmulas de Hanin"); "Copa del
Tránsito"; "frasco" for flask (flask.legacy). The ingredient
ingred_bittergreen_petals_01 is renamed "Pétalos de verdeamarga" (DEC-0050;
it still said "Pétalos de Verde-Amarga"), and so is the Bloodmoon
greeting 2326845792330332319. (3) "El extraño": bk_a2_1_thestranger and
bk_a1_4_sharnsnotes quote the verses word for word as Nibani Maesa's
reviewed lines (1297126814324225932, 28402318451627019758), and the
prophecy's opening now takes the subjunctive in all three places ("Cuando
la tierra se quiebre, y los cielos se vuelvan negros, / Y los durmientes
sirvan a las siete maldiciones"): a future "cuando" takes the subjunctive.
(4) The charters agree: "Ley de Gremios" for the Guilds Act, "coliseos"
for the arenas, "el potentado Versidue-Shaie", both title lines
"Estatutos imperiales del Gremio de X" (the English title line; the names
are the short labels), "Normas y procedimientos", "Requisitos de ingreso",
"Solicitudes de ingreso", the same Attachment A sentences ("provincia de
Morrowind" lower case). bk_charterMG's schools are lower case (DEC-0250).
(5) bk_darkestdarkness says "Padre de las Conspiraciones" (DEC-0288).
(6) bk_a2_1_sevenvisions is named "Las Siete Visiones", as the topic
"las Siete Visiones" and journal A2_1_MeetSulMatuul, and its heading
reads "Las Siete Visiones de las siete pruebas del Encarnado" (DEC-0264(2)).
(7) "A Short History of Morrowind" is "Breve historia de
Morrowind" without the article, as DEC-0291(2) did for the Brief
History of the Empire: the name field, the title line and the dialogue
citations 1549121151198319317, 2432486371929512484 (historia de
Morrowind) and 236713753295718220 (journal book_history).

Rejected: two texts for the Bartender's Guide copies; ingredient names in
lower case mid-line (the brief's item-line rule takes the record name
verbatim); "Estatuto de Gremios" (it clashes with the charter word
"Estatutos"); "las arenas" (reads as sand; the project's arena is
"Coliseo"); bk_a2_1_thestranger's own fuller rendering of the verses
("se ahoguen en negrura", "nacido desnudo y de padre incierto") against
the dialogue the book is quoted in (one text for the prophecy); "Una breve
historia de Morrowind".

Consequences: STATUS B09; the addendum's "Series set by run B09";
terms/core: short-history-of-morrowind.book (citing DEC-0291 until
this entry lands). bk_wherewereyoudragonbroke (341, B15; the speaker
label "Mannimarco, Dios de los Gusanos, los Nigromantes:") and
bk_ArkayTheEnemy (variety-keep, by hand) still capitalize "Nigromantes":
check each when it comes up.

## DEC-0297. "los Grandes Cenagales": a scathe is an ashmire, a "cenagal" (2026-09-24)

Context: run B10 (plan units 217-240) reviewed bk_guide_to_vvardenfell,
whose Molag Amur section names "the worst part of Molag Amur, called the
Great Scathes". The inherited Spanish said "las Grandes Brasas"; the
verifier proposed "los Grandes Cenagales" and logged the dispute, since
the guide describes Molag Amur by its lava pools and ash pavements. The
word occurs elsewhere only in bk_poisonsong6, which defines it: "The
ashmire appeared quite suddenly... It was a huge unnamed scathe", "Do you
know a way around the scathe?", and the guards' bodies sink "beneath the
ashmire". No term covers either word; the project's only rendering of
ashmire is bk_poisonsong6's "cenagal de cenizas" (5 times), whose
"scathe" lines said "ciénaga".

Decision: a scathe is an ashmire, and takes the ashmire's noun:
"cenagal". The Great Scathes are "los Grandes Cenagales"; bk_poisonsong6
says "Era un enorme cenagal sin nombre" and "¿Saben de algún camino para
rodear el cenagal?" (was "ciénaga", "evitar la ciénaga"), so one book
defines the word the other uses as a name.

Rejected: "las Grandes Brasas" (embers: a heat sense the English does not
give the word, and no link to the ashmire the other book equates it
with); "ciénaga" for the scathe beside "cenagal de cenizas" (two nouns for
what the English says is one thing).

Consequences: STATUS B10; the addendum's "Series set by run B10";
bk_poisonsong6 (299, B13) keeps "cenagal" when its unit comes up.

## DEC-0298. Books run 10: the guides as one series, retainers, "lord-hechicero", the Gwylim press and Galur Rithari's title line (2026-09-24)

Context: run B10 reviewed the five guides (Ald'ruhn, Balmora, Sadrith
Mora, Vivec, Vvardenfell) in parallel chunks, and their Spanish drifted
in the headings and shared terms; the Vvardenfell guide repeats in its
English sentences of the Vivec, Sadrith Mora and Balmora guides, and its
writer had followed the dialogue twins of those paragraphs instead. The
Vivec guide's verifier restored "servidores" for retainers and flagged
the Redoran topic line that still said "vasallos". The Gwylim press
appeared as "Editorial de la Universidad de Gwylim" in the run and as
"la Universidad de Gwylim Press" in BookSkill_Athletics1.
bk_galur_rithari's_papers' writer and verifier disagreed on its title
line.

Decision: (1) The guides share their headings and terms: "Servicios",
"Figuras notables", "Transporte" ("Viajes y transporte" where the English
says "Travel and Transportation"), "sede de distrito" for "district seat",
"puerto de zancador de ciénagas", "por un módico precio" for "for a
modest fee", "Puerta Sur", "Puerta Oeste". (2) Where the Vvardenfell
guide repeats a city guide's English, it repeats its Spanish: "la
población más grande", "todo un pueblo", "el Palacio de Vivec", "Los
forasteros suelen limitarse al Cuartel Extranjero" (the English "Foreign
Canton" is a slip for the Foreign Quarter the next paragraphs name),
"alberga el Consejo Telvanni, aunque en realidad solo uno de los
consejeros Telvanni vive en la ciudad", "una población isleña", "los
servidores Telvanni". The dialogue twins keep "Cantón Extranjero" and
"el palacio de Vivec": their wording is bound by the hyperlinks the
English offers (DEC-0163), and a book has none. (3) Retainers are
"servidores" (retainer.legacy, DEC-0071): the Vivec guide twice, and
dialogue 16878356283055619 "parientes y servidores Redoran". (4)
"lord-hechicero" is lower case mid-sentence (DEC-0046, rank words
after a hyphen): the Vvardenfell guide and its 10 dialogue twins in
topics Tel Fyr and Tel Aruhn. (5) The University of Gwylim Press is "la
Editorial de la Universidad de Gwylim" (bk_frontierconquestaccommodat;
BookSkill_Athletics1 by hand, a variety-keep record). (6)
bk_galur_rithari's_papers keeps the title line "Escritos privados de
Galur Rithari, Boyante Armiger", the English text's own heading, against
the name "Escritos de Galur Rithari" (DEC-0294(4)). (7) Hetman
Abelmawia is "Cacique Abelmawia" in bk_gnisiseggminepass, as the NPC and
the topic. (8) bk_guide_to_balmora names the strider's real fourth stop
("Ald'ruhn, Suran, Vivec y Seyda Neen"; the English repeats Ald'ruhn),
as the caravaner's destinations and dialogue give it.

Rejected: "Personajes destacados" beside "Figuras notables"; "sede del
distrito de la Casa X" (reads as the district belonging to the House);
"vasallos" for retainers; "Cantón Extranjero" in a book (a place that
does not exist); the dialogue's "hogar del Consejo Telvanni" in the book
(the calque the Sadrith verifier removed); "Universidad de Gwylim Press"
(half-translated); cutting Galur Rithari's title line to the name (drops
"privados" and "Boyante Armiger", which the English heading carries).

Consequences: STATUS B10; the addendum's "Series set by run B10";
terms/core: 5 stale exceptions removed (hide.legacy bk_firmament,
magister.legacy bk_galerionthemystic, manor.legacy bk_graspingfortune,
bk_great_houses, bk_guide_to_balmora). bk_widowdeed (342, B15) still
signs "Hetman Abelmawia".

## DEC-0299. Books run 11: the deed formula, "muthsera", the licence sentences and the Kagrenac and Llaalam copies (2026-09-24)

Context: run B11 (plan units 241-264) reviewed three deeds in parallel
chunks (bk_landdeed_hhrd, bk_landdeedfake_hhrd, bk_indreledeed), which open
with the same English formula ("By the Grace of ALMSIVI, Lords and Rulers
of All", "Know all Dunmer by these words that", "Seal of the Buyer") and
came back with three versions of it: capitals or lower case for the
style, "por la presente" or "por el presente documento", and "Muthsera"
or "muthsera" before a name. Three more deeds with the same formula come
in later runs. bk_hospitality_papers repeats in four sentences the legal
English of bk_arrilles_tradehouse (reviewed in B09), and its writer
rendered them differently. bk_kagrenac'sjournal_excl and
bk_kagrenac'splans_excl share their bracket sentence, and
bk_letterfromllaalam and _2 have identical English; each pair was written
in parallel. The dialogue writes the vocative "Muthsera" with and without
the capital (the English does too).

Decision: (1) One deed formula: "Por la gracia de los ALMSIVI, señores y
soberanos de todo" ("gracia" is a common noun, as in "por la gracia de
Dios"; the style is a descriptive apposition, DEC-0244, like a
king's "rey de Castilla"), "Sepan todos los dunmer por la presente que",
and "Sello del comprador", "Sello del vendedor", "Sello de los
compradores" for Seal (the English says seal, not signature). Where two
deeds share English they share Spanish ("las tierras al sur del Feudo
Arvel y al este de Pelagiad"). (2) "muthsera" is lower case before a name
and as a vocative mid-sentence ("el muthsera Rovone Arvel", "¿Qué pasa,
muthsera?"): it is the honorific "sera", which the corpus writes lower
case in over 100 lines, and an English capital on a title word is not
copied (DEC-0290). A signature line and a sentence-initial
"¿Muthsera?" keep the capital. Applied to the three deeds,
bk_hospitality_papers and the Hello vocatives 746352221329031174 and
190026394271627615. (3) A licence repeats the other licence's Spanish
where the English repeats it: bk_hospitality_papers takes
bk_arrilles_tradehouse's "por la gracia de todos los dioses rey de
Morrowind ...; defensor del pueblo y de la ley; leal servidor del ...",
"ha otorgado fianza con sus fiadores", "cuyos nombres se escriben más
abajo", "durante tres años completos contados desde hoy" and the proviso
"con la condición de que, si ... no observa fiel y cabalmente ..., esta
licencia cesará de inmediato y quedará del todo nula". (4)
bk_kagrenac'splans_excl takes bk_kagrenac'sjournal_excl's bracket sentence
word for word and keeps the English's "Ald Aldmeris". bk_letterfromllaalam
and _2 carry one text; their category lines are not item records and take
plain sentence case ("Bienes duraderos"), and "Artefactos d." keeps the
English abbreviation unexpanded. (5) Forms the verifiers confirmed for
later books: "abad de Holamayan" lower case in the Apographa brackets
(bk_kagrenac'stools); undead kinds "espirituales, con carne y sin carne",
"aparición" for wraith (bk_legionsofthedead, as the undead topic lines);
"mi bomboncito" for Crassius Curio's "dumpling" in his play, as in his
dialogue; bk_indreledeed corrects the English slip "Velando" to Velanda.

Rejected: "Señores y Soberanos de Todo" with capitals (an English title
case on common nouns); "Gobernadores" (a provincial office, not the
English "Rulers"); "Firma" for Seal; "por el presente documento" beside
"por la presente" (two wordings of one formula); "Muthsera" with the
capital mid-sentence (the dialogue majority is not orthography); the
future subjunctive "dejare" in the hospitality proviso (the B09 licence
already has the plain "no observa", and one text serves both); expanding
"D." to "dwemer" (the English leaves it coy).

Consequences: STATUS B11; the addendum's "Series set by run B11";
bk_stronghold_c_hlaalu (324) and bk_stronghold_ld_hlaalu (325, B14) and
bk_widowdeed (342, B15) take the formula; bk_sharnslegionsofthedead (318,
B14) copies bk_legionsofthedead's text; bk_thelostprophecy and
bk_thesevencurses (328-329, B14) write "abad de Holamayan".

## DEC-0300. Four quest links restored: centurión araña, encontrado muerto, fe verdadera in the Ordinator greeting, AddTopic "puerta cerrada" (2026-09-24)

Context: the first `linkmap learnable` run (TOOL-0301) found three
English-learnable topics that no Spanish line or script taught, and one
AddTopic naming a dead id. `topic-graph` could not see any of them,
because each English link was excused line by line in
`topic-graph-keep.tsv`, including the `faith` `*` rule of entry DEC-0206.

- `centurion spider`: the English links it in 246551470990629104 and
  5249272462913321422 ("the centurion spider, the centurion sphere, and
  the steam centurion"). The Spanish id was the plural "centuriones
  araña", while the lines, the topic's own two responses and the Creature
  term all say "el centurión araña".
- `found dead`: answered only by Meralyn Othan and Almalexia (Tribunal,
  TR_ShowPower). Almalexia's line under "Final de los Tiempos"
  (617217641178732517, English "many of their members have been found
  dead") is how the player learns the quest topic. The eight others
  report a man found dead (Meralyn's brother, Drinar Varyon, Fedris Hler,
  Vandas, Ienas Sarandas, Gavas). Every subject is masculine, and the
  feminine id "encontrada muerta" matched none of them.
- `faith`: its only responder is ordinator_high fane. The English teaches
  the topic chiefly through that Ordinator's own greeting, "Faith, law,
  and justice. Walk on." (10226130343113922755, 1592024070112572945). The
  Spanish id "fe verdadera" (entry DEC-0206) appeared only in an Idle bark,
  which never links (TOOL-0238), and in the topic's own response.
- DialogueInfo 259416102111428375 (escritor anónimo, TR09_Journalist
  20): its result script said `addtopic "locked door"`, but the topic is
  "puerta cerrada".

Decision: (1) `rename_topic.py "centuriones araña" "centurión araña"`. The
two lines already spell the singular and now link it. The list line
2702611209137626743 ("spider centurions" in the English) now links it
too, as it already linked "centurión esfera", and it is accepted as the
same concept. (2) `rename_topic.py "encontrada muerta" "encontrado
muerto"`, and seven lines reworded so the id appears where the English
says "found dead":
- "Lo han encontrado muerto"
- "¡Han encontrado muerto a Drinar Varyon en su cabaña!"
- "Han encontrado muerto a Fedris Hler."
- "el pobre Vandas fue encontrado muerto"
- "Dicen que Ienas Sarandas fue encontrado muerto en su casa" (in both
  rumor copies)
- Almalexia's "a muchos de sus miembros los han encontrado muertos",
  where "encontrado muertos" links by prefix.

Two Almalexia lines already said "Han encontrado muerto". (3) The
Ordinator greeting becomes "Fe verdadera, ley y justicia. Sigue tu
camino." It mirrors how the English teaches the topic, and it is the
Ordinators' own formula ("Una Fe Verdadera"). An AddTopic would teach
without the English's line. (4) The literal becomes `addtopic "puerta
cerrada"`. It slipped through by this path: the upstream translation
already renamed the topic and left the literal in its initial state
(58e569ca). The live English topic "locked door" kept the grant working
until entry DEC-0180's dupes gate (82e11976) wrote a DELETED stub for "locked
door". That stub deleted the English topic the literal still named, and
nothing checked AddTopic literals against deleted ids. `rename_topic.py`
was never involved, and it does rewrite AddTopic literals. `linkmap
learnable` now reports any AddTopic naming no live Spanish topic.

Rejected: reverting "fe verdadera" to "fe" (the 227 prefix hits of entry
DEC-0206); an AddTopic for faith (the English teaches it through a spoken
line); "encontrado muerto" in Meralyn's own response (a self-echo teaches
nothing); another `*` or per-line keep row for any of the three.

Consequences: `linkmap learnable` reports 2032 ok, 0 lost, 0 dead-addtopic.
`links.tsv` gains 14 link rows and loses the 11 en-drop rows. In
`topic-graph-keep.tsv`, the 11 rows for centurion spider and found dead
are removed as stale. `topic-collisions-ok.tsv` gains one row
(centurión araña, 2702611209137626743). `topic-graph` reads 0/0/0 and
`topics` 0 problems. STATUS L01.

## DEC-0302. Books run 12: one closing per letter writer, "Estimado señor:", the Bashuk and Bugrol notes (2026-09-28)

Context: run B12 (plan units 265-288) was 22 short notes and letters plus
bk_note and bk_oldways. Two pairs were written in parallel chunks and
share English. Irgola's letters to Bashuk (bk_notefromirgola) and to
Valvius (bk_notetovalvius) both close "Sincerely, / Irgola the
Pawnbroker" and came back as "Un cordial saludo," and "Atentamente,"; the
books brief allows either closing and says nothing about a writer who
uses one formula twice. Bashuk's and Bugrol's notes to each other
(bk_notefrombashuk, bk_notefrombugrol) share the coinage "townbosses".
Two letters open "Dear Sir," (bk_notefromberwen, bk_notetovalvius).

Decision: (1) A writer who repeats an English formula across books
repeats one Spanish formula: both Irgola letters close "Atentamente, /
Irgola el prestamista" ("Atentamente" is the plain equivalent of
"Sincerely", and the English does not warm it for the friend); the
signature keeps "prestamista" lower case, as the dialogue names him.
(2) "Dear Sir," is "Estimado señor:" (the brief's colon and the usual business salutation; was "Querido
señor,"). (3) Bashuk and Bugrol both say "jefes de ciudad"
for "townbosses"; Bashuk's "Will look for you there" is singular ("Te
busco allá"), as her dialogue in topic nota de Bugrol, and Bugrol's
hiding place ("junto al árbol cerca de una roca y otra roca") echoes it.
(4) Forms the verifiers confirmed: the ingredient names verbatim in
bk_notefrombildren and bk_notefromferele ("Liquen verde", "Cieno";
DEC-0296); "un pícaro como yo" in bk_notefromnelos, as Nelos's
dialogue (DEC-0224(1)); bk_oldways quotes Taheritae as the Monomyth
does ("la fuerza sin centro ni origen") and names the Psijic sages as
bk_fragmentonartaeum ("el sabio Taheritae", "Celarus el Sabio").

Rejected: "Un cordial saludo," in one Irgola letter and "Atentamente," in
the other (one signer, one English formula); "Sinceramente," (a calque);
"bribón" for Nelos's "rogue" (his own dialogue says "pícaro"); "sin foco
ni origen" (a second wording of a quoted line).

Consequences: STATUS B12; the addendum's "Series set by run B12". No
later run is affected: neither pair has another copy.

## DEC-0303. Books run 13: the Poison Song title line and series, book paragraphs that repeat dialogue, "Nocturna", "Berry" (2026-09-28)

Context: run B13 (plan units 289-312) put the seven Poison Song volumes
through parallel chunks. The English heading of each is "The Poison
Song<BR>Book N" and its name "Poison Song N"; the Spanish names are
"Canción venenosa I" .. "VII", but every title line said "La canción
venenosa / Libro N". The vol. I verifier dropped the article; the vol. III
and V verifiers disputed the writers' "La" (DEC-0294(4) against
DEC-0294(1) and DEC-0289(3)). The parallel texts also rendered Edebah's
"inheritance" (the Dagoth ring) as "legado" in vols. III-IV and "herencia"
in vol. V, and "senior initiate" two ways. bk_ordolegionis opens with the
English of a reviewed Legión Imperial topic line, and bk_redbook426
shares an intro sentence with bk_BrownBook426; both writers had worded
them anew. bk_onoblivion wrote "Nocturna" (the B07 series rule), while
bk_BookOfDaedra (B05) and bk_Yagrum's_Book still said "Nocturnal".
bk_realbarenziah2 kept Barenziah's alias "Berry", which the keep-listed
bk_RealBarenziah1 rendered "Churri".

Decision: (1) The orchestrator ruled that the Poison Song heading is the
same title as the name in another shape (the article and the volume
word), so the name's words win, split over the heading's two lines:
"Canción venenosa<BR>Libro N" in all seven volumes (DEC-0294(1),
DEC-0289(3); DEC-0294(4) is for a heading that is a different title). (2) The
volumes share their series forms: kinship words lower case ("la tía
Ulliah", "el tío Triffith"); "la Canción" with the capital as the motif,
"la Canción Venenosa de Morrowind" as its full name; "Serjo" before a
name, as the 18 uses outside the series, and "serjo" and "kena" as
vocatives (DEC-0299(2); vol. II "Disculpe, kena"); "legado" for
the ring in vols. III, IV and V ("me había robado mi legado", one object
in the English); "iniciado veterano"; "la señal de Retorno" (the spell
name); "cenagal" (DEC-0297); "blasón" for crest; "esfera de vidrio"
for glass, "orbe/esfera de cristal" for crystal, as the English. (3) A
book sentence with the English of a reviewed dialogue line takes that
line's Spanish: bk_provinces_of_tamriel (the province topic lines) and
bk_ordolegionis ("La Legión Imperial, el ejército más disciplinado y
eficaz de la historia, se encarga de preservar la paz y de hacer
respetar la ley en el Imperio.", 1620192062361913125). Two books that
share English share Spanish: bk_redbook426 takes bk_BrownBook426's
"...y de las resoluciones que tomó el consejo." (4) "Nocturnal" is
"Nocturna" in every book: bk_onoblivion, and by hand bk_BookOfDaedra and
bk_Yagrum's_Book. bk_onoblivion also keeps "Puerto-Helado" for
Coldharbour (BookSkill_Restoration4) and "Sombra de la Luna". (5)
"Berry" stays in English in both Real Barenziah volumes that use it
(bk_realbarenziah2; bk_RealBarenziah1 by hand, 4 "Churri" and one "dijo
Barenziah" where the English says Berry), as Straw and Darkmoor
(DEC-0289(2)). (6) "ulmaria" and the drawled "úl" of
"úl-ti-ma-men-te" (vol. I, "late-ly") go to spell-allow.

Rejected: "La canción venenosa" as the title line (the English article
carried into a Spanish title, as "Una breve historia", DEC-0291(2));
the name "Canción venenosa N" on one line (it breaks the heading's line
count, which the apply guards); "herencia" in vol. V beside "legado" in
III-IV (two words for the one ring); "iniciado de último año" (a
final-year student, not a senior rank); the dialogue twins' Spanish left
aside for a new book wording; "Churri" (peninsular slang, not a name);
plain "últimamente" for the drawl (it drops the English's spelled-out
voice).

Consequences: STATUS B13; the addendum's "Series set by run B13" and its
"Later runs": bk_yellowbook426 (346, B15) "por la gracia de Almsivi"
lower case and the yearbook layout; bk_Artifacts_Tamriel (558, B24)
"Nocturna"; bk_truenatureoforcs (333, B14) takes bk_BookOfDaedra's
current Malacath wording. The Hammerfell topic lines keep "los guardia
rojo" (the topic link "guardia rojo"); the book says "los guardias
rojos".

## DEC-0304. Books run 14: "la Sociedad Imperial", a quoted book keeps its capitals, the stronghold deeds, misspelt NPC names (2026-09-28)

Context: run B14 (plan units 313-336). bk_tamrielicreligions (Rolard
Nordssen's "The Ruins of Kemel-Ze") names "the Fellows of the Imperial
Society" and twice "the Society"; the writer wrote "Sociedad imperial",
since without a table row the demonym rule lowercases "imperial", and the
verifier disputed it. The dialogue says "sociedad imperial" twice
(1805_cultura_imperial, 3167_mi_oficio) for Imperial society at large.
bk_truenatureoforcs quotes Malacath's line from bk_BookOfDaedra, whose
reviewed Spanish capitalizes "el Juramento Solemne" and "la Maldición
Sangrienta"; this book's English drops "the keeper of" and writes "the
sworn oath, and the bloody curse" in lower case, and both agents
lowercased them. The same writer replaced the book's title line with its
31-character name, which lint reported as a stale DEC-0214
exception. The two stronghold deeds reached the DEC-0299 formula
with a player as buyer and a player as vassal. Two book Englishes
misspell an NPC.

Decision: (1) The orchestrator ruled that "the Imperial Society" is a
named learned body: "la Sociedad Imperial", "la Sociedad", with a
`tables/proper-nouns.tsv` phrase row (faction). The dialogue's
"sociedad imperial" is the common noun and stays lower case. (2) The
orchestrator ruled that a book quoting another reviewed book takes its
wording and its capitals and changes only what its own English drops:
bk_truenatureoforcs "cuyo dominio es el amparo de los despreciados y los
marginados, el Juramento Solemne y la Maldición Sangrienta" (no
"guardián de"). "Old Knocker" is "el Viejo Noqueador", as
bk_fivesongsofkingwulfharth and bk_varietiesoffaithintheempire. The
title line stays "La verdadera naturaleza de los orcos" against the name
"La verdadera naturaleza orca" (DEC-0214). (3) The stronghold deeds
extend DEC-0299: "Su Excelencia, el duque de Vvardenfell" for "His
Grace"; "En fe de lo cual firmo al pie" for "Witness my hand below";
"Sello de la parte compradora" where the buyer is the player (unmarked,
DEC-0265(1)); "Sello del vasallo" for the player as vassal
(masculine generic, 243, since no unmarked form reads naturally); "nulo
y sin efecto"; "hombres de armas y servidores" (retainer.legacy). (4) A
book whose English misspells an NPC takes the NPC record's name, as
Velanda (DEC-0299): "Muvrulea" in bk_shalitjournal_deal
("Mulvrulea"), "Teruise Girvayne" in bk_seydaneentaxrecord ("Terurise
Grivayne"). (5) bk_sharnslegionsofthedead is bk_legionsofthedead's B11
text plus its bracket line; bk_thelostprophecy's verse is its dialogue
quote 1900326399200225427 word for word; bk_uleni's_papers takes
bk_hospitality_papers's legal frame, which it parodies. (6) Coinages:
"Pasamuros" for the lost spell Passwall (bk_seniliasreport; no record
names it), by the verb-plus-noun pattern of GUIDELINES Names; "Su
Reverendísima" for "his Reverend Honor" (bk_saryoni_note); "la Falla de
Vvardenfell" for the Vvardenfell Rift. Senilius's heading reads
"Informe 11 de la excavación de Nchuleftingth" (the spell tokenizer
splits "n.º").

Rejected: "Sociedad imperial" (a named body read as a demonym phrase);
lowercasing the dialogue's "sociedad imperial" to match, or capitalizing
it (a different sense); the lower-case "el juramento solemne y la
maldición sangrienta" after this English's case (two spellings of one
quoted line); "el Viejo Golpeador" (upstream, beside the corpus's
"Noqueador"); the name as the orcs book's title line (DEC-0214
rejected it); "Sello del comprador" for the player (marks the player's
gender where an unmarked form reads well); "Sello de la parte vasalla"
(not natural Spanish); the English misspellings; "Traspasar Muros"
(title-cased, a phrase rather than a name).

Consequences: STATUS B14; the addendum's "Series set by run B14" and its
"Later runs": bk_vampiresofvvardenfell2 (337, B15) takes vol. I's forms
("Tomo II", "Clan Berne", "vampiros Aundae", "linaje Quarra",
"no-muertos"); bk_widowdeed (342, B15) takes the stronghold deeds' forms
where its English matches. The topic "Las Siete Maldiciones" and the
dialogue citing it keep their capitals (the topic id); the book's name is
"Las siete maldiciones".

## DEC-0305. "the Mane" is "la Melena" (2026-09-28)

Context: run B15 reached the two books that name the Khajiit spiritual
leader, the office the prophet Rid-Thar-ri'Datta first held.
bk_varietiesoffaithintheempire wrote "Rid-Thar-ri'Datta, el Melenas", a
masculine nickname; bk_wherewereyoudragonbroke's writer put "la Melena"
("Tender to the Mane" as "al servicio de la Melena") and asked for one
form. BookSkill_Athletics2 ("la cólera de Mane") and bookskill_hand to
hand5 ("El mismo Mane") keep the English word. No term, table row or
entry covered it. Owner, 2026-09-28.

Decision: (1) "the Mane" is "la Melena": the feminine noun with its
article, whatever the holder's sex, and feminine agreement ("la
mismísima Melena" for "the Mane itself"). The capital stays: a title
standing for the holder, as "el Rey Sombrío". (2) Applied in
bk_varietiesoffaithintheempire ("Rid-Thar-ri'Datta, la Melena") and
bk_wherewereyoudragonbroke ("al servicio de la Melena", "era la Melena
la que observaba el ja-Kha'jay") in run B15. (3) terms/core `mane.title`
(forward "the Mane" -> "Melena"; Ice-Mane, Melena-Helada, and a lower-case
mane are not this term) and a `tables/proper-nouns.tsv` row.

Rejected: "el Melenas" (a coined nickname where the English uses the
noun); "Mane" left in English (an English word inside Spanish prose);
masculine agreement with a feminine noun ("el mismo Melena").

Consequences: STATUS B15; the addendum's "Series set by run B15" and
"Later runs". BookSkill_Athletics2 (spell-nofix, by hand) and
bookskill_hand to hand5 (plan row 366, run B16) take "la Melena"; until
then terms/core `mane.title` carries two accepted exceptions for them,
which the B16 finisher removes (lint reports them stale once fixed). The
term's provenance is "partial" with no decision ref, because term_store
refuses a ref to an entry DECISIONS.md does not yet have: once this entry
is appended, set `decision_refs` to [305] and provenance to documented.

## DEC-0306. Books run 15: the catalogue of gods and its bynames, Amuleto de los Reyes, Danza de las Dos Lunas, Cuentos y Velas, the yearbook and deed series (2026-09-28)

Context: run B15 (plan units 337-360, 23 extracted; bookskill_enchant4 is
a 36 Lessons sermon, keep-listed). bk_varietiesoffaithintheempire carried
the queued fixes of runs B06, B07 and RUN-A95, RUN-A96, RUN-A97, RUN-A98, RUN-A99, RUN-A100, RUN-A101, RUN-A102, RUN-A103, RUN-A104, RUN-A105, RUN-A106, RUN-A107, RUN-A108, RUN-A109, RUN-A110 (descriptive epithets,
"dioses-reyes", "Empeño Psijic", "Reyes Cercenados", "el Nacido de
Dragón") and gained new bynames; its sibling bk_manyfacesmissinggod is in
variety-keep and shares its Lorkhan and Yokudan passages. "the Amulet of
Kings" was "Amuleto de reyes" in bk_wherewereyoudragonbroke and "Amuleto
de los reyes" in the catalogue. Three disputes: bk_widowdeed's seal line,
bk_words_of_the_wind's "the wise one", bookskill_destruction2's "the
Vampiric Cloud". bk_yellowbook426 carries the Llethan line of
bk_redbook426 word for word in its English. Palla II names the holiday
"Tales and Tallows" that Palla I (bookskill_illusion4, run B16) also names.

Decision: (1) The catalogue of gods: a "God/Goddess of X" parenthetical
is descriptive and lower case ("dios dragón del tiempo", "diosa de la
belleza", "el dios bandido"); a byname keeps its capitals and goes to
`tables/proper-nouns.tsv`: "Dios Ausente" (the Missing God; was "Dios
Perdido"), "Madre Morrowind", "Devorador del Mundo", "Matadioses",
"Papá Alto" (Tall Papa), "Nacido de Dragón", "Pueblo Transmutado",
"Empeño Psijic", "Lejanas Costas". "Tall Papa" is "Papá Alto", never
"Alto Papa": unaccented "papa" reads as pope or potato. (2) "the Amulet
of Kings" is "Amuleto de los Reyes" in both books: a named artifact with
no record keeps the English capitals, as "Anillo de los Antepasados"
(DEC-0294(2)). (3) "Two-Moons Dance" is "Danza de las Dos Lunas"
(orchestrator): "Riddle'Thar (Danza de las Dos Lunas)". (4) "Tales and
Tallows" is "Cuentos y Velas" (orchestrator): tallow is candle fat, and
the holiday's pair is tales and candles; Palla II here, Palla I in its
run. (5) bk_widowdeed takes the DEC-0299 and DEC-0304 formula and "Sello
del cacique Abelmawia" lower case (orchestrator): a rank before a name
(GUIDELINES Names); the signature capital of DEC-0298 covers only a
bare signature line ("Cacique Abelmawia" in bk_gnisiseggminepass).
"Attested by" is "Con el refrendo de", "Lord de Gnisis" the loan title as
the cacique's topic line. (6) bk_words_of_the_wind: "Ruego por el alma
sabia / Que busca bajo la colina" (orchestrator): the English "the wise
one" marks no gender. (7) bookskill_destruction2: "la Nube vampírica"
(orchestrator): the English capital and article make it a named spell
with no record, so sentence case; Levitation (the effect) and Shock Bolt
(no record) stay lower case. (8) The yearbooks: bk_yellowbook426 takes
bk_redbook426's layout, "por la gracia de Almsivi" lower case, and its
twin line word for word, "El rey Hlaalu Athyn Llethan, alto consejero y
Lord de Morrowind"; the councilor entries keep redbook's loan title for a
landed lordship, so Velanda Omani (the English "Lord of Omani
Plantation") is "Lady de la plantación Omani", as "Lady de Maar Gan".
(9) Series kept: bk_vampiresofvvardenfell2 "Vampiros de Vvardenfell /
Tomo II" as vol. I; "el sabio Celarus", "el Rey Sombrío", "los Antiguos
Pergaminos", "la Caza Salvaje", "Huesos de la Tierra", "el Viejo
Noqueador" as the earlier books; "la anticipación de X" lower case in
the catalogue as bk_anticipations and bk_vivecandmephala; "Mephala de las
Manos Negras" as the sermons; bk_wordsclanmother's "Celosía Lunar" and
Azurah "el anochecer y el amanecer" as the catalogue and every Azura
epithet; "Editorial de la Universidad de Gwylim" (bk_wildelves, the
English "Gwilym" twice). "the Akaviri Trouble" is "el Conflicto
akaviriano" (the demonym lower case inside an event name, as "la Guerra
Civil española"; the corpus adjective is "akaviriano"). (10) Correction
to DEC-0290(2): its example "la dinastía Anaquinine" no longer
exists. bk_varietiesoffaithintheempire reads the English "Pre-ri'Datta
Dynasty Anaquinine deity" as an Anaquinine deity from before the
ri'Datta dynasty ("Deidad anaquinine anterior a la dinastía ri'Datta",
Alkosh and Lorkhaj); the lower-case "dinastía" rule is unchanged.

Rejected: "Alto Papa" (reads as a high pope); the English's lower-case
"Amuleto de los reyes" of the old catalogue (a description of any kings'
amulet); "Danza de Dos-Lunas" (an English hyphen compound); "Cuentos y
Sebos" (sebo is the raw fat, not the candle); "Sello del Cacique
Abelmawia" (the signature capital stretched to a phrase with "del");
"el sabio" and "la sabia" (a gender the English does not give); "la nube
vampírica" (reads as a description of the effect); "consejero supremo y
señor de Morrowind" in one yearbook against "alto consejero y Lord de
Morrowind" in its twin; "Conflicto Akaviri" (a capital demonym).

Consequences: STATUS B15; the addendum's "Series set by run B15" and its
"Later runs": bookskill_hand to hand5 (366, B16) "la mismísima Melena"
and "Danza de las Dos Lunas" (the temple, its masters and "the Two-Moons"); bookskill_illusion4 (373, B16)
"Cuentos y Velas"; BookSkill_Athletics2 (spell-nofix, by hand) "la
Melena"; bk_manyfacesmissinggod (variety-keep, by hand, Part 3) takes
the catalogue's text where the English is the same ("Papá Alto" for its
"Alto Papa", the Lorkhan paragraph, "Lejanas Costas", "Espíritus
Primigenios"), not the reverse. tables/proper-nouns.tsv: the row "Reyes
Divididos" is gone (no record uses it) and the "Reyes Cercenados" note
reads "Trono", as the 6 dialogue lines; the god-king.legacy exception on
bk_varietiesoffaithintheempire is gone. Seen, not changed: "Doom Drum"
(Lorkhan) is "Tantán de la Perdición" in the two catalogues, "Tantán de
la condena" in bk_fivesongsofkingwulfharth, "Tantán Maldito" in
BookSkill_Athletics5 and "Tambor de la Perdición" in dialogue
3093529840607520818; bookskill_conjuration5's name "La carga del
guerrero" (pass 7) reads "charge" as a burden where the English means
the Warrior's wards, "protegidos" in the verse.

## DEC-0307. Books run 16: "cuidador" for the Charwich-Koniinge caretaker, Antiochus's "unhatch", la Melena applied (2026-10-15)

Context: run B16 (plan units 361-384, 21 extracted; bookskill_heavy
armor5, bookskill_long blade3 and bookskill_medium armor5 are 36 Lessons
sermons, keep-listed). Two disputes. The four Charwich-Koniinge letters
(bookskill_unarmored2, BookSkill_Mysticism5, bookskill_hand to hand3 and
4) call the werewolf "the cemetery caretaker", "the lycanthropic
caretaker"; src had "vigilante" in three of them, and this run's
verifiers split between "vigilante" and "cuidador". bookskill_illusion1
has Antiochus tell Potema to "unhatch whatever other plots you have to
keep me from the throne"; the writer read it as a dare ("urde"), the
upstream as "aborta". The run also carried the queued B16 fixes of
DEC-0305 and DEC-0306.

Decision: (1) "caretaker" is "cuidador" in all four letters ("el
cuidador del cementerio", "el cuidador licántropo"): the English is the
graveyard's keeper, an elderly shuffling man, and the Tribunal class
Caretaker is already "Cuidador". BookSkill_Mysticism5 (spell-nofix) takes
it by hand; bookskill_unarmored2 (plan unit 404) takes it in B17, whose
verified batch already has it. (2) bookskill_illusion1: the call-off
reading, "Y luego, antes de que acabe el día, deshaz cualquier otra
conspiración que hayas urdido para apartarme del trono": the prefix
"un-" reverses "hatch", and the line is one of Antiochus's terms after he
turns Potema's forgery against her ("Give me your forgery and go take a
walk in the rain ... Now go."). "antes de que acabe el día" restores
"later today". (3) DEC-0305 applied: bookskill_hand to hand5 "la
mismísima Melena" and BookSkill_Athletics2 (spell-nofix, by hand) "la
cólera de la Melena"; terms/core `mane.title` loses its two pending
exceptions and now cites 305 (provenance documented). DEC-0306(3)
and (4) applied: "Danza de las Dos Lunas" in hand to hand5, "Cuentos y
Velas" in bookskill_illusion4.

Rejected: "vigilante" (a watchman or guard, not a keeper); "urde" (a
dare, the sense reversed); "desbarata" (said of foiling someone else's
schemes); "aborta" (the plainer upstream, and it dropped "later today").

Consequences: STATUS B16; the addendum's "Series set by run B16", "Run
B16" and "Later runs". BookSkill_Mysticism5 keeps its old series forms
("Día 13 de la Última Semilla", "Mi Querido Koniinge,", "T Amgo,") until
a hand edit. B17's verified batches (plan units 387-404) date from
2026-09-28, before the B15 and B16 rulings, and are checked against the
addendum before they apply. terms/core: glass.legacy and recall.legacy
take accepted exceptions for bookskill_marksman4 ("a glass of wine") and
bookskill_hand to hand2 (the verb "recall"); the mug.legacy exception on
bookskill_marksman3 went stale and is removed.

## DEC-0308. Books run 17: the Building Commission as a named company, la Voz del Pueblo, Indie's leather, restoration1 deferred (2026-10-15)

Context: run B17 (plan units 385-408, 23 extracted; bookskill_sneak5 is
a 36 Lessons sermon, keep-listed). The run was re-extracted and re-run
rather than applying batches verified on 2026-09-28, which predated
DEC-0305, DEC-0306, DEC-0307. Both verifiers of A Dance in Fire ch. 6 and 7
(bookskill_mercantile4, bookskill_mercantile5) lowered "Comisión" under
DEC-0290. sc_Indie's "my trusty leather, my steel and, most
importantly, my token hat" was disputed. A safety classifier stopped
both the writer and the verifier of bookskill_restoration1.

Decision: (1) The Building Commission of A Dance in Fire is a named
company, so it keeps its capitals: "la Comisión de la Construcción de
Atrius", "la Comisión de la Construcción de Lord Vanech", and "la
Comisión" when it means the company. Ch. 1's English (BookSkill_Acrobatics2)
names it ("the Atrius Building Commission, the company of clerks and
estate agents", the gilt "ATRIUS BUILDING COMMISSION BY APPOINTMENT OF
HIS IMPERIAL MAJESTY"), and GUIDELINES Names keeps an organization's
name, as "Compañía del Imperio del Este". DEC-0290 covers a common
noun before a dynasty name, not this. Generic, indefinite or plural uses
stay lower case (ch. 4's "an Imperial building commission"). Ch. 3
(BookSkill_Athletics2, spell-nofix, by hand) and ch. 5
(BookSkill_Marksman2) take the series form. (2) "the Voice of the
People", the Silvenar's byname, is "la Voz del Pueblo". Both go to
tables/proper-nouns.tsv. (3) sc_Indie: "mi fiel armadura de cuero".
The list is an adventurer's kit (armor, weapon, hat), and leather is an
armor class in Tamriel ("clad in leather mail", BookSkill_Block3); the
game has no jackets. (4) bookskill_restoration1 is deferred to a hand
edit. Its known defects are listed in the books addendum ("Later
runs"), and it stays out of the remaining-units count as a deferred item.
(5) BookSkill_Mysticism5 (spell-nofix, by hand) takes the series forms
of the Charwich-Koniinge letters: "13 de Última Semilla, 411 3E", "Mi
querido Koniinge:", "T amgo," (the English's misspelled "Yr Frend").

Rejected: lower-case "comisión de construcción" for the named company
(the verifiers' reading of DEC-0290); bare "mi fiel cuero" (a
material, and Mexican slang for an attractive person); "chamarra" (a
garment the game does not have); "chaqueta" (vulgar in Mexico);
retrying restoration1 through the workflow.

Consequences: STATUS B17 and its deferred items; the addendum's "Series
set by run B17", "Run B17" and "Later runs". The 2026-09-28 B17 batches
are kept in tmp/batches-b17-20260928/ and were not applied. terms/core:
glass.legacy (bookskill_security5, "glasses" on the table) and
master.legacy (bookskill_unarmored2, "his only master" rephrased) take
accepted exceptions; five exceptions went stale with the new text and
are removed (candle.legacy sneak1, hide.legacy sneak4, manor.legacy
security4, old-man.legacy unarmored2, witch.legacy restoration3).

## DEC-0309. Books run 24, the last required run: Ebonheart, one Common Tongue, lower-case materials in bk_custom_armor (2026-10-15)

Context: run B24 (plan units 553-579, 27 extracted: the last three units
joined the run rather than making a run of three). Two disputes. The
seven Dwemer manuals (book_dwe_*) split on their shared opening line:
the mach00 writer proposed a new frame, the other six kept the old one.
bk_custom_armor's writer wrote the material quantities as lower-case
running text, its verifier as the ingredient record names with their
capitals (DEC-0296(2)). bk_commontongue and bk_commontongue_irano,
two copies of one text, came back from separate chunks with different
Spanish for the same English ("remits"). bk_diary_sailor's verifier
replaced "Ciudad de Ébano" with "Ebonheart". bk_artifacts_tamriel's
writer rendered the intro's "Tamrielic lore" as "tradición tamriélica".

Decision: (1) The Dwemer manuals keep their shared frame, "Este libro
está escrito en lo que parece una lengua dwemer desconocida. Por los
esquemas parece ser un manual ...": six of seven already carried it,
"parece ser" is ordinary Spanish, and the new frame fixed no error.
(2) bk_custom_armor writes its materials in lower case as running text
("30 unidades de ébano en bruto", "10 unidades de mineral de adamantio").
Its English writes them in lower case in its own words ("30 raw ebony"),
the record name "Ébano" would drop "raw", the sibling flyer bk_fur_armor
already writes "pieles de oso de las nieves", and Bols's dialogue says
"el ébano en bruto". DEC-0296(2) stands for books whose English
capitalizes the ingredient, as bk_bartendersguide does. The armor names
stay verbatim as their Armor records. (3) bk_commontongue and
bk_commontongue_irano carry one Spanish text wherever their English
matches; only the Irano paragraph differs. "remits" granted by "the
Imperial Board of Census and Excise" are "exenciones a la importación"
(a duty office waives a duty); "intelligence officer" is "oficial de
inteligencia". (4) "Ebonheart" is the city's one Spanish name (topic id,
cell prefix per DEC-0239, some 475 uses). The five records that
said "Ciudad de Ébano" now say "Ebonheart": bk_diary_sailor and the
DialogueInfo lines 937525612307228695 (TR_DBAttack), 1427848482992332617
(transporte a Vvardenfell), 1392327964637821771 (Asciene Rane) and
654353502652722783 (asuntos del Fuerte). Three of these lines now carry
the English's Ebonheart link: their topic-graph-keep rows and
linkmap/links.tsv en-accident rows, which named the rendering as the
real bug, become plain link rows. (5) bk_artifacts_tamriel keeps "la
sabiduría tamriélica" for "Tamrielic lore": terms/core
tamrielic-lore.book chose the book title "Sabiduría tamriélica" to echo
this phrase, and the writer's "tradición tamriélica" broke the echo.

Rejected: the mach00 writer's frame for the Dwemer manuals (a
series-wide change with no error to fix); the record names with
capitals for bk_custom_armor's materials (the English does not
capitalize them, and "Ébano" drops "raw"); "permisos de importación"
(nothing in the text says the trade needs a permit); "Ciudad de Ébano"
(an upstream leftover no term defines); "tradición tamriélica".

Consequences: the required book queue is done (STATUS "Remaining
units"). STATUS B24; the addendum's "Run B24". topic-graph-keep.tsv
loses three rows; linkmap/links.tsv turns three en-accident rows into
link rows. spell-allow gains "págueme" (bk_Teran_invoice). Not done,
for later: three Tribunal Armor records spell out "derecha/izquierda"
(glass_pauldron_right and the two adamantium pauldrons) where the
corpus abbreviates "izq./der."; DEC-0025 sets the rule and
bk_custom_armor's item lines change with them. Gold amounts are written
both "N de oro" and "N monedas de oro" across the armor flyers.

## DEC-0310. Armor side labels are "izq."/"der." in every family; sc_fur_armor takes bk_fur_armor's text (2026-10-15)

Context: entry DEC-0309 deferred three Tribunal pauldrons that spell out the
side. A count of every Armor name with a side found 124 abbreviated
("Hombrera izq. de hierro", "Brazal de ébano der.", "Guant. izq. de
cuero de netch") and 14 spelled out: glass_pauldron_right and
dwemer_pauldron_right (whose left halves say "izq."), the two adamantium
pauldrons, the eight "de Su mano" pieces and the Gauntlet of Glory pair,
which entry DEC-0156 had un-abbreviated under entry DEC-0025 because it fits in 31
characters. Two pairs also drifted in punctuation: the Gah-Julan
pauldrons wrote a bare "izq"/"der", and the Royal Guard pauldrons and
gauntlets wrote "izq:" with no "de la", unlike the rest of their set
("Coraza de la Guardia Real"). The fur-armor scroll sc_fur_armor kept an
old upstream text ("6000 oro", "osos de la nieve", "pieles ligeras de
cuero blanco") although its English is the flyer bk_fur_armor's, word
for word, but for "bring down enough of the beasts".

Decision: (1) An armor side label is "izq."/"der." in every family,
pauldrons, bracers and gauntlets alike, whether or not the spelled-out
word would fit. Entry DEC-0025's "the abbreviation is undone where the name
fits" covers the rest of a name, not the side label: applied to sides it
would rename about a hundred records and still leave every family mixed,
because the long members ("Hombrera izq. de cuero de netch",
"Hombrera templar imperial izq.") cannot spell it out. The 14 records
take "izq."/"der."; Gah-Julan takes the period ("Hombr. izq. de hueso
Gah-Julan", the head noun abbreviated as the snow-wolf pauldrons already
do, 30 characters); the Royal Guard pieces take their set's "de la"
under the same abbreviation ("Hombr. izq. de la Guardia Real",
"Guant. izq. de la Guardia Real", 30 each). The snow bear and snow wolf
pieces keep their colon ("Hombrera izq: oso de las nieves"): "de" would
take them past 31. Gloves (Clothing) spell the side out and fit, so their
family stays as it is, and "Mano izquierda de Zenithar" is an artifact's
name, not a side label. bk_custom_armor quotes the renamed records
verbatim. Dialogue Choice menus and the fur flyers' price lines are
prose, not item names, and keep the spelled-out side. (2) sc_fur_armor
carries bk_fur_armor's Spanish, with "para abatir bastantes de esas
bestias" for its own "enough of the beasts", as entry DEC-0309(3) did for the
two Common Tongue copies. That also brings its sums to "N de oro"
(entries DEC-0060 and DEC-0153). Entry DEC-0309's note on gold sums is closed: no book
writes a numeric "N monedas de oro" now. The narrative "cincuenta
monedas de oro" of the novels stays, as entry DEC-0152(4) allowed, and
"3645 piezas de oro" stays under entry DEC-0153(4).

Rejected: spelling the side out wherever it fits (entry DEC-0025 read
literally; the families would stay mixed); keeping the Glory pair
spelled out as an artifact (its name is a side label on a gauntlet like
any other); "Hombrera izq. Guardia Real" without "de la" (it drops the
set's own preposition when the head noun can be abbreviated instead).

Consequences: 20 Armor names; three item lines of bk_custom_armor; the
terms left-gauntlet-of-glory.armor and right-gauntlet-of-glory.armor
move to the new form (entry DEC-0156 historical); sc_fur_armor rewritten.
STATUS's Armor sides item is closed.

## DEC-0311. Pass 6 is done; the voice units stay an optional backlog (2026-10-15)

Context: ROADMAP pass 6's done test reads "every batch reviewed once".
Every required unit of tables/prose-plan.tsv has been reviewed (dialogue
and journals in runs 1-52, books in B01-B25), and the deferred items the
books left are closed (entry DEC-0310). What remains are the 191 voice rows
of the plan (189 units, 5811 lines: Hello 3845, Idle 821, Attack 482,
Hit 397, Flee 132, Thief 100, the rest a handful). The plan marked them
optional from the start (TOOL-0112), and STATUS listed them as "not
planned". The engine shows a voice line as text only as a subtitle
(entry DEC-0235(2)), and subtitles are off by default (OpenMW f4bec41,
files/settings-default.cfg "subtitles = false"). The owner asked the
orchestrator to act as editor and make this call.

Decision: pass 6 is done. Its done test means every required batch; the
voice units are not a gate for it. They stay in the plan as an optional
backlog, to be run with the same workflow and brief if a later pass
reaches them; nothing else waits on them.

Rejected: reviewing the 5811 voice lines before closing (about eight
workflow runs for text most players never see, while it is already
checked by spell, variety, lint and twins); dropping the voice rows from
the plan (they are real player-visible text with subtitles on, and the
plan hash and progress baseline count them).

Consequences: ROADMAP pass 6 "Done" is checked off with this entry.
STATUS keeps the optional units in "Remaining units".

## DEC-0312. Pass 6 reopens for the protected books the plan left out (2026-10-15)

Context: entry DEC-0311 closed pass 6 on the plan's count. The plan has no
unit for a Book record listed in `variety-keep.txt` or `spell-nofix.txt`,
because the workflow applies through `batch-apply` and no script may
edit those records. The 36 Lessons volumes had their full review in
pass 7 (entry DEC-0158). The other 30 had at most spot fixes: the scripture
and liturgy (bk_ArcanaRestored, bk_BookDawnAndDusk, the Saryoni sermons,
bk_vivec_murders and the rest), the two Barenziah novels that are
keep-listed for one quoted passage each, and the six deliberately
misspelt letters, journals and playscript. The two N'Gasta Kvata Kvakis
copies are an invented language and need no prose review. Separately,
sc_fur_armor (entry DEC-0310) turned out to be a verified batch from
2026-09-09 that was never applied. A check of every verified batch
against src/ found no other such book. The 39 dialogue rows it lists
were overridden later on purpose, by the twins harmonization or by later
rules (lower-case "mujer sabia", entry DEC-0152(4)'s gold sums).

Decision: pass 6 is not done until those 30 books are reviewed once.
They are reviewed by hand: Opus reviewers read each book whole against
its English and the books brief. They keep what the record's keep reason
protects (the vosotros/vos register, the named misspellings and
elisions), and in the two Barenziah novels they protect only the quoted
blessing and incantation. They draft exact span edits. A read-only
script turns each span into its raw JSON form and checks that it occurs
exactly once, and the edits are made with the editor, never by a script
that writes src/. Words added to the spell-nofix books are spell-checked
on their own, since `just spell` skips those records.

Rejected: leaving the books as they are behind entry DEC-0311 (they are
required text a player reads, and the keep lists protect a register,
not a review); lifting the keep rows to run the workflow (the rows are
the registry that stops bulk tools rewriting those records).

Consequences: ROADMAP pass 6 "Done" is unchecked and gains a
protected-books item. STATUS's position names the run.

## DEC-0313. Run P01, the protected books: what the review settled (2026-10-15)

Context: run P01 reviewed the 30 books of entry DEC-0312 by hand: seven Opus
reviewers drafted 921 checked spans; they were merged into 104 regions
and pasted with the editor; every record was then compared with its
intended text. sc_FiercelyRoastThyEnemy_unique needed no change. Most
books had never been reviewed and carried upstream meaning errors,
several of them reversals (bk_vivec_murders said the candles were
"incorrect" where the English says poisoned; bk_realbarenziah4 had
conspiracies "to perpetrate" for conspirators to be executed).

Decision: (1) Each keep row protects what its comment names and nothing
more: the vosotros/vos of scripture, liturgy and the Daedra; the quoted
blessing in Barenziah 1 (with the people's "Bendecidla, bendecidla")
and the incantation in Barenziah 4; the deliberate misspellings of the
letters and journals. Everything else follows the books brief. (2) The
player is tú even in Vivec's own memo (bk_vivecs_plan), as entry DEC-0158
and the brief say. (3) Upstream slips in the English stay as the English
has them: "a mortal Kagrenac" in bk_vivecs_plan, Symmachus's "his son"
for Pelagius in bk_realbarenziah4, "epitaphs" in bk_manyfacesmissinggod.
(4) bk_playscript is the same English as bookskill_destruction1 and
takes its reviewed Spanish (the twins rule), changing only where the
English differs. Its "sargen'" was a misreading of "serjo", the Dunmer
honorific the twin, playScript and the dialogue use, so the record has
no deliberate misspelling left and leaves spell-nofix.txt. (5) Lady and
Lord of a Dunmer house are "la señora" and "el señor" (Barenziah's
parents, "el señor y la señora de Mournhold"), as entry DEC-0076(3) made "Lady
Barenziah" "la señora Barenziah"; the reviewer's "la Lady" was rejected.
(6) The Nightingale addresses Barenziah as usted and she him as tú
throughout Barenziah 4 (entry DEC-0042's one form per ordered pair). (7) The
Greedy Man is "el Hombre Codicioso" in bk_BM_Aevar, as the journal and
BM_Wind say, and the container bm_greedyman becomes "Bolsa del Hombre
Codicioso". (8) Pun names in Barenziah 4 (Know Wan, No Buddy, Dunroamin
and the rest) stay in English, with the invented Spanish glosses
removed. The Yellow Book's "lead" riddle keeps "plomo" and loses the pun
rather than becoming a new riddle. (9) The two Saryoni copies and Dawn
and Dusk share one wording for the sayings they share; the Saryoni graces
keep the shrine scripts' wording for now. (10) Smaller rules the
reviewers applied: a signature "-- Name" is "—Name"; quoted thoughts and
whispers inside narration take straight double quotes with the period
outside; speech followed by narration in one paragraph keeps straight
quotes; "compromise" is "concesiones"; Gate Citadel is "Ciudadela
Portón", as the dialogue has it; "the Blight on Morrowind" is a
preposition, not the book "Sobre Morrowind" (a term exception).

Rejected: "un Dagoth Ur mortal" (a correction the English does not
make); vos from Vivec to the Nerevarine; keeping "sargen'"; "la Lady";
coining Spanish pun names (a naming decision for its own pass).

Consequences: 29 books. spell-allow gains chap'thil, corriéndole,
ensanchándolas, joss, plantarlos. variety-keep.txt loses four rows whose
books have nothing left to protect (bk_BookDawnAndDusk,
bk_hanginggardenswasten, bk_redbookofriddles, bk_vivecs_plan), by hand;
spell-nofix.txt loses bk_playscript, by hand. terms/core: an
on-morrowind.book exception for bk_vivecs_plan; desk.legacy loses its
stale bookskill_acrobatics2 exception. Words added to the five
remaining spell-nofix books were spell-checked with their rows lifted:
every unknown word is a name or a misspelling inside a letter. Left for
later (STATUS Deferred): the Saryoni graces with the shrine scripts, and
Dumac's epithet ("enano-Orco", "orco-Enano") across the books.

## DEC-0314. Run P01 verified; the riddle books follow the acertijo dialogue; corrections to entries DEC-0310, DEC-0312 and DEC-0313 (2026-10-15)

Context: every other book had a writer and a separate Opus verifier; P01
had one reviewer per book. Seven fresh Opus verifiers then read the
committed text of the 29 books against the English, for meaning, lost or
invented content, register and broken Spanish only. A search of the
non-Book records for sentences of the old text found the riddle books
quoted in the dialogue topic "acertijo", and the Saryoni sermons and
the Dagoth Ur letter quoted in scripts and dialogue. A check of the
citations in entries DEC-0310, DEC-0311, DEC-0312, DEC-0313 found wrong entry numbers.

Decision: (1) The verifiers' 15 fixes are applied the same way as P01:
grammar (leísmo, agreement, "practicar cómo ser", "me asombran incluso
a mí"), "cerrados y atrancados" for "locked and barred", "con la
sorpresa de su parte" for "with surprise on his side", the signature
"—Vivec". (2) Where a riddle's English is the same in a riddle book and
in "acertijo", the two say the same Spanish: the books take the
dialogue's "corazones", "bofetada ... por todos lados", "la codicia por
el oro de un hombre" and the Bosmer riddle's two sentences. The dialogue
takes the book's wording where it was wrong: the lead riddle's "Lo que
hacesss para ir por delante" for "What you do to ssstay ahead" (it said
"what you wield from now on", which lost the answer's pun), and "Este
libro lo escribió un oso" in its three twins. One more line of the
topic, 1917828747684414781, takes "los escalofríos". The Saryoni and
Dagoth Ur quotes still match their books. (3) An English slip that only
changes a fact stays (entry DEC-0313(3)); a slip that makes a sentence
contradict itself is rendered by its evident intent (BookSkill_Athletics1's
"not too often ... but not too often": "ni tan a menudo ... ni tan
poco"). (4) A title before a name stays a title: "Lord Symmachus", like
"Lord Vivec"; entry DEC-0313(5) covers the bare "the Lord and Lady".

Corrections. (a) Entry DEC-0313(2) names entry DEC-0158 for "the player is tú";
the rule is entry DEC-0042 ("NPC lines and letters to the player stay tú
everywhere"). (b) Entries DEC-0310, DEC-0312 and DEC-0313 cite "entry DEC-0152(4)" for the
books' narrative "monedas de oro"; it is entry DEC-0151(4). (c) Entry DEC-0313
removed four variety-keep rows (bk_BookDawnAndDusk,
bk_hanginggardenswasten, bk_redbookofriddles, bk_vivecs_plan). The rows
are also the registry of records no script may rewrite, and
`ratchet.tsv` says a row is removed only by an owner call (TOOL-0181),
as the owner kept the stale 36 Lessons rows on 2026-09-11. The four are
restored by hand and the variety stale baseline is 14. (d) Entry DEC-0312
said the 39 dialogue rows of the unapplied-batch check were overridden
later on purpose, on four spot checks. A pickaxe search of each row's
reviewed text now shows every one reached src/ and was later changed by
a named commit: the twin rulings ("Muy bien. Continúa", Carnius Magius's
"Muy bien. Aquí tienes", the twin-drift groups), the hyperlink-graph
restoration and the inverted-mark rewording, the "mujer sabia" casing,
the gold-sum sweep, the pass 7 item names and the plugin fold. None was
lost by a missed apply. The "un minero de huevos" line (14236281672144830895)
is spoken by either sex but carries the "minero de huevos" link; it waits
for the player-sex split (entry DEC-0243).

Rejected: re-applying the 39 dialogue rows (each later change was a
ruling or a link repair, not an accident); taking the dialogue's
passive "fue escrito por" into the book.

Consequences: 15 book spans in 9 books; five lines of 3300_acertijo.json;
four variety-keep rows restored; `ratchet.tsv` variety stale 14. STATUS
Deferred gains "Lady Almalexia" against "la señora Almalexia" (the
corpus is split between Morrowind and Tribunal dialogue).

## DEC-0315. Dumac's epithet is "Enano-Orco"; "rey enano" stays for the office (2026-10-15)

Context: entry DEC-0313 deferred Dumac's epithet, naming two forms,
"enano-Orco" and "orco-Enano". A survey of src/ found only the first:
four times in three books (bookskill_mysticism4,
bk_fivesongsofkingwulfharth, bk_vivec_murders). "orco-Enano" does not
occur, and the English never says "Orc-Dwarf". Every "Dwarfking",
"Dwarf King" and "Dwarven King" already reads "rey enano".

Decision: (1) "Dwarf-Orc" is "Enano-Orco": a hyphenated byname
capitalizes each content word and takes no article (entry DEC-0155(2));
"the Dwarf-Orc" after a name is "el Enano-Orco" (DEC-0155(3)). "Enano" stays
first, in the English order. (2) The king forms stay "rey enano", lower
case: they name his office, beside "el rey chimer". The four spans are
edited by hand, since all three books are in variety-keep.txt; the
bk_vivec_murders span also loses a comma between subject and verb.

Rejected: "Rey-Enano" as a byname for the one glued "Dumac Dwarfking"
(the other records treat it as a title); "Orco-Enano" (reverses the
English).

Consequences: four spans in 28_Book.json; new term
`dumac-dwarf-orc.epithet`. Correction: entry DEC-0313's "orco-Enano" never
existed in the tree.

## DEC-0316. The Saryoni graces reworded in the books and the shrine scripts together (2026-10-15)

Context: entry DEC-0313 kept the sermon books' grace text identical to the
shrine scripts' MessageBox text and deferred its faults. A reading of
all seven graces against the English found two named faults and four
more: Justice's "el reparto justo obtiene ... como fruto" (fair dealing
is conduct, and "como fruto" is padding); Pride's "me mantendré junto a
ellos" ("stay beside them" for "insist upon them"); Humility's
"grandioso mundo" ("grandiose" for "greater") with two verbs sharing one
object; Valor's "desalentaré" ("lose heart" for "quail"); Daring's
"evitaré ... bajo la máscara" ("shun", "behind"); Courtesy's
"perniciosa" ("ruinous" for "hurtful").

Decision: (1) The six graces read: Valor "No me arredraré ni daré la
espalda, sino que haré frente a mis enemigos y a mi miedo"; Daring "No
rehuiré el riesgo ni me esconderé tras la máscara del consejo prudente,
pues la fortuna favorece a los audaces"; Justice "... pues el trato
justo se gana el amor, la confianza y el respeto de nuestro pueblo";
Courtesy "No diré palabra hiriente ni áspera, sino que hablaré con
respeto, ..."; Pride "... y los haré valer, a ellos y a mis antiguos
derechos" ("hacer valer" is the Spanish for insisting on rights);
Humility "No me pavonearé ni me acicalaré con vanidad, sino que
conoceré el lugar que ocupo en el ancho mundo y daré gracias por él".
Generosity stays as aligned in run RUN-A118. (2) The books and the scripts
change together and stay identical; the scripts change only `text`, as
in RUN-A118, since OpenMW compiles the source at load.

Rejected: Pride "me afirmaré en ellos" (with persons it reads "lean on
them"); "los defenderé con firmeza" (adds "defend"); Courtesy "aplacar
la ira" ("apartar" keeps the Proverbs echo).

Consequences: two books (keep-listed, edited by hand) and seven Script
records in 08_Script.json. The book headings stay lower case ("La
gracia del valor") while the scripts write "La Gracia del Valor"; that
casing is left for a later pass, not a fault of meaning.

## DEC-0317. "Lady Almalexia" and "Lady Barenziah" everywhere; "nuestra señora" stays devotional (2026-10-15)

Context: entry DEC-0314 deferred the split between "Lady Almalexia" (the
Morrowind lines and books) and "la señora Almalexia" (most Tribunal
lines). The English itself differs: Morrowind writes "Lady Almalexia",
Tribunal "the Lady Almalexia" 16 times and "our Lady Almalexia" 4 times.
Entry DEC-0076(3) made Barenziah "la señora Barenziah" after "la señora
Almalexia", but six Tribunal lines still say "Lady Barenziah". Lord
Vivec and Lord Sotha Sil are "Lord" in every plugin, also for Tribunal's
"the Lord Sotha Sil". Entry DEC-0046 keeps Lord and Lady as capitalized
English loans, and entry DEC-0314(4) says a title before a name stays a
title.

Decision: (1) "Lady" or "the Lady" before Almalexia's or Barenziah's
name is "Lady", with no article: "con Lady Almalexia", "Lady Barenziah
regresó". One goddess or queen has one name in every plugin, and the
triad reads "Lord Vivec, Lord Sotha Sil y Lady Almalexia". This
supersedes DEC-0076(3). (2) "our Lady Almalexia" stays "nuestra señora
Almalexia": it is devotional, and "servicio a nuestra señora" is a topic
id the Greeting line must keep. A bare "the Lady" with no name stays "la
señora" (entry DEC-0313(5)). (3) "The Most Blessed Lady Almalexia" is "La
Santísima Almalexia", the Spanish devotional superlative, beside "la
Bendita Almalexia" of entry DEC-0253.

Rejected: "la señora Almalexia" everywhere (three edits, but it
contradicts DEC-0314(4) and the Lords); keeping the split by the English
article (one person would carry two names in the same quest).

Consequences: 16 Almalexia lines and 6 Barenziah lines in the Tribunal
dialogue; two Real Barenziah books (keep-listed, edited by hand). New
terms with exceptions for the "our Lady" lines.

## DEC-0318. The seven graces are proper names: "la Gracia del Valor" (2026-10-15)

Context: entry DEC-0316 left the sermon books' headings lower case ("La
gracia del valor") while the shrine scripts, the Morrowind journal
entries and Ienas Sarandas write "la Gracia de la Generosidad", and the
books themselves "las Siete Gracias". The seven TT_* quest names in the
Tribunal and Bloodmoon plugins were lower case too, and two of them
carried an article the English lacks ("Templo: La gracia del valor" for
"Temple: Grace of Valor").

Decision: (1) Each grace's name capitalizes both content words: "la
Gracia del Valor", "la Gracia de la Audacia", "la Gracia de la
Justicia", "la Gracia de la Cortesía", "la Gracia del Orgullo", "la
Gracia de la Generosidad", "la Gracia de la Humildad". It is the name
of a sermon and a shrine prayer, like "las Siete Gracias". (2) The quest
names read "Templo: Gracia de X", with no article, as five already did
and as the English does. (3) A line that praises the quality in the
player stays lower case: "Tienes la gracia de la cortesía" (English
"You have the grace of courtesy", lower case too).

Consequences: 14 headings in two keep-listed books, edited by hand; 14
quest names (seven ids, each in the Tribunal and the Bloodmoon plugin).

Note on entry DEC-0317(3): "La Santísima Almalexia" for "The Most Blessed
Lady Almalexia" is deliberate. Spanish devotional usage renders "Most
Blessed" with "Santísimo" ("the Most Blessed Sacrament" is "el
Santísimo Sacramento"), and entry DEC-0253's "Bendita" stays for the plain
"Blessed".

## DEC-0319. The last "el señor X" for "Lord X" in prose; Azura stays feminine (2026-10-15)

Context: after entry DEC-0317 a survey of every "señor/señora" before a
capitalized name in src/ (40 hits) checked each against its English.
Most are other forms of address and stay: "Mistress Morvayn", the
devotional "nuestra señora Almalexia", the Dunmer "Ser", "Master
Decumus", "Mr. Beauchamp", "My lord Molag Bal". Thirteen were a "Lord X"
or "Lady X" title rendered as "el señor X" / "la señora X", and one line
called Azura "el sutil señor daedra", against entry DEC-0022's "la Señora
Daedra Azura".

Decision: (1) Under entries DEC-0046, DEC-0314(4) and DEC-0317(1), prose writes the
title: "Lord Ihlendam" (nine spans of bk_ChroniclesNchuleft, heading
included), "Lady Inga" (bk_RealBarenziah1 by hand, bk_realbarenziah2),
and "Lord Hircine" in sc_witchnote for "the Lord Hircine". (2) Vivec's
"the subtle Daedra Lord Azura" is "la sutil señora daedra Azura".
(3) Names are left alone: entry DEC-0156 rejected "Cenizas de Lord Brinne"
because names lowercase "lord" before a name, so "Cenizas de lord
Brinne", "Perg. venganza de lord Mhas" and "Último baile de lord
Jornibret" stay, though the Jornibret poem's body writes "Lord
Jornibret". That split between names and prose is an owner question in
STATUS.md. (4) Out of scope and fixed on the way: the Bloodmoon Choice
"sé qué le pasó a su aeronave" takes its accent.

Rejected: rewriting compound titles (archicanónigo, "Lord Master",
"lord-hechicero", entries DEC-0233 and DEC-0298) or a house rank used as a title
("la lord Hlaalu Raynasa Rethan"): each has its own ruling.

Consequences: 13 book spans in three books, one Bloodmoon book span,
one Morrowind dialogue line, one Bloodmoon Choice label.

## DEC-0329. "master of security" is "maestro de la seguridad" (2026-10-16)

Context: in the Thieves Guild South Wall quest, Sugar-Lips Habasi sends
the player to find "a master of security", the Altmer Hecerinde, an expert
in locks and the Security skill who can judge the wall's defenses. The
quest title (DialogueInfo 1950521169921429488, "Thieves Guild: Master of
Security"), its journal line 692953783052416942 and the `trabajos` line
3304234993260222307 render him "maestro de la seguridad". Four Muro Sur
lines (238301920417512447, 2923615262219576824, 916227728199305439,
929928635506023643) and Greeting 5 line 24786224653246720171 said "jefe
de seguridad", which names an office, a head of security, that Hecerinde
does not hold, and which five `master.legacy` exceptions excused as a
common noun. The glossary sense-rule work (TOOL-0328) found the split.

Decision: (1) "master of security" is "maestro de la seguridad" in every
line, following the quest title the player sees in the journal; "maestro"
is the expert in a craft and "seguridad" the skill's own name. (2) The
five exceptions that excused "jefe de seguridad" are removed, so the term
`master.legacy` now enforces "maestro" on these lines.

Rejected: "jefe de seguridad" everywhere, which would rename the quest
title to an office Hecerinde does not hold; a sense rule excluding
"master of security", which would stop checking the lines that use the
title sense.

Consequences: five Morrowind dialogue lines; five term exceptions
removed. The `smaster` GameSetting exception is unrelated and stays.

## DEC-0330. Term exceptions that hid a second rendering of one sense (2026-10-16)

Context: an audit of every `exceptions` row in `terms/core/collection.json`
(scratch/20261016-exception-audit.md), on the model of entry DEC-0329, found
rows whose reason did not describe the line. Each hid a second Spanish
rendering of the term's own sense, or an English word left in the line.
The Palla books (bookskill_illusion4, bookskill_enchant3) called the
Mages Guild "Magister" "gran maestro", though the project writes
"magíster" for the Psijic Magister of the Isle, "magíster del Gremio"
(entry DEC-0293) and "archimagíster" (entries DEC-0072(1), DEC-0233), and "gran maestro"
is the Grandmaster tier of seven item names. The bartender's guide
(bk_bartendersguide, bk_bartendersguide_01) mixes a drink "in large mug",
the vessel, as "en un tarro grande". The raíz de trama lines
(15618316922347218542, 263807669600124810) said "arbusto trama" where
every Container and book says "arbusto de trama". The Maar Gan line
31295116372823213211 dropped "Daedra Lord" from "the Bad Daedra Lord
Mehrunes Dagon". bookskill_restoration3 kept "ni roba bolsas con más
destreza" for "pickpocket", the calque entry DEC-0073 parked until the book
pass. Sermon 11 (bookskill_unarmored3) rendered "they are the mercy
seat" as "en ellas reside la piedad", against the term and the other
sermon's "el asiento de la misericordia". Two Tribunal Imperial greetings
(2642629656327448334, 626620566947113538) kept the English word "Drake",
which entry DEC-0013 forbids. Ennbjof's "old reaver" (6404234940546818) was
"viejo saqueador", the word of raider.legacy.

Decision: (1) The Mages Guild Magister of the Palla books is "magíster",
plural "magísteres", lower case in prose (entry DEC-0233(2)): "el magíster
Ilther", "—Lo siento, magíster —balbuceé—.", "Tres magísteres del
Gremio". "the masters" stays "los maestros". (2) The bartender's mug is
"una jarra grande", the term's form. (3) "del arbusto de trama", "El
arbusto de trama crece". (4) "burló al señor daedra Mehrunes Dagon, uno
de los Malos Daedra", as the dremora lines render "the Daedra Lord
Mehrunes Dagon"; the new "daedra" link is declared with a note. (5)
"Dicen que nadie en Morrowind bloquea mejor con el escudo ni es mejor
carterista." (6) "El secreto de las armas es este: son el asiento de la
misericordia.", by hand, the record being keep-listed. (7) The Imperial
"Drake" is "Draque": "Draque y Dragón, ciudadano.", "Salve bajo el
Draque, ciudadano." The coin is itself the dragon coin, so "draque"
carries both readings as "drake" does, and the project already writes
"Túnica del orgullo del draque". (8) Ennbjof is "un viejo asolador": he
is not a Solstheim Reaver, but the English word has the same sense, a
Nord sea raider, and asolador is reaver.npc's preferred form.

Rejected: keeping "gran maestro" with a widened exception, which would
leave one title with two Spanish names and collide with the Grandmaster
items; "Dragón y Dragón" for the greeting, which loses the pair, and
"draco", a new word; keeping "saqueador" with a corrected reason, which
puts two English words on one Spanish word.

Consequences: 12 records (five Morrowind Book records, one keep-listed
book by hand, four Morrowind and two Tribunal dialogue lines; no other
plugin carries them). 12 term exceptions go stale and are removed. One
exception is added: mistress.legacy on bookskill_enchant3, whose "my
mistress" is Palla, the narrator's beloved, "mi amada", a line the old
"gran maestro" had satisfied by accident. The term's rationale says
"mistress" as lover is "amante"; "amada" is kept because Palla is a
courtly beloved and "mi amante" suggests an affair. Four stale reasons are reworded (master.legacy
smaster, retainer.legacy, two manor.legacy books) and two exception ids
lowercased to the aligned-table form. spell-allow.txt drops "Drake" and
gains "magísteres". The magister.legacy rationale, which named only the
Telvanni rank, is widened to the Mages Guild and Psijic title.

## DEC-0331. What the spell allow list was hiding (2026-10-16)

Context: entry DEC-0330(7) found "Drake" in two Tribunal lines that passed
`just spell` only because spell-allow.txt had a row for it. An audit of
every row (scratch/20261016-spell-allow-audit.md) walked exactly what
`just spell` checks and read every row that hunspell en_US accepts, every
lower-case row, and every row with a missing or unclear reason. It found
English words and typos the list let through, prefixes written apart
against the RAE, English loans no decision keeps, English interjections,
six reasons that did not describe their hits, and 359 rows no checked
text uses. The `\n` tokenizer fix of the same day (TOOL-0332) took one
`id:` row out and exposed the typo "Encandenados" in the Bal Ur shrine
poem.

Decision: (1) The five Tribunal Npc names "Hand X" are "Mano X" (Arnas
Therethi, Drals Indobar, Sadas Mavandes, Savor Hlan, Vonos Veri). The
order is "Manos de Almalexia" in every prose line and the Faction has no
rank names (entry DEC-0219 has nothing to follow), so the order's own noun is
the title, capitalized as the first word of a label (GUIDELINES "Names",
"Duque Vedam Dren"). Entry DEC-0013 keeps no English title but Lord, Lady and
Armiger.

(2) The Sotha Sil Choice "I found Sotha Sil dead, and killed Almalexia."
is "Encontré muerto a Sotha Sil y maté a Almalexia." on all six buttons
that carry it (953143582754326842, which said "Sotha Sil dead", and
27854294722000614405, 30990172302627631518, 2066941002246624310,
51692265709314169, 175649058167116682): Sotha Sil is male, so "muerto",
never "muerta" or "muertos"; one tense; no comma before "y". The "[Lie]"
buttons that list several dead keep the plural "muertos".

(3) A prefix joins its word, as the RAE writes it: "vicemariscal"
(198632767870215793; the project already wrote it in "alguien en
particular"), "subrazas" (the two Khajiit race lines), and in the 36
Lessons "prequimérica", "previda", "transinmortal" and "minimilagros".
The last line was also a meaning error: "Instinct is not reflex action,
but mini-miracles held in reserve." is "El instinto no es una acción
refleja, sino minimilagros guardados en reserva."; "pero mantenía"
invented a verb and a tense. "supra numerantes" (bookskill_light armor5)
mirrors the English "two supra numerates" and stays.

(4) Typos and English misspellings copied from the English are fixed:
"eI" for "el" in Larienna Macrina's subtitle (Script BILL_FG_Nchurdamz02,
with "daedroth" lower case as in all prose and "lo encontraré" for "I
will find it", entry DEC-0047); "Cáliz dwemer grande" for the vanilla "Large
Dewmer Goblet"; "ginkgo", the DLE spelling, for "Ginko" in
bk_specialfloraoftamriel; the leftover English "Discount" in the first
TGDiscountScript MessageBox is "Descuento" ("1. Descuento fijado en
CrimeGoldDiscount %.0f"). That script is a debug script: its only
StartScript in the masters is commented out. The variable names stay.

(5) "Bristleback Leather" is "Cuero de jabalí". Entry DEC-0154(6) made
Solstheim's bristleback "jabalí" and named the ingredient among the
holdouts it fixed, but the record was never changed. The
riekling-boarmaster.creature rationale, written in the same commit, said
the species name stayed in English in the ingredient; entry DEC-0154(6) is the
ruling and the rationale now says so.

(6) Loanwords. "golem" is "gólem", plural "gólems", the DLE spelling, in
all thirteen places, including the constellation "el Gólem" in
bk_firmament. These English loans stay, as accepted Spanish usage:
- ghoul: the creature word of Spanish fantasy; "gul" is neither DLE nor
  dictionary usage, and "necrófago" names a different creature.
- khan: the root of the Ashlander ranks "ashkhan" and "gulakhan", which
  the project keeps; a respelling would split the family.
- Milady / Milord: the address of English-style nobility in Spanish
  fiction; the Real Barenziah books lean on its courtly register, and
  Lord and Lady stay before names (entries DEC-0314, DEC-0317).
- master / plugins: the names of the engine's file types in three
  GameSettings, modding terms a player meets as such.
- ecdisiasta: a deliberate joke loan for the English "ecdysiast".

(7) English interjections take a Spanish form on lines with no voice
clip: Holmar's "*gulp gulp gulp*" is "*glup glup glup*", "um" is "em" in
the Choice "Bien, em, no exactamente." (17992260512256100) and in Louis
Beauchamp's stammering greeting (2414351711554517395, spell-nofix, by
hand). A voice line (dialogue type Voice, or any line with a sound file)
keeps its English interjection, which subtitles the actor's sound: the
eleven Hiss, Hah, Oomph and Humph lines stay as they are.

(8) spell-allow.txt keeps only rows that checked text uses. The rows no
text used after these fixes are removed, the new words are added with
this entry's number, and eight rows (six words) whose reasons did not describe their hits are
rewritten (Discount, Var, videncia, Hawker, Am, and um, whose only hit
left is the pronunciation guide "ar-TAY-um").

Rejected: keeping "Hand" (entry DEC-0013); "Cuero de bristleback" by the term
rationale, which records no ruling of its own; "necrófago" for ghoul;
"mi señora" for every Milady, which loses the courtly register; Spanish
forms on voice lines, where the subtitle would no longer match the sound
the player hears; keeping stale allow rows, which hide the next typo that
happens to match them.

Consequences: five Tribunal Npc names; six Tribunal Choice lines (one
dialogue record of the Sotha Sil topic and five of the Almalexia topic);
two Morrowind Script records (BILL_FG_Nchurdamz02, TGDiscountScript), the
Bloodmoon ingredient, the Morrowind goblet, three Morrowind
dialogue lines for the prefixes, three keep-listed 36 Lessons books by
hand, bk_specialfloraoftamriel, four books and one Chimarvamidium line
for gólem, Holmar's line, one Choice, and Beauchamp's greeting by hand.
No other plugin carries these records. spell-allow.txt loses 375 rows
(the audit's 359 and 16 these fixes left unused: bristleback, Bristleback,
dead, Dewmer, Ginko, golem, Golem, golems, gulp, Hand, mini, Pre, pre,
sub, trans, Vice) and gains nine (gólem, gólems, subrazas, em, ginkgo,
minimilagros, prequimérica, previda, transinmortal). The
riekling-boarmaster.creature rationale is corrected; its decision_refs
gain 331 through scratch/20261016-d331-refs.patch once this entry
exists. The Discount rows stay, for the variable name in the other two
MessageBoxes. Script:SoundTest keeps its `id:` row and its "Parardo".

## DEC-0333. Prose, banners and cells that drifted from their record names (2026-10-16)

Context: the name drift audit (scratch/20261016-name-drift-audit.md) asked
whether the Spanish of every line that quotes a named record carries that
record's Spanish name. It found eighteen drifts (R1-R18): renamed items and
creatures still quoted by an old name ("Divisor" for Quebrantador,
"Espíritu Oso", "vieja bruja Fryse"), cells quoted another way ("Sala del
Trono", "tumba de Hrothmund", "pueblo skaal", "Túmulo de Kolbjorn"),
Temple shrine buttons that did not name the spells they grant, and record
names that had drifted themselves (two banners called an Enchanter
"hechicero", two female shopkeepers' banners in the masculine, "Llave de
menta Na"). It also left thirteen questions (U1-U13), which the editor
ruled on 2026-10-16. The main one: 62 shop and tavern banners differed
from the cells they hang outside, most only in casing ("Ocho platos"
against "Balmora, Ocho Platos"), some in their words ("La mazmorra
afortunada" against "Mazmorra Afortunada", "Mercancías comunes Hlaalu"
against "Mercancías Generales").

Decision: (1) A shop or tavern banner is a sign, so entry DEC-0215 governs it:
it names its cell verbatim, with the cell's words and the cell's capitals,
not the sentence case of entries DEC-0026 and DEC-0030. "Ocho Platos", "Club del Shalk
Negro", "Meldor: Armero", "Mazmorra Afortunada", "Hoyo de Fara en el
Muro", "Milie Hastien: Ropera Exquisita". The name is the cell's part
after the town. A Vivec canton cell ("Vivec, Hlaalu, Alquimista") gives
its sign the natural order of entry DEC-0236(4), "Alquimista Hlaalu"; only the
words and capitals come from the cell: "Mercancías Generales Hlaalu",
"Encantador Telvanni". The Enchanter banners take the class word
"Encantador" ("Miun-Gei: Encantador", and "Vari: Encantador", which, like
its English, shortens "Llether Vari"); the banners of Bivale Teneran and
Dandera Selaro take their cells' feminine "Ropera" and "Herrera". The
Tel Branora banner "Taberna de Sethans" names the cell "Taberna de
Sethan", the same tavern (the banner hangs at Tel Branora; English
"Sethans Tradehouse" against "Sethan's Tradehouse"), and takes its form.
Banners whose English names their place another way ("Puchero y
argamasa", "Las flores de oro", Nalcarya, Tiras Sadus, Ibarnadad, Desele,
the St. Olms and St. Delyn halls) are not signs of a cell in this sense
and stay as they are.

(1a) `scripts/sentence_case.py` no longer lowers a sign: an Activator
whose name is a sign form of a live cell, as defined in (1), is exempt
(TOOL-0334). "Vari: Encantador", which no rule can derive, takes a
`name` keep row in tables/case-exceptions.tsv.

(2) Prose that quotes a place, an item or a creature uses the record's
Spanish name. Each fix and its English:
- "Quebrantador te ha hecho una herida mortal." (ouch_sunder, "Sunder").
- "almohada requetecómoda" (pillowScript, "Extra-Comfy Pillow").
- "la búsqueda del Oso espíritu." (weretracker2Script and
  weretrackerStatScript, "the Spirit Bear").
- "Los cielos de Mournhold vuelven a estar despejados." (TribEnd, the four
  Say subtitles tr_azuraend3a-3d; "The skies of Mournhold are clear once
  again"). The Spanish named Morrowind, and "están claros" was a calque.
  The same subtitles also take the vocative comma ("Lo has hecho bien,
  mortal."), "él" twice, and lose the comma copied from the English
  "Vivec, is dead". No clip in voice/provenance.json was generated from
  them, so no Spanish voice file goes stale. Note that `just voice-stale`
  reads only dialogue records and would not report a Script Say clip.
- "el Salón del Trono", the cell's word, in Book bk_irano_note and seven
  Tribunal lines ("en el Salón del Trono", "fuera del Salón del Trono").
- "el túmulo de Hrothmund el Rojo", "Dentro del túmulo", "Busca el Túmulo
  de Hrothmund" (22907504756187992, "barrow"). Only Louis Beauchamp
  answers the topic "Túmulo de Hrothmund", so Svenja's line links it in
  neither language and links.tsv takes no row.
- "El asedio del Poblado Skaal" (the BM_SkaalAttack quest name).
- "el Túmulo Kolbjorn" (four mi única amiga lines), as the cell and the
  quest's journal write it.
- "la Sede de la Morag Tong" (920337182508630738).
- "una daga de herida invernal de alguna arpía glacial" (two pequeño
  consejo lines, "a frysehag's winterwound dagger"; the creature of entry
  DEC-0155(4)).
- "Jon Buhonero" in the two Choice buttons of 186405935283923376, as the
  Npc and his journals have it.
- "Le enseñas el libro de cuentas secretas de Caldera." on both buttons
  (2176253323006810316, 317397797188695026), the ledger shape of entry DEC-0157.
- "en el Túmulo Jolgeirr. Además, allí había un libro, 'Caída del Príncipe
  de las Nieves'." (26086230462119628166). The title stays in single
  quotes because a double quote would end the Choice literal. The same
  sentence restores the English "ancient" and drops the calque comma.
- "'Diez-Lenguas' Weerhat" with the Npc's quotes in the five journals whose
  English has them. Spoken lines keep "Diez-Lenguas Weerhat", the topic id
  they link.
- The greetings of Benunius Agrudilius and Fara (1425616576295610166,
  527372282078813986) quoted the old banners: "de La mazmorra
  afortunada", "de El hoyo de Fara en el muro". With (1) the banners no
  longer carry the article, so the prose goes lower case like the other two
  Lucky Lockup lines, per entry DEC-0236(4): "de la mazmorra afortunada", "del
  hoyo de Fara en el muro".

(3) A Choice button that grants a spell carries the spell's name in its
sentence case (GUIDELINES "Names"; entry DEC-0152). In all 16 Temple and
Imperial shrine scripts the cure buttons read "Curar enfermedad", "Curar
plaga" and "Curar veneno". The spells these buttons cast have longer names
("Toque de cura de veneno"), and the English buttons are short forms too,
so the buttons keep their own words in sentence case. The named blessings
take the spell exactly: "Gracia de la Doncella", "Gracia de Rilm", "La
inhabitación de Veloth", "El misterio de Vivec", "La furia de Vivec", "La
humildad de Vivec", "La roca de Llothis", "Restaurar atributos".
shrineRilm's "Si" takes its accent.

(4) Record names: "Llave de Menta Na" (key_menta_na), with "Menta Na" added
to tables/proper-nouns.tsv so that no casing pass lowers it again. "Escudo
eléctrico" (Activator active_akula_lightning), the name of the Spell
lightning shield and of the alchemy prose; "relámpago" appeared nowhere
else.

(5) Cells: one place, one name, through rename_cell.py. "Balmora, Gremio
de la Morag Tong", as Sadrith Mora's guild and the 22 prose uses write it.
"Tel Branora, Mazmorras de la Torre", as at Tel Uvirith: both are the
English "Tower Dungeon", and no entry or term fixes another word.
"Ebonheart, Misión argoniana", by the demonym rule (entry DEC-0030), as the 25
prose lines already write it. "Tel Vos, Mazmorra": the same English word,
"Dungeon", in the singular as the English has it. "Balmora, Milie
Hastien: Ropera Exquisita": the shopkeeper is female, as with the
feminine cells and banners of Bivale Teneran and Dandera Selaro; her
banner follows verbatim. No prose names these cells.

(5a) shrineMaarGan's first MessageBox takes the final period its twin has.

(6) Two side findings in the same strings: Helseth's subtitle in
karrodMovement takes its opening mark ("¡Que comience el duelo!"), and
"It's not a mistake you'll get to repeat." is "Es un error que no tendrás
ocasión de repetir." in 241682758788163302 and its twin
243683213951405453. Both said "No está de más repetírtelo", the opposite
sense.

(7) Kept:
- U6, "las tumbas antiguas de Skaalara": the topic "Tumbas de Skaalara"
  is Spanish-only (entry DEC-0185), and a second line linking it needs its own
  ruling.
- U7, "Recuperar la chatarra": the quest title's short form is
  unambiguous.
- U8, "las extrañas semillas": a prompt, not the item's label, and the
  adjective may precede it.
- U11, "hogar del Consejo Telvanni": the paraphrase avoids a second "Casa"
  after "sede de la Casa Telvanni".

Rejected:
- Sentence case for the banners. A sign then reads differently from the
  cell name the player sees on entering, which entry DEC-0215 forbids.
- The feminine "Milie Hastien: Ropera Exquisita" for the banner alone:
  the banner follows its cell, so the cell is renamed with it.
- "Tel Vos, Mazmorras": the English is singular.
- A keep row per banner in tables/case-exceptions.tsv: the rule of (1)
  already says which names qualify, and rows go stale with every rename.
- Double quotes for the Snow Prince title inside the Choice: they would
  end the literal.
- "Calabozos" for both Tower Dungeons: "Mazmorras" was the ruling.
- Declaring a "Túmulo de Hrothmund" link for Svenja: the gate would report
  it unreachable.

Consequences: Commit A (RUN-A180) changes 109 records.
- 22 scripts: ouch_sunder, pillowScript, the 16 shrine scripts, the two
  Bloodmoon weretracker scripts, TribEnd and karrodMovement. Only the
  string literals change; the bytecode does not (precedent RUN-A118).
- 1 Tribunal book and 29 dialogue records: 14 Tribunal, 9 Bloodmoon and
  6 Morrowind.
- 55 banner Activators, active_akula_lightning and key_menta_na. Of the
  audit's 62 banners, 8 Vivec canton signs differed from their cells only
  in word order and keep it (entry DEC-0236(4)); furn_banner_tavern_elven was
  not on the audit's list but names the Elven Nations cell, so it changes
  too.
- No other plugin carries these records.
- spell-allow.txt loses the stale Fryse, fryse and Hawker rows; the Jon
  row's reason now names Jon Buhonero.

Commit B (RUN-A181) renames 3 cells through `rename_cell.py --map`:
3 cell records, 3 door destinations, 3 path grids, 6 info cell filters,
5 result-script literals and 1 Script literal (rabinna_death). The tool
compares names case-insensitively, as the engine does, and refuses a
case-only rename, so "Misión Argoniana" ran as two map rows through a
temporary name; the end state is a pure case change and no prefix test
changes meaning. The split files are renamed with `git mv`, and cell-refs
and cell-parity stay at 0.

The follow-up commit (RUN-A182) does the rest:
- It renames 2 cells through `rename_cell.py --map` (Tel Vos and Milie
  Hastien): 2 cell records, 4 door destinations and 2 path grids.
- It changes 3 banners (Vari, Sethan, Milie Hastien) and the
  shrineMaarGan string.
- It adds the `sentence_case.py#sign_names` exemption with
  tests/test_sentence_case.py (TOOL-0334), plus a `policy` row and the
  "Vari: Encantador" `name` row in tables/case-exceptions.tsv.

- Five older signs that a rerun of sentence_case.py would still have
  lowered (the two "Molag Mar" signs, "Gremio de Magos de Caldera",
  "Compañía Minera de Caldera", "Suministros de Mebestian") are kept by
  four rows added to tables/proper-nouns.tsv: "Molag Mar", "Caldera",
  "Mebestian" and "Compañía Minera de Caldera". A dry run then changes no
  sign. The 45 other names a rerun would still change are outside this
  entry; nothing reruns the pass.

## DEC-0335. English left in visible names (2026-10-16)

Context: an audit of every name field, cell name, topic id and GameSetting
value (scratch/20261016-english-names-audit.md) asked which Spanish names
still carry English the player can see. It tested each field two ways:
equal to the English byte for byte, and holding a word that es_ES rejects
and en_US accepts, with spell-allow.txt not allowed to hide a hit. Of
14529 fields, fourteen records were English and visible, one was unclear,
and the rest were proper nouns, decided loans or records the player never
sees. Entry DEC-0155 read only the Npc names whose Spanish already differed from
the English, so four Npc names identical to the English were never
reviewed, and "person name" rows in spell-allow.txt then kept them out of
`just spell`. The editor ruled on 2026-10-16.

Decision: (1) Npc bynames and epithets are translated as entry DEC-0155 did:
"Alfhedil Taja-Elfos" (Alfhedil Elf-Hewer, a Nord byname of verb and
object, like "Horstar Rompe-Hogares"); "Livia la Roja" (Red Livia, a
female Imperial smuggler; a personal epithet follows the name and takes
the article, DEC-0155(3)); "Arroyo-Turbio" (Stream-Murk, an Argonian
descriptive name; entry DEC-0155 translates those, "Pluma-de-Charrán", and
entry DEC-0012 keeps only syllabic ones like On-Wan). Breech-Star stays as it
is, by the editor's ruling: unresolvable, as DEC-0155(9) kept "Gacha-Simple"
for Mush-Mere (the audit's "Estrella-Trasera" was its weakest proposal). No prose, script, journal or
topic quotes any of the four; the book "La tercera puerta" names a
different Alfhedil with no byname and stays.

(2) The ship Fair Helas is "Bella Helas" in its three cells ("Bella Helas,
Camarote", "Bella Helas, Nivel Inferior", "Bella Helas, Nivel Superior").
Helas is a Dunmer family name and "Fair" an English epithet, and the
sibling ships "Flecha" and "Conato de Falvillo" are translated. The rename
goes through `rename_cell.py`, so the Ald Velothi doors and the doors
between the decks follow. Grytewake and Chun-Ook stay, being bare proper
nouns.

(3) The Activators lucan_scriptholder and active_nels_pelagiad carry the
Hlaalu banner mesh, and OpenMW shows an Activator's name on hover
(`apps/openmw/mwclass/activator.cpp#Activator::hasToolTip`, f4bec41). They
take the name of furn_banner_hlaalu_01, "Casa Hlaalu", so the player sees
one name for one banner. "Scriptholder" names an editor device, not the
object the player sees.

(4) Five GameSettings that OpenMW shows (f4bec41) are Spanish: sPrefs
"Preferencias" (the settings window's first tab; its siblings are
"Controles", "Audio", "Video"), sScrollup and sScrolldown "Desplazar
arriba" and "Desplazar abajo" and sInfo "Información" (controller hints),
sEnableJoystick "Habilitar control" (the settings window). "Control" is
the word for a game controller in Latin American Spanish; "mando" is the
peninsular word, and the variety rule (GUIDELINES "Variety") takes the one
every Latin American reader knows. Entry DEC-0012 keeps only the key-name
captions in English, and these are labels. OpenMW's own English shortens
"Prefs" for the tab bar, but its other locales use the full word
("Einstellungen", "Préférences"), and the tab bar sizes its buttons to
their text, so "Preferencias" is kept whole.

(5) The ingredient Gravetar is "Brea de tumba". It is a transparent
English compound (grave and tar), the shape entry DEC-0331(5) translated in
Bristleback; entry DEC-0033's last resort, "X de Y", reads more naturally here
than a one-word "Breatumba". No prose names it.

(6) The four Bloodmoon creature abilities "Hircine Resists1" (the three
aspects of Hircine) and "Karstaag Resists1" (the frost giant) are
"Resistencias de Hircine" and "Resistencias de Karstaag", the shape of
their sibling "Resistencias de hombre lobo", without the developer "1".
No script gives them to the player; the change makes the family one shape.
The term `hircine-resists1.spell` takes the new form.

Rejected: "Cortaelfos" (one word breaks the hyphenated byname family);
"Roja Livia" (English order) and "Livia la Pelirroja" (reads hair into an
opaque nickname); "Estrella-Trasera" for Breech-Star; keeping "Fair
Helas", which no decision covers; "Portaguion de Lucan" for the banners;
"Habilitar mando" (peninsular) and "Habilitar joystick" (English); keeping
"Info" as a short form; "Breatumba".

Consequences: three Morrowind Npc names, three Morrowind cells with four
door destinations (two at Ald Velothi, two between the decks; the three
split files renamed), two Morrowind Activators, five Morrowind
GameSettings, one Bloodmoon Ingredient and four Bloodmoon Spells. No other
plugin carries these records. spell-allow.txt loses nine rows no checked
text uses any more (Elf, Fair, Gravetar, Hewer, Murk, Prefs, Resists,
Scriptholder, Stream) and needs none; the Info row's reason now names its
one remaining use, the dialogue id "Info Refusal". Breech, Livia, Star,
Joystick (sJoystickNotFound) and Scroll (the Scroll Lock key name) stay in
use. The term `hircine-resists1.spell` takes "Resistencias de Hircine",
with a new rationale and rejected form; its decision_refs gain 335 through
scratch/20261016-d335-refs.patch once this entry exists.

## DEC-0336. Meaning errors the length and negation screens found (2026-10-16)

Context: a read-only audit (scratch/20261016-meaning-audit.md) paired the
English and Spanish of every dialogue line without a voice clip, every
book paragraph and every MessageBox, Choice and Say string, 45009 units
in all. Two screens flagged units. The length screen read the 30481
units whose English has at least 40 characters, and flagged a Spanish
to English ratio outside p0.5 and p99.5, or a Spanish line with two or
more fewer sentences. The negation screen flagged a negative cue on one
side only, after removing fixed phrases and implicit English negatives.
The screens flagged 1578 units, 1356 distinct pairs, and Opus readers
read every one. The audit found 31 errors (E1-E31) and 4 unclear items
(U1-U4). Most errors came from the negation screens: a "no" lost or
added marks a clause the translator misread. The editor ruled on
2026-10-16: apply E1-E31, U1 and U2; keep U3 and U4. Each fix was
checked again against the English, the quest or the whole book before
it was made.

Decision: (1) Negation and exception logic. An "unless" exception is
not a second condition, and "hard" is not "impossible":
- "salvo que lleves los papeles de hospitalidad" (Sadrith Mora, the
  Gateway).
- "No hay forma de subir a menos que vueles. O que tengas pociones."
  (Divayth Fyr).
- "hasta a mis socios más cercanos les cuesta convencerme" (a debt).
- "Que algunos sean más malévolos que otros no es una ilusión."
  (sermon 32; the English typo "in" for "is" had become "en", and the
  "not" was lost; "algunos" stays where the audit had "unos").
- SothaOilLever's MessageBox: "La palanca está trabada por el óxido. No
  tienes la fuerza suficiente para moverla." The box shows only while
  the player's Strength is below 100, so "Nadie" was false.
- "¿Qué habrá sido de él?" for "Wonder what ever happened to him?",
  with "hablaba" for "was talking".
- "Estoy seguro" for "quite sure", not "casi seguro".
- "Aún vive, pero a duras penas." for "but barely".

(2) Omissions and additions:
- The Suran services line loses the sentence about barkeepers. It has
  no English, and all six declared links survive the cut.
- Louis Beauchamp's third airship button says "pero no había
  sobrevivientes", as its English does. The crash clause had been
  copied from the sibling buttons. Those buttons keep "supervivientes":
  variety-lexicon.tsv and GUIDELINES "Variety" do not list it, and the
  corpus uses both forms.
- karstaagdoor2Script: "No se puede entrar en el castillo de arriba
  hasta que el señor del castillo dé permiso." This restores "above"
  and fixes "de" for "dé".
- The first sleepers dream keeps its simile: "como si atravesaran una
  celebración de bodas". This follows the A1_Dreams journal's "como si
  atravesáramos una celebración de bodas", not the audit's "como por
  una fiesta de bodas".
- IL_KnightShield loses the invented "y de su ocultación".
- BM_Morale's "useful" is restored: "varias pociones de curar
  enfermedad, útiles porque en esta isla hay enfermedades poco
  comunes". The useful potions and the reason for it stay in one
  clause. The audit's "que me serán muy útiles" was set aside.

(3) Wrong sense, referent, person or gender:
- "a vuelo de riscazor" for "as the racer flies", as Ald Daedroth
  already said. It is fixed in the Erabenimsun line and both Urshilaku
  lines.
- "mi amiga Berwen", twice. Berwen is a woman.
- "la sortija" for the Mazed Band, twice. "la cinta" had named another
  object.
- "Son muy reservados." for "a cagey bunch".
- "Ante ti, Lord Dagon, me muerdo el pulgar". The insult is aimed at
  Dagon.
- "el hacha de mis ancestros" for "the axe of my fathers". The audit
  proposed "antepasados", but that is a topic id, and a Nord's line
  would then link the Dunmer ancestor topic, which the English does
  not.
- "el guion" for the play's script, twice. The quest journal and the
  greeting already say "guion".
- "Antes de que digas una palabra más". The English typo "work" for
  "word" had been translated.
- "este asunto" for "this matter", not "esta materia".
- "Alguien dijo que había oído que hablaste con Tiber Septim". The
  line is a rumor, not someone who overheard the talk.
- Gaenor's button "Claro, aquí tienes.", which hands over the gold.
  The old text read "porque no".
- Zabamund's second button "Presumo de mis honorables proezas y
  reclamo el derecho a hablar con Sul-Matuul". It now describes the
  action in the first person, as its sibling buttons do; the old text
  was an invented question.
- The ash poet's "Allí vendréis a mí, mi amor, ... a través del deleite
  del océano de tinta". "wilt" had been read as the verb "to wilt". The
  line keeps vos, and the adverb leads, as Spanish places it (the audit
  had "Vendréis a mí allí").
- bk_manyfacesmissinggod: "haciendo uno a partir del viejo". The old
  "hacer uno con" reads "become one with".

(4) The 36 Lessons, in their archaic register (entry DEC-0158), by hand:
- Sermon 19: "un lugar no espacial que se colmaba de interacción e
  información mortales, una cartografía sin lienzo de todas y cada una
  de las mentes que había conocido, un acontecimiento que había
  desarrollado cierto atisbo de chispa divina". The space fills, not
  Vivec. "an event" is in apposition. "cada simple mente" had read
  "every simple mind". "se colmaba" replaces the audit's colloquial
  "hasta el tope".
- Sermon 10: "Vivec dice al adalid que recuerde", all seven times.
  "dentro del" had made "unto" mean "inside". The verb follows the
  Hortator, who is named in the third person. Also "AÚN NO
  PREGUNTADAS" for "NOT YET QUERIED", agreeing with "TODAS LAS COSAS";
  "y Él partirá el todo por un guijarro" for "for the sake of a
  shingle"; and "Templad vuestras voces", an imperative among the
  vosotros imperatives where an infinitive had stood.
- Sermon 3: "y miradas que se demoran demasiado", in place of an
  invented clause. "donde, con el tiempo, a veces puede convertirse",
  with love as the singular subject and "eventually" as "in time".
  "uniones duras, insolubles e infusibles". "Su papel y su valor en la
  sociedad en general son controvertidos." The typo "a su captores" in
  the same sermon is also fixed.
- Sermon 17 (U1): "Vivec lo encontró en un campo de larvas". "grub" is
  the larva, not grubbed land. No other volume uses the word, so there
  is no other rendering to align with. "lo" replaces the leísmo.
- Sermon 26 (U2): both of its "litany fiends" lines take one form,
  "demonios de la letanía": "Aparecieron demonios de la letanía y
  bebieron del exceso." (which also fixes "Una ... aparecieron") and
  "¡Columnas de estupidez y demonios de la letanía!". The audit
  thought a second sermon used the phrase; both lines are in this one.

Rejected:
- U3, sermon 10's "INTERMITENTE TIENE ESPERANZAS SUFICIENTES" for
  "INTERMITTENT HOPES ENOUGH", kept. The English is cryptic, and the
  verb reading the audit offered ("ESPERA LO BASTANTE") is no surer
  than the noun reading the text already has.
- U4, Dagoth Vemyn's "Pues habla conmigo", kept. It carries the
  declared link "habla conmigo" and changes no meaning.
- "antepasados" in Widowmaker's line, for the stray link described in
  (3).
- Aligning the airship buttons' "supervivientes" and "aeronave" with
  the journal's "dirigible". Both are outside the ruling and are left
  for a pass on that quest.

Consequences: 37 records. 27 dialogue records: 16 Morrowind, 6
Tribunal, 5 Bloodmoon. Of these, 3 are Choice literals in result
scripts, and one is keep-listed (26442662180976552), edited by hand.
3 Script records: SothaOilLever (Tribunal), karstaagdoor2Script
(Bloodmoon) and sleepers (Morrowind). Only their MessageBox literals
changed, as in precedent RUN-A118. 7 keep-listed Morrowind books, edited by
hand: sermons 3, 10, 17, 19, 26 and 32, and bk_manyfacesmissinggod.
Every edited span existed once in src/, apart from the twins named
above, and no other plugin carries these records. None of the edited
lines is a voice line or has a generated clip. links.tsv needs no
change. spell-allow.txt needs no row. Sermon 17 holds further meaning
errors the screens could not see ("intentó atacarles" for "attempted to
attach them", "el libro comodín" for "the pillow book", "el borde del
plano" for "the edge of the map"), so the 36 Lessons get a full meaning
review of their own rather than spot fixes here. The airship Choice
buttons that kept "supervivientes" follow E10's "sobrevivientes", the
LatAm form, so the three buttons read alike.

## DEC-0337. The 36 Lessons read again for meaning: about 300 errors fixed by hand (2026-10-16)

Context: entry DEC-0336's screens found errors in four sermons, and sermon 17
then showed errors no length or negation screen can see ("intentó
atacarles" for "attempted to attach them", "el libro comodín" for "the
pillow book", "el borde del plano" for "the edge of the map"). Run P01
(entries DEC-0312, DEC-0313, DEC-0314) had reviewed the sermons for register and the riddles,
not sentence by sentence for sense. Three Opus reviewers each read twelve
sermons against the English, sentence by sentence, under one brief: flag
meaning only, and leave the deliberate obscurity of the series alone
(entry DEC-0158). They found 87, 94 and 134 items (scratch/
20261016-lessons-review-01-12.md, -13-24.md, -25-36.md). The editor then
wrote one ruling table for the items that cross sets
(scratch/20261016-lessons-rulings.md), and three appliers worked one after
another, because all 36 records share one file, re-checking each item
against the English before editing it by hand. Their notes are in
scratch/20261016-d337-notes.md.

Decision: (1) The errors are fixed. They were reversals ("somos los únicos
aspirantes" where the Dwemer are merely aspirants; Vivec asking the
Hortator for counsel; the emperor riding under the bull), wrong subjects
and genders (Molag Bal "hermosa", Ayem "acompañado"), false friends
("logísticos" for logicians, "librerías", "garantizada" for granted,
"atestada", "mística" for mythic), misread idioms and words ("unto" as
inside, "word" as world, "star-wise" as wisdom, "of all places" as
everywhere, "a thousand arms" as a hundred), and dropped or invented
clauses. (2) One word for one image across the series: "Rostro de Agua"
for Water Face (it said "Forma de Agua" in five places); "el simulacro"
for the simulacrum (sermons 3 and 5 said "copia" and "la imagen");
"tablilla" for the shingle in sermons 10 and 15; "andahuesos" for the
Bonewalker (entry DEC-0161); "Esquina de Dagon" beside the "Cuatro Esquinas";
"by which I mean" with "me refiero a", never "denoto", "sugiero" or "por
lo que entiendo"; and a sermon that repeats another's English takes its
wording (sermon 34's prayer from sermon 3, sermon 11's opening from 13 and
15). (3) Address follows entry DEC-0158(1) where a line broke it: sermon 15's
Vivec speaks to the Hortator alone, so tú, not vosotros; sermon 8's
"Boethiah-que-eres-tú" (Vivec to Ayem, equals) and Nerevar's vos to Ayem;
sermon 16's Nerevar keeps vos to Vivec throughout; sermon 11's lone tú
joins the vosotros around it. (4) On the way: leísmo ("lo encontró", "Lo
rodearon para atraparlo"), the peninsular "Se enfadó", "dwemer" in lower
case for "Dwemeriano(s)", and the typos the reviews listed.

Rejected: "INTERMITENTE TIENE ESPERANZAS SUFICIENTES" stays, as entry DEC-0336
kept it; "hendirse" for "cleave unto" and "Kagrenac el Canalla" stay;
"compromiso" stays in sermons 13 and 32, where the compromise is one
cosmological pact, not the bargaining entry DEC-0313(10) renders "concesiones";
the coinage "hiperoculares" gave way to a plain wording.

Consequences: 41 records in src/Espanol - Morrowind/28_Book.json, all
keep-listed and all edited by hand with the editor (commits 19cc1ea,
efa76a79, f64cd6ba and d1f0b23b). spell-allow.txt gains seven
real verb forms and "equiparación". The river.legacy term drops its
exception for sermon 25, which now says "río". Sermon 15 has no vosotros left,
so its `variety-keep.txt` row no longer excuses anything; it stays, since only
the owner removes a row, and the variety stale baseline in ratchet.tsv
follows the count. The review, ruling and notes files are tracked with
this entry so the evidence can be checked. Open, for a later reader: the
"lessons of ruling kings" frame is tú to the Hortator in sermons 13 and 15
but vosotros in sermon 11, whose "Pronto seréis el abuelo" has a singular
noun; whether lesson 1 should match lessons 2 and 3 is left as it is.

Status: applied.

## DEC-0338. The other protected records read for meaning: 13 fixes by hand, and the address ruling outside the 36 Lessons (2026-10-16)

Context: entry DEC-0337 read the 36 Lessons sentence by sentence. The other
keep-listed and spell-nofix records had been reviewed in run P01
(entries DEC-0312, DEC-0313, DEC-0314) for register, riddles and the books brief, and the
dialogue lines among them had never had a meaning review. Two Opus
reviewers read them whole, English beside Spanish, for meaning only.
Review A (scratch/20261016-protected-review-a.md) read 15 books and
found 3 errors and 3 unclear items. Review B
(scratch/20261016-protected-review-b.md) read 14 books and 8 dialogue
lines and found 11 errors (8 of meaning, 3 of address), 1 unclear item
and 1 mechanical one. Review B put one question first: does entry
DEC-0158(1) reach a keep-listed record outside the 36 Lessons? The editor
ruled on 2026-10-16, and each item applied was checked again against
the English before it was made.

Decision: (1) Meaning errors are fixed:
- bk_BookDawnAndDusk: "atribuidos ya al Tribunal, ya a sus santos y
  servidores" for "attributed variously". "indistintamente" said every
  saying belonged to all of them alike.
- bk_fivesongsofkingwulfharth: "A casi todos los nórdicos les devoraron
  los años hasta dejarlos en seis." for "eaten down to six years old".
  The Time-Eater's image had been lost.
- bk_HomiliesOfBlessedAlmalexia: "si un kagouti se mete en una charca
  hirviendo" for "steps into". "colarse" adds stealth.
- bk_realbarenziah4: "una lustrosa yegua ruana" for "a shiny roan
  mare". "pinta" is a different coat. The line is outside the
  incantation the keep row protects (entry DEC-0313(1)).
- Dagoth Gares, 108707789268526921 and 14148643117627102: "bids you
  come" is "te pide que vengas", not a proposal, as the dream line
  165644507137825997 already says. "pledge that friendship anew" is
  "con solo que le jurases de nuevo esa amistad", an oath the player
  swears, not an offer accepted. The two lines share the English
  sentences, so they now share the Spanish: 14148643117627102 also
  takes "el honor" and the conditional "te concedería".
- Arethan Mandas, 280595387110124720: "hija mía, ¿por qué no quisiste
  escuchar?" for "my daughter would you not listen?". The father
  reproaches his daughter; the old text asked the player whether they
  had listened to her. "Audaz y estúpida espía": the spy is Delyna.
- The frost atronach, 31338133502524219876: "¿O se os hiela la
  sangre?" for "does thy blood run cold?". "corre fría" is a calque the
  reader does not take as fear. "para mí" goes as a calque too. The
  vos stays (see Rejected).
(2) The prayer in bk_BookDawnAndDusk, "By Breath and Blood protect us
all!", is "protegednos": the faithful address the gods, an inferior to
a god under DEC-0158(1), and the plural fits the three of Almsivi. The
book's maxims to the reader keep tú.
(3) A double space in Dagoth Ur's 28643110711167622166 is removed.

Rejected:
- Review B's A1 (Nerevar and Dumac in bk_vivec_murders), A2
  (Jalemmil and Zarek in BookSkill_Athletics1) and the address half of
  D8 (the frost atronach to the player), all to tú. Entry DEC-0158(1) states
  the convention of the 36 Lessons and governs them. Outside them, a
  keep-listed record's archaic vos is deliberate: its keep row names
  that register, as run P01 kept bk_LegendaryScourge's. One ruling
  settles all three, and review A's bk_LegendaryScourge item with them.
- D7, the Temple guard's "Vuestros Señores" (2823228763200130073). The
  line is voiced and stays frozen with its clip.
- U2, the vosotros of Vivec's closing warning in bk_vivec_no_murder.
  The English "you" does not mark number, and the magistrates are
  present.
- Review A's "la visión élfica" for "the Elder view" in
  bk_manyfacesmissinggod. "Elder" may also read as the old order's
  view, so "la visión antigua" stays.

Consequences: 9 records, all edited by hand: 4 Morrowind books in
src/Espanol - Morrowind/28_Book.json and 5 Morrowind dialogue lines.
All 9 are rows of variety-keep.txt; none of the dialogue lines is
voiced. Every edited span existed once in src/. links.tsv needs no
change, and spell-allow.txt needs no row. bk_BookDawnAndDusk had no
vos left after run P01; "protegednos" makes its keep row live again, so
the variety stale baseline in ratchet.tsv goes from 15 to 14. The
frost atronach's keep row still names its register, since the vos
stays. The two reviews are tracked with this entry so the evidence can
be checked.

Status: applied.

## DEC-0339. The second meaning pass: Nevermind buttons and four more (2026-10-16)

Context: entry DEC-0336's negation screen set aside 1035 pairs where the
Spanish has a negation the English sentence lacks but the English carries
an implicit negative cue (un-, -less, unless, barely, few, only, fail,
lack). A second read-only audit (scratch/20261016-meaning-audit-2.md)
rebuilt the aligned table from the current src/, dropped the keep-listed
and spell-nofix records and the voiced lines, and merged identical pairs:
758 distinct pairs. Ten Opus readers read them under entry DEC-0336's brief
plus an addendum on the cue traps (scratch/20261016-meaning-audit-2/,
brief2.md and results00-09.md). In almost every pair the cue carries the
negation. The audit found 3 error groups covering 13 records, 1 more
error found in passing, no unclear item, and a short list of notes. The
editor ruled on 2026-10-16: apply errors A to D, apply the notes that
are plain errors, leave the calques. Each fix was checked again against
the English before it was made.

Decision: (1) A "Nevermind" button backs out of the choice; it neither
defies nor insults the speaker:
- "No me importa." ("I don't care") becomes "Olvídalo." in the Thieves
  Guild's expiar buttons, beside "Lo pago.", "Los pago." and "Siento lo
  que hice...", and in the forged land deed's button. It read as refusing
  a fine out of contempt and as an apology turned to defiance.
- In the Beden Giladren ransom talk it becomes "No me interesa.", the
  wording the same quest's third "Nevermind" button already uses. "No me
  importa." there said the player did not care about the hostage.
- "No te importa." ("none of your business") becomes "Olvídalo." in
  Orvas Dren's four "Why do you want to be Hortator?" lines and in the
  Legion's question about the player's past.
(2) The scrib and rat seller (Tribunal, 1005153272593428750): "pero como
de pronto me encuentro corto de dinero, me veo obligado a poner en
liquidación mis scribs y ratas entrenadas a la perfección como mascotas."
"unexpectedly", "I'm reduced to" and "superbly" had been dropped, and
"superbly" sets up his joke about the animals' "limited capacities". The
topic id "scribs y ratas entrenadas" (entry DEC-0075(5)) stays verbatim.
(3) vampdreamScript, the elder vampire dream: "seguro de que ahora te
otorgará poderes aún mayores" for "even greater power"; "grandes poderes"
had lost the comparative. "Caminado" is fixed to "Caminando". Only the
MessageBox literal changed, as in precedent RUN-A118.
(4) The notes that are plain errors:
- The DA_Mehrunes journal says "la Navaja" with feminine agreement. The
  weapon is "Navaja de Mehrunes" (term mehrunes-razor.weapon, entry DEC-0156),
  but the journal said "el Navaja" and "está oxidado", and "the Razor"
  alone was still "el Filo", the old name that entry rejected. So:
  "la mítica daga, la Navaja de Mehrunes", "la Navaja yace escondida",
  "encontrar la Navaja y devolvérsela", "está oxidada, desafilada e
  inservible", "me entregó la Navaja restaurada". The audit named one
  of the three entries; the other two carry the same fault in the same
  quest.
- The ebony trade line 317904973207495299: "amenazó con comprar ... si no
  bajábamos los precios". The threat is past, so the condition takes the
  imperfect.
- The Seven Curses gloss: the A2_4_MiloGone journal entry
  253481798128665567, which quotes Gilvas Barelo's reading, says
  "Desesperanza", as his dialogue gloss 26247323472996427214 does. Both
  English lines say "Despair", and the book and the prophecy line name
  the curse "Maldición-de-Desesperanza".

Rejected:
- The audit's calque notes ("Incluso eso no cubre", "casa no llorada")
  and Uncle Sweetshare's lost "little": the editor left them for a later
  pass.
- Mehrunes Dagon's "digno portador del Navaja de Mehrunes" in
  the shrine script. It is a Player->Say string with a clip, so it stays
  frozen with its voice, like entry DEC-0338's D7.
- The "Desesperación" spell names (Blood Despair and its siblings). They
  name a different thing from the curse.

Consequences: 18 records. 17 dialogue records: 16 Morrowind (11 Choice
literals in result scripts, 4 journal entries, 1 topic line) and 1
Tribunal. 1 Script record, vampdreamScript, whose MessageBox literal
alone changed. None is keep-listed or in spell-nofix.txt, none is voiced
or has a generated clip, and no other plugin carries these records. The
Choice literals were replaced with asserted counts per file; every other
span existed once in src/ and was edited by hand. links.tsv needs no
change, and spell-allow.txt needs no row. The audit and the readers'
results are tracked with this entry so the evidence can be checked.

Status: applied.

## DEC-0340. The sample audit of the regular text, and "Azura's Fool" is "Necio de Azura" (2026-10-16)

Context: entries DEC-0336, DEC-0337, DEC-0338, DEC-0339 read for meaning the records the screens flagged
and the protected records. The rest of the text (dialogue lines that are
not keep-listed and not voiced, and books that are not keep-listed) had
had several review passes but no meaning read. A read-only sample audit
(scratch/20261016-sample-audit.md) estimated how many meaning errors are
left there, to decide whether a full reread is worth it.

Method:
- The population came from `just align` on 2026-10-16, with the Spanish,
  type and sound_path read from src/. Dialogue: 26,258 lines of type
  Topic, Greeting, Persuasion or Journal, with no sound_path, not in
  spell-nofix.txt or variety-keep.txt, both sides non-empty. Books: 268
  books of 10 or more English words, not keep-listed.
- Seed 20261016. 400 dialogue lines in proportion to plugin size
  (Morrowind 292, Tribunal 54, Bloodmoon 54). 40 books, 10 from each of
  four bands by English word count.
- Twelve Opus readers read 11,913 English words of dialogue and 33,353 of
  books, sentence by sentence, under one brief (MEANING ERROR, MINOR, OK;
  style and register not counted). The orchestrator checked every error
  raised against the English and its context.
- Recall check: one dialogue chunk and one book chunk had a second,
  independent reader. Neither pair found a meaning error; on MINOR items
  the dialogue readers mostly agreed and the book readers did not
  overlap. So the counts are a lower bound.

Result:
- One meaning error in 400 dialogue lines: 0.25 per 100 lines (Wilson 95%
  CI 0.04-1.4), 0.08 per 1000 English words (95% upper bound 0.47).
  Scaled to the population: about 66 errors (95% range about 10-370), or
  1 per 11,000-13,000 English words read.
- No meaning error in 40 books: at most 0.11 per 1000 words pooled.
  Summed band by band the bound is about 75-97 errors, and most of that
  looseness comes from the short band (10-149 words, 7,230 words in all).
- About 11 MINOR items in the dialogue sample and 6 in the books. The
  entry does not apply them.

Decision: (1) No full reread of the regular text. About 880,000 English
words would have to be read to find roughly 66 errors, against entry
DEC-0337's density of about 300 errors in the 36 Lessons. The regular text
has had several review passes; the Lessons had none for sense. The
short-book band, where most of the book uncertainty sat, was then read
whole: the 122 books of 10-149 English words the sample had not drawn,
and the 128 under 10 words it had left out (scratch/
20261016-short-books-audit.md). No meaning error; 290 of the 396
books not keep-listed have now been read whole for sense. Of its minor
items one is a name drift and is fixed: "Posada A Medio Camino" in the
Pelagiad prisoner log and one Ligereza sanguínea line becomes the cell's
"Taberna A Medio Camino" ("Halfway Tavern").
(2) The one error is fixed. Dagoth Ulen's greeting (DialogueInfo
2113134302501210239) says "Look! It's Azura's Fool! ... Just a pathetic
puppet of prophecy." The Spanish said "¡Es el Engaño de Azura!". An
engaño is a deception, an act; the English names a person, the
Nerevarine taken in by Azura. The topic's own line ("te sorbió el seso
con sus bonitas profecías") says the same. "Engaño de Azura" is the
topic id for the English topic "Azura's Fool", so the topic is renamed
"Necio de Azura" through scripts/rename_topic.py, and the greeting says
"¡Es el Necio de Azura!", which still links it. The rendering came from
the initial commit; no entry chose it.

Rejected:
- "Bufón de Azura". A bufón is a jester, someone who entertains on
  purpose. The English means someone who was taken in.
- A text edit of the greeting alone. The greeting is the only line that
  teaches the topic, so the topic would stop linking.

Consequences: 2 dialogue records in the Morrowind plugin: the Dialogue
record (its split file is renamed to 2036_Necio_de_Azura.json) and the
greeting. The rename also updated the topics.tsv row and the
linkmap/links.tsv row of the greeting. No AddTopic, script or filter
names the topic. The English "Azura's Fool" already has its DELETED stub
(2527_Azura_s_Fool.json), so no new stub was written. "Necio de Azura"
occurs nowhere else in src/, so the new id makes no accidental link. No
record is keep-listed or voiced, and terms/ has no entry for the topic.
`linkmap check` and `learnable` report 0. tables/prose-plan.tsv still
names the old id: it records the batches of an earlier pass and is not
rewritten. The audit is tracked with this entry so the evidence can be
checked.

Status: applied.

## DEC-0341. The voiced lines read for meaning: 12 errors fixed, 1 left with its clip (2026-10-16)

Context: entry DEC-0311 left the voice text out of pass 6, and entry DEC-0340's
sample audit left it out of the regular text. A voiced line shows as text
only as a subtitle, but some lines now have a generated Spanish clip
(voice/provenance.json), and a text fix makes that clip stale. Two
read-only audits measured and then counted the meaning errors there.
- The sample (scratch/20261016-voice-sample-audit.md): the population
  from `just align` on 2026-10-16 is 6,250 voiced lines (DialogueInfo of
  type Voice and script Say lines with a sound path, keep-listed lines
  left out), merged into 3,789 distinct English+Spanish texts, 27,376
  English words. Seed 20261016; 300 texts, with the 213 clip texts
  oversampled (60). Three Opus readers and a recall reader for the clip
  texts found 3 errors (E1-E3), about 0.9 per 100 texts, which projected
  about 33 (range 9-112).
- The full read (scratch/20261016-voice-full-read.md): the other 3,489
  texts, 153 clip and 3,336 no-clip, in 35 chunks of about 100 under the
  same brief. A 36th reader read the 153 clip texts again. Readers raised
  19 errors; the orchestrator checked each against `just ctx` or the
  script and its English, and 10 held. So the voiced text has 13 known
  meaning errors, 0.34 per 100 texts, a count and not an estimate. Each
  no-clip text had one reader, so a few may still hide there. The 153
  clip texts had two readers, and neither found a new error.
- Of the 13, 12 have no Spanish clip on their sound path, so a fix makes
  nothing stale. One, E1, has a clip. The editor ruled on 2026-10-16:
  apply the 12, two of the minor groups, and the CavernIncarnateDoor
  question the full read left to the owner; hold E1. Each item was
  checked again against the English before it was made, and
  voice/provenance.json has no key on these sound paths and no clip text
  that quotes an old span.

Decision: (1) The 12 errors, as the full read proposed:
- E2, the Nord greeting 15335240891496512603: "You're on your honor" is
  a warning that trusts the player, not a courtesy. "El honor es tuyo"
  becomes "Confío en tu honor"; the topic "suerte" stays.
- E3, Azura's ending speech (TribEnd): "a power no mortal was meant to
  possess" is "ningún mortal estaba destinado a poseer". "puede poseer"
  denied what the three gods had done.
- Molag Bal's speech (DaedraMolagBal): "He was spawned a creature of
  terror!" is "¡Fue engendrado para ser una criatura del terror!". The
  Spanish had Menta Na make a creature.
- Sheogorath's speech (DaedraSheogorath): "Usa el Tenedor sabiamente,
  mortal. Pocos lo han empuñado" and "Usa el Tenedor para". "la Horca"
  named a pitchfork, the name entry DEC-0156 rejected for the Fork of
  Horripilation.
- The Nord Flee bark 6323218861113626602: "You fight unfair" accuses the
  player; "Esto no está igualado" admitted being outmatched. It becomes
  "Peleas sucio", as the female twin already says.
- The Khajiit female greeting 80341682443658297 "Khajiita no es una
  sanadora", the Argonian female greeting 1236628697264093373 "Llamada
  por otro", and the Thirsk Imperial female idles 28101294053248424393
  and 22291988676145012 "Más vale parecer ocupada": the speaker speaks of
  herself. The male copies of the first two share the text and stay.
- The play's Anara (playScript): "More than a fortnight ago" is "Hace
  más de dos semanas", not "cuatro noches".
- The Mournhold Imperial greeting 30238241231299129790: "good for
  business" is trade, "bueno para los negocios", as its twin says.
  "asuntos" is Tribunal's topic id for "business", but a voiced greeting
  shows only as a subtitle, so the line taught no topic.
- The wolf door (WolfDoorScript): "A booming voice calls out" is "Una voz
  atronadora resuena". "en auge" is booming as in trade.
- Hircine's welcome (hircine1Script): "You have proven yourself a worthy
  hunter" is "Has demostrado ser un cazador digno"; "de valía en la casa"
  had "casa" for "caza" and lost the hunter.
(2) Two minor groups. Sheogorath's three Say lines say "el Tenedor": the
Tenedor is masculine. The High Elf female greetings "To what do I owe
the pleasure, X?" say "¿A qué debo el placer, X?", as the male twins do.
The full read counted 8; there are 9 (vo\h\f\Hlo_HF119 to HF127), and
every one says "pleasure" in the English. The Wood Elf copies with the
same Spanish say "honor" in the English and stay.
(3) CavernIncarnateDoor: both Say branches say "En las horas de la
aurora, bajo la Estrella de Azura, la puerta se abre." The English says
"dawn" in the 6-8 AM and the 6-8 PM branch, and both play one recording,
vo\misc\A2-6_cave_open.mp3. The evening branch said "crepúsculo". It was
true to the hour but not to the recording, and provenance is keyed by
sound path, so one Spanish clip for that path could match only one
branch. Only the Say literal changed.

Rejected:
- E1 now. The Nord bounty greeting 295937765471428980 narrows "hang the
  lot of you" to the player ("Deberían colgarte"); its twin
  64262202887432566 already says "Deberían colgarlos a todos ustedes".
  The line has a current clip, n/m/Hlo_NM019.mp3, and the fix would make
  it stale. It waits for the owner's call on regenerating voice.
- The full read's recommendation for CavernIncarnateDoor, one wording
  for both hours ("En la hora del alba o del ocaso"). It is not what the
  English or the recording says.
- The other minor items of both audits. They are listed in the audits
  for a later sweep.

Consequences: 23 records. 16 dialogue records: 12 Morrowind (11 Hello, 1
Flee), 1 Tribunal Hello, 2 Bloodmoon Idle. 7 Script records, whose Say
literals alone changed: DaedraMolagBal, DaedraSheogorath and
CavernIncarnateDoor (Morrowind), TribEnd and playScript (Tribunal),
WolfDoorScript and hircine1Script (Bloodmoon). None is keep-listed or in
spell-nofix.txt, and no other plugin carries these records. Each edit
was anchored on its record id and asserted one hit, since several spans
are shared with correct male or Wood Elf copies. `just voice-stale`
lists the same 6 clips as before. links.tsv needs no change. The same
fault in unvoiced lines followed in a second commit: the DA_Sheogorath
journal's five "la Tenedor de la horripilación" (with "me lo puedo
quedar"), its "llevarle la Horca", and the topic line "Tienes la Horca.
¡La Horca es tuya!" now say "el Tenedor". The audits are tracked with this entry so the evidence can be
checked.

Status: applied.

## DEC-0342. The audits' clear-cut minor items (2026-10-16)

Context: entries DEC-0336, DEC-0337, DEC-0338, DEC-0339, DEC-0340, DEC-0341 applied the meaning errors of the 2026-10-16
audits and left their MINOR items, notes and side findings for a later
sweep (entry DEC-0341, Rejected). One table now collects them all
(scratch/20261016-minor-sweep.md): the two meaning audits and their
readers' notes, the sample, short-book and voice audits, the protected
and 36 Lessons reviews, the name drift side findings and the entry DEC-0337
notes. 174 rows; 14 were already fixed by a later commit.

Decision: (1) Only the clear-cut items are applied: grammar slips
(agreement, tense, mood, leísmo under entry DEC-0047), missing or wrong
accents and inverted marks, typos, stray or missing punctuation, doubled
spaces, casing against entries DEC-0030 and DEC-0156 and tables/proper-nouns.tsv, a
word whose sense is plainly wrong for the English ("Ya puedo decir que"
for "I can already tell", "Bien por mí" for "It's fine with me"), and a
calque that does not read as Spanish ("Al sol y caliente", "ha crecido
descuidado", "Incluso eso no cubre"). Where a twin already had the right
wording, the fix copies it. 61 rows, 95 records. Each was checked again
against the English first.
(2) Some of the applied fixes:
- The blessings take the subjunctive: "Que los dioses te concedan
  justicia", "Que los Nueve te concedan sabiduría".
- "Club de las Naciones Élficas" (a DECIDED phrase) in 9 records, "Copa
  Amarga" (entry DEC-0156) in 6, and "Boyantes Armiger" in sermon 24.
- "¡Lord, Madre y Mago!", the ALMSIVI triad that tables/proper-nouns.tsv
  protects as deity epithets. The oath's spelling, which two books
  already use, becomes a fourth row there.
- "Palabras de la madre de clan Ahnissi": Ahnissi is the clan mother,
  not the clan.
- MV_SlaveMule says "no era la esclava" for Rabinna.
- The High Elf female slave's "¿Necesitas una sirvienta?", by entry
  DEC-0341's rule for a speaker describing herself.
- In the Daedra speeches, "Mátalo", "Lo encontrarás", "Búscalo", "él
  era" and "cuál".
- Anara says "ofrecerte", as she says tú to the serjo everywhere else.
- Mehrunes Dagon's shrine (DaedraMehrunes) says "un digno portador de la
  Navaja de Mehrunes". Entry DEC-0339 kept "del Navaja" frozen on the belief
  that the line had a clip, but voice/provenance.json has no key on its
  sound path, Vo\Misc\DA_MehrunesChoice1.wav. Entry DEC-0341's rule therefore
  applies, and the editor made the fix in a follow-up commit.
(3) Dropped: style preferences and defensible nuance losses; anything a
topic id holds ("lobos de la nieve", "mercancías comerciales queridas");
lines with a generated clip ("Ahora muere", "Mi señoría", "valer la
molestia"); sound effects; term questions ("magos de
batalla", "Velothianos", "casa no llorada"); and the usted of the Legion
greetings, a pass-7 flavour call.

Rejected:
- "Club del Shalk Negro" in prose. No proper-nouns row covers it. Prose
  may name a place in lower case (entry DEC-0236(4)), and the name drift
  audit's U13 advised no prose edit.
- "¿Adónde vas?" for "¿Dónde vas?". "dónde" with a verb of motion is
  accepted usage.

Consequences: 95 records. 81 dialogue records: 65 Morrowind, 8
Tribunal, 8 Bloodmoon. 63 of them are voiced lines with no generated
clip, and 1 is a Choice literal in a result script. 9 Script records
changed only in Say and Choice literals: VampireMolag, DagothUrCreature2,
DaedraMalacath, DaedraMehrunes, DaedraMolagBal, DaedraBoethiah,
DaedraSheogorath, playScript and WolfDoorScript. 5 books:
bk_guide_to_vivec and bk_wordsclanmother, and sermons 14, 24 and 31,
which are keep-listed and were edited by hand. Each edit was anchored on
its record id with an asserted count. Every record id exists in one
plugin only. `just voice-stale` lists the same 6 clips. links.tsv needs
no change, spell-allow.txt needs no row, and the variety stale baseline
in ratchet.tsv stays at 14. tables/proper-nouns.tsv gains the row "Lord,
Madre y Mago". playScript's Choice "¿Cómo te llamas" also gains its
closing "?", which no audit listed.

Status: applied.

## DEC-0343. "Lord" keeps its capital before a name in names too (2026-10-16)

Context: entry DEC-0156 rejected "Cenizas de Lord Brinne" because the corpus
lowercased "lord" before a name in item and book names. Entries DEC-0046, DEC-0317
and DEC-0319 since settled that prose writes the title "Lord X", and the
Jornibret poem's own body says "Lord Jornibret" under the book name
"Último baile de lord Jornibret". Entry DEC-0319(3) left the split between
names and prose to the owner. Owner, 2026-10-16: capitalize.

Decision: (1) A "Lord X" title before a name is "Lord X" in record names
as in prose, so one person's title reads one way: "Cenizas de Lord
Brinne", "Llave del cofre de Lord Brinne", the urn 'Urna grabada "Lord Brinne"',
"Perg. venganza de Lord Mhas", and "Último baile de Lord Jornibret" (name
and the heading in the book's body). (2) This reverses entry DEC-0156's
rejection of the capital and settles DEC-0319(3). (3) Untouched: "lord" as a
common noun or a house rank ("el lord Telvanni de mayor rango", entry
DEC-0319's Rejected) and the address "mi lord Molag Bal".

Rejected: leaving the split. A player reads "lord Brinne" on the urn and
"Lord Brinne" in the same quest's prose and sees two spellings of one
title.

Consequences: 5 records: 2 MiscItem, 1 Container, 2 Book
(bookskill_light armor3, sc_lordmhasvengeance), none keep-listed. The
term scroll-of-lord-mhas-vengeance.book follows, and its rationale no
longer cites entry DEC-0030 for the lower case. No topic id, cell name or
script literal holds these names.

Status: applied.

## DEC-0346. The pre-release evaluation and its fixes (2026-10-19)

Context: before the first release (0.0.1) the owner asked for one more
read of the translation. Entry DEC-0340 had estimated the regular text's
meaning-error rate from a sample and ruled out a full reread. This pass
read in full what every player sees, plus a fresh sample comparable to
340, and counted four kinds of issue: meaning, naturalness, consistency,
and typos and grammar (scratch/20261019-eval/brief.md).

Method: (1) Set A, the player path, read in full: the opening, the Ini
strings, GameSettings, the OMWEngine l10n context, the race, class,
birthsign, skill, attribute and magic effect descriptions, the common
item and spell names, the greetings and the topics every NPC answers
where Seyda Neen or Balmora can reach them, all Persuasion lines, the
main quest of act A1, and the main-quest journals of all three games:
4,681 items, 99,025 English words. The full player path is about 214,000
words; the owner chose this trim (scratch/20261019-eval/manifest.md).
(2) Set B, a sample by 340's method with seed 20261019: 400 dialogue
lines and 40 books, 50,184 words, excluding set A. (3) Nineteen Opus
readers, one of them an independent second reader of a sample chunk.
(4) One verifier checked all 171 findings against the English, the
decisions, terms/ and the engine source (references/openmw f4bec41):
115 clear, 7 needing a topic or link change, 12 calls for the owner, 37
rejected (scratch/20261019-eval/verified.md).

Result: (1) Set B dialogue: 0 meaning errors in 400 lines (Wilson 95%
upper bound 0.95 per 100 lines); pooled with 340, 1 in 800 lines. All
upheld findings: 1.5 per 100 lines. (2) Set B books: 0 meaning errors in
38,918 words; pooled with 340, 0 in 72,271 words. (3) Set A: 105 upheld
findings, 1.06 per 1000 words, 5 of them meaning errors, densest in the
GameSettings and the descriptions. (4) The two readers of one chunk
shared about half their findings, so every count is a lower bound.

Decision: (1) The clear findings are applied, expanded to every twin
and plugin copy: 265 entries on 270 records (707c00c9, 8079b44b). (2)
Four topics are renamed through scripts/rename_topic.py: "altos cargos"
-> "lugares altos" (Ajira sells levitation, "a way to get to those high
places"), "Informar a Caius Cosades" -> "Presentarse ante Caius Cosades"
(the quest title), "amistad del Lord" -> "amistad del señor", and "esta
materia" -> "este asunto" (61b7d182, 0b5abc2c, 019779b4, 5a664dcc). (3)
Two build bugs are fixed (1c672742). sMagicFabricantID was "Fabricant"
since the upstream import; the expansions set "Fabricant_summon", and
apps/openmw/mwmechanics/summoning.cpp looks the value up as a creature
id, so Summon Fabricant (Barilzar's Mazed Band) spawned nothing. It is
"Fabricant_summon" again, kept in the Morrowind plugin by DEC-0204(1).
sLevelUpMenu1 is "Has subido al nivel": apps/openmw/mwgui/levelupdialog.cpp
appends a space and the level. (4) The owner's calls (scratch/20261019-eval/owner-calls.md)
are applied in a later commit and recorded in the next entry. (5)
Entry DEC-0340's book population was wrong: it looked books up by exact-case
id while tmp/aligned.tsv stores Book ids in lower case, so every book
with a capital in its id fell out. The population is 564 books with
text (429 of 10 or more words, 261,604 words), not 396 (268, 138,177).
340's "290 of the 396 books read whole" is 290 of 564. Its bound of 0
meaning errors in the sampled books stands on the larger frame
(scratch/20261019-eval/bookpop.py reproduces both counts).

Rejected: (1) A full reread of the player path (about 32 readers): the
journals carry the main quest at a fraction of the words. (2) Applying
the verifier's six SummonWolf and SummonBear visual entries: their
direction was reversed. Bloodmoon.esm leaves those visuals blank and the
Bloodmoon plugin sets them; the plugin's other non-text changes are the
next entry's subject. (3) Changing "Hacha. batalla" in four weapon names
and "sabiduría tamriélica" in bk_Artifacts_Tamriel: entry DEC-0156 and the
term tamrielic-lore.book settle both.

Consequences: no touched record is voiced or keep-listed. linkmap check
reports 0 problems and learnable 2032 ok, unchanged. The four "amigos
en altos cargos" rumor lines keep their text; their rows are now
en-accident "high places". Six Helseth lines that the "este asunto"
rename would have linked by accident say "al respecto". RUN-A209.
The brief, manifest, verified report and owner answers are tracked
beside this entry.

Status: applied.

## DEC-0347. The owner's calls on the pre-release evaluation (2026-10-19)

Context: the verifier of entry DEC-0346 left twelve findings for the owner.
Nine questions came out of them (scratch/20261019-eval/owner-calls.md);
each answer followed the recommendation.

Decision: (1) A bare or possessive "Lord" for Dagoth Ur is "señor" in
lower case: "Sirve a tu señor, Dagoth Ur", the way the Temple says
"nuestra señora Almalexia". 21 lines change. "Lord Dagoth" before a
name keeps its capital (343). Rejected: "tu lord". (2) "Durmiente" is
lower case mid-sentence, as a member noun of the Sixth House (46) and
as the quest titles already wrote it: 47 records. Rejected: a
capitalized proper noun. (3) A %Faction line with no faction filter
reads "la facción %Faction": the variable expands to masculine and
feminine names, so no bare article fits every speaker. Filtered copies
keep "del/de la %Faction". Rejected: "de tu facción, %Faction". (4)
"Moverme con ocultación" is "moverme a escondidas" in four thief lines;
the two "pequeño consejo" lines keep "ocultación", where the English
links the topic "sneak". (5) Forced labor is "trabajo forzado" in 55
records, as DEC-0163(2) chose; "labores forzadas" had drifted back in.
Rejected: "trabajos forzados", which links "trabajos". (6) The frost
giant is "gigante de hielo" in every record, matching the other Frost
records ("Atronach de hielo"). "Escarcha" stays in the names that hold
it. Rejected: "gigante de escarcha". (7) Prophecy-verse titles in the
journals keep their capitals ("El Extraño", "Las Siete Maldiciones"),
per DEC-0264(2). Rejected: sentence case. (8) DEC-0314(3) is amended: an English
slip that misdirects the player in a way the game itself contradicts
is corrected. The one case is the Balmora line that put the Commercial
District east of the river; bk_guide_to_balmora puts it west. (9) The
plugins' non-text drift from the masters is reviewed and fixed before
0.0.1, the partial DELETED stubs are repaired, and the esm-reverts
check is extended to catch both. That work gets its own entry.

Consequences: 05991ea4, e79676a6, 6a348153, 034b1390, d180f010; RUN-A210.
No touched record is voiced or keep-listed. "Trabajo forzado"
links the topic "trabajo", which only nine named NPCs answer; the 46
lines are declared as accident rows in linkmap/links.tsv, as 206
allows. linkmap check reports 0 problems and learnable 2032 ok. Left
for later: "el Lord Despertado", the capitalized topic ids
"Durmientes" and "ataques de Durmientes", "Soñadores", and whether the
book names of the prophecy verses follow (7).

Status: applied, except (9).

## DEC-0348. The project's scope: vanilla GOTY on its own terms (2026-10-19)

Context: the drift review of DEC-0347(9) found that the plugins carry more
than a translation. The upstream import (58e569ca) brought third-party
bug fixes, one script named `PfP_umbraScript` (Patch for Purists), and
gates on a foreign mod's variable (`LtM_MaduraQuest`), all present in
the upstream plugin itself. The owner was asked what the project is
for.

Decision: (1) The target is vanilla Morrowind GOTY (Morrowind,
Tribunal, Bloodmoon) as GOG ships it, translated end to end on the
project's own terms. (2) The upstream community translation (Josseh,
Eiduk, Clan DLAN) was a bootstrap. The project replaces it completely
and keeps nothing of it alive. Upstream wording that passed the
project's review counts as the project's own. (3) The plugins carry
only the translation. Every non-text value equals the GOG masters,
except what translating requires: renamed topics and cells with their
DELETED stubs, speaker-sex splits, and journal flags. Anything else
that differs from the masters is restored, third-party fixes included.
This extends DEC-0200(1) to records one master alone defines. (4) Only once
vanilla is done might the scope grow to popular mods, each as its own
1:1 plugin in this repository, translating that mod and nothing else.
(5) `original/` and `just unpack` are retired; `src/` is the only
source. (6) The upstream art in `data/` (book maps, menu textures,
journal buttons) stays in the private 0.0.1, credited, and is replaced
after it. (7) What was never reviewed gets a targeted pass: the Voice
lines, the Topic and Greeting lines outside every unit, and the
GameSettings and descriptions. Voiced lines with clips are listed, not
changed (341).

Rejected: (1) Keeping the third-party fixes with a keep row each. It is
a defensible product choice, but it makes the translation a partial
Patch for Purists that nobody can audit without that patch's own notes.
A player who wants the fixes installs the patch. (2) A full reread of
the upstream text: the measurement found 4.5% of it by English words
still byte-identical to upstream, prose 0.4 to 1.9%, the rest names
that passes 3 and 7 decided and the unreviewed text of (7)
(scratch/20261019-upstream/report.md).

Consequences: the drift work of DEC-0347(9) restores the third-party fixes
and drops the foreign gates. ROADMAP Deferred gains the art item.

Status: (1)-(4) in force; (5)-(7) to do.

## DEC-0349. Every DELETED stub deletes every vanilla reference, matched by RefNum (2026-10-19)

Context: entry DEC-0203 made each DELETED interior carry the vanilla reference
list. The drift review of DEC-0347(9) recounted by RefNum and found 43 stubs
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
`just cell-stubs` is the gate (TOOL-0354).

Rejected: matching on refr_index alone (collides across masters);
deleting expansion references from the Morrowind plugin (it cannot name
a master it does not list).

Consequences: 5674 deleted references appended to 43 stubs, 4 new
stubs, 3 clone re-declarations; 0 stubs short of vanilla. Extends DEC-0203.

## DEC-0350. Two Bethesda journal slips stay fixed: 'compasión' and 'falso encarnado' (2026-10-19)

Context: DEC-0348(3) restores every non-text value to the masters. Two
DialogueInfo scripts in the upstream import differ from Morrowind.esm
because the master writes a journal index that does not exist. OpenMW
throws "unknown journal index" for such a write
(apps/openmw/mwdialogue/journalentry.cpp#idFromIndex), so the entry is
never written and the rest of the script does not run.
- 'compasión' 613064632292223605 (Tuls Valen, "compassion"). The master
  writes `Journal TT_Compassion 110`. TT_Compassion has 10, 50, 100 and
  200. Ours writes 100, "Tuls Valen thanked me for curing Bulfim
  gra-Shugharz". The same script grants the Temple reputation, which a
  throw skips.
- 'falso encarnado' 98417052332465 (Elvil Vidron, "false incarnate",
  Choice 3 "Show him the Moon-and-Star ring"). The master writes
  `Journal TT_Compassion 55`, which does not exist. Ours writes
  `Journal TT_FalseIncarnate 55`, which exists in Morrowind.esm
  (208813206730401638, "I showed Elvil Vidron the Moon-and-Star ring. He
  recognized me as the true incarnate."). That is the event this line
  closes. Phase 1 said that neither index exists. It looked only at the
  last master, which re-saves TT_FalseIncarnate with 0, 10 and 100 only;
  Morrowind.esm's 50, 55 and 60 stay live under it.

Decision: both scripts keep the existing index, as an exception to
DEC-0348(3) for a journal write that the masters make to a missing index.
Each has a row in `esm-drift-keep.tsv` that cites this entry.

Rejected: restoring the master's value. The journal entry would never be
written, and on 'compasión' the reputation and disposition would be
lost too.

Consequences: 2 keep rows. The owner confirmed both (2026-10-19).

## DEC-0351. The non-text drift is restored to the masters (2026-10-19)

Context: DEC-0347(9) asked for the plugins' non-text drift to be reviewed and
fixed before 0.0.1, and DEC-0348(3) set the rule: every non-text value equals
the GOG masters, except renamed topics and cells with their stubs,
speaker-sex splits and journal flags. The phase 1 analysis is
scratch/20261019-eval/drift/plan.md. Nearly all of the drift came from
the upstream import (58e569ca). Some of it broke play, and some of it was
third-party fixes (owner call F1) or another mod's quest gates (F2).

Decision: (1) This extends DEC-0200(1) to records that one master alone
defines. Every record, cell, path grid, DialogueInfo field, info order
and script outside the exceptions takes the last master's value. Text
and literals are kept. (2) F1 and F2 are restored and removed, as 348
Rejected(1) settles. (3) A Spanish clone of a renamed interior is
compared as the union of every plugin's record of its name. A plugin
that masters an expansion re-declares the clone with the references that
expansion adds there. (4) Info order is fixed on the live record whose
prev_id contradicts the English order, not wholesale
(components/esm3/infoorder.hpp#InfoOrder::insertInfo). (5) Kept outside
the rule, with their own entry (350): 'compasión' and 'falso encarnado'
(journal slips; the owner confirmed both). The ten journal flags of
202/208, and the ids of infos the upstream re-created in renamed
topics, are DEC-0348(3) exceptions (the owner confirmed both). (6) A
Tribunal.esm info that Bloodmoon.esm re-saves carries one id in both
plugins: the Bloodmoon plugin's copy takes the Tribunal plugin's id and
overrides it, as Bloodmoon.esm does. Neither expansion masters the
other, so each plugin keeps its copy for an install without the other.
'Botas del apóstol' was the one case.

Rejected: keep rows for the third-party fixes (348 Rejected(1));
resetting prev_id and next_id from the masters (it detaches the Female
copies and points re-created infos at ids their topic lacks).

Consequences: RUN-A211, RUN-A212, RUN-A213, RUN-A214, RUN-A215, RUN-A216, RUN-A217, RUN-A218, RUN-A219. 7 A1_6 infos; 5674 stub references and
4 new stubs; 271 record fields and 1 record; 462 cell changes; 127 infos;
107 prev_id values; 4 F2 infos; 10 scripts; 2 'Botas del apóstol' ids
(RUN-A222). linkmap drops three `link Elone` rows and the 7 rows of
the retired id 484428438144599013. 'Tumbas de Skaalara' is removed by
352. The extended esm-reverts check reports 0.

## DEC-0352. 'Tumbas de Skaalara' is removed; DEC-0185(3) is amended (2026-10-19)

Context: DEC-0185(3) kept `Tumbas de Skaalara`. It is a topic the upstream
import added, with one Korst Wind-Eye info (1287921638283156835, "Están
ubicadas al este y un poco al sur del poblado skaal.") and no English
counterpart. DEC-0348(3) says the plugins carry only the translation. The
topic fits none of that entry's exceptions: it is not a renamed topic,
not a speaker-sex split and not a journal flag.

Decision: the topic and its info are removed, for parity with vanilla.
The directions stay where vanilla gives them, in journal BM_Ceremony1
index 20 ("al este y un poco al sur del poblado skaal"). Other text that
mentions the place is unchanged. This amends DEC-0185(3); 185's other points
stand.

Rejected: keeping it with a keep row in `esm-drift-keep.tsv` (DEC-0348(3)).

Consequences: the dialogue file is deleted. The `topics.tsv` row, the
`coverage-keep.tsv` row and the one `links.tsv` accident row (Skaal) go
with it. No AddTopic or test named the topic.

## DEC-0353. Prophecy verse titles: sentence case, in quotes (2026-10-19)

Context: DEC-0347(7) kept the capitals of the prophecy-verse titles in the
journals ("El Extraño", "Las Siete Maldiciones"), per DEC-0264(2). The owner
revisited that call: a verse title is a title and follows the sentence
case of book titles, like the Book names already did ("El extraño", "Las
siete maldiciones", "La profecía perdida").

Decision: (1) The three verse titles are written in sentence case,
inside quotes, everywhere, journals included: "El extraño", "Las siete
maldiciones", "La profecía perdida". "Las siete maldiciones del Sharmat"
(EN "The Seven Curses of the Sharmat", the same prophecy as one speaker
remembers it) follows them. (2) "las Siete Visiones" keeps its capitals
as the prophecy's name (DEC-0264(2)). (3) A book heading that is the verse
itself stays unquoted. (4) The descriptive "siete maldiciones" of the
verses and lines ("las siete maldiciones de Dagoth Ur") stays lower case
and unquoted. This amends DEC-0347(7).

Rejected: the capitalized form (DEC-0347(7) as first answered).

Consequences: 14 records. 9 dialogue lines and journal entries change
case (2619330914230387314 also gains its quotes); 4 lines put an
unquoted title in quotes ('Herramientas de Kagrenac'
568820157669732248, 'profecías Nerevarine' 308574348295993367, 'pasar la
prueba' 309174525291904929, 'Primera prueba' 1449919062308162706), as
does "Las siete maldiciones" in Sharn's notes (bk_a1_4_sharnsnotes).
None is voiced. The `Siete Maldiciones` row leaves
tables/proper-nouns.tsv. Left for the orchestrator: the topic ids "La
Profecía Perdida", "Las Siete Maldiciones" and "el Extraño" keep their
capitals. Changing them is a case-only rename, which `rename_topic.py`
does not handle safely (347 Consequences, "Durmientes").

## DEC-0356. Cited work titles: sentence case, straight double quotes; laws and labels excepted (2026-10-19)

Context: DEC-0157(6) put Book names in sentence case. 353 put the three
prophecy-verse titles in sentence case and in quotes. Dialogue and books
still cited other works in three ways: bare ("un ejemplar de A
contrapelo", "MI copia de Legiones de muertos"), quoted in title case
("Metafísica Divina"), and quoted in sentence case. A bare
sentence-case title reads as prose. The audit
(scratch/20261019-titles/report.md, findings.tsv) reviewed every
citation and found 95 lines to fix. It left eleven questions and the
title-case topic ids for the owner. The owner answered on 2026-10-19.

Decision: (1) A cited work title is sentence case inside straight
double quotes. That covers a book, poem, song, sermon or prophecy
verse. Proper names inside it keep their capitals ("Libro de alcoba de
Boethiah", "Cuatro Esquinas de la Casa de los Problemas"). A Spanish
article that the sentence needs stays outside the quotes (`las
"Crónicas de Nchuleft"`). Only the straight `"` is used: curly quotes
and « are not separators in keywordsearch.cpp and break topic links.
(2) A name of a thing in the world keeps its capitals even when it
names a text ("las Siete Visiones", DEC-0264(2)). (3) Exception (a):
official documents, laws and charters keep the capitals of their
significant words and take no quotes ("Ley de Gremios", "Estatutos del
Gremio de Magos"). The charters' two quoted "Ley de Gremios" lose their
quotes. (4) Exception (b): labels never take quotes. A label is a
Book's own name field, a quest name or a title line inside a book.
"Gremio de Magos: Robar el Chimarvamidium" stays as it is.
(5) The owner's answers:
- Kagrenac: `el "Libro de planos de Kagrenac" y los "Diarios de
  Kagrenac"`. The plural stays for the topic link.
- Hospitality Papers in prose are a permit, not a work: "papeles de
  hospitalidad", lower case.
- 'Casa Redoran: Informe de Shishi' is kept.
- Trebonius (25870222012130220462): 'Este libro, "El huevo del tiempo",'.
- The Red Book is "Libro rojo de la Gran Casa Redoran" (short form
  "Libro rojo"), quoted, in sentence case.
- "Enciclopedia tamriélica" is quoted every time.
- Foreign-language titles are quoted ("Mnoriad Pley Bar", "Meh
  Ayleidion", "Dansir Gol", "Dirith Yalmillhiad").
- The Gnisis pass and ledger names keep their descriptive form as they
  are: "Pase: mina de huevos de Gnisis", "Cuentas de la mina de Gnisis"
  (owner, after the hold: the ledger cannot carry the cell name "Gnisis,
  Mina de Huevos" inside 31 characters).
(6) Names beside the rule:
- "la batalla de la Montaña Roja": "batalla" is a generic noun, lower
  case except at the start of a sentence or a name.
- "las Herramientas de Kagrenac" are named artifacts, capitalized
  everywhere.
- Both get a phrase row in tables/proper-nouns.tsv.
- "La Reina Loba" in the nine Wolf Queen Book names and title lines,
  for Potema's byname.
- J'Zhirr takes the Npc record's spelling everywhere it is text, per
  DEC-0304(4): the Book "Nota de J'Zhirr", the key "Llave de J'Zhirr" and three
  dialogue lines (19521152372291710481, 274292533383316844,
  29246122175967962). Record ids, owners, speakers and filters keep the
  id "J'zhirr". The proper-nouns row "J'zhirr" is removed.
- 'Diez-Lenguas' Weerhat keeps its single quotes, as DEC-0333
  has it. The quotes are part of the Npc's name, which is a label, not a
  quotation, so GUIDELINES "Text" does not apply. The brief's item to put
  1910120722584628677 and 244499154941416119 in double quotes was wrong.
  2b6b30a1 applied it, and RUN-A230 reverted it. 333 stands.
(7) Topic ids that are titles take sentence case through
`rename_topic.py`, per DEC-0185(1): each word takes the case of its English
counterpart, and a capital inside the English id is lowered, as
"Divine Intervention scrolls" became "pergaminos de intervención
divina". "Durmientes" (English "Sleepers") keeps its capital: it is one
word, so it is the id's first word, and the English starts with a
capital. "ataques de Durmientes" (English "Sleeper attacks") becomes
"ataques de durmientes": the member noun is lower case inside the id,
per DEC-0347(2). This entry amends
DEC-0353 only by generalizing it from the verse titles to every cited title.

Rejected:
- Capitals in quoted titles (title case), which follow the English.
- Leaving titles bare. Once quoted, no title read better with capitals.
- Quotes in quest names, which would put nested quotes in the journal
  heading.
- Lower case for Kagrenac's books as private notebooks: the term
  kagrenac-s-planbook.book pins the name.
- The Book form "Informe sobre Shishi" for the quest name, which would
  split it from the topic.
- "Tamrielica" as a fixed Latin-style title.
- Bare foreign titles, read as names of classics.
- Capitals for the battle, which is a generic noun.
- Lower case for Kagrenac's Tools, which are named artifacts.

Consequences: seven commits.
- 2b6b30a1 (RUN-A224): quotes and case in 120 records. These are 84
  audit fixes, 21 Kagrenac lines, 5 hospitality lines, the Trebonius
  line, 6 books (Alteration2, Block3, Marksman2, both charters, Sharn's
  notes), 2 'Diez-Lenguas' lines (reverted in RUN-A230) and
  BookSkill_Acrobatics2 by hand (spell-nofix).
- 7aff1c46 (RUN-A225): 39 records. The battle is lower case in 18, the
  Tools are capitalized in 12, plus the 9 Wolf Queen Books and
  J'Zhirr. bk_vivec_no_murder and bk_vivecs_plan were edited by hand
  (variety-keep). Two proper-nouns rows were added.
- 51405f38 (RUN-A226): case-only renames in `rename_topic.py` (TOOL-0357).
- 8467255a (RUN-A227): 12 topic ids renamed: La lengua común, El progreso
  de la verdad, Metafísica divina, Huevo del tiempo, Secretos de cocina
  Redoran, Thirsk, una historia, Antecedentes de la ley dwemer,
  Jardines colgantes, La profecía perdida, Las siete maldiciones, el
  extraño, ataques de durmientes. 6 AddTopic calls followed, plus 12
  topics.tsv rows and 76 links.tsv rows.
- The follow-up (RUN-A228) clears GIT_* in the new git test, so that it
  cannot write the outer index from inside the pre-commit hook.
- 78478f19 (RUN-A229): J'Zhirr in the key and 3 dialogue lines; the
  proper-nouns row "J'zhirr" is removed.
- 1f7848f5 (RUN-A230): the two 'Diez-Lenguas' journals go back to 333's single-quoted
  Npc name.

None of the changed lines is voiced. The checks pass, linkmap check
reports 0 problems, and learnable is 2032 ok.

Left open:
- Periodicals other than the Red Book, and scripture, have no case yet.

## DEC-0359. The targeted review of the never-reviewed text: three sets applied (2026-10-20)

Context: DEC-0348(7) asked for a review of the text that no earlier
pass had read and that was still byte-identical to the upstream
translation. Three sets were built (scratch/20261019-review/plan.md),
written by Opus and verified by Opus through
`.claude/workflows/translate-batches.js` under
scratch/20261019-review/brief.md. Lines with a Spanish clip were held out
(341). The brief told the writer that a line returned unchanged with a
"keeps" note counts as done, so correct barks were not rewritten for
show.

Decision: (1) The three sets are applied:

| set | items | changed | corrected | disputed | change rate |
|---|--:|--:|--:|--:|--:|
| outside (Topic and Greeting lines) | 78 | 33 | 1 | 0 | 42% |
| gmst (GameSettings and descriptions) | 524 | 137 | 7 | 4 | 26% |
| voice (Voice lines) | 2,857 | 783 | 34 | 6 | 27% |

The verifiers corrected about 1.2% of items. Their corrections were
calques the writer had kept in a sentence it rewrote ("Has sido
expulsado", "Cualquier atributo derivado es recalculado"), "pulsa" for
the input verb (DEC-0135(4)), a lost subject ("Ella se ve como si..."),
missing opening marks, a filter-gender slip and twin alignment.

(2) The owner settled the disputes:
- sMouse keeps "Ratón" (361; term mouse.ui).
- The Restore descriptions take the active "Si un ataque mágico ha
  reducido ..."; the family is swept, RestoreAttribute and
  RestoreMagicka included.
- 31363293692332619486 "¡Tu sufrimiento será grande!" and
  9782187182290312729 "Oigámoslo." keep the writer's text.
- A Voice line whose filter fixes the player's sex follows the filter,
  as in DEC-0195(1): 11541843770315869 keeps "señor" (SameSex == 1 with a
  male speaker), and 480311581823216025 is "¿Sí, señora?" (PcSex == 1).
- 80861185667517266 and its twin 1561987462632625156 take "Si tienes
  fuerzas para caminar, deberías ir a que te curen."
- The "Gemido." dispute went to the stage-direction rule (360).

(3) A fix that a verifier or writer routed to a twin or sibling outside
its batch is applied in the same commit as its set, so twins stay
identical. A script did this with an expected-before check and refuses
any line with a Spanish clip. 31 Voice lines and 11 gmst records
changed this way. None had a clip.

(4) A description family reads as one wording. "Se recalculan los
atributos derivados" is now the sentence in all twelve Drain, Damage and
Fortify descriptions. DetectAnimal takes DetectEnchantment's range
sentence. Trollkin takes the birthsign pattern "Constelación del X,
cuya faceta principal es Y".

Rejected: holding the Restore family on the passive for consistency. The
passive with an agent is a calque ("No calques"), and the sweep costs
two records. Also rejected: changing only the batch items and leaving
their out-of-batch twins. The twins gate would catch the same-speaker
cases, and the rest would split identical English.

Consequences: commits d6aec44 (outside), 7677c3f2 (gmst) and 1d88f2af
(voice). STATUS rows RUN-A232, RUN-A233, RUN-A234. The YAML copies of sLocal, sTopics and
sControlsMenu3 follow their GameSettings (DEC-0147(1)). Left open for the
owner: the Witchhunter class name, sEffectLock "Cerradura",
sTypeAbility "Habilidades" beside the skill "Habilidad", sEffectFeather
"Emplumar", the shield descriptions' "puntos de armadura" beside
sArmorRating "Clase de armadura", the twelve "Ha!" Attack twins split
between "¡Ha!" and "¡Ja!", the "Oh"/"Ah" twin 282526135538415897, and
817021084126393453, whose wav says "Tidings, citizen.".

## DEC-0360. Stage directions stay directions, as in vanilla (2026-10-20; amends DEC-0194(1))

Context: DEC-0194(1) read Bethesda's subtitle directions for the actor
("Groan.", "Grunt.", "Cough.", "Whistle.", "Sniff.", "Clears throat.") as
sounds. The Spanish was to carry the sound the clip makes, varied across
siblings. By the targeted review (DEC-0348(7), 359) the corpus held both rules at
once. "Groan." read "Gemido." in 41 lines and a sound in 12. "Grunt."
read "Gruñido." in 42 lines and one of nine sounds in 13. The review
writers split on which rule to follow, and the verifier disputed the
35 "Gemido." items.

Decision: (1) Follow vanilla. Where the English subtitle is a direction,
the Spanish is the same direction, one form per English form:

| English | Spanish |
|---|---|
| Groan. / Groan! | Gemido. / ¡Gemido! |
| Grunt. / Grunt! | Gruñido. / ¡Gruñido! |
| Growl. / Growl! / Growls | Gruñido. / ¡Gruñido! / Gruñe |
| Cough(.) | Tos(.) |
| Whistle(.) / Whistles. / Whistling. | Silbido. / Silbido. / Silbando. |
| Sniff. / Sniff, sniff. | Olfateo. / Olfateo, olfateo. |
| Clears throat. / Clearing throat. | Se aclara la garganta. |
| Gasp. | Jadeo. |
| Sigh. | Suspiro. |
| Scream. | Grito. |
| Humm. / Humming. / Humms. | Canturreo. |
| Hiss / Hiss. / Hiss! / Hisses | Siseo / Siseo. / ¡Siseo! / Sisea |
| Roar! | ¡Rugido! |
| Wheeze! | ¡Resuello! |
| Purr. / Purrs. | Ronroneo. / Ronronea. |
| Squeak! / Squeak? | ¡Chillido! / ¿Chillido? |

(2) DEC-0194(2) stands. An English subtitle that writes a sound ("Ungh!",
"Oof!", "Hissss!", "Rarrrgh!") keeps the sound, and a voiced subtitle
keeps the actor's interjection (DEC-0331(7)).

(3) A line with a real Spanish clip is never changed for this rule. It
is listed instead. In this sweep none needed a change.

Rejected: keeping the sounds and varying them across siblings (DEC-0194(1)).
A subtitle can only guess at the sound. Vanilla's direction is what
English players read. The varied sounds also broke identical twins
("Groan." as "Gemido." beside "¡Nnngh!" for one speaker).

Consequences: commit bad31248, RUN-A235. 93 lines in every plugin
changed by script with an expected-before check and the clip gate. The
writers' sound rewrites in the voice review were left out of that apply
for this rule. spell-allow drops the 23 sound rows that only the
replaced lines used (DEC-0331(8)). The directions Hiss, Growl, Roar and
Wheeze were not named by the owner; they follow (1) as "any other
direction of that kind".

## DEC-0361. "Ratón" for the mouse (2026-10-20)

Context: in the targeted review (DEC-0348(7), 359) the gmst verifier disputed sMouse
"Ratón". It argued for "mouse", the Mexican and es-MX software word,
under the brief's Mexican tie-break. The writer kept "Ratón" because
sControlsMenu2 "Sensibilidad del ratón", sMouseWheelUpShort/DownShort and
the l10n keys Interface:Mouse and OMWEngine:MouseAndKeyboard all use it.
No term or entry settled the word.

Decision: "ratón" is the word for the pointing device in every control
label and its data/l10n copy (owner). Term mouse.ui records it, so the
question is not reopened.

Rejected: "mouse". Readers everywhere understand "ratón", and the switch
would move the whole controls family and its YAML copies at once for no
gain in meaning.

Consequences: no text changed. terms/core/collection.json gains
mouse.ui. Its decision_refs cite this entry.

## DEC-0363. "Cazador de brujas" for the Witchhunter class (2026-10-20)

Context: the targeted review (DEC-0348(7), 359) left the class name open. The
gmst verifier noted that "Cazador de brujos" (Class Witchhunter,
sWitchhunter) clashes with the settled words: witch is "bruja"
(witch.legacy, DEC-0155(4)) and warlock is "brujo" (warlock.legacy, 13). So
"Cazador de brujos" reads as a hunter of warlocks only. The English names
the trade one way everywhere ("Witchhunter", "witchhunter's trade", "I am a
witchhunter", "Fodder for the witchhunters"). The class description lists
the prey separately: "vampires, witches, warlocks, and necromancers".
The book bk_ArkayTheEnemy already said "Pasto de los cazadores de brujas". No term
or entry settled the class name.

Decision: the class is "Cazador de brujas" (owner). This is the set Spanish
phrase for the trade. A woman of the class says "Soy cazadora de brujas"
(274). The class description keeps "brujas, brujos y nigromantes" for the
English list, because there "brujos" is the warlocks. The term
witchhunter.class records the form.

Rejected: "Cazador de brujos". It names only the warlocks, it is not the
set phrase, and it disagreed with the book that already named the trade.

Consequences: 5 records changed by script with an expected-before check:
Class Witchhunter (name and the description's opening "Los cazadores de
brujas"), sWitchhunter, and the dialogue lines 27418283354703857 and
2856837943004247143 ("mi oficio", Male and Female) and 260773163107962111
("pequeño consejo"; Tribunal's copy of the English has no Spanish copy of
its own). sWitchhunter has no data/l10n copy. None of the lines is voiced.
terms/core/collection.json gains witchhunter.class. Its decision_refs cite this entry. Commit c55ca5c8,
RUN-A238.

## DEC-0364. Follow-ups to the targeted review: buscar un sanador, clase de armadura, DetectAnimal, one twin (2026-10-20)

Context: entry DEC-0359 left some items open, and the English settles four of
them.
- In the voice review, the "find a healer" lines split. Where the writers
  rewrote the sentence (Argonian, Khajiit, Redguard and Dark Elf
  greetings), they chose "buscar". Their Orc and Breton verifiers kept the
  calque "Deberías encontrar un sanador". So identical English read two
  ways even within one race: Breton 342413152212409201 said "buscar", and
  4476259601365829465 said "encontrar".
- The shield descriptions said "puntos de armadura" for "Armor Rating",
  which sArmorRating renders "Clase de armadura".
- DetectAnimal had dropped the English clause that lists what counts.
- Greeting 9 282526135538415897 said "Ah... eres tú. ¿Te ayudo en algo?",
  where its four Hello twins say "Oh... eres tú. ¿Puedo ayudarte?".

Decision: (1) "Find a healer" is "buscar un sanador" in every line. This
is settled per sentence, not by copying the verified files line by line,
and it overrides 15 verified keeps: 112412351821125110,
2207517519112845481, 5642167481976028211, 2678024696101274678,
10813100682656728900, 142281836626533556, 1667978492228615500,
169831073331280678, 23076263212403013430, 19736202825734272,
21283201721506616014, 281612457733514864, 1160120209287024916,
1944127328613410493 and 658320893317438137. "Find healing" follows the
verified wording for the same English: "Deberías buscar a alguien que te
cure", or "Deberías curarte" for the Redguard line. The Nord "Get to a
healer" is "Ve con un sanador".
(2) One English term gets one Spanish term. "Armor Rating" is "clase de
armadura" in the four shield descriptions, as in sArmorRating, and lower
case mid-sentence like the other stats in those descriptions.
(3) DetectAnimal carries the English list again, in the list words of the
Calm, Frenzy, Demoralize and Rally descriptions ("humanoides, no-muertos,
daedra ... artefactos"), and "cualquier entidad" for "any entity".
(4) A twin with the same English matches its siblings whole, not just in
the word the review flagged.

Rejected: copying the verified voice chunks as they stand. That would
keep the calque the review meant to remove, in exactly the races whose
verifiers missed it. Also rejected: changing only "Ah" in the Greeting
twin, which would leave its second sentence split from the siblings.

Consequences: commits 8c21f001 (5 MagicEffect descriptions, RUN-A239)
and 3583cd3c (29 lines: 1 Greeting, 28 Hello; RUN-A240). All went
through a script with an expected-before check and the clip gate. None has
a Spanish clip. DetectAnimal says "todos los tipos de monstruos" for "all
classes of monsters", because "clase" is the game's word for a
character Class (commit 1a7744e1, RUN-A241).

## DEC-0365. Effect and label names left by the review: Rasgos, Levedad, Cerradura, ¡Ja! (2026-10-20)

Context: entry DEC-0359 left four names open for the owner.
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
(4) Laughter is "ja" (DEC-0194(2)). The four "¡Ha!" Attack lines
1100350952746527226, 53783046152005794, 2056722926397718930 and
25898138414280219 are "¡Ja!" like their eight siblings. The split was a
leftover, not variety. The High Elf "Hah!" 28931117591670927209 keeps
"¡Hah!", an interjection the voice keeps (DEC-0331(7)).
(5) 817021084126393453 needs no change. Entry DEC-0359 said its wav says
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
- 58d65bd5 (RUN-A242): 2 GameSettings.
- eabded95 (RUN-A243): 24 records. These are 1 GameSetting, 3 Spells,
  4 potions, 3 enchanted items, 1 journal line, 11 dialogue lines (4 + 7
  twins) and 1 book.
- ffd1397b (RUN-A244): 4 Attack lines.
- c9d9ca51 (RUN-A245): no text.

No spell-allow row used only these words (DEC-0331(8)). terms/core gains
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

Their decision_refs cite this entry.

The Dispel description's "abilities" is the Ability spell type, so it
says "rasgos" (3dfc62c5, RUN-A246). The ability Spell names
"Habilidades de Gaenor", "Habilidades divinas" and "Habilidad
fantasmal" stay: they are names, not the list header.

## DEC-0371. The upstream art stays until a far-future replacement (2026-10-20, amends DEC-0348(6))

Context: DEC-0348(6) kept the upstream art (`Bookart/` maps, `Textures/` menu
and journal buttons, now in `layers/core/assets/`) in the private 0.0.1,
credited, and replaced it "after" that build. The plugin rename (TOOL-0370)
made the next build 0.0.2 before 0.0.1 reached any tester, so the
version named in DEC-0348(6) no longer marks anything. The owner was asked
what the rule should say.

Decision: the upstream art stays in the builds, credited. Replacing it is
a far-future goal, tied to no version. The open item stays on the STATUS
list as long-term.

Rejected: keeping it through the 0.0.x test builds and replacing it
before the first public release (the owner: a far-future goal, not tied
to a release); replacing it now.

Consequences: DEC-0348(6) is amended. Whether the art may ship in a public
release is part of the licence item on the STATUS list.

Status: in force.

## DEC-0372. "Lobo de las nieves", one form for the snow wolf (2026-10-20)

Context: the English always says "snow wolf", but the Spanish had two
forms. "Lobo de las nieves" named the creature, the armor, the book and
most dialogue. "Lobo(s) de la nieve" stood in 12 Bloodmoon lines and in the
topic id "lobos de la nieve". Its partner, the snow bear, is always "oso de
las nieves", so some lines mixed the two forms in one sentence ("las pieles
de los osos de las nieves y los lobos de la nieve"). Brynjolfr's line
switched forms within a single paragraph.

Decision: "lobo(s) de las nieves" everywhere. The topic is renamed to
"lobos de las nieves" with `tools/edit/rename_topic.py`, which also
rewrites its `topics.tsv` row and its `links.tsv` rows. The 12 lines take
the plural form. None of them is in a keep list, and none has a Spanish
clip (`just voice-stale` lists only the 7 clips it already did).

Rejected: "lobo de la nieve" everywhere. The creature name, the armor
items and the bear already use "de las nieves", the usual Spanish form for
a snow animal.

Status: done.

## DEC-0373. The capitals 347 left: "el señor despertado", "un soñador" (2026-10-20)

Context: entry DEC-0347 left four items for later: "el Lord Despertado", the
topic ids "Durmientes" and "ataques de Durmientes", "Soñadores", and the
book names of the prophecy verses. Two were already settled. DEC-0356(7)
renamed "ataques de durmientes" and kept "Durmientes" on purpose, and 353
put the verse titles, book names included, in sentence case. STATUS also
asked for a frost-giant term row. The owner answered on 2026-10-20.

Decision: (1) The rule of thumb for case. A word that names one unique
thing, or a byname that stands for a name, is capitalized ("el Lord
Loco", "Imsin la Soñadora", "el Falso Encarnado"). A member of a group, a
rank or a description is lower case ("un soñador", "los durmientes", "el
señor de la Sexta Casa"). A one-word topic id keeps the English capital
(185, DEC-0356(7)).
(2) Dagoth Gares's "Dagoth Ur is the Awakened Lord of the Sixth House"
(14148643117627102) reads "el señor despertado de la Sexta Casa". It
describes him, as "señor de la Sexta Casa" already does for "Lord of the
Sixth House" (123815797508925651, 1692926208291287990), and DEC-0347(1) puts a
bare Lord for Dagoth Ur in lower case. The line keeps its variety-keep row
and its "compartisteis": the owner keeps the sermon voice.
(3) "Dreamer" is a member noun of the Sixth House like "Sleeper" (46,
DEC-0347(2)): "soñador(es)" in prose, in bk_dagoth_urs_plans, 2580016962292434560,
1849614430326495910 and 1946625247392230995, and "un soñador y un
embustero" in the Ordinators' three twins (173263525702029756,
2881816586228271887, 796831297140985878), where "un" marks both as common
nouns beside the bynames "el Falso Encarnado" and "el Demonio de las
Mentiras". "Imsin la Soñadora", the Class "Soñador" and a label's first
word keep the capital. The term dreamer.legacy says so.
(4) 1849614430326495910's "nuestro señor" and "del señor" for Dagoth Ur,
which DEC-0347(1) covered and its commit missed.
(5) Term rows: hard-labor.crime ("hard labor" and "punitive labor" ->
"trabajo forzado", DEC-0163(2), DEC-0347(5); the English never says "forced
labor"), with one exception for bookskill_medium armor3, where hard labor
is workers at work; frost-giant.creature ("gigante de hielo", DEC-0347(6)).
`just lint` now guards both.

Rejected: (1) Keeping "el Lord Despertado" as an epithet like "el Lord
Loco" (05991ea4's reading). "The Mad Lord" stands for Sheogorath's name
and recurs; "Awakened Lord" appears once, as a description. (2) A
capitalized "Soñador" as a proper noun, which left "durmientes y
Soñadores" split within one phrase.

Consequences: 1b245e62 (RUN-A272), 9 records. The fix also corrects
Brynjolfr's BM_FurArmor journal (2087519112815410551), which 372 missed:
"lobo de las nieves" and "oso de las nieves". No line has a Spanish clip,
and `just voice-stale` lists the same 7 clips. links.tsv is unchanged.
Left open: a snow-wolf term row (372). The editor test Npc
bm_snowarmortest_2 keeps the English name "Snow Wolf armor test guy" by a
spell-skip row, and a term exception cannot excuse a name field, so the
row would fail `just lint`.

Status: applied, except the snow-wolf row.

## DEC-0375. An unpaired " -- " break is "..." (2026-10-20)

Context: the release sweep of 2026-10-20 found the English double hyphen
copied into Spanish as " -- " in six level-up texts (`Level_Up_Level4`, 6,
12, 15, 17 and 20, shown at every level-up) and in denegorScript. For
example: "Toda la energía y el tiempo que desperdiciaste -- es un pecado."
Spanish does not write a double hyphen. DEC-0313 covers only the
signature "-- Name", which is "—Name".

Decision (owner 2026-10-20): an English " -- " that breaks a sentence with
nothing to pair it becomes "..." in Spanish, written the way the project
writes "..." elsewhere: "...que desperdiciaste... es un pecado." The seven
texts are changed (RUN-A277). A paired English dash around an aside is
not covered here; it keeps the raya pair of Spanish typography.

Rejected: (1) A lone raya "—". In Spanish a raya opens and closes an aside;
one with no partner reads as English. (2) A colon or comma chosen by sense
for each line. More idiomatic in places, but it loses the pause the level-up
texts are written around.

Kept: the English stutter "E-e--e-excuse me" ("D-d--d-disculpa"), developer
separator lines, and the rules list of bk_bm_aevar; `layers/core/keep/typography-keep.tsv`
lists each. The `typography` gate fails on any other "--" (TOOL-0376).

## DEC-0377. Names may run to 38 characters (2026-10-20, amends DEC-0025, DEC-0157 and DEC-0225)

Context: DEC-0025 and DEC-0225 cap an item name at 31 characters, and
DEC-0157 sets the 31-character rungs for book names. The cap came from
the original engine and the Construction Set, which cut the English's own
names ("Belt of Sanguine Impaling Thrus"). The release targets OpenMW only.
OpenMW 0.51 reads every name field at the length its subrecord has
(`components/esm3/esmreader.cpp#ESMReader::getHString`, used for FNAM by the
record loaders; references/openmw commit
f4bec41444214a7903bebd178389ca22ca13f646). tes3conv writes a name of any
length, except a faction rank name, a fixed 32-byte field: over 31 it fails
with "Invalid string length". About 300 names carry an abbreviation for the
old cap ("Hab.", "Perg.", "Guant.", "H.", "F."), and more drop a preposition,
"Poción de" or "Cinturón".

In OpenMW a long name widens the tooltip and the HUD and wraps in messages.
It is clipped, with no ellipsis, in the magic menu list (a window the player
can resize), the quick-key magic selection and the repair and recharge
dialogs (both a fixed 330 px wide), and the spell merchant list (425 px)
(`apps/openmw/mwgui/spellview.cpp#SpellView::layoutWidgets`,
`files/data/mygui/openmw_magicselection_dialog.layout`,
`files/data/mygui/openmw_repair.layout`). Containers, barter and the
inventory show icons, so a name appears there only in the tooltip.

Decision (owner 2026-10-20): (1) A display name may run to 38 characters,
the estimated width of the fixed 330 px dialogs. Every rule of DEC-0025,
DEC-0157 and DEC-0225 that names 31 now reads 38: the full form is used where it
fits, and only a longer name is shortened, by the same rungs and in the
same order (a dropped preposition, "Guant.", "vol."/"cap.", "Perg.", the
potion family steps). (2) An abbreviation or dropped word made only for the
old cap is undone where the full name fits in 38. A family still takes its
longest member's shape. (3) Faction rank names stay at 31: the file format
fixes them at 32 bytes. (4) Armor side labels keep "izq."/"der." (DEC-0310);
that is a style rule, not a width one. (5) Never "d" for "de", never a
word cut mid-way, never a one-letter abbreviation ("H.", "F.").

Rejected: (1) No cap. The fixed dialogs clip a long name with no ellipsis.
(2) Keeping 31. The cap no longer serves an engine the release supports,
and it leaves hundreds of names abbreviated. (3) An in-game test before the
change, with a throwaway plugin. The owner chose to lift now and check in
game after; a clipped name found then is shortened by the rungs.

Consequences: the name lint's limit, the type check's fallbacks and the
`_note` lines that say a name must not be expanded follow the new number.
A book title line that repeats its name in full (DEC-0161) now often
matches the name exactly.

## DEC-0378. Honorifics are lower case before a name (2026-10-20, amends DEC-0303(2))

Context: DEC-0303(2) wrote "Serjo" with a capital before a name, as
the 18 uses outside the Poison Song series did, and kept "serjo" and "kena"
lower case only as vocatives. DEC-0299 lowers "muthsera". So the same
word took two cases by position: "Disculpe, kena" but "Serjo Salyn
Sarethi". The release sweep of 2026-10-20 counted about 23 lines with a
capital honorific mid-sentence before a name, in books, dialogue and one
script. Spanish writes a title of address in lower case ("el señor
García", "sir Lancelot"), and the project already does so for "sera".

Decision (owner 2026-10-20): (1) "serjo", "kena", "muthsera" and "sera"
are lower case before a name as well as alone: "serjo Salyn Sarethi",
"kena Ulliah". (2) A sentence start and a signature line keep the
capital, as any word does there. (3) The `typography` gate's honorific
rule (TOOL-0376) covers the before-a-name case too.

Rejected: keeping the capital before a name (DEC-0303(2)). It splits one word
into two cases by position and copies the English title case.

Consequences: the lines are changed (STATUS, the honorifics run); a
capital change does not touch the recorded voice.

## DEC-0379. "sedura" follows 378 (2026-10-20, extends DEC-0378)

Context: DEC-0378 lowered "serjo", "kena", "muthsera" and "sera"
before a name. Applying it left "sedura", the Telvanni honorific, with the
split 378 removed: lower case alone ("—No, sedura") but a capital before
a name ("Sedura Iachilla Xyr", "Sedura kena Telvanni Hordalf Xyr").

Decision (owner 2026-10-20): "sedura" is lower case before a name too; a
sentence start and a signature line keep the capital. The `typography`
gate's honorific rule covers it.

Rejected: keeping the capital before a name. One word would again take
two cases by position.

## DEC-0384. Rulings from the release scans (2026-10-21)

Context: five read-only scans on 2026-10-20 (`tmp/scans/`, triage in
`tmp/scans/triage.md`) compared records with each other and with the
English, where the earlier sweeps had checked written rules. Most findings
apply a rule already in force; these needed a ruling first.

Decision: (1) "Culto Imperial" takes capitals wherever it names the
organization, as DEC-0026 and its proper-noun row say (owner
2026-10-20). Prose had drifted to "culto imperial" in about 360 lines and
the topic id was lower case; both follow the rule. A generic use (any
imperial cult) stays lower case. (2) Monosyllables follow the 2010
Ortografía: "rio", "guio", "crio", "crie", "hui", "fie" take no accent, as
"se rio" already does 24 times; this extends the "solo" rule. (3) Sewers
are "alcantarillas", the word of the cell labels ("Alcantarillado") and the
usual LatAm word; "cloacas" goes, and the topic "cloacas y ruinas" with
it. (4) A topic id that mistranslates its English is renamed by the
English sense: "compartir un querer" ("share a care", a worry) and
"amuleto de padre" ("amuleto paterno", which fits every line). (5) A
courtesy "le" to a man addressed as usted ("ayudarle, Majestad") stays:
the RAE accepts it, and DEC-0047 targets the third-person direct
object.

Rejected: (1) "culto imperial" by majority; the majority came from drift,
not a ruling, and it would split the faction from "Legión Imperial". (2)
"cloacas" with the cells renamed; the cells are the fixed reference
(DEC-0108).

## DEC-0385. The scan fixes' own rulings (2026-10-21)

Context: the fix batches of the release scans (RUN-A302, RUN-A303, RUN-A304, RUN-A305, RUN-A306, RUN-A307, RUN-A308, RUN-A309, RUN-A310, RUN-A311, RUN-A312, RUN-A313) applied
DEC-0384 and the rules in force, and made choices no entry recorded.
The case scan also left calls the editor settles here.

Decision: (1) Morag Tong writs are "la ejecución honorable de" in prose,
as the writ books and 64 lines already said; the fronted adjective was the
calque. The book names "Mandato honorable de ejecución" (DEC-0157)
stay. (2) Ahnassi's "share a care" is "compartir una preocupación"
(DEC-0384(4)). (3) Cells follow DEC-0384(3): "Hlormaren, Alcantarillado",
"Falasmaryon, Alcantarillado", "Viejo Mournhold: Alcantarillado
Olvidado". (4) A shop cell of a female keeper takes the feminine trade
word (DEC-0333): ten cells and their banners ("Ropera", "Herrera",
"Apotecaria", "Camisera"). A banner that matches no cell keeps its form.
(5) One place, one name, the cell label's: "Poblado Skaal", "Glaciar
Mortrag", "Mina de Huevos Inanius" (the topic and its lines take the label
by a case-only rename). (6) Lower case where the English is a description
or a binomial: "Dioses vivientes", "Hypha facia", "sacerdotes disidentes"
beside a lower-case head noun (DEC-0049(5); the proper-noun row is
narrowed to the faction name), "la guerra del Primer Consejo" (DEC-0356(6)).
"planta subterránea" stays the topic; a line naming one canton's
underworks takes its label. (7) Capitals for a unique named thing: "Tío
Crassius", the byname he uses for himself; the two martial schools "el
Arroz Salado" and "el Caramillo Dorado". (8) The orc particle is lower
case in a name: the cell "Plantación gro-Bagrat", as the Npc writes it.
(9) Spelling the RAE prefers in a compound: "cazarrecompensas",
"autocontrolarme", "cazaesclavos" (the topic renamed). (10) "u" for "o"
before a word that begins with an "o" sound, and "e" for "y" before an
"i" sound, by pronunciation, not spelling.

Rejected: (1) "honorable ejecución" by the journal majority; it copies the
English order. (2) Lower-case "Caramillo dorado" to match one stray
"Arroz salado"; both name one school each.

## DEC-0386. Names are held to the pixel width of the list that shows them (2026-10-21, amends DEC-0377)

Context: DEC-0377 let a name run to 38 characters, an estimate of
what the fixed 330 px dialogs hold, and planned an in-game check after.
A measurement replaced the estimate (references/openmw commit f4bec41444214a7903bebd178389ca22ca13f646, MyGUI 3.4.3). OpenMW draws
the shipped font (`layers/core/assets/Fonts/`) at 16 px with no kerning, and
a line is the sum of the glyph advances. At GUI scale 1.0 the repair and
recharge lists leave 277 px for a name and the quick-key magic selection
273 px (`files/data/mygui/openmw_repair.layout`,
`apps/openmw/mwgui/quickkeysmenu.cpp#MagicSelectionDialog::MagicSelectionDialog`);
the spell merchant list is wider and every spell it sells is in the
quick-key list too. That is about 34 average characters, not 38: release
0.0.4 carries 33 names that clip, 20 of them scrolls. A name that appears in
none of these lists (a constant-effect ring, a key, a potion, an ability)
shows only in tooltips, the HUD and messages, which widen or wrap; 38 cut
those for no reason, such as the Sanguine wisdom rings.

Decision (owner 2026-10-21): (1) A name that can appear in a clipping list
must fit the narrowest one it can appear in, measured in pixels in the
shipped font: 273 px for spells, powers and items enchanted cast-when-used
or cast-once, 277 px for weapons with a condition, armor and cast-on-strike
items. Where 377 and the rules it amends name 38, they now read this
budget. (2) A name no clipping list shows has no length limit; its full
form is used. (3) The budget covers the name alone, not the " (N)" count
the quick-key list adds to a stack. (4) A family no longer takes its
longest member's shape for width: only a name over its budget is
shortened, by the rungs of DEC-0377(1). (5) DEC-0377(3) to (5) stand: faction ranks
stay at 31, "izq."/"der." stay, and never "d", a cut word or a
one-letter abbreviation.

Rejected: (1) Raising the cap to 40. It still cut keys
of 41 to 43 characters that no list clips, and it let more clipped names
through. (2) Reserving room for the stack count: about 46 scrolls would
shorten instead of 19, for a count the inventory icon also shows. (3)
Keeping the family rule: one 299 px scroll would put all 134 scrolls back
to "Perg.", and about 250 names in all would be abbreviated though they fit.
(4) Budgeting the magic menu: the player resizes it, and at the default
36 % of a 1920 px view it holds about 570 px.

Consequences: the lint measures names in pixels (TOOLING entry to follow).
The 33 names over budget are shortened, and names shortened only for 38
outside the lists regain their full form: the Sanguine wisdom rings and
belts, the keys, and the potion families that dropped "Poción de". A family
can now mix full and shortened members, such as "Pergamino" and "Perg.".
The in-game look at 0.0.4 checks the clipped names and those within 8 px
of their budget, the measurement's margin of error.

## DEC-0388. Lines that gender the player are split by player sex (2026-10-21, supersedes DEC-0243(1) and (2))

Context: DEC-0243 kept every word addressing the player masculine and
deferred the split by player sex until the lost-link problem was solved: a
female line's word often no longer contains the topic id ("forastera"
against the topic "forastero"). The design
(`docs/plans/20261015-player-sex-split-design.md`) found an engine answer
243 never weighed: OpenMW reads an explicit link `@word#` and maps the shown
word to a topic through a `<plugin>.top` file. The owner's smoke test on
2026-10-20 (`docs/evidence/243/20261016-smoke/`) showed it working in game:
"forastera" painted as a link, opened "forastero" and taught it.

Decision (owner 2026-10-21): (1) A Topic, Greeting, Persuasion or Voice line
that genders the player gets a female twin: the masculine line takes the
PcSex filter for a male player, and the female line follows it. (2) Where
the feminine word loses a topic id, the female line carries `@word#`, and a
`.top` file built from a tracked table maps the word to its topic. Only
those lines carry markers, and never a Voice line, journal, script or book.
(3) Voice lines are split too; the female twin plays the same sound file. A
line with a Spanish clip keeps its text until the clip is regenerated. (4)
A female player is "la Encarnada" and "la Elegida" where a line addresses
or describes her by a prophecy title. The prophecy texts themselves keep
their wording. (5) The female twins are stored records, written and reviewed
like any line. A gate fails when one half of a pair changes without the
other, and a substitution table drafts the first version. (6) DEC-0243(3)
stands: "sir" and "brother" to a woman are "señora" and "hermana". (7)
What cannot be split (journals, script messages, game settings, the lines
whose filters leave no room) keeps the default of DEC-0243(1) and the neutral
wording of 265.

Rejected: (1) A silent AddTopic in the female line: the word cannot be
clicked, so a woman sees no link where a man does. (2) Leaving Voice
masculine: barks would say "forastero" to a woman whose dialogue says
"forastera". (3) A fixed masculine title, "el Elegido" for everyone. It
clashes with "forastera" in the same line. (4) Female lines generated at
build time by word swaps: swaps miss agreement ("el amigo" to "la amiga",
adjectives), and no one reviews the result.

Consequences: a player who installs the plugins without the `.top` file
sees the marked words as plain text, and those lines teach no topic. The
release ships the file beside the plugins. The tooling comes first, in one
TOOLING entry:
- the pair gate and its sync;
- the `.top` table and its build;
- the marker rules in every text tool;
- the placement and id scheme.
Then the lines are split topic by topic through the translate-batches
workflow, with a brief that names the markers and the pairs.

## DEC-0390. Rulings from the player-sex pilot (2026-10-21, extends DEC-0388)

Context: the pilot split of the Urshilaku "habla conmigo" lines (RUN-A329)
and the brief `docs/briefs/20261021-player-sex-brief.md` raised calls
388 left open.

Decision: (1) A female player told she may be, or is, the Nerevarine is
"la Nerevarine": the word stays and the article agrees, as with "la
Encarnada" (DEC-0388(4); owner 2026-10-21). (2) A writer may append a
phrase-forms row during a run, after checking that the row is not already
there; the gate catches an unused or doubled row. (3) The lines already
paired by speaker sex (DEC-0274) are split too, through the four-way
chain the tooling supports. (4) A line whose six filter slots are all used
has no room for PcSex, so it is reworded neutrally under 265, as DEC-0388(7)
says of what cannot be split. (5) A noun whose feminine is disputed or
changes meaning ("orca") is settled case by case, as a verifier dispute to
the editor. (6) A faction rank name keeps the rank record's own form in
both halves, since the record is one for both sexes.

Rejected: (1) "el Nerevarine" as a fixed title: it clashes with
"Bienvenida" in the same line. (2) A phrase-forms table only the editor
writes: every form nobody seeded fails the dry run. (3) Neutral rewording
for the four-way chains: the tooling handles them, and rewording is the
fallback only where a split is impossible.

Consequences: the brief's "keep el Nerevarine until ruled" note gives way
to (1). Journals, which cannot be split, keep "el Nerevarine".

## DEC-0393. Rulings from the player-sex run ps-p1 (2026-10-21, extends DEC-0388)

Context: the first workflow run of the split (RUN-A339, 196 lines)
raised calls the brief `docs/briefs/20261021-player-sex-brief.md` does not
settle; the editor decided them under DEC-0390(5).

Decision: (1) A bait line that the player is meant to take for herself
("Hey! Good-looking... No, chump, not you", Voice Idle, five records) puts
the bait in her sex too: "¡Oye! Guapa... No, boba, tú no". The gag works
only if she turns around. (2) A question about "an outlander" that
challenges the player's own claim is about her: Kaushad's "¿cómo puede una
@forastera# ser la Nerevarine?" (1856071151271028892F, after the line's
"La @forastera# que afirma cumplir las profecías"). (3) A bark aimed at
the player that does not name Nerevar follows her sex, Dagoth Ur's
included ("Estúpida"). (4) Where a feminine word would agree with a rank
name kept masculine under DEC-0390(6) ("una de los %PCRanks"), the clause is
reworded so nothing agrees across the rank ("Eres de los %PCRanks más
prometedores").

Rejected: (1) "Guapo" under the third-person rule: the English "not you"
marks the bait as aimed elsewhere only after the fact, and "Guapo... boba"
leaves a female player nothing to mistake. (2) The masculine generic in
(2): "el Nerevarine" beside "La forastera" in one line clashes, as 390
rejected (1). (3) "una de los": it mixes genders in one phrase.

Consequences: 234912026478963047F still reads "una de los %PCRanks" and is
fixed in the next run.

## DEC-0398. Rulings from the player-sex run ps-p3 (2026-10-21, extends DEC-0388 and DEC-0393)

Context: the run ps-p3 (RUN-A348) raised two disputes that the brief
`docs/briefs/20261021-player-sex-brief.md` does not settle; the editor
decided them under DEC-0390(5).

Decision: (1) Nothing agrees across %PCRace, as nothing agrees across
%PCRank (DEC-0393(4)). Each race prints its one masculine name
(`layers/core/plugins/Morrowind (es)/05_Race.json`: "Argoniano", "Elfo
oscuro", "Orco"), so "una %PCRace" would print "una Argoniano". A twin
that would put a feminine article or adjective on the placeholder is
reworded instead, most simply with the race as a form of address:
"¿Estás segura de eso? O sea, con solo verte, es obvio que tienes
recursos, %PCRace." (1749437732779125280F), as Gaenor already says "me
crees tonto, %PCRace" (1427024818124768213). The male line keeps "eres un
%PCRace de recursos". (2) A comparison that counts the player among the
people compared agrees with her: "I hope I don't encounter another trader
as sharp as you" becomes "Espero no toparme con otra mercader tan
perspicaz como tú" (204186042278416672F). "Another" makes her one of the
sharp traders. A third person the player is not one of stays masculine
(the brief's verifier rule 3): "el cliente quede contento"
(15517172812159024624F).

Rejected: (1) The minimal twin "eres un %PCRace de recursos": it says
"un Argoniano" to a woman, which the female twin exists to avoid. (2)
"otro mercader" in (2): it reads the trader as a stranger, which the
English "another" does not allow.

Consequences: the unsplit lines that put an article or adjective on
%PCRace ("no eras más que un %PCRace recién salido del cascarón", "No
eres un %PCRace digno de confianza", "Pareces un %PCRace listo") are
reworded the same way when their run comes. No check flags that shape yet.

## DEC-0399. A clip that does not say its line's text is deleted; voiced twins get their own clip (2026-10-21, extends DEC-0341 and DEC-0388(3))

Context: the `voice-text` gate (TOOL-0397) found 8 voiced lines whose
text differs from the text their Spanish clip was made from (7 clips; two
Hello lines share n/m/Hlo_NM022). Six clips say the same thing in other
words ("Cúbrete" for "Tápate"); two stray from the English ("Deberían
colgarte" for "They should hang the lot of you", and an invented line for
"On or off the boat. Oh, for the marshes of home"). The gate holds them
in `voice-text-keep.tsv` for now. A female twin also plays its male line's
clip, so a voiced twin cannot say other words than its male line.

Decision (the owner, 2026-10-21): (1) The owner makes and picks every
clip; agents never generate audio. (2) When a voiced line and its clip
disagree, the text wins: delete the clip and its provenance entry, keep
the text, and update any record that needs it. The line plays the
original English recording until the owner voices it again, and `just
voice-ui` lists it as a line to voice. This is the fix the gate names; a
keep row is not. The 8 lines are the first. Agents still do not edit the
text of a line that has a clip (341) without the owner. (3) A voiced
female twin keeps its male line's sound path, and so its words, until the
owner makes its own clip. A tool then moves it to its own path, the male
path with an `F` suffix (vo/n/m/Hlo_NM022F.mp3), and the gate holds it to
that clip. In `voice-ui` the twin sits in its speaker's voice group, next
to its male line: the speaker is the same NPC, only the words change.

Rejected: (1) Changing the 6 lines' text to their clips' wording: the
reviewed text is the source, and the owner remakes audio anyway. (2)
Keeping stale clips listed for regeneration: the player would hear words
the subtitle does not say. (3) Giving a twin its own path before its clip
exists: no vanilla file stands behind the new path, so a woman would hear
nothing.

Consequences: a tooling job deletes the 7 clips with their provenance
entries, empties `voice-text-keep.tsv`, makes the gate name the deletion,
checks that `voice-ui` lists every voiced line without a clip, and builds
the twin path switch and grouping. The split's Voice and Hello lines wait
for (3).

## DEC-0408. Rulings from the player-sex run ps-p4 (2026-10-21, extends DEC-0393 and DEC-0398)

Context: the run ps-p4 (RUN-A358) raised four disputes on three
questions that the brief `docs/briefs/20261021-player-sex-brief.md` does
not settle; the editor decided them under DEC-0390(5).

Decision: (1) An "another" that names someone still to come is a third
person, not a comparison, and stays masculine. Mastrius's "Another will
come to free me", after "I should have known you were an imperfect
servant!", stays "Otro vendrá a sacarme de este lugar"
(343621443375821492F). DEC-0398(2) covers a comparison that counts her among
the people compared; the one who will come is not her. (2) A noun that
names a kind of task after "de" keeps its form; the same noun said of
her after "como" agrees with her. "Another lay healer mission" is
"otra misión de sanador seglar" in all six twins (2772221606846127364F,
25709104522193123755F and the run's four others), like "misión de
asistente"; "tu cometido como sanadora seglar" is about her. (3) A twin
that would put "una" before a masculine group is reworded, as 393
Rejected (3) refuses "una de los": "You don't look like another one of
these cultists" becomes "No pareces ser de estos cultistas"
(1341351932062032129F).

Rejected: (1) "Otra vendrá" in (1): it makes the next rescuer a woman,
which nothing in the English says. (2) "misión de sanadora seglar" in
(2): it reads the mission type as her description, and it split the run
two against four. (3) "No pareces una más de estos cultistas" in (3): a
feminine partitive on a masculine group, the shape 393 rejected; the
reword drops only the "another".

## DEC-0413. A female twin shares its male line's keep rows; the sermon and Trebonius split (2026-10-21, extends DEC-0312, DEC-0388)

Context: Dagoth Gares's sermon (14148643117627102, topic "Dagoth Ur")
says "si eres digno" to the player, so 388 gives it a female twin. It is
in `variety-keep.txt`, which keeps its "compartisteis", and no script
edits such a record; its twin, a record of its own, failed `variety` on
the same word (RUN-A344). Trebonius's "Eres el nuevo archimago"
(2047130459593218715) could not split while our file held the line that
follows it in the game before it (TOOL-0409). The owner ruled on both
on 2026-10-21.

Decision: (1) A female twin shares its male line's rows in
`variety-keep.txt` and `spell-nofix.txt`: the two halves are one line in
two forms, so the register or misspelling a row keeps is kept in both.
No row for a twin is added by hand. (2) The owner approves, one id at a
time, a script split of a listed line; the first is the sermon. Its twin
changes only "digno" to "digna": "un amigo fiel" is Dagoth Ur and stays.
(3) 145448221388318435 moves after its prev_id in our Trebonius file, the
order the engine already gives it, so 2047130459593218715 can split; its
twin follows DEC-0393(4) for the rank name "archimago".

Rejected: (1) A hand row per twin in the keep lists: every split of a
listed line would wait on the owner for a row that only repeats the male
line's. (2) Leaving the sermon masculine: a female player would read
"si eres digno" in one of the few lines that judge her worth. (3)
Leaving Trebonius held: the move changes no merged order.

Consequences: run ps-p5 splits both lines; the sermon's twin text is
final in the split TSV, since `batch-extract` gives no writer a listed
line.

## DEC-0415. A voiced twin falls back to its male line's clip (2026-10-21, amends DEC-0399(3))

Context: the run ps-p6 (RUN-A366) splits 443 Morrowind Hello lines,
none with a Spanish clip yet. Under DEC-0399(3) a twin keeps its male line's
sound path "and so its words", and the `voice-text` gate holds it to the
male clip's text. A feminine twin ("Bienvenida, forastera") could then
never sit on a Spanish male clip: the owner could not promote a male clip
alone, and the 11 lines that already have one could not split.

Decision (the owner, 2026-10-21): a line with no Spanish clip of its own
falls back. A male or neutral line falls back to the English recording.
A female twin falls back to its male line's clip: the Spanish one if it
exists, else the English one. Only a twin's own `F` clip must say the
twin's text. So the `voice-text` gate holds a line to the clip it owns,
and a twin that still plays its male line's path is held to nothing; its
text is held to its male line by the `player-sex` gate as before. The 11
lines with a Spanish clip held out of ps-p6 may split.

Rejected: (1) Making each recording's male and female clips together: it
ties every promote to a second clip. (2) A twin on its own path that
plays nothing until its clip exists: a woman would lose the bark (399
Rejected (3)). (3) Holding Voice lines until they are voiced: a woman
reads the masculine for no gain.

Consequences: a female player may hear "Bienvenido" under the subtitle
"Bienvenida" until the owner promotes the twin's clip; that is the
fallback, not a defect. DEC-0399(2) still deletes a clip that disagrees with
the line that owns it.

## DEC-0417. "Snowman" said to a female Nord is "mujer de las nieves" (2026-10-21)

Context: in the run ps-p7 (RUN-A369) an Argonian's Attack bark to a
Nord player, "You're finished, snowman!" (24269295112880914218), reads
"¡Estás acabado, hombre de las nieves!". The writer made the female twin
"¡Estás acabada, mujer de las nieves!"; the verifier kept "hombre de las
nieves" as a fixed insult noun, since "el hombre de las nieves" is the
yeti in Spanish and the brief keeps an insult noun's form ("Eres un
perro").

Decision (the owner, 2026-10-21): "snowman" calls the player a Nord, one
from the ice lands, not a yeti. It is a race nickname, so it agrees with
her like any race word said to her: "mujer de las nieves". The same holds
for every line that calls a female Nord player "snowman", including the
Khajiit Attack lines "Eres torpe, hombre de las nieves."
(3088193112997815896, 28220200571916315946) and "¡Suplica piedad, hombre
de las nieves!" (2903927988192572256), which split for the noun alone.

Rejected: keeping "hombre de las nieves" for her as the yeti's fixed name:
the English names the Nord's homeland, and calling a woman "hombre" reads
as an error, not a joke.

Consequences: the twin of 24269295112880914218 takes the writer's text.
The three Khajiit lines need splits; the scan must take "hombre de las
nieves" as an address to the player, since no agreeing word flags them.

## DEC-0418. "Snowman" is "muñeco de nieve", and "muñeca de nieve" for her (2026-10-21, supersedes DEC-0417)

Context: 417 kept "hombre de las nieves" for the Attack taunt "snowman"
at a Nord player and gave her "mujer de las nieves". Run ps-p7 (RUN-A370)
applied it to four lines: the Argonian 24269295112880914218 and
three it named as Khajiit, though 2903927988192572256 is spoken by a male
High Elf. The owner then asked for the best insult, not the nearest
form. "Mujer de las nieves" reads as a folk spirit, not a taunt.

Decision (the owner, 2026-10-21): "snowman" is "muñeco de nieve", and
the female twin says "muñeca de nieve". It is the most natural thing to
shout, calls a Nord soft, and says he will melt, which fits "¡Estás
acabado!". For her, "muñeca" also carries a condescending "doll"; from an
enemy mid-fight that sharpens the insult and stays well inside what the
game's enemies say ("perro", "escoria"). The four male lines change, and
the Spanish clip of 24269295112880914218 is deleted for the owner to
record again.

Rejected: (1) "hombre/mujer de las nieves" (417): the yeti works for him,
but the feminine is weak. (2) "témpano" or "carámbano", one form for
both sexes as the English has: sound odd shouted as a name. (3)
"norteño": loses the snow image. (4) "muñeca" for her only, with "hombre
de las nieves" for him: the pair would mock two different things.

Consequences: any other line that calls the player "snowman" follows
this; the scan must take "muñeco de nieve" as an address to the player.

## DEC-0431. Base-game corrections ship as a separate generated plugin (2026-10-22, amends DEC-0348)

Context: RUN-A391 found three vanilla dialogue lines whose PCRace filter is
wrong in the English masters. The male Khajiit Attack line
20362222589916173 ("I will feast well on you, Argonian.") tests 2 for an
Argonian; the male Redguard Hello 47553651203113930 ("Greetings,
Argonian.") tests 0, a value `RaceCheck` never leaves; the female
Redguard Hello 1291961513532371 ("Breton") tests `>= 2` and so greets
every race from Breton to Orc as a Breton. Each record's own script
comment names the intended value (";PCRace=1;[argonian]",
";PCRace=2;[breton]"). Entry DEC-0348(3) keeps every non-text value equal to
the masters and rejected third-party fixes as unauditable. The owner
wants the base game's mistakes fixed, so players get a correct game, and
a log of each correction, so none is forgotten.

Decision: (1) The project corrects clear base-game mistakes: a value the
game's own data shows is wrong (a script comment, a sibling record, a
pattern every other line follows). Balance, taste and design changes are
out. (2) Core stays a translation: DEC-0348(3) still holds for every core
plugin. (3) The only source of a correction is a row of a corrections
log beside core, naming the record, the field, the master's value, the
corrected value, what was wrong and the evidence. A row on a split male
line applies to its female twin too. (4) `just build` generates a
separate plugin from core's current records plus the log, and the
release ships it loaded last, after the Spanish plugins, so a player can
drop it. No copied record is kept in git, so a correction never holds
stale text. (5) A check proves each row's old value equals the English
master, that every row is used, and that the generated plugin differs
from core only in logged fields. (6) A correction changes no text; a
wrong English line is a translation matter (DEC-0347(8)).

Rejected: (1) Fixing records inside core with a log as the exception
list, since core would mix translation and gameplay changes. (2) A full
child layer with committed plugin JSON: child layers do not build,
release or check today, and copied records go stale when core changes.
(3) Leaving the slips, so the subtitle matches the English clip: the
owner wants a correct game.

Consequences: the tooling gets its own entry. The three PCRace slips
are the first rows. Open: the plugin's name and its masters, settled by
the tooling entry.

Status: to do.

## DEC-0433. What counts as a base-game slip (2026-10-22, amends DEC-0431(1))

Context: RUN-A394 swept the masters' dialogue for slips like RUN-A391's and
found 32 more of several kinds: a filter on the wrong variable or
function, a value no script sets, an operator that breaks its ladder, a
missing speaker field. DEC-0431(1) asked for a value "the game's own data
shows is wrong" without saying which data counts.

Decision: (1) The evidence is the record's own script comment, its run
of siblings (same topic, speaker fields and disposition), or the lines
on the same clip number for other races, read against the values the
setting scripts assign (RaceCheck: PCRace 1-10; Main: Random100 0-100)
and the engine's first-match rule
(apps/openmw/mwdialogue/dialoguemanagerimp.cpp#DialogueManager::say).
(2) A row may change any field DEC-0431(6) and TOOL-0432 allow: a leaf
value, a whole filter, or a speaker field such as `speaker_faction`. (3)
No row may make another line unreachable; a fix that would needs the
owner. (4) A pattern repeated across many lines, such as a whole ladder
on the speaker's Reputation or every ReactionLow line, goes to the owner
rather than into the log, since it reads as a design choice. (5)
Threshold variety in Random100 ladders is tuning, not a slip. (6) A
comment that disagrees with a filter is not evidence on its own when the
line's text agrees with the filter; most such comments are stale
templates.

Rejected: logging every comment disagreement (about 890 remain after
name tidying, mostly design notes); fixing a shadowed ladder by swapping
its values, which mismatches the text's severity; a standing finder
check, since the masters never change and the `corrections` check
already proves every row.

Consequences: RUN-A394's 32 rows (35 rows, 48 lines with the twins). Its
open patterns are owner questions in STATUS.

## DEC-0434. The owner's rulings on repeated base-game slips (2026-10-22, extends DEC-0433)

Context: DEC-0433(4) sends a slip repeated across many lines to the owner.
RUN-A394 left five such patterns.

Decision: (1) Hostile greetings that test ReactionLow (or ReactionHigh)
`>= -2` test `ReactionLow <= -2`, as their comments and male clip lines
show; ReactionLow is 0 for a player in no rival faction, so `>= -2`
fired for nearly everyone. FactionRankDifference lines whose comment or
male clip line names a reaction follow. (2) The "heard of you" Hello
lines that test the speaker's Reputation, where their comments say
PCReputation, test PcReputation. The clothing lines that test the
speaker's Reputation stay. (3) A ladder whose milder rung comes first,
so the harsher line never plays, keeps its order and text; the mild
rung gets an upper bound in an empty filter slot (PcCrimeLevel >= 100
gains < 1000). The bound may only limit what the line already tests.
(4) 7324245462460320100 ("give up crime") tests PcCrimeLevel >= 100
with that bound, its Random100 test being the slip. (5) A wounds ladder
whose text speaks of the player's wounds tests PcHealthPercent, not the
speaker's HealthPercent. (6) A run that is the same as a ruled one on
the same clips takes the same fix, though the owner did not name it.

Rejected: leaving the patterns as vanilla, since the owner wants a
correct game; swapping a ladder's values, which mismatches the text;
capping a ladder whose text would then insult the better-dressed player
more harshly (two Dark Elf and Breton clothing ladders).

Consequences: RUN-A395, 101 rows (136 rows, 171 lines with the twins); 66
dead Hello lines now play and none becomes unreachable. Left for the
owner in STATUS: the Redguard female Attack `== 25` / `== 15` lines and
a few runs without evidence of the value meant.

## DEC-0442. Rulings from the player-sex run ps-p11 (2026-10-22, extends DEC-0390)

Context: two rereads of the lines judged `none` found 22 that gender
the player (RUN-A404). Two of them needed a call the rules did not
make.

Decision: (1) "lagarto", said to an Argonian player as an insult, is
"lagarta" for a female player (834231106227620177,
22110306541847621216). The feminine's other sense, a sly woman, only
sharpens the insult; this settles it as DEC-0390(5) asks. (2) A line with
all six filters used whose gendered word is a topic link is reworded
neutrally under DEC-0390(4) and loses the link, but only when the topic
stays learnable on the same path. Falura Llervu's 605882651780015993
became "Vamos a viajar tú y yo..." because her next greeting
(16538300371313719685 and its twin), which this line's journal stage
opens, links "viajar juntos" in both halves; the `en-drop` row in
`layers/core/links.tsv` names it.

Rejected: (1) A neutral reword of the "lagarto" barks ("reptil"): it
loses the race slur the English has. (2) Keeping "juntos" on the
six-filter line: a woman would hear it from a woman. (3) Freeing a
filter slot on that line: its filters are the quest's own and a
corrections row may only bound a test the line already makes (435).

Consequences: none for the tools; `linkmap-learnable` already checks
that a dropped link leaves the topic reachable.

## DEC-0443. A group said to the player counts her (2026-10-22, extends DEC-0388)

Context: a third random reread of the lines judged `none` found 3 misses
in 600, and a targeted reread on their patterns found 24 more. Their
largest group was a plural noun with "como tú" said to the player
("los forasteros como tú", "los zoquetes como tú"). The table judged it
both ways: "patanes como tú" got a twin ("tipas como tú"), "aventureros
como tú" was refuted as a generic plural, and the first targeted reread's
own instructions said such groups stay masculine.

Decision: (1) A plural noun or adjective with "como tú" (or "como usted")
said to the player counts her in the group, so it agrees with a female
player, in a neutral remark or an insult alike: "las forasteras como
tú", "aventureras como tú" (owner 2026-10-22). (2) The same holds when
the line places her in a group: "eres de esos amantes del lagarto"
becomes "de esas", "no eres de los nuestros" becomes "de las nuestras".
(3) A line that adds her to the speaker's mixed following keeps the
masculine: Almalexia's "te cuento entre los míos" means her people, not
her women. (4) Advice to the listener with an adjective on "te" ("te
vuelve rápido y estúpido", "te hace sentir fuertísimo") is a twin, as
the armor lines already were.

Rejected: (1) Only insults agree: the line between an insult and a
remark is a call each time, and a woman told "aventureros como tú"
still hears herself grouped as men. (2) Always masculine: it would undo
the "tipas como tú" twin and read wrong to a female player.

Consequences: `docs/briefs/player-sex-verdict.md` lists the group cases.
Run ps-p12 splits the 24 lines.

## DEC-0444. A rank written out about the player follows her sex (2026-10-22, extends DEC-0390 and DEC-0393)

Context: a fourth random reread found 4 misses in 600 lines, three of them
words about the player's rank. A targeted read on the pattern found 61
lines, plus some about her rank that the tables had judged both ways. Some
use the %PCRank tag ("eres %PCName el %NextPCRank"); others write the rank
out in the line ("Un conjurador del Gremio de Magos, veo", "eres gran
maestro", "te nombraré maestro del Gremio"). DEC-0390(6) and DEC-0393(4) settled the
tag but not a rank written out.

Decision: (1) A rank name written out in a line and said of the player
takes her sex, with its article and adjectives: "Una conjuradora del
Gremio de Magos", "eres gran maestra", "maestra del Gremio" (owner
2026-10-22). A rank with one form for both sexes ("aprendiz",
"archimagíster") changes only its article. Where Spanish has no settled
feminine ("factor"), the clause is reworded so nothing agrees with the
rank. (2) The %PCRank and %NextPCRank tags keep DEC-0390(6) and DEC-0393(4): the
tag prints the record's one name, so the words around it are reworded
("%PCName, %NextPCRank"). (3) A remark about "un %PCRank" that means her
counts, even when it sounds general ("No tengo tareas para un %PCRank"),
under the brief's third-person rule; a remark about other holders of the
rank does not ("A diferencia de un %PCRank de verdad").

Rejected: (1) Rewording around every written-out rank, to match the
stats screen: some lines turn stiff, and three twins already say
"maestra del Gremio". (2) Treating a written-out rank like the tag: the
tag cannot change, but text can.

Consequences: `docs/briefs/player-sex-verdict.md` lists the cases. Run
ps-p13 splits the lines, rereads the bare ranks that earlier none rows
kept under DEC-0390(6), and fixes the Ranis Athrys twin that still says "para
un %PCRank".

## DEC-0445. The female forms of the ranks, and whimsy that lands (2026-10-22, extends DEC-0444)

Context: DEC-0444(1) gives a rank written out about the player her sex, and
run ps-p13 and a greetings read of 162 lines use the female forms. Most
are regular ("gran maestra", "consejera", "espadachina"), but a few have
no settled feminine. 444's Context also says three twins "already say
'maestra del Gremio'"; that was wrong: none did, and run ps-p13 fixes two
of them (the third names the post, "el puesto de maestro del Gremio").

Decision: (1) The ranks whose feminine was in doubt take these forms
(owner 2026-10-22): Patriarch "matriarca" (the usual counterpart, and it
fits a temple led by Almalexia, "Mother Morrowind"); Curate "clériga";
Primate "primada"; Factor "factora"; "brujo" "bruja", read as a title,
not an insult, in a Mages Guild greeting; "padre de la Casa" "madre de la
Casa"; "caballero" "caballera" (DEC-0277(1)). Every other rank takes its
regular feminine. (2) With the rank agreeing, a twin restores what the
old avoidance dropped: the article and adjectives of the male line ("te
nombro nueva maestra del Gremio", "Eres la maestra del Gremio"). (3)
Whimsy is fine, since Morrowind's own English is odd and playful: a
coinage, a rank form or a turn of phrase may be playful too, as long as
it lands for a Spanish speaker, who should get the joke or the flavor
without stumbling over it (owner 2026-10-22).

Rejected: (1) Dropping the address for the doubtful ranks: it loses the
form of address the English has, and the feminines read fine in a world
where women hold these offices. (2) "sacerdotisa" for Curate and "dama"
for knight: other words, not the rank's own. (3) Sex-neutral rank
records so the stats screen agrees: the records are one per rank for
both sexes (DEC-0390(6)), and renaming every rank is a far larger change than
the mismatch costs.

Consequences: GUIDELINES.md "Names" says whimsy must land. The
player-sex verdict brief and the run addenda use the forms in (1).

## DEC-0447. Git is the archive; the logs hold only live rules (2026-10-22, amends DEC-0006, supersedes this file's append-only rule and plan/261020-0900/D8)

Rule: (1) The tree holds only what is in force. A superseded or dead
entry, a resolved board item, an old run row, an orphan evidence file, a
finished brief or a finished plan is deleted; git keeps it. Numbers stay,
gaps allowed. (2) Each entry and run has one token, `DEC-0447`,
`TOOL-0325`, `RUN-A392` (sub-item `DEC-0399(3)`), spelled the same in
headings, cites, comments, term rows and commits. (3) A reason is written
once, at the widest scope it is true for: a rule over many records here,
one term in its term row, one record in its `_note`, which is pinned to
the text it justifies (amends DEC-0006). (4) An entry is Rule, Why and Rejected
only. The plan is plan/261022-1259.

Why: the append-only logs passed 1 MB and cost each session about 70k
tokens before any work. Git already keeps every version, and one token per
entry makes it searchable. A reason stored once cannot drift between
copies.

Rejected: freezing the logs as read-never archives (grep keeps hitting
them); renumbering (breaks every cite in old commits); bare or one-letter
ids (collide with record ids and plain text); a sidecar notes table (a
second record identity, broken by INFO ids reused across topics).
