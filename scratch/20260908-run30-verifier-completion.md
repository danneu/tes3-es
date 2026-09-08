# Run 30: final three verifier tasks

Historical verification checkpoint. Subsequent adjudication and application
are complete; see [the final report](20260908-run30-adjudication.md).

Verified directly by Codex on 2026-09-08, as explicitly authorized by the owner.
The Claude rewrites and the 17 completed verifier results were retained. Source translations were not applied.

| Chunk | Items | Accepted | Corrected | Disputed | Dry run |
|---|---:|---:|---:|---:|---|
| tr-journal-11.000.json | 32 | 28 | 4 | 0 | 0 warnings |
| tr-journal-12.000.json | 32 | 27 | 5 | 0 | 0 warnings |
| tr-journal-13.000.json | 33 | 30 | 2 | 1 | 0 warnings |

## Corrections

- 97208898715625683 (TR_Champion): The feminine relative de la que cannot refer cleanly to both hechizo and arma; adopts the independently checked correction in the partial verifier file.
- 937525612307228695 (TR_DBAttack): Replaces the literal marked-for-assassination construction with natural Spanish while retaining the player as the target.
- 6154171682605531466 (TR_DBHunt): Avoids assigning male gender to the player.
- 12631170692358815522 (TR_DBHunt): Corrects the literal marks me for execution, preserves the initial H., and avoids male player agreement.
- 22020250701577618499 (TR_MissingHand_01): More than a little is an emphatic understatement, not the literal Spanish comparative más que un poco.
- 3257231197153697978 (TR_MissingHand_01): Matches the same opening in the shorter quest entry and removes the literal comparative.
- 1296308201923721170 (TR_MissingHand_02): The English eliminates the threat posed by Salas Valor only, not every threat to Mournhold.
- 1927928285195522854 (TR_MissingHand_02): Limits the eliminated threat to Salas Valor, as the English does.
- 1159321361269732856 (TR_MissingHand_02): Limits the eliminated threat to Salas Valor and matches the sibling outcome.
- 1140531858212056346 (TR_ShrineDead): Quest context describes spiritual corruption and undead, not ordinary spoilage; se ha corrompido makes the sense of soured clear.
- 2330566401209622813 (TR_SothaSil): Names Almalexia explicitly so the madness cannot be attributed to the reporting speaker Azura.

## Owner dispute

Both Trueflame weapon name records read Llama Verdadera, but Llama Real is the protected dialogue topic. No settled term exists in just term. Recommend reconciling the topic and prose to the item name with rename_topic.py in a separate owner-approved change; retaining the linked writer wording for this batch.

Record: 1695570725107486, TR_SothaSil. The verified file retains Llama Real; no forced apply or topic rename was performed.

## Other observations

- TR_DBAttack 990629136204134460 says mainland in the English even though it describes returning from Mournhold. The protected tierra firme wording remains, with a note identifying the geographical concern.
- The partial chunk-11 verified file was backed up before review. Its two changes were checked independently and retained within the final corrections.

## Full-run accounting

All 20 chunks now have verifier reports and verified files, covering 582 input entries. There are 47 corrected and 16 disputed entries across both reviewers. Subtracting these distinct, input-validated IDs gives 519 accepted entries.
The three earlier accepted counts below are inconsistent with their actual chunk sizes. Original reports are preserved; the combined report labels the reconciled count as derived.

- tr-greeting-04.000.json: reported 25 accepted; derived 23.
- tr-journal-05.000.json: reported 32 accepted; derived 30.
- tr-journal-09.000.json: reported 30 accepted; derived 29.

## Artifacts and next step

- Verified files: tmp/batches/tr-journal-11.000.verified.json through tr-journal-13.000.verified.json.
- Per-chunk reports, coverage receipts, source/writer/output hashes and dry-run logs: tmp/runs/run30-codex-review/.
- Combined results: tmp/runs/run30-codex-review/completed-run.json; combined 16 disputes: all-disputes.json in that directory.
- Claude workflow metadata and journal are unchanged. Do not resume the three verifier tasks merely to repeat this completed review.
- Next: adjudicate the full run's disputes, then apply through the normal reviewed-batch process and perform any required sweeps and checks.
