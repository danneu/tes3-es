# Rebirth names: settled words

English = Spanish (kind or sense; example record; source). "term" marks a word in
`layers/rebirth/terms/collection.json`. "TD" is tamriel-data, "TR" tamriel-rebuilt.
A row whose English did not change keeps core's Spanish. When the mod renamed a record
(core_en and core_es are in names.tsv), translate the new English; reuse core's words, not its old name.
Sentence case. Races and demonyms lower case, House and tribe names capitalized.
Families in families.tsv that are parts of a person's name (alen, oran, aren, falas, meris and so on) or
letters inside another word ("guard" in Guardian, "lord" in Bonelord) need no term.

## 1. Pattern of a name with a colon

- "X: Left / Right" = "<piece> de X izq. / der.", the side always last (owner, 2026-12-22): "Hombrera de adamantio izq.", "Hombrera Indoril izq.", even where core has the side in the middle. "Righ" is a typo for Right.
- "Helm: Open" = "Casco abierto de X" (MR iron and steel open helms; term, from TD). Closed Helm = "Casco integral" (core).
- "Spell: Grade" = the spell, then the grade, no colon ("Resistir fuego mayor"; core).
- "Potion of X: Grade" = "Poción de x <grado>", no colon ("Poción de rejuvenecimiento barata"; MR_Rejuvenation_Bargain; core).
- "Person: Trade" keeps the colon ("Baissa: mercader"; core).
- "Companion: X" = "Compañero: x" (MR_Companion_Resist_Elements; term). The one spell label that keeps a colon: it names the target, as core's "Habilidad desatada: hacha" names the skill. A grade after it takes none: "Compañero: escudo mayor". Heal Companion = "Sanar compañero" (core).
- "Barrier: First ... Ninth" = "Primera barrera ... Novena barrera"; "Barrier: Fire / Frost / Shock" = "Barrera de fuego / de hielo / eléctrica" (core).
- "Touch: Creature / Humanoid" is a target, not a grade (new; no term).
- "Soul Gem: Black" = "Gema de alma negra"; Petty ínfima, Lesser menor, Common común, Greater mayor, Grand grande, Fake falsa (core; Black new).
- "[Ranged]" = "[distancia]" (core).

## 2. Grades

Spells (core; the grade agrees with the head noun)

- Weak = débil
- Lesser = menor
- Strong = superior
- Great, Greater = mayor (Fire Shield: Great was "feroz" in core as Fierce; now "mayor")
- Wild = desatado/a. A wild animal is "salvaje" (core)
- Variable (also "Variabl", trailing space) = variable
- Cruel = cruel
- Dire = horrendo/a
- Fierce = feroz
- Crushing = aplastante

Potions (core)

- Bargain = asequible
- Cheap = barata
- Standard = normal
- Quality = de calidad
- Exclusive = exclusiva
- Spoiled = podrida

## 3. Spells, potions, scrolls

