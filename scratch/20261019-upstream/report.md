# Upstream-identical Spanish text

Baseline: upstream community translation at commit 58e569ca (snapshot in the drift tree). Current: working tree `src/` at measurement time. Match key: (plugin, record type, id); DialogueInfo by info id, so topic renames and file moves do not matter; cells by their file index within the plugin cell directory (cells were renamed; both trees hold 2813 and 2813 cell name fields). Empty text is skipped. Weights: English words from `tmp/aligned.tsv` where the row exists, else Spanish words. Identical means byte-identical string. New means no upstream field (or an empty one).

## Headline

| Category | fields | identical | changed | new | words | identical w | changed w | new w | identical % by words | identical, 1-3 words |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Birthsign names | 13 | 12 | 1 | 0 | 26 | 24 | 2 | 0 | 92.3% | 12 |
| Book names | 635 | 133 | 502 | 0 | 2468 | 419 | 2049 | 0 | 17.0% | 85 |
| Book text | 632 | 39 | 593 | 0 | 321509 | 1438 | 320071 | 0 | 0.4% | 0 |
| Cell names | 2551 | 2353 | 198 | 0 | 9854 | 8918 | 936 | 0 | 90.5% | 1009 |
| Class names | 82 | 65 | 17 | 0 | 107 | 67 | 40 | 0 | 62.6% | 65 |
| Creature names | 396 | 153 | 243 | 0 | 756 | 238 | 518 | 0 | 31.5% | 146 |
| Descriptions (MagicEffect/Skill/Class/Race/Birthsign) | 258 | 114 | 144 | 0 | 8332 | 2246 | 6086 | 0 | 27.0% | 16 |
| Dialogue: Greeting | 4105 | 383 | 3711 | 11 | 90842 | 3291 | 87454 | 97 | 3.6% | 83 |
| Dialogue: Journal | 4601 | 330 | 4265 | 6 | 102860 | 1911 | 100838 | 111 | 1.9% | 68 |
| Dialogue: Persuasion | 485 | 31 | 454 | 0 | 5797 | 176 | 5621 | 0 | 3.0% | 13 |
| Dialogue: Topic | 17094 | 863 | 16086 | 145 | 540705 | 7991 | 525629 | 7085 | 1.5% | 136 |
| Dialogue: Voice | 6075 | 3071 | 2931 | 73 | 35519 | 14855 | 20580 | 84 | 41.8% | 1363 |
| Faction names | 27 | 27 | 0 | 0 | 63 | 63 | 0 | 0 | 100.0% | 25 |
| Faction rank names | 204 | 119 | 85 | 0 | 257 | 143 | 114 | 0 | 55.6% | 111 |
| GameSetting strings | 1066 | 634 | 408 | 24 | 3587 | 1825 | 1642 | 120 | 50.9% | 487 |
| Item names | 4526 | 1344 | 3182 | 0 | 10976 | 2501 | 8475 | 0 | 22.8% | 1140 |
| NPC names | 3041 | 2889 | 152 | 0 | 5284 | 4949 | 335 | 0 | 93.7% | 2872 |
| Race names | 10 | 6 | 4 | 0 | 15 | 6 | 9 | 0 | 40.0% | 6 |
| Region names | 16 | 16 | 0 | 0 | 65 | 65 | 0 | 0 | 100.0% | 6 |
| Spell names | 1065 | 169 | 896 | 0 | 2564 | 306 | 2258 | 0 | 11.9% | 158 |
| **All** | 46882 | 12751 | 33872 | 259 | 1141586 | 51432 | 1082657 | 7497 | 4.5% | 7801 |

Of fields present in both trees: 12751 of 46623 identical (27.3% by fields), 51432 of 1134089 words (4.5% by words). Upstream fields no longer present or now empty: 2381 fields.

