# Spike 4 gates: scaled training (written before any spike 4 training or results)

## Context
Method C passed all spike 3 bars on 663682885 but trained on only 2 videos.
Spike 4 tests whether training on many archive videos (DANDI 000564, the archive the scored videos come from) generalizes better.
Two candidates are scored identically.

## Candidates
- **C2:** the Method C architecture and scoring pipeline, trained on frames sampled from about 30 archive videos. Crops are centered on the MARS keypoint centroid plus random jitter to mimic the tracker.
- **E:** YOLO-pose (Mehul's pipeline) on the full frame, with resident and intruder as separate classes, trained on the same frames.

## Data rules
- About 40 frames per video from about 30 archive videos.
- 663682885 and the held-out recording defined in docs/tracking_spike2_gates.md are excluded from training and from the side test.
- About 8 whole archive videos are kept aside as a side test set. The ID list is written to a file outside the repo before any training.
- No frame from a side-test or scored video is used for training or for choosing hyperparameters.
- All hyperparameters are fixed before any test result.

## Bars (all must hold)
1. Median keypoint error at most 15 px and p90 at most 40 px versus MARS, in raw px, on 663682885.
2. Attack F1 at least 0.40 versus human labels on 663682885 (MARS reference 0.94, reported beside it).
3. False attack rate on the side-test videos within 10 percentage points of the MARS-keypoint baseline on the same videos. These videos are unseen, unlike Method C's spike 3 bar 3.
4. Both mice present in at least 90 percent of frames of 663682885.

Error and missing-mouse definitions are those in docs/tracking_spike3_gates.md.

## Selection rule
- Among candidates that pass all bars, choose the higher attack F1 on 663682885.
- If the two are within 0.03, choose the simpler and faster one (C2).
- If neither passes, Method C remains the experimental version 3 model.
- Choosing between two candidates on the same test video adds a little optimism.

## Stop time
Sat 2026-12-05 12:00 PM ET for scored results of both candidates.

## Limitations
- MARS output is the reference, not human ground truth.
- There is one human-labeled test video.
- Both candidates learn to imitate MARS.
- Ultralytics YOLO is AGPL-3.0. Check this before shipping.
- The evidence is preliminary.

## Amendment, 2026-12-04 (before any spike 4 training or results)

1. **Bar 3 rule:** extra attack rate = fraction of frames where the candidate predicts attack and the MARS-keypoint classifier does not, computed over all frames of each side-test video. It must be at most 10 percentage points on each side-test video. If a side-test video has human labels, the usual false attack rate is also reported beside it.
2. 1622370886 and 1624285452 may be in the training pool, never in the side test.
3. The wording "archive videos (DANDI 000564)" is kept.
4. If version 3 is not integrated by Sun 2026-12-06 evening, Method C ships as the offline experimental result and spike 4 results are reported as future work.

## 2026-12-04 Amendment: attack-frame presence bar

**Diagnostic:** a read-only diagnostic of Method C on 663682885 found both mice present in 98.0 percent of all 17,126 frames, but in only 64.5 percent (316 of 490) of human-attack frames, versus 99.0 percent of other frames.

**Timing:** this amendment is written after seeing that Method C result and before any Method C2 or Method E result exists.

**New bar for C2 and E:** both mice present in at least 90 percent of the human-attack frames of 663682885. This is the same 90 percent threshold that `tools/video_to_keypoints` (branch v3-offline) enforces, but that tool applies it to all frames of an uploaded video, not to attack frames.

**Method C:** recorded as failing this bar, at 64.5 percent. Its spike 3 verdict was reached on the spike 3 bars and is not rewritten.

**Limits:** the diagnostic is one video with four attack bouts, and the cause of the losses is not determined.