- Fortify <skill or attribute> = Fortalecer <x>. Core's spells say "Fortalecer habilidad acrobacias" (fortify skill spells): keep it on those ids. A potion is "Poción de fortalecer acrobacias <grado>" (core)
- Resist = resistir; X Resistance (potion) = resistencia a x; Weakness to = debilidad a (core)
- Restore restaurar; Absorb absorber; Drain drenar; Detect detectar; Command dominar; Frenzy enfurecer; Paralyze paralizar; Burden sobrecarga; Feather levedad; Slowfall caída lenta; Jump salto; Open apertura; Noise ruido; Sanctuary santuario; Chameleon camaleón (core)
- Blind = cegar (the spell); Blindness ceguera (core / TD)
- Rising Force = levitación; Shadow = sombra; Reflect = reflexión on a potion, reflejo on a spell (core)
- Elements = elementos: "Resistir elementos mayores" (the grade agrees in number), "Debilidad a los elementos", "Poción de los elementos barata", "Flecha de los elementos" (MR_Resist_Elements; term, new)
- Elemental = elemental; Elemental Bolt "rayo elemental" (MR_Elemental_Claymore; term, from TD). The spell Elemental Burst = "Explosión elemental" (TD); core's scroll of the same name keeps "Pergamino de explosión: fuego"
- Ward = amparo: Fire Ward "Amparo de fuego", Frost Ward "Amparo de hielo", Shock Ward "Amparo eléctrico" (MR_Fire_Ward; term, from core's "Amparo de Eleidon"). Shield stays "Escudo", Warding "protección"
- Rejuvenate, Rejuvenation = rejuvenecimiento (MR_Rejuvenation_Bargain; term, from TD)
- Mending = sanación (Glove of Mending; TD)
- Iron Skin = piel de hierro; Diamondskin = piel de diamante; Quicksilver = azogue (MR_Potion_Iron_Skin_Cheap; new / core)
- -ball = bola; -bloom = brote; Firebite = mordisco de fuego (core)
- Burning / Freezing / Shocking / Poisonous Touch = toque ardiente / gélido / electrizante / venenoso (core)
- Poisonous Cloud = nube venenosa (TD); core's old name on that id was Toxic Cloud, "Nube tóxica"
- War Cry = grito de guerra (TD); Battle Cry = grito de batalla (new)
- Tome of X = Tomo de x (MR_Tome_Alteration; term, from TD)

## 4. Elements on gear

- Fire = de fuego; Flame = de llamas; Frost = de hielo; Shock and Lightning as a modifier = eléctrico/a; Poison = de veneno; Viper = de víbora; Shard = de esquirlas; Spark = de rayos (core)
- Flaming = llameante; Freezing = gélido/a; Shocking = electrizante; Poisonous = venenoso/a (MR_Flaming_Scythe; TD / core)
- Fireguard, Flameguard = guardafuegos; Frostguard = guardahielos; Poisonguard = guardaveneno; Shockguard = guardaelectricidad, as an adjective on a ring, shield or gauntlet: "Anillo guardafuegos" (MR_Ring_Fireguard; core)
- God's Fire / Frost / Shock = fuego / hielo / electricidad de dios (MR_Silver_Arrow_Gods_Fire; core, whose God's Spark is "Chispa de dios")
- Righteous Fire = fuego justiciero (MR_Righteous_Fire_Bow; term, new)
- Divine Lightning = rayo divino (MR_Divine_Lightning_Bow; term, new)
- Waning Fire / Frost / Shock = fuego / hielo / electricidad menguante (MR_Mail_Waning_Fire; term, new)

## 5. Weapons

