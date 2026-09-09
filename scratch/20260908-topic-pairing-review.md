# Missing-topic pairing audit (2026-09-08)

Read-only investigation after run44, against source commit e3fd3092 and
bookkeeping commit 913a8f96. No translation or pairing rule changed.

## Findings

Of 2102 live Spanish topic names, 2030 have at least one paired English name
and 72 have none. This measures pairing availability, not pairing correctness
or engine link coverage. All 72 have response signatures.

Replaying the structural fallback's actual candidate pool classifies 68 as
tied best candidates, two as below the 50% overlap threshold, and two as having
no remaining signature overlap. Ties are checked before the threshold; these
categories describe the first refusal, not mutually exclusive underlying causes.
The table below preserves the full tied-best set for each missing topic.

The candidate pool excludes English topics claimed by shared INFO IDs or by
identical topic names. It is built once before structural matching. English
topics paired later by structural matching remain competitors; recomputing the
pool from all final pairs would incorrectly make 16 failures appear eligible.
See scripts/align.py pair_topics and scripts/topic_collisions.py english_ids.
The matching signatures contain no filesystem paths: the Spanish filename
sanitizer change is not the cause of these failures.

## nieve / snow

Read all five responses in Bloodmoon English topic snow and Spanish topic
nieve (src/Espanol - Bloodmoon/24_Dialogue/0835_nieve.json).

| Context | English INFO | Spanish INFO | Cell filter EN -> ES |
| --- | --- | --- | --- |
| Falco: snow will not stop work | 22977315761337810804 | 216663595159621819 | empty -> empty |
| All-Maker gift, tracking and shelter | 1918416951124910957 | 2282428527242357037 | Skaal Village -> Poblado Skaal |
| Exporting snow | 4746186191920024540 | 32130196042379631952 | Fort Frostmoth -> Fuerte Frostmoth |
| Already plenty here | 2580132341664912021 | 89052985217478846 | Raven Rock -> Roca del Cuervo |
| White and wet | 241786553612023324 | 6610699023728767 | Solstheim -> Solstheim |

All five INFO IDs were regenerated. With untranslated structural comparisons,
only Falco and Solstheim match: 2/5, tied with Captain Carius and also below
threshold. info_sig treats speaker_cell as translation-invariant, although
rename_cell.py explicitly maintains translated dialogue cell filters.

A research-only substitution of exactly the three observed cell names makes
snow the unique best remaining candidate with 5/5 signatures; six other topics
share 4/5. This supports investigating validated cell-name correspondence as a
recovery mechanism. It does not authorize dropping cell filters, guessing
translations, lowering the threshold, or changing global alignment now.

Run44's zero findings therefore did not assess snow/nieve. Its source-settled
species exception remains valid from manual full-context review (DECISIONS 117).
Generic Solstheim weather dialogue exists; do not call nieve speaker-ineligible.

## Next increment

Expose structural pairing failure reasons and candidate overlap counts in the
read-only diagnostic, retaining the existing unmapped_topics list and refusing
to infer a winner for ties. Exercise regenerated IDs, translated cell filters,
ambiguous shared-speaker topics and the candidate-pool behavior above. Replay
run44 and the run39 ancestry defect before considering a recovery rule.

After that, evaluate cell-name correspondence with explicit provenance and
ambiguity handling. Snow is a useful acceptance case; snow bears/snow wolves
and the six-way custom-fur-armor tie are useful counterexamples. A cell fix
cannot be assumed to resolve structurally identical topics. Keep enforcement
and agent launch automation deferred.

## Validation and evidence

Research script and full snapshot: tmp/topic-pairing-audit/{inspect.py,report.json}.
The script reads source/master topic trees, replays the fallback and writes only
its research report. No alignment or source publication occurred. Existing
run44 required checks remain passing with no stale inputs or changed logs via
just run-checks --status tmp/runs/run44/checks1. The implementation is unchanged;
the existing 293-test suite was not rerun for this documentation-only increment.

## Complete missing-topic inventory

Candidate names below are structural suggestions, not approved translations.

