# Targeted review pass: plan (2026-10-19)

Preparation only. Nothing here ran the workflow, edited `src/` or
committed. The owner's call is DECISIONS 348(7): a review of the text no
earlier pass reviewed, through `.claude/workflows/translate-batches.js`
with writer "opus". The brief is `scratch/20261019-review/brief.md`.

## How the sets were built

`scratch/20261019-review/build.py` (docstring has the command) after
`just align`. Identity with upstream (58e569ca, the drift tree
`scratch/20261019-eval/drift/init/src`) uses `measure.py`'s loader and
keys, measured on `src/` at 707c00c9^, the tree just before the
evaluation's fixes. Then:

- **Evaluation fixes.** A record that 707c00c9 or 8079b44b changed is
  dropped only when the evaluation read it in full (manifest.tsv tier
  "read"). 35 were dropped, all in the gmst set (16 GameSettings, 17
  MagicEffect and 2 Skill descriptions). No record the fixes changed
  without a full read falls in any set, so none was added back.
- **Voice set.** The Voice lines identical to upstream and in no non-voice
  pass-6 unit (`measure.reviewed_ids`). This reproduces the report's
  3,045 exactly, plus 4 lines that were identical at 707c00c9^ and changed
  afterwards by other commits (for example "El durmiente despierta",
  05991ea4): they were never reviewed in full, so they stay.
- **Outside set.** The Topic and Greeting lines identical to upstream and
  in no unit: the report's 85 exactly.