- Longsword espada larga; Shortsword espada corta; Broadsword espada ancha; Claymore mandoble; War Axe hacha de guerra; Battle Axe hacha de batalla; Halberd alabarda; Club garrote; Spear lanza; Staff bastón; Throwing X = x arrojadizo/a; Bolt virote (core)
- Longspear = lanza larga (MR Daedric Longspear; term, from TD)
- Rapier = estoque (Iron Rapier; term, from TD). Saber = sable (Silver Saber; new)
- Scythe = Segadora (MR_Flaming_Scythe, a dai-katana mesh; term, from core's Steel Flamescythe)
- Weapon-shape suffixes -blade cuchilla, -sword espada, -skewer Espiga, -cleaver Partidora, -mauler Almaina, -slayer Mandoble, -star estrella (Imperial Flameslayer; core)
- Dwarven = enano/a; Dwemer = dwemer. The mod renames Dwarven weapons to Dwemer: write "dwemer" (Dwemer Halberd "Alabarda dwemer"; core words)
- Dwemer Crystal = de cristal dwemer (MR_Dwemer_Crystal_Mace; term, new). Glass stays "vidrio"
- Infernal = infernal (MR_Infernal_Spear; term, from TD)
- Piercing = perforante (MR_Piercing_Spear; term, new)
- Shattering = destrozador/a (MR_Shattering_Spear; term, new)
- of Corrosion = de corrosión (MR_Iron_Arrow_Corrosion; term, from TD)
- of Smiting = de impacto (MR_Smiting_Club; core)
- Training = de entrenamiento (MR_Training_Mace; term, from TR)
- Holy = sagrado/a; Sacred = sacro/a, since both are arrows here; Blessed = bendito/a; Saintly = celestial (MR_Silver_Arrow_Holy, MR_Sacred_Arrow; core, Sacred new)
- Corkbulb = de bulbo de corcho; Adamantium adamantio; Orcish orco/a; Nordic nórdico/a (core)

## 6. One-word item names (suffixes)

Write one Spanish compound or "noun de x", by the suffix. Core and TD give the pattern; the marked ones are new.

- -bane = Perdición: Firebane "Perdición ígnea", Frostbane "Perdición gélida", Shockbane "Perdición eléctrica", Poisonbane "Perdición venenosa", Nightbane "Perdición nocturna" (MR_Firebane; core scrolls, TD rings)
- -fang = Colmillo de x (MR_Coldfang_W; core Stormfang)
- -heart = Corazón de x (MR_Coldheart; TD)
- -fist = Puño de x; Shockfist "Puño eléctrico" (MR_Firefist; TD)
- -tip = Punta de x; Shocktip "Punta eléctrica" (MR_Firetip; TD Embertip)
- -hide, -skin = Piel de x (MR_Wyrmhide; core)
- -song = Canto de x (MR_Frostsong; new)
- -string = Cuerda de x (MR_Shadowstring; new)
- -strike = Golpe x (Thunderstrike "Golpe de trueno"; new)
- -weaver = Teje- (MR_Fireweaver "Tejefuegos"; TD Tejearenas)
- -stealer = Roba- (MR_Lifestealer "Robavidas"; TD)
- -breaker = Rompe- (Willbreaker "Rompevoluntades"; core)
- -seeker = Busca- (Truthseeker "Buscaverdades"; TD)
- -eater = Devora-, Come-, Traga- (Flesheater "Devoracarne"; core)
- -guard, -warder, -keeper = Guarda- (Voidguard "Guardavacío", Ashguard "Guardacenizas", Gravewarder "Guardatumbas", Oathkeeper "Guardajuramentos"; core, TD)
- -ward = Amparo x (Spellward "Amparo contra hechizos", Curseward "Amparo contra maldiciones"; core Stormward). Not "Guarda-": it would meet Spellkeeper
- -caller = Invoca- (MR_Flamecaller "Invocallamas", Stormcaller's Helm "Casco del invocatormentas"; new, from TD "invocador")
- -binder = Ata- (Spellbinder "Atahechizos"; new)
- -walker = Camina- (Voidwalker "Caminavacíos"; TD Cloudwalker "caminanubes"). Icewalker "Caminahielos", Frostwalker "Caminaescarcha", to keep them apart. A bonewalker is still "andahuesos"
- -bringer = Trae-; -bearer = Porta- (Lightbringer "Traeluz", Lightbearer "Portaluz"; new)
- -crusher = Tritura-; -cutter = Corta- (Lockcrusher "Trituracerrojos", Bonecutter "Cortahuesos"; new)

## 7. Armor and clothing

- Helm, Helmet casco; Cuirass coraza; Greaves grebas; Pauldron hombrera; Gauntlet guantelete; Bracer brazal; Glove guante; Boots botas; Tower Shield, Towershield escudo torre; Targe rodela; Mail cota (core). Slave's Bracer = Esposa (core)
- Cuff of Horny Fist is "Brazal de tela del puño córneo izq. / der." (left cloth horny fist bracer; core's words, side last). Do not write "Puño del puño"
- Leggings = Perneras (MR_Iron_Leggings, in the boots slot; term, new). "Perneras de piel nórdica"
- Cap = gorro (MR_Cap_Vigor; term, from TD)
- Headwrap = turbante (MR_Headwrap_Closed; new): "Turbante de cuero", "Turbante de cuero abierto"
- Breastplate, Chestplate, Chest of X, and Plate as a cuirass = Peto (MR_Sacrificial_Plate; term, from core's Chest of Fire). Plate on a table = Plato. "Gah-Julan Bonemold Plate Helm" is a helm of plate: "de placas"
- Husk = Caparazón (MR_Aquatic_Husk; term, new sense)
- Hide as a cuirass = Piel (MR_Hunters_Hide; TD "Piel del cazador")
- Garb = Ropaje (MR_Alads_Garb; term, from TR)
- Embrace = Abrazo (MR_Ravens_Embrace; term, from TD)
- Visage = Faz (MR_Kurogs_Visage; TD)
- Cloak = Capa (MR_Arcane_Cloak; term, new)
- Vest = chaleco; Gambeson = gambesón (Hunter's Vest; TD / new)
- Sash = fajín (TD); Girdle = ceñidor (core); Cinch = cincho (Acolyte's Sash, MR_Cinch_Bonewalkers; Cinch new)
- Tribal Shield = Escudo tribal Ahemmusa (MR_Shield_Ahemmusa; term, new)
- Duke's Guard on armor = de la Guardia del duque (MR_Duke_Guard_Boots; from core's NPC)
- of Nimbleness soltura; Fortitude fortaleza; Vigor vigor; Righteousness rectitud (core). Vitality vitalidad; Resilience aguante (new)
- Nordic Wool = de lana nórdica (TD); core's old "común" names go

## 8. Creatures

Order: noun, kind, grade ("Atronach de fuego impuro", "Centurión araña avanzado").

- Tainted = impuro/a (MR_Tainted_Scamp; term, from core's cell "Ilunibi, Médula Impura")
- Putrid = pútrido/a (MR_Putrid_Lich; term, from TD)
- Corrupt, Corrupted = corrompido/a (MR_Corrupt_Ash_Slave; term, from TD)
- Summoned = invocado/a (scamp_summon; term, from TD)
- Advanced avanzado (core); Blighted infestado; Diseased enfermo; Dead muerto (core)
- Ranched = de rancho (netch_bull_ranched; term, from core dialogue); Domesticated = domesticado (MR_Shalk_Friendly; new)
- Runt, Stunted = enclenque (MR_Clannfear_Runt, MR_Stunted_Scamp; TD "Bribón enclenque", the same mesh)
- Centurion Archer / Sphere / Spider = Centurión arquero / esfera / araña (core); Blademaster = espadachín (MR_Centurion_Blade; term, new); Guardian = guardián; Giant = gigante; Miner = minero; Drone = obrero; Overlord = supremo (MR_Centurion_Overlord; new)
- Silver Saint = santo plateado (MR_Silver_Saint; term, from core's "Santo dorado")
- Earth Atronach = atronach de tierra (MR_Earth_Atronach; term, from core's pattern)
- Dremora Lord = señor dremora; Draugr Deathlord = Señor de la muerte draugr (MR_Draugr_Deathlord; core's Bonelord pattern)
- Dwarven Spectre espectro enano (core); Wraith aparición enana (core word); Phantom fantasma enano; Ghast espanto enano (MR_Dwarven_Ghast; new). Four different words for four creatures
- Skeleton Champion / Warrior / Archer / Mage = Esqueleto campeón / guerrero / arquero / mago (core, Mage new)
- Jotun = jotun (MR_Jotun_01; term, new); Berserker = berserker (core)
- Voriplasm = voriplasma (MR_Voriplasm; term, new)
- Shambles = Despojo (MR_Shambles, a walking pile of bones; new)
- Longhorn = Cornilargo (MR_Longhorn, a beetle; new)
- Rockcrab = Cangrejo de roca; Slaughtershark = Tiburón carnicero (new, from core's "Pez carnicero")
- Wormmouth = bocagusano (MR_Wormmouth; term, from TD); Frost Monarch = Monarca de hielo (TD)
- Bear Cub osezno; Wolf Cub lobezno (MR_Animal_Bear_Cub; plain Spanish)
- Swamp X = de los pantanos; Ash X = de ceniza (MR_Swamp_Scrib; TD, core)

## 9. People

- Guard guardia; Guard Captain capitán de la guardia; Elite Guard guardia de élite; Duke's Guard guardia del duque; Sharpshooter Guard guardia francotirador; Imperial Archer arquero imperial (core)
- Ordinator ordenanza; Elite Ordinator ordenanza de élite; Buoyant Armiger Boyante Armiger (core)
- Dead X = X muerto/a, by the sex of the body: Dead High Elf "Alta elfa muerta" (the English no longer says a plain body, so not "Cadáver"; TD)
- Names on -the- and hyphens follow the person's sex (GUIDELINES)

## 10. Things, places, keys

- Key to X's Chest = Llave del cofre de X; Key to X Tomb = Llave de la tumba de X; X Slave Key, Key for X Slaves = Llave de esclavos de X (core)
- Tomb tumba; Burial sepulcro; Barracks barracones; Armory armería; Manor feudo; Tradehouse taberna; Canton cantón (core). Vault = caja fuerte or banco when core names that cell so, else bóveda (TR); check the cell
- X Ore Vein = Veta de x; Diamond Ore Vein "Veta de diamantes" (rock_ebony_01; core)
- Trading Card = Carta coleccionable: San / Santa X (MR_Card_Rilms; term, new). Santa: Meris, Rilms, Seryn. San: Aralor, Delyn, Felms, Llothis, Nerevar, Olms, Roris, Veloth, Vivec
- Dwemer Card = Carta dwemer: <signo> (MR_Dwemer_Card_Lady; term, from TD). Core's signs: El Aprendiz, El Atronach, La Doncella (The Lady), El Señor, El Amante, El Mago, La Serpiente, La Sombra, El Corcel, El Ladrón, La Torre, El Guerrero
- Coin = moneda (core; no series here)
- Schematic: core has both "Esquemas" and "Bosquejos" (misc_dwrv_artifact20, misc_dwrv_artifact40): keep the word core has on that id
- Crime and Punishment I-VI = Crimen y castigo I-VI (MR_Imp_Law_Book_01; term, new)
- Log = registro (prison, visitors, shipping; TD); diario when one person writes it (core "Diario de Starlover")
- Note to / from = Nota para / de; Letter to / from = Carta para / de; Contract contrato; Deed escritura (core)
- Supply Chest = Cofre de abastos de x (MR supply chests; new). Core's "Cofre de equipo" is Equipment Chest
- Sconce = Soporte para antorcha (flgLightSconce01Off01a; TD); Gate = portón (core); Ashpit = Foso de cenizas (MR_Ashpit_01; TD); Dwemer Crank = Manivela dwemer
- To X Canton (Vivec teleport buttons) = Al cantón X, as a place to go: "Al Cantón de San Olms" (MR_Vivec_Teleport_Button_04; core's cantón names)
- Redware barro rojo; Limeware barro; Silverware de plata; Glass (a dish) de vidrio; Goblet cáliz; Tankard pichel; Pitcher jarro; Pot vasija; Platter bandeja; Plate plato (core)
- Trader mercader; Smith herrero/a; Alchemist alquimista; Pawnbroker prestamista; Armorer armero/a; Clothier ropero/a (core)

## 10b. Words the pilot settled (2026-12-23)

- of Xbloom on ammunition = de brote x: "Flecha de hierro de brote de fuego / de brote de hielo / de brote venenoso / de brote eléctrico"
- Flame / Shard / Spark / Viper before Arrow, Bolt or Dart = de llamas / de esquirlas / de rayos / de víbora, after the material: "Virote de hierro de esquirlas"
- Hardened = endurecido (Hardened Iron Bolt "Virote de hierro endurecido")
- -scale = Escama de x; -bond = Vínculo de x; -rend = Desgarro de x; -vein = Vena de x; -sucker = Chupa- (one-word item names)
- Flame-Eater, Frost-Eater = tragafuegos, tragahielos; Fireguard as a noun's modifier stays "guardafuegos"
- Ghostwalker = Caminante fantasmal; Glimmer, Glimmering = titilar, titilante; Grim = siniestro
- Goods (a trader's locked stock) = mercancías; Den of beasts = guarida; Bedroom dormitorio; Desk escritorio; Closet armario
- A "Key to X Door(s)" drops the door where core does: "Llave de la tumba de Arano"
- A spell that differs from a core spell only by the English possessive takes an article: Endus' Wrath "La cólera de Endus", beside core's "Cólera de Endus"
- A sign with a cell row copies its trade in the row's title case ("Ereesei: Herrera"); a sign no cell names has the trade in lower case ("Elegal: mercader")
- Soot-Scale = Escama-de-Hollín; Mebestien Ence = Mebestian Ence (core's name); Stand-In-Shallows and MR_Stands_In_Shallows = Permanece-en-los-Bajíos; Hides-In-Trees = Se-Oculta-en-los-Árboles; Olyf the Flatfooted = Olyf el Pies Planos

## 11. Least sure (pick, rejected, why)

1. Leggings = Perneras. Rejected: Grebas (that is Greaves) and Botas. They fill the boots slot, so a player may expect footwear.
2. Tainted = impuro/a. Rejected: corrompido, which Corrupt needs. Core's cell name decides it, but "impuro" is milder than the English.
3. Trading Card = Carta coleccionable. Rejected: Estampa, the natural word for a saint's card, but a devotional print.
4. Shattering = destrozador/a. Rejected: quebrantador/a, which is core's name for Sunder.
5. Righteous Fire = fuego justiciero. Rejected: fuego justo, which reads as "fair".
6. Scythe = Segadora. Rejected: TD's Guadaña. Core uses Segadora for the same mesh, but only as a suffix word.
7. Dwarven Ghast = Espanto enano, Phantom = Fantasma enano. Rejected: Espectro for either, taken by Spectre. Core also uses Fantasma for Ghost.
8. Centurion Drone = Centurión obrero. Rejected: zángano, which means an idler. The spider throws shock balls and nothing in the mod says what its work is.
9. Shambles = Despojo. Rejected: Osamenta. The mod has no text about it.
10. Companion: X = "Compañero: x". Rejected: "X a compañero", closer to Spanish but further from core's "Sanar compañero".