| Spanish topic | First refusal | Best overlap | Best remaining English candidates |
| --- | --- | --- | --- |
| a quién puedes creer | tied best candidates | 2/2 | Shrine of the Dead; whom you may trust; Dark Brotherhood; High Ordinators; Queen Mother; Royal Guard; author |
| alcohol | tied best candidates | 1/43 | Captain Carius; booze |
| alguna idea | tied best candidates | 1/1 | King Llethan's death; some understanding; Dark Brotherhood; High Ordinators; Queen Mother; Royal Guard |
| amenaza para nuestra monarquía | tied best candidates | 2/2 | threat to our monarchy; bit of misinformation; see us dead |
| Arboleda Brodir | tied best candidates | 1/1 | barbarian's sad tale; Brodir Grove |
| armadura a medida | tied best candidates | 1/1 | adamantium armor; adamantium ore; custom armor; glass armor; ebony armor |
| armadura de pieles a medida | tied best candidates | 1/1 | custom fur armor; snow wolf armor; snow bear armor; snow wolves; snow bears; Services |
| arpías glaciales | tied best candidates | 2/2 | someone in particular; specific place; fryse hags; mead |
| Avance | tied best candidates | 2/2 | Advancement; Advancement |
| beneficio | tied best candidates | 1/1 | improve my effectiveness; change the plan; keep me healthy; Black Dart Gang; little advice; heavy loads; contract; profit |
| biografía | tied best candidates | 1/1 | Shrine of the Dead; caused some damage; whom you may trust; grace of the lady; Dark Brotherhood; High Ordinators; greater honor; Queen Mother; Royal Guard; biography; author |
| causé algunos daños | tied best candidates | 1/1 | Shrine of the Dead; caused some damage; whom you may trust; grace of the lady; Dark Brotherhood; High Ordinators; greater honor; Queen Mother; Royal Guard; biography; author |
| Ciudad Mecánica | tied best candidates | 1/1 | Hands of Almalexia; High Ordinators; man he once was; Clockwork City; missing Hand; his madness; Royal Guard; unstable |
| cloacas y ruinas | tied best candidates | 1/1 | transport to Vvardenfell; sewers and ruins; little advice; latest rumors |
| cuento triste del Bárbaro | tied best candidates | 1/1 | barbarian's sad tale; Brodir Grove |
| descubrimiento | tied best candidates | 1/1 | extra payment; assassinated; aiding me; discovery; decision; report; estate |
| el Poder de los skaal | tied best candidates | 8/8 | restore the power of the Skaal; the power of the Skaal |
| entrar al Salón del Aguamiel | tied best candidates | 1/1 | enter the mead hall; little advice; little secret; latest rumors; one more task |
| esa noche en el mar | tied best candidates | 2/2 | eternal wakefulness; that night at sea |
| Fuerte Frostmoth | tied best candidates | 2/19 | someone in particular; Tharsten Heart-Fang; travel together; Castle Karstaag; Mortrag Glacier; Captain Carius; wolf creatures |
| Glaciar de Mortrag | tied best candidates | 2/8 | Tharsten Heart-Fang; Castle Karstaag; Mortrag Glacier |
| Gracias de la Dama | tied best candidates | 1/1 | Shrine of the Dead; caused some damage; whom you may trust; grace of the lady; Dark Brotherhood; High Ordinators; greater honor; Queen Mother; Royal Guard; biography; author |
| gran horror | tied best candidates | 1/1 | making ourselves ready; great horror; beliefs |
| grandísimo honor | tied best candidates | 1/1 | Shrine of the Dead; caused some damage; whom you may trust; grace of the lady; Dark Brotherhood; High Ordinators; greater honor; Queen Mother; Royal Guard; biography; author |
| hombre que fue una vez | tied best candidates | 1/1 | Hands of Almalexia; High Ordinators; man he once was; Clockwork City; missing Hand; his madness; Royal Guard; unstable |
| hombres lobo | below overlap threshold | 3/9 | werewolves |
| Imperial @ley# | no remaining overlap | 0/1 | (none) |
| importante asunto de Culto | tied best candidates | 2/2 | important cult matter; missionary work; local savages |
| inestable | tied best candidates | 1/1 | Hands of Almalexia; High Ordinators; man he once was; Clockwork City; missing Hand; his madness; Royal Guard; unstable |
| jabalí colmilludo | tied best candidates | 1/3 | someone in particular; Tharsten Heart-Fang; Tusked Bristleback; Castle Karstaag; Mortrag Glacier; specific place; Captain Carius; Korst Wind-Eye; little advice; little secret; Lake Fjalding; snow wolves; snow bears; fryse hags; werewolves; bonewolves; Services; wolves; bears; mead; snow |
| Juego del Cazador | tied best candidates | 2/2 | Hunter's Game; Hunter's plan |
| La Lengua Común | tied best candidates | 2/2 | The Common Tongue; official matter |
| lago Fjalding | tied best candidates | 1/5 | someone in particular; Tharsten Heart-Fang; Tusked Bristleback; Castle Karstaag; Mortrag Glacier; specific place; Captain Carius; Korst Wind-Eye; little advice; little secret; Lake Fjalding; snow wolves; snow bears; fryse hags; werewolves; bonewolves; Services; wolves; bears; mead; snow |
| ligero inconveniente | tied best candidates | 1/1 | threat to our monarchy; bit of misinformation; slight inconvenience; see us dead; this matter |
| lo que deberías saber | tied best candidates | 1/1 | disturbing information; what you should know |
| lobos | tied best candidates | 1/6 | someone in particular; Tharsten Heart-Fang; Tusked Bristleback; Castle Karstaag; Mortrag Glacier; specific place; Captain Carius; Korst Wind-Eye; little advice; little secret; Lake Fjalding; snow wolves; snow bears; fryse hags; werewolves; bonewolves; Services; wolves; bears; mead; snow |
| lobos de la nieve | tied best candidates | 3/5 | snow wolves; snow bears |
| Lobos óseos | tied best candidates | 1/4 | someone in particular; Tharsten Heart-Fang; Tusked Bristleback; Castle Karstaag; Mortrag Glacier; specific place; Captain Carius; Korst Wind-Eye; little advice; little secret; Lake Fjalding; snow wolves; snow bears; fryse hags; werewolves; bonewolves; Services; wolves; bears; mead; snow |
| Manos | tied best candidates | 1/1 | King Llethan's death; Shrine of the Dead; Dark Brotherhood; High Ordinators; Royal Guard; Hands |
| materias que discutir | tied best candidates | 1/1 | service to our Lady; matters to discuss; new recruits |
| mejorar mi efectividad | tied best candidates | 1/1 | improve my effectiveness; change the plan; keep me healthy; Black Dart Gang; little advice; heavy loads; contract; profit |
| mi barco volador | tied best candidates | 2/2 | Hrothmund's Barrow; recover the amulet; my airship |
| mineral de adamantio | tied best candidates | 1/1 | adamantium armor; adamantium ore; custom armor; glass armor; ebony armor |
| nieve | tied best candidates | 2/5 | Captain Carius; snow |
| ninguna aparición pública | tied best candidates | 1/1 | blessings of Almalexia; no public appearance; Hands of Almalexia; Lady of Mercy |
| nos estamos preparando | tied best candidates | 1/1 | making ourselves ready; great horror; beliefs |
| Nórdico de cabeza de barro | tied best candidates | 1/1 | clay-brained Nord; had my revenge |
| osos | tied best candidates | 1/4 | someone in particular; Tharsten Heart-Fang; Tusked Bristleback; Castle Karstaag; Mortrag Glacier; specific place; Captain Carius; Korst Wind-Eye; little advice; little secret; Lake Fjalding; snow wolves; snow bears; fryse hags; werewolves; bonewolves; Services; wolves; bears; mead; snow |
| osos de las nieves | tied best candidates | 3/5 | snow wolves; snow bears |
| otros problemas | tied best candidates | 1/1 | discontent in the Temple; King Llethan's death; Shrine of the Dead; whom you may trust; Dark Brotherhood; High Ordinators; other matters; Queen Mother; Royal Guard; author |
| pequeña falta de información | tied best candidates | 2/2 | threat to our monarchy; bit of misinformation; see us dead |
| plan del Cazador | tied best candidates | 2/2 | Hunter's Game; Hunter's plan |
| poderes divinos | tied best candidates | 1/1 | reorganize the Temple; divine powers |
| probar tu valía | tied best candidates | 1/1 | service to your king; prove yourself |
| recuperar el amuleto | tied best candidates | 2/2 | Hrothmund's Barrow; recover the amulet; my airship |
| reina madre | tied best candidates | 3/3 | Dark Brotherhood; High Ordinators; Queen Mother; Royal Guard |
| reorganizar el Templo | tied best candidates | 1/1 | reorganize the Temple; divine powers |
| restaurar el poder de los skaal | tied best candidates | 8/8 | restore the power of the Skaal; the power of the Skaal |
| Risi Melena-Helada | below overlap threshold | 5/11 | Engar Ice-Mane |
| salvajes locales | tied best candidates | 2/2 | important cult matter; missionary work; local savages |
| scribs y ratas entrenadas | tied best candidates | 1/1 | trained scribs and rats; selling off |
| ser un aventurero | tied best candidates | 2/2 | become an adventurer; don't belong here |
| Señora de la Misericordia | tied best candidates | 1/1 | blessings of Almalexia; no public appearance; Hands of Almalexia; Lady of Mercy |
| su locura | tied best candidates | 1/1 | Hands of Almalexia; High Ordinators; man he once was; Clockwork City; missing Hand; his madness; Royal Guard; unstable |
| trabajo de misionero | tied best candidates | 2/2 | important cult matter; missionary work; local savages |
| tu alojamiento | tied best candidates | 1/1 | mead hall business; your quarters |
| Tumbas de Skaalara | no remaining overlap | 0/1 | (none) |
| Túmulo de Hrothmund | tied best candidates | 2/2 | Hrothmund's Barrow; recover the amulet; my airship |
| un pedazo | tied best candidates | 1/1 | Museum of Artifacts; Stendarr's Hammer; one piece |
| una tarea más | tied best candidates | 1/1 | enter the mead hall; little advice; little secret; latest rumors; one more task |
| Unicidad | tied best candidates | 2/2 | Tharsten Heart-Fang; Korst Wind-Eye; Oneness |
| vernos muertos | tied best candidates | 2/2 | threat to our monarchy; bit of misinformation; see us dead |
