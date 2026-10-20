## NNN. 'Tumbas de Skaalara' is removed; 185(3) is amended (2026-10-19)

Context: 185(3) kept `Tumbas de Skaalara`. It is a topic the upstream
import added, with one Korst Wind-Eye info (1287921638283156835, "Están
ubicadas al este y un poco al sur del poblado skaal.") and no English
counterpart. 348(3) says the plugins carry only the translation. The
topic fits none of that entry's exceptions: it is not a renamed topic,
not a speaker-sex split and not a journal flag.

Decision: the topic and its info are removed, for parity with vanilla.
The directions stay where vanilla gives them, in journal BM_Ceremony1
index 20 ("al este y un poco al sur del poblado skaal"). Other text that
mentions the place is unchanged. This amends 185(3); 185's other points
stand.

Rejected: keeping it with a keep row in `esm-drift-keep.tsv` (348(3)).

Consequences: the dialogue file is deleted. The `topics.tsv` row, the
`coverage-keep.tsv` row and the one `links.tsv` accident row (Skaal) go
with it. No AddTopic or test named the topic.