English word counts were missing (Spanish words used) for: Birthsign names 13, Book names 208, Book text 208, Cell names 2551, Class names 82, Creature names 90, Descriptions (MagicEffect/Skill/Class/Race/Birthsign) 258, Dialogue: Topic 211, Faction names 27, Faction rank names 204, GameSetting strings 1054, Item names 906, NPC names 517, Race names 10, Region names 16, Spell names 44.

## Reviewed-unit coverage of identical Dialogue and Book text

A record counts as inside a reviewed unit when its id appears in a `tmp/prose/<unit>.tsv` report of a non-voice unit of `tables/prose-plan.tsv` (the reports are the local extraction output, so they show membership, not outcome). Voice units are optional and were never run.

| Category | identical | in reviewed unit | only in a voice unit | in no unit |
|---|--:|--:|--:|--:|
| Dialogue: Journal | 330 | 330 | 0 | 0 |
| Dialogue: Topic | 863 | 793 | 0 | 70 |
| Dialogue: Greeting | 383 | 368 | 0 | 15 |
| Dialogue: Persuasion | 31 | 31 | 0 | 0 |
| Dialogue: Voice | 3071 | 26 | 0 | 3045 |
| Book text | 39 | 37 | 0 | 2 |

Outside every unit report, excluding Voice: 87 records (Topic/Greeting lines and two or three non-prose books: the N'Gasta Magic Cards gibberish and blank paper scrolls). Caveat: tmp/prose holds the last local extraction, which may skip twins and lines a run deduplicated, so these 'in no unit' records are not proof that nobody reviewed them. All ids are in outside-units.txt.

## Identical short fields (1-3 Spanish words)

| Category | identical | of which 1-3 words |
|---|--:|--:|
| Birthsign names | 12 | 12 |
| Book names | 133 | 85 |
| Book text | 39 | 0 |
| Cell names | 2353 | 1009 |
| Class names | 65 | 65 |
| Creature names | 153 | 146 |
| Descriptions (MagicEffect/Skill/Class/Race/Birthsign) | 114 | 16 |
| Dialogue: Greeting | 383 | 83 |
| Dialogue: Journal | 330 | 68 |
| Dialogue: Persuasion | 31 | 13 |
| Dialogue: Topic | 863 | 136 |
| Dialogue: Voice | 3071 | 1363 |
| Faction names | 27 | 25 |
| Faction rank names | 119 | 111 |
| GameSetting strings | 634 | 487 |
| Item names | 1344 | 1140 |
| NPC names | 2889 | 2872 |
| Race names | 6 | 6 |
| Region names | 16 | 6 |
| Spell names | 169 | 158 |

## Sample: 15 identical dialogue lines (seed 1, lines of 6+ words)

- Morrowind DialogueInfo 1038579781787315855 [Dialogue: Voice]
  - EN: Are you a herder, or am I mistaken?
  - ES: ¿Eres un pastor, o me equivoco?
- Morrowind DialogueInfo 27441813594421757 [Dialogue: Voice]
  - EN: Leave, before I call the guards!
  - ES: ¡Vete, antes de que llame a los guardias!
- Morrowind DialogueInfo 98266831758322239 [Dialogue: Voice]
  - EN: You prey on the weak. There is no honor in this.
  - ES: Atacas a los débiles. No hay honor en eso.
- Morrowind DialogueInfo 79552494210157123 [Dialogue: Topic]
  - EN: Why do you bother us? We don't like you. Go away.
  - ES: ¿Por qué nos molestas? No nos gustas. Márchate.
- Morrowind DialogueInfo 610152341544129580 [Dialogue: Voice]
  - EN: Let me guess. You were robbed and dressed in those ridiculous clothes.
  - ES: Déjame adivinar. Te han robado y vestido con esa ridícula ropa.
- Bloodmoon DialogueInfo 2445043123276514407 [Dialogue: Voice]
  - EN: Can't a girl get a break?
  - ES: ¿No puede una chica tomarse un descanso?
- Morrowind DialogueInfo 14568195802742316846 [Dialogue: Voice]
  - EN: Come on. I haven't got all day you know.
  - ES: Vamos. Sabes que no tengo todo el día.
- Bloodmoon DialogueInfo 78134240255386497 [Dialogue: Journal]
  - EN: I have completed the Gift of Winds ritual.
  - ES: He completado el ritual del Presente de los Vientos.
- Morrowind DialogueInfo 2416218459903226761 [Dialogue: Voice]
  - EN: If you value your freedom you'll mend your ways, thief.
  - ES: Si valoras tu libertad enderezarás tu rumbo, ladrón.
- Morrowind DialogueInfo 59614345236217740 [Dialogue: Journal]
  - EN: Odral Helvi thanked me for killing the farmers.
  - ES: Odral Helvi me dio las gracias por matar a los granjeros.
- Morrowind DialogueInfo 2252110449119965289 [Dialogue: Voice]
  - EN: A healer can tend your wounds.
  - ES: Un sanador puede remediar tus heridas.
- Morrowind DialogueInfo 23345235203264622121 [Dialogue: Greeting]
  - EN: I shall always be grateful, Nerevarine. I will try to be a good ashkhan to the Erabenimsun.
  - ES: Siempre te estaré agradecido, Nerevarine. Intentaré ser un buen ashkhan para los Erabenimsun.
- Morrowind DialogueInfo 31017194363236531975 [Dialogue: Voice]
  - EN: There is no time for talk with you.
  - ES: No hay tiempo para hablar contigo.
- Morrowind DialogueInfo 199641425381905494 [Dialogue: Topic]
  - EN: Yes, I will free the others. Soon we will return to Black Marsh.
  - ES: Sí, liberaré a los demás. Pronto volveremos al Pantano Negro.
- Morrowind DialogueInfo 727929417347325045 [Dialogue: Voice]
  - EN: I surrender! I surrender! Hah-hah-hah-hah-hah!
  - ES: ¡Me rindo! ¡Me rindo! ¡Ja, ja, ja, ja, ja!

## Sample: 5 identical book paragraphs (seed 1)

- Morrowind Book bk_gnisiseggmineledger
  - EN: <DIV ALIGN="LEFT"><FONT COLOR="000000" SIZE="3" FACE="Magic Cards"><BR>\r\nZebdusipal    4 eggs<BR>\r\nShanud    9 eggs<BR>\r\nMausur    5 eggs<BR>\r\nKummi    6 eggs<BR>\r\n
  - ES: <DIV ALIGN="LEFT"><FONT COLOR="000000" SIZE="3" FACE="Magic Cards"><BR>
Zebdusipal    4 huevos<BR>
Shanud    9 huevos<BR>
Mausur    5 huevos<BR>
Kummi    6 huevos<BR>
- Morrowind Book bk_NGastaKvataKvakis_c
  - EN: (paragraph counts differ; English start)
  - ES: ¡N'Gasta! ¡Kvata! ¡Kvakis! ahkstas so novajxletero (oix jhemile)  so Ranetauw. Ricevas gxin pagintaj membrauw kaj aliaj individuauw, kiujn iamaniere tusxas so raneta aktivado. En gxi aperas informauw unuavice pri so lokauw  so cxiumonataj kunvenauw, sed nature ankoix pri aliaj aktuasoj aktivecauw so societo. Ne malofte enahkstas krome plej diversaspekta materialo eduka oix distra.
- Morrowind Book bk_NGastaKvataKvakis_o
  - EN: (paragraph counts differ; English start)
  - ES: ¡N'Gasta! ¡Kvata! ¡Kvakis! ahkstas so novajxletero (oix jhemile)  so Ranetauw. Ricevas gxin pagintaj membrauw kaj aliaj individuauw, kiujn iamaniere tusxas so raneta aktivado. En gxi aperas informauw unuavice pri so lokauw  so cxiumonataj kunvenauw, sed nature ankoix pri aliaj aktuasoj aktivecauw so societo. Ne malofte enahkstas krome plej diversaspekta materialo eduka oix distra.
