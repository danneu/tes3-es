Parity check: does vanilla English produce a comparable rate of prefix-only
topic links?
===========================================================================

Read-only research. Scripts: `scratch/_parity_common.py`,
`scratch/_parity_run.py`. Raw counts: `scratch/_parity_prefix_spanish.tsv`,
`scratch/_parity_prefix_english.tsv`. Log: `scratch/_parity_log.txt`.

## Method

Reused `protect.trie_matches` / `protect.resolve_overlaps` /
`protect.whole_word_only` (the same engine mirror `topic_collisions.py`
uses) and `align.deleted` / `align.json_files` / `align.src_files`.

1. `scan_language()` walks a list of per-file record lists in master order
   (Morrowind, Tribunal, Bloodmoon) and reproduces "later master overrides,
   DELETED removes" at both the Dialogue (topic) and DialogueInfo (line)
   level: a `Dialogue` record sets the topic's alive/kind/display state
   (overwriting any earlier occurrence of the same id, lower-cased);
   `DELETED` clears it. A `DialogueInfo` under a live topic whose kind is
   Topic/Greeting/Voice/Persuasion is kept keyed by `(topic id, info id)`,
   overwritten by a later master's copy, and dropped if a later copy is
   `DELETED`. English input: `tmp/en/{Morrowind,Tribunal,Bloodmoon}.json`.
   Spanish input: `src/Espanol - {Morrowind,Tribunal,Bloodmoon}` in the
   same order (the built plugin's load order).
2. Candidates: single-word Topic-kind topic ids that hunspell's `es_ES`
   (Spanish) or `en_US` (English) dictionary accepts, mirroring
   `topic_collisions.common_words` exactly but with the dictionary as a
   parameter. This is a like-for-like restriction: a multi-word id such as
   "to serve" is skipped on the English side exactly as a multi-word
   Spanish id would be.
3. Engine walk: `trie_matches` + `resolve_overlaps` over the candidate set
   against every surviving line's text; `whole_word_only` classifies each
   surviving match as whole-word or prefix-only.

**Deliberate simplifications versus the real `topic_collisions.py` check**
(called out per the task):
- **No `compatible()` speaker filter.** The real check only counts a hit
  when the line's speaker filters are compatible with at least one
  response of the topic. Reproducing that faithfully needs the topic's
  registered responses gathered the same way `scan_src` does, plus the
  `topics.tsv` registry English test doesn't have an equivalent for. Ran
  both sides without it, so the comparison is like-for-like rather than
  Spanish-filtered vs. English-unfiltered.
- **No origin-English carve-out.** The real check drops a Spanish hit when
  the aligned English line already spells the *paired* English topic id as
  a deliberate whole-word link (a reporting filter, not the engine model,
  per `topic_collisions.py`'s docstring). Not reproduced on either side,
  again for like-for-like reasons.
- **No `topic-collisions-ok.tsv` exceptions.**
- These three omissions are exactly why this run's Spanish totals do not
  reproduce 2478/2054 (see below) -- they are reporting filters the
  project applies only downstream of the engine-true count, not part of
  the engine behavior itself.

## Totals

| side | live Topic-kind topics | surviving spoken lines | single-word dict candidates | total hits | prefix-only hits |
|---|---:|---:|---:|---:|---:|
| Spanish | 2099 | 27687 | 293 | 26147 | 4931 |
| English | 2098 | 27786 | 288 | 25329 | 3931 |

A second run with candidates = *every* live Topic id (no dictionary
filter at all, so proper nouns count too) gives the same shape:
Spanish 54552 hits / 5213 prefix-only over 2099 candidates; English 56189
hits / 5133 prefix-only over 2098 candidates. Prefix-only rate per
candidate-line-encounter is essentially the same order of magnitude on
both sides in both runs.

**Does this run reproduce the project's 2478 hits / 2054 prefix-links on
100 topics?** No, and it should not: `just topic-collisions` restricts to
100 topics because it also requires `compatible()` and drops any hit whose
paired English line already links the same topic whole-word (see
Simplifications above); loosening the pipeline to be comparable to English
naturally surfaces more topics (293 candidates, 90 with at least one
prefix hit) and more raw hits. The Spanish share of hits that are
prefix-only in this looser run is 4931/26147 = 18.9%, versus English's
3931/25329 = 15.5% -- close, not disproportionate at the aggregate level.

## Paired top offenders (topic_es <-> topic_en via topics.tsv)

Prefix-only hit counts, English partner resolved through `topics.tsv`
(Topic rows only; "-" means no single-word English partner was in the
Topic-kind, dictionary-filtered candidate set -- usually because the
English id is multi-word, e.g. "to serve", "accompany you").

| topic_es | es prefix hits | topic_en | en prefix hits | ratio (es/en) |
|---|---:|---|---:|---:|
| deber | 699 | duty | 0 | inf |
| fe | 635 | faith | 117 | 5.4x |
| plan | 353 | plan | 335 | 1.05x |
| servir | 303 | to serve | 0 (multi-word, excluded) | inf |
| imperial | 270 | Imperial | 63 | 4.3x |
| salud | 265 | health | 18 | 14.7x |
| guardia | 220 | guard | 339 | 0.65x |
| forastero | 192 | outlander | 0 | inf |
| lanza | 152 | spear | 4 | 38.0x |
| autor | 123 | author | 75 | 1.6x |
| mercader | 67 | trader | 50 | 1.3x |
| ley | 99 | law | 65 | 1.5x |
| vos | 1 | Vos | 0 | inf |

## Every Spanish id whose prefix count is >3x its paired English partner's

(from the full 293-candidate run; "inf" rows are mostly multi-word or
otherwise-excluded English partners, listed separately from the finite
ratios)

Finite ratios >3x:
| topic_es | es | topic_en | en | ratio |
|---|---:|---|---:|---:|
| lanza | 152 | spear | 4 | 38.0x |
| negocio | 125 | business | 5 | 25.0x |
| fuerza | 69 | strength | 3 | 23.0x |
| salud | 265 | health | 18 | 14.7x |
| nieve | 102 | snow | 11 | 9.3x |
| fe | 635 | faith | 117 | 5.4x |
| ascenso | 5 | promotion | 1 | 5.0x |
| imperial | 270 | Imperial | 63 | 4.3x |

Infinite ratios (English partner had 0 prefix hits; several because the
English topic id is a phrase, so it never entered the candidate set):
deber/duty (0, single word, genuinely 0 prefix hits), servir/"to serve"
(multi-word), forastero/outlander (0), ropa/clothes (0), enano/dwarven (0),
sagrado/sacred (0), acompañar/"accompany you" (multi-word), and 20 more
smaller-count ids (see `scratch/_parity_prefix_spanish.tsv` /
`_parity_prefix_english.tsv` for the full 90/108-row lists).

## Reading

At the aggregate level the Spanish translation is inside the vanilla
range: stripped of the project's downstream filters, English topic ids
produce prefix-only links at a similar rate to Spanish ones (15.5% vs.
18.9% of hits), and the raw prefix-only counts are the same order of
magnitude (3931 vs. 4931) over a comparable candidate set (288 vs. 293
single dictionary words). Individual ids diverge sharply, though, and the
divergence has one dominant cause: Spanish is a synthetic, richly
inflected language, so a topic id that is a verb stem or noun root shows
up as a *prefix* of many different surface forms that English expresses as
a separate word instead. `deber` (a modal/duty verb) links inside
`deberías`, `debería`, `deberá`... and has no single-word English
counterpart at all (the paired topic is literally titled "duty", a noun,
0 prefix hits); `fe` (faith) sits inside `fervorosos`, `fecha`, `feroz`
etc. -- short, common Spanish stems draw in a lot of unrelated vocabulary
that happens to start the same way; `salud` (health) is a stem shared with
`saludos`/`saludar` (greetings), a collision the English "health" cannot
have since "hello" doesn't share a root with it; `lanza` (spear) is also
the 3rd-person/imperative of "lanzar" (to throw/launch), so it prefixes
verb forms English's "spear" never will. `guardia`, by contrast, runs
*lower* than its English partner `guard` (220 vs. 339) because English
"guard" is itself a common word (guardian, guarded, guarding) that
prefixes just as promiscuously -- so the two are not simply "Spanish worse
across the board," they are "short, morphologically productive stems
collide more, in whichever language has the short stem." The ids that are
disproportionate are exactly the ones GUIDELINES.md would flag as
foreseeable given the language (short, common verb/noun stems: deber, fe,
salud, lanza, negocio, fuerza, nieve), not a translation defect, and the
existing `topic-collisions-ok.tsv` review process is the right tool for
triaging them line by line rather than treating the raw count as a
regression versus vanilla.