- **Gmst set: the cut.** Every GameSetting string identical to upstream,
  less the ones that are not player text: the 30 `sMagic*ID` values are
  record ids the engine spawns (apps/openmw/mwmechanics/spelleffects.cpp)
  and must never change; OpenMW never reads the 141 `sKeyName_*` or the
  19 `*Xbox` settings (no hit in references/openmw/apps/openmw; the only hit under files/ is the SDL gamecontrollerdb.txt); 2 are unused
  placeholders whose value is their own id (sEffectSummonCreature04/05);
  4 have no letter ("1", "2", "?", "%"); `sStartCell` is a cell name ("Caverna del Encarnado"), and cells are ids. Plus every identical
  description of Race, Birthsign, Skill, MagicEffect and Class, the Class
  ones only for playable classes (the 27 NPC-only class descriptions are
  never shown; the evaluation's pick.py made the same cut). No Race
  description is identical. The plugin Header description and the Ini
  level-up texts are outside the owner's scope and were left out.
  Every excluded setting is in `skipped.tsv` with its reason.
- **Voiced lines.** A DialogueInfo whose sound path has a clip in
  `voice/provenance.json` (matched by `scripts/voice_stale.py#clip_key`)
  is held, per DECISIONS 341, and listed in `voiced-held.tsv` (set, type,
  id, topic, sound_path, en, es): 191 lines, all from the voice set. The
  check ran on all three sets.
- **Never-edit lists.** `batch-extract` drops records in
  `spell-nofix.txt` and `variety-keep.txt`. The build drops them first and
  lists them in `skipped.tsv`: 1 voice line and 7 outside lines (slurred
  or hissing speech).
- **Drift since the measurement**: 4 voice rows differ from their
  707c00c9^ text now (the 4 above); 0 in the other sets.

Each set's report is `scratch/20261019-review/review-<set>.tsv`, header
`type id field category match snippet`, every row `review` in category and
the set name in match, so each item's flag reads `review:<set>`.

## Extraction and chunks

`just batch-extract scratch/20261019-review/review-<set>.tsv
tmp/batches/review-<set>.json`, then
`python3 scratch/20261019-review/rechunk.py` (sizes below). Every extract
reported English text on every group and no report row without a field
in src.

`batch.py extract --chunk` cuts in src order, which splits twin groups
(identical English) across chunks and so across writers. `rechunk.py`
keeps each twin group whole in one chunk, packed in src order. A chunk
closes before a group that would push it past the size, and a group
bigger than the size gets its own chunk, so sizes vary. It writes chunks
with `batch.write_batch`, so the journals sidecars are the extract's.

| Set | Items | Records held | English words | Distinct English | Chunk size | Chunks | Journals sidecars |
|---|--:|--:|--:|--:|---|--:|--:|
| voice | 2,857 | 191 voiced | 14,101 | 1,438 | 25 | 124 (3-45 items) | 2 |
| outside | 78 | 0 | 1,143 | 66 | 25 | 4 | 2 |
| gmst | 524 | 0 | 3,437 | 497 | 50 GameSetting, 15 descriptions | 15 (9 + 6) | 0 |
| **All** | **3,459** | 191 | 18,681 | | | **143** | |

The voice items: Hello 1,743, Idle 370, Attack 312, Hit 267, Flee 73,
Thief 68, Intruder 23, Alarm 1. The gmst items: GameSetting 437,
MagicEffect 61, Birthsign 12, Class 7, Skill 7. The GameSetting chunks
use 50 because a setting averages about 4 English words and has no
context to read; the descriptions use 15.

A sidecar exists only for a chunk whose items name a journal; every such
chunk has one (checked), and most Voice chunks name none.

370 voice items have a twin in `voiced-held.tsv`; the brief tells the
writer to change those only for a real error.

## The brief and the workflow

The workflow's writer prompt says that when the brief makes every sentence
the writer's, an item returned unchanged is an item not done. Most of this
text is already right, so the brief overrides that in so many words: an
unchanged item with a "keeps" note is done, and the verifier accepts it.
Watch the first chunks for needless rewrites of correct barks.

## Agent estimate

Each chunk is one Opus writer and one Opus verifier.

| Option | Chunks | Agents |
|---|--:|--:|
| As built (voice 25) | 143 | 286 |
| Voice at 50 | 79 | 158 |
| Voice at 100 (the 341 full-read size) | 49 | 98 |

A voice chunk of 25 is about 125 English words, far below what one agent
handles. Re-chunking costs one command and changes only the voice chunk
files and its args: `python3 scratch/20261019-review/rechunk.py
tmp/batches/review-voice.json 100` (30 chunks; 50 gives 60), then rewrite
`args-voice.json` from the new file list. The orchestrator chooses.

## After the workflow

1. The owner decides the disputes.
2. `just batch-apply <chunk>.verified.json --dry-run`, then without it,
   per chunk (or `sh scripts/pass6/apply_run.sh`).
3. Twins outside a batch. `batch-apply` writes every plugin copy but not twins, and `twin_drift` holds same-speaker groups (any topic type) and speakerless spoken-topic groups at 0. At extraction, 5 outside items have an identical-English twin outside the batch (3 with the same speaker: persius mercius, rolf long-tooth) and 5 voice items have a same-speaker twin outside it (Carnius Magius, Salas Valor, Seler Favelnim, rolf long-tooth, the dialog placeholder). None has a held same-speaker twin. When one of them changes, copy the change to the twin or ask the owner for a `twins-keep.tsv` row; `sh scripts/pass6/checks.sh` reports it.
4. Every item noted "l10n:" changed a GameSetting that
   `data/l10n/*/es.yaml` copies exactly (DECISIONS 147(1); the list is
   `gmst-l10n.tsv`). Copy the new Spanish into the YAML key by hand;
   `just l10n` reports any key left behind as a `gmst` warning.
5. Route notes that need a topic rename (`scripts/rename_topic.py`) or a
   held twin to the owner.
6. `nix develop -c just spell`, `just build`, `sh scripts/pass6/checks.sh`,
   and `just voice-stale` (expected unchanged, since no clip line was in a
   batch). STATUS.md run log row; ROADMAP item for 348(7).

## Workflow args

Also saved as `scratch/20261019-review/args-<set>.json`.

### outside

```json
{
 "chunks": [
  "tmp/batches/review-outside.000.json",
  "tmp/batches/review-outside.001.json",
  "tmp/batches/review-outside.002.json",
  "tmp/batches/review-outside.003.json"
 ],
 "brief": "scratch/20261019-review/brief.md",
 "what": "dialogue lines",
 "writer": "opus"
}
```

### gmst

```json
{
 "chunks": [
  "tmp/batches/review-gmst.000.json",
  "tmp/batches/review-gmst.001.json",
  "tmp/batches/review-gmst.002.json",
  "tmp/batches/review-gmst.003.json",
  "tmp/batches/review-gmst.004.json",
  "tmp/batches/review-gmst.005.json",
  "tmp/batches/review-gmst.006.json",
  "tmp/batches/review-gmst.007.json",
  "tmp/batches/review-gmst.008.json",
  "tmp/batches/review-gmst.009.json",
  "tmp/batches/review-gmst.010.json",
  "tmp/batches/review-gmst.011.json",
  "tmp/batches/review-gmst.012.json",
  "tmp/batches/review-gmst.013.json",
  "tmp/batches/review-gmst.014.json"
 ],
 "brief": "scratch/20261019-review/brief.md",
 "what": "GameSetting UI strings and record descriptions",
 "writer": "opus"
}
```

### voice

```json
{
 "chunks": [
  "tmp/batches/review-voice.000.json",
  "tmp/batches/review-voice.001.json",
  "tmp/batches/review-voice.002.json",
  "tmp/batches/review-voice.003.json",
  "tmp/batches/review-voice.004.json",
  "tmp/batches/review-voice.005.json",
  "tmp/batches/review-voice.006.json",
  "tmp/batches/review-voice.007.json",
  "tmp/batches/review-voice.008.json",
  "tmp/batches/review-voice.009.json",
  "tmp/batches/review-voice.010.json",
  "tmp/batches/review-voice.011.json",
  "tmp/batches/review-voice.012.json",
  "tmp/batches/review-voice.013.json",
  "tmp/batches/review-voice.014.json",
  "tmp/batches/review-voice.015.json",
  "tmp/batches/review-voice.016.json",
  "tmp/batches/review-voice.017.json",
  "tmp/batches/review-voice.018.json",
  "tmp/batches/review-voice.019.json",
  "tmp/batches/review-voice.020.json",
  "tmp/batches/review-voice.021.json",
  "tmp/batches/review-voice.022.json",
  "tmp/batches/review-voice.023.json",
  "tmp/batches/review-voice.024.json",
  "tmp/batches/review-voice.025.json",
  "tmp/batches/review-voice.026.json",
  "tmp/batches/review-voice.027.json",
  "tmp/batches/review-voice.028.json",
  "tmp/batches/review-voice.029.json",
  "tmp/batches/review-voice.030.json",
  "tmp/batches/review-voice.031.json",
  "tmp/batches/review-voice.032.json",
  "tmp/batches/review-voice.033.json",
  "tmp/batches/review-voice.034.json",
  "tmp/batches/review-voice.035.json",
  "tmp/batches/review-voice.036.json",
  "tmp/batches/review-voice.037.json",
  "tmp/batches/review-voice.038.json",
  "tmp/batches/review-voice.039.json",
  "tmp/batches/review-voice.040.json",
  "tmp/batches/review-voice.041.json",
  "tmp/batches/review-voice.042.json",
  "tmp/batches/review-voice.043.json",
  "tmp/batches/review-voice.044.json",
  "tmp/batches/review-voice.045.json",
  "tmp/batches/review-voice.046.json",
  "tmp/batches/review-voice.047.json",
  "tmp/batches/review-voice.048.json",
  "tmp/batches/review-voice.049.json",
  "tmp/batches/review-voice.050.json",
  "tmp/batches/review-voice.051.json",
  "tmp/batches/review-voice.052.json",
  "tmp/batches/review-voice.053.json",
  "tmp/batches/review-voice.054.json",
  "tmp/batches/review-voice.055.json",
  "tmp/batches/review-voice.056.json",
  "tmp/batches/review-voice.057.json",
  "tmp/batches/review-voice.058.json",
  "tmp/batches/review-voice.059.json",
  "tmp/batches/review-voice.060.json",
  "tmp/batches/review-voice.061.json",
  "tmp/batches/review-voice.062.json",
  "tmp/batches/review-voice.063.json",
  "tmp/batches/review-voice.064.json",
  "tmp/batches/review-voice.065.json",
  "tmp/batches/review-voice.066.json",
  "tmp/batches/review-voice.067.json",
  "tmp/batches/review-voice.068.json",
  "tmp/batches/review-voice.069.json",
  "tmp/batches/review-voice.070.json",
  "tmp/batches/review-voice.071.json",
  "tmp/batches/review-voice.072.json",
  "tmp/batches/review-voice.073.json",
  "tmp/batches/review-voice.074.json",
  "tmp/batches/review-voice.075.json",
  "tmp/batches/review-voice.076.json",
  "tmp/batches/review-voice.077.json",
  "tmp/batches/review-voice.078.json",
  "tmp/batches/review-voice.079.json",
  "tmp/batches/review-voice.080.json",
  "tmp/batches/review-voice.081.json",
  "tmp/batches/review-voice.082.json",
  "tmp/batches/review-voice.083.json",
  "tmp/batches/review-voice.084.json",
  "tmp/batches/review-voice.085.json",
  "tmp/batches/review-voice.086.json",
  "tmp/batches/review-voice.087.json",
  "tmp/batches/review-voice.088.json",
  "tmp/batches/review-voice.089.json",
  "tmp/batches/review-voice.090.json",
  "tmp/batches/review-voice.091.json",
  "tmp/batches/review-voice.092.json",
  "tmp/batches/review-voice.093.json",
  "tmp/batches/review-voice.094.json",
  "tmp/batches/review-voice.095.json",
  "tmp/batches/review-voice.096.json",
  "tmp/batches/review-voice.097.json",
  "tmp/batches/review-voice.098.json",
  "tmp/batches/review-voice.099.json",
  "tmp/batches/review-voice.100.json",
  "tmp/batches/review-voice.101.json",
  "tmp/batches/review-voice.102.json",
  "tmp/batches/review-voice.103.json",
  "tmp/batches/review-voice.104.json",
  "tmp/batches/review-voice.105.json",
  "tmp/batches/review-voice.106.json",
  "tmp/batches/review-voice.107.json",
  "tmp/batches/review-voice.108.json",
  "tmp/batches/review-voice.109.json",
  "tmp/batches/review-voice.110.json",
  "tmp/batches/review-voice.111.json",
  "tmp/batches/review-voice.112.json",
  "tmp/batches/review-voice.113.json",
  "tmp/batches/review-voice.114.json",
  "tmp/batches/review-voice.115.json",
  "tmp/batches/review-voice.116.json",
  "tmp/batches/review-voice.117.json",
  "tmp/batches/review-voice.118.json",
  "tmp/batches/review-voice.119.json",
  "tmp/batches/review-voice.120.json",
  "tmp/batches/review-voice.121.json",
  "tmp/batches/review-voice.122.json",
  "tmp/batches/review-voice.123.json"
 ],
 "brief": "scratch/20261019-review/brief.md",
 "what": "Voice lines (combat, idle and greeting barks shown as subtitles)",
 "writer": "opus"
}
```
