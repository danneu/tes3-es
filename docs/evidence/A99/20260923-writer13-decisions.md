# Writer 13 DECISIONS drafts (orchestrator numbers them)

## NNN. Dwemer ruin exteriors read "<Nombre>, Ruinas" on the map (2026-09-23)

Context: entry 242(3) renamed the exterior "Ruinas de Nchuleft" (English "Nchuleft Ruin") to "Nchuleft, Ruinas" so that `ShowMap Nchuleft` marks it. Two sibling Dwemer ruin exteriors kept the other shape, "Ruinas de Mzahnch" (English "Mzahnch Ruin") and "Ruinas de Mzuleft" (English "Mzuleft Ruin"), so the world map labelled three ruins of the same kind two ways. No English prefix literal was broken for them (the Mzuleft result scripts name the whole cell, `ShowMap "Mzuleft Ruin"`), so this is about a uniform map label, not coverage. Orchestrator call, 2026-09-23.

Decision: (1) The two exteriors are "Mzahnch, Ruinas" and "Mzuleft, Ruinas", the shape of "Nchuleft, Ruinas" and of the other "<Lugar>, <Parte>" cell ids (entry 239(1)). (2) Prose, books and signs keep natural word order: "las ruinas de Mzuleft" stays (entries 236(4), 239(4), 242(4)).

Rejected: reverting Nchuleft to "Ruinas de Nchuleft" for uniformity (it would lose `ShowMap Nchuleft`, entry 242(3)). Leaving the two as they were (three Dwemer ruins labelled two ways on one map).

Consequences: rename_cell.py --map scratch/20260923-writer13-t3-renames.tsv: 2 exterior cells, 2 result-script `ShowMap` literals (lugares dwemer, anteproyectos); 2 split files `git mv`'d. cell-parity 0, cell-refs 0. STATUS run A99.

## NNN. The class Enforcer is "Matón" (2026-09-23)

Context: the NPC class Enforcer was "Forzador" (Class name and description, STATUS A90), and the Nightblade description ("thieves, enforcers, assassins") and two lines followed it: Ienith 360515014277765678 ("their best enforcers") and mi oficio 63852583145327472 ("I am an enforcer. There are rules. The boss makes the rules. I enforce them."). "Forzador" is built on forzar, which in Spanish also means to rape, and a player reads that sense first. The other lines about the same people (TG_KillIenith 1212811031122027163 and 1448579441840710326, últimos rumores 2755722079225508269, trabajos 499230085676914328, English "the Camonna Tong's best enforcers") already said "los mejores matones de la Camonna Tong". Owner, 2026-09-23.

Decision: (1) The class is "Matón" (description "NPC Matón"); "enforcer" in prose is "matón"/"matones": "Soy matón.", "sus mejores matones", "ladrones, matones, asesinos a sueldo". (2) Term `enforcer.class` in terms/core. The word is shared, knowingly, with the Camonna Tong rank Tough ("Matón", entry 72) and the prose word for a thug (term thug.legacy): all three name a gang's hired muscle, and the Enforcers the player meets are Camonna Tong.

Rejected: "Forzador" (reads as "rapist"). "Ejecutor" (reads as "executioner", one who carries out death sentences). 

Consequences: 4 records (Class Enforcer name and description, Class Nightblade description, 2 dialogue lines); 3 spell-allow rows for forzador(es) removed; "matón" is not a topic id and prefixes none. STATUS run A100. The term's provenance is "partial" until this entry has a number: add it to `enforcer.class` decision_refs and set provenance to documented.

## NNN. Topic ids that were broken verb phrases or English-shaped passives become noun phrases where one serves (2026-09-23)

Context: a topic id is linked where a line contains it at the start of a word (apps/openmw/mwdialogue/keywordsearch.cpp:36-63), so a Spanish id that copies an English fragment forces every line that teaches it into the same shape. Five ids did: "malversado fondos" (English "embezzled funds"), a participle with no auxiliary, ungrammatical on its own, which forced "encontrar a quien ha malversado fondos" into Canctunian Ponius's thanks (STATUS A92); and four passives that STATUS A91 had to keep, "esposo fue asesinado" ("husband was murdered", Widow Vabdas), "sido infectado" ("been infected", Korst Wind-Eye), "secuestrada por cultistas" ("taken by cultists", Sason) and "fui expulsado" ("was cast out", Aesliip). Each quest was read in full (IC14 Ponius/Mossanon journals and both pledge topics; IL_WidowLand; Korst's greetings, "proteger a esta gente" and BM_WolfGiver; MV_CultistVictim; Aesliip's "mi historia").

Decision: (1) An id that no Spanish sentence can carry naturally is renamed to the noun phrase the lines can say: "fondos malversados" ("Gracias de nuevo por recuperar nuestros fondos malversados"), "asesinato de mi esposo" ("Si tienes pruebas del asesinato de mi esposo"; "El asesinato de mi esposo lo cometió un legionario"), "infectado" ("Tú, mi amigo, estás infectado"; "Sé que estos hombres lobo te dejaron infectado"). (2) An id that is already idiomatic Spanish stays. "fui expulsado" is how Spanish tells its own expulsion ("fui expulsado del colegio"), and Aesliip's three lines read naturally with it; "secuestrada por cultistas" is the Spanish quest name (MV_CultistVictim 0, "Secuestrada por cultistas", English "Kidnapped by Cultists"), and "¡Mi esposa ha sido secuestrada por cultistas!" is the ordinary Spanish exclamation for a kidnapping, where the agent is the news. (3) A journal line that says the same thing uses the same noun phrase where the English does ("lo encaré por los fondos malversados", "the embezzled funds"); a journal line with the English verb keeps the verb ("ha malversado fondos").

Rejected: "destierro"/"mi destierro" for "was cast out" (the lines would need "me condenó al destierro", heavier than the English). "cultistas" or "unos cultistas" for "taken by cultists" (Sason's own answers say "esos cultistas" and would link where the English does not, and "unos cultistas" is no label). "infección" for "been infected" (Korst's answers say "la infección" where the English does not link). "secuestro de mi esposa" (the greeting cannot carry it without an added sentence).

Consequences: 3 topics renamed with rename_topic.py (no AddTopic, no stubs: none of the old ids was an English id); 14 lines and journals for "fondos malversados" (STATUS A101); 8 for the other two (STATUS A102). topic-graph 0/0/0.
