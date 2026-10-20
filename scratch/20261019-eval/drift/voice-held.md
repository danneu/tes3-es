# Drift phase 2: voiced infos held for the owner

The brief's voice gate: an info whose sound path has a key in
`voice/provenance.json`, and whose text or clip pairing a restore would
change, is not changed and is listed here.

None. Every DialogueInfo the phase changes was checked
(`scratch/20261019-eval/drift/phase2/dialogfix.py` output, the order rows
and F2). Thirteen of them carry a sound path, and none of those paths has
a provenance key.

- Khajiit female hellos 11651279332970911884 ("¿El argoniano habla?") and
  23053232212787924572 ("¿El bosmer habla?"). Their clips swap back to
  Morrowind.esm's pairing (Hlo_KF102 and Hlo_KF101). k/f/Hlo_KF101.mp3 and
  k/f/Hlo_KF102.mp3 have no provenance key, so they play the English clips.
  Phase 1 suspected that the vanilla clips are swapped. If so, vanilla
  pairs the wrong clip with the text, and this restore keeps vanilla's
  slip.
- Orc female race hellos (Hlo_OF065 to OF072). Only the PCRace filter
  changes. Each text keeps its clip.
- Nord Hlo_NM074, Imperial Hlo_IM116, Breton Hlo_BF106. Only the filters
  change.
