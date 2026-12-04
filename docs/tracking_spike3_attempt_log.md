# Spike 3: attempt log

Rules are in `docs/tracking_spike3_gates.md`.

## Method D: silhouette geometry (2026-12-04)

**Code:** `tools/method_d/`. Frozen in commit `444483b` before the test video was run through Method D. The test was run once, with no re-tuning.

**Method:** Method B masks and tracking rules (values copied from `docs/tracking_spike2_gates.md`, since no `params.json` for Method B is on this machine; `method_b.py` unchanged). Largest blob per mouse, principal axis, width profile, 7 keypoints at fixed positions along and across the axis, head end chosen by a Viterbi pass over motion direction and taper.

**Tuning (1622370886 and 1624285452 only):** 12 rounds. Dev median went from 28.1 to 23.4 px and p90 from 127.1 to 80.1 px. The targets (12 px, 35 px) were not reached. The abort line (median above 30 px) was not crossed. The keypoint positions are medians of the dev MARS positions in each blob's body frame, so they are calibrated to MARS even though no model is learned.

**Choice fixed before tuning:** a frame with a carried or lost blob counts as a missing mouse. Its keypoints are interpolated only so the classifier has input.

### Results

| Bar | Requirement | Result | Verdict |
|---|---|---|---|
| 1. Median error, 663682885 | at most 15 px | 18.6 px | FAIL |
| 1. p90 error, 663682885 | at most 40 px | 47.2 px | FAIL |
| 2. Attack F1, 663682885 (490 attack frames) | at least 0.40 | 0.00 (no frame predicted attack); MARS keypoints 0.94 | FAIL |
| 3. False attack rate, 1622370886 | within 10 points of MARS | 0.0% vs MARS 0.0% | PASS |
| 3. False attack rate, 1624285452 | within 10 points of MARS | 0.0% vs MARS 0.2% | PASS |
| 4. Both mice present | at least 90% of frames, each video | 96.7%, 96.9%, 98.0% | PASS |

**Overall: FAIL. Method D stops.**

### Reading these results

- Bar 3 passes only trivially: Method D predicted no attack in any of the three videos, so it shows nothing about telling attack apart from other behavior.
- Bar 3 is also optimistic for D, because D was tuned on those two videos. The gates file states this caveat for Method C only; it applies to D too.
- The MARS reference measured here is F1 0.94, while the gates file quotes 0.90. The reason for the difference was not checked. No bar depends on it.
- The Method B brightness thresholds D reuses were set using frames from all three Stage A videos, including 663682885.
- The error is agreement with MARS output, not with human annotation.
- Why attack is never predicted was not tested.

## Note on the MARS reference F1, and Method C setup (2026-12-04, before any Method C training)

**0.90 versus 0.94.** The gates file quotes a MARS-keypoint attack F1 of 0.90 for 663682885. In the repo docs, "0.90 MARS" first appears in commit `aa731db` (the Method B pre-registration), with no calculation recorded with it. The recorded calculation, `docs/tracking_spike_gates.md` section 4, gives 0.940 for this video (476 true positives, 47 false positives, 14 misses). Measuring it again with the same pipeline gives 0.9398. So 0.94 is the traceable value, and no computed source for 0.90 was found. The gates file is not edited. No bar depends on this number.

**Method C setup choice.** Bars 3 and 4 need Method C keypoints on every frame of the two training videos. Those crops are not part of the uploaded dataset (600 MB limit), so `score.py` runs the saved model on them on the Mac with the same crop code. Training and test predictions run on a Colab GPU, so the two devices can differ very slightly.

## Method C verdict (2026-12-04)

Code: `tools/method_c/`, committed in `2ebad2f` before training.

| bar | need | result | verdict |
|---|---|---|---|
| 1 median error, 663682885 | <= 15 px | 7.2 px | PASS |
| 1 p90 error, 663682885 | <= 40 px | 16.2 px | PASS |
| 2 attack F1 (490 frames) | >= 0.40 | 0.625 (MARS 0.940) | PASS |
| 3 false attack, 1622370886 | <= MARS + 10 points | 0.0% (MARS 0.0%) | PASS (optimistic, training video) |
| 3 false attack, 1624285452 | <= MARS + 10 points | 0.0% (MARS 0.2%) | PASS (optimistic, training video) |
| 4 both present, 1622370886 | >= 90% | 96.7% | PASS |
| 4 both present, 1624285452 | >= 90% | 96.9% | PASS |
| 4 both present, 663682885 | >= 90% | 98.0% | PASS |

**OVERALL: PASS**

Caveats:

- Single test video, preliminary evidence only.
- MARS output is the reference, not human ground truth.
- Bar 3 is optimistic for Method C.
- F1 0.625 is well below the 0.940 MARS-keypoint F1.
- Stage B on the held-out video has not been run and runs once only after the owner confirms.

## 2026-12-04 Disclosure: held-out recording 1575593225 is not pristine

1. The version-3 session cut the first 3000 frames of recording 1575593225 into `test_video.mp4` and `test_keypoints.json` for a browser test.
2. It ran the deployed classifier on MARS keypoints for those frames and compared the output with human labels: 48 human attack frames, 77 predicted, 37 overlap, recall 77 percent, precision 48 percent, frame agreement 2949 of 3000. The frame agreement is dominated by non-attack frames and is never to be quoted as attack accuracy.
3. By that session's own account, no threshold, model weight, parameter or bar changed because of what it saw.
4. The scale factor 0.773765446567018 was computed earlier from body lengths of 50 recordings including this one (pose only, no labels), and is applied in `score.py` and `video_to_keypoints`.
5. Consequence: Stage B on this recording is not a pristine one-shot for the classifier, any "never opened" claim is withdrawn, and a Stage B rule must be written before it is run.

**Note, 2026-12-04:** the statements at `docs/tracking_spike2_attempt_log.md` lines 28, 65, 99 and `docs/tracking_spike_attempt_log.md` lines 20-21 ("untouched", "never opened", "was never opened", never "looked at") are false as of 2026-12-04 because recording 1575593225 was opened and compared against human labels in the version-3 session; "not run" at `docs/tracking_spike_attempt_log.md` lines 49 and 64 and `docs/tracking_spike3_attempt_log.md` line 66 refers to tracker tests only; "Stage B (one shot)" at `docs/tracking_spike2_gates.md` line 27 is no longer a clean one-shot; "0.90 MARS reference" at `docs/tracking_spike2_gates.md` line 127 and `docs/tracking_spike3_gates.md` line 11 has no calculation behind it and the traceable value is 0.94; the earlier entries are left unedited and are superseded by this note.

**Note, 2026-12-04:** the classifier had also been run on the MARS keypoints of recording 1575593225 against its human labels in an earlier piece of work (`docs/tracking_spike_gates.md` section 4, which says it was computed 2026-12-03, committed in `74ee413` that day, before the version-3 tool commit `e8d5586`: F1 0.627, 1944 true positives, 2285 false positives, 30 misses). This note takes those numbers from that table; they were not recomputed.
