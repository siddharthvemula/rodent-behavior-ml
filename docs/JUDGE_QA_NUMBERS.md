# Judge Q&A: numbers we may say aloud

Rule: never say a number without its scope. "F1" below is attack F1 unless it says macro-F1.

## Classifier on keypoints (the main product)

| Say | Exact scope |
|---|---|
| **0.887** four-class macro-F1 | Deployed model, CalMS21 Task 1, 19 test recordings, smoothed, one training seed |
| **0.861** baseline, unsmoothed | Logistic regression, **macro-F1**, same test set. The reported baseline is 0.853 (smoothed). The published interval for the gap (0.020 to 0.049) is against 0.853, not 0.861 |
| **0.82** attack F1 | Deployed model on the CalMS21 test set |
| **0.78** attack F1 | Same model on 50 recordings from another lab, MARS keypoints, coordinates rescaled. Not a fully independent test |

## Same classifier, other lab, MARS keypoints (no video method involved)

| Say | Exact scope |
|---|---|
| **0.94** | **One recording only** (663682885) |
| **About 0.82** (0.817) | Pooled over the **10** attack recordings of the broader test (spike 6) |
| **About 0.63, unverified** | **One recording**, the reserved demo recording, recorded in an earlier project note. Not re-checked. That recording is not pristine. It is **not** a result for the video method |

## Video method (Method C): EXPERIMENTAL

**Broader test (spike 6): overall FAIL** against bars fixed before the recordings were downloaded. 15 recordings, one lab, one camera setup (1024x768), MARS as reference.

| Measure | Result |
|---|---|
| Keypoint error vs MARS | median 8.0 px, p90 20.6 px |
| Attack F1, 10 attack recordings | 0.500 (MARS keypoints: 0.817) |
| Both mice found, all frames | 94.7% |
| **Both mice found, attack frames** | **67.2%**; none of the 10 reached the 90% bar |
| False attacks, 5 recordings without attack | 0 per hour, because it predicted no attack there. This does not show precision |

**What FAIL means:** four bars passed and one failed, and we required all five. The method often loses a mouse exactly when the behavior we care about is happening. We report it as experimental, not as working.

**Follow-up diagnostic** (11 recordings: the 10 above plus 663682885): both mice found in 67.1% of attack frames, usable on both in 29.5%, identity swaps 0.22%. (67.1% and 67.2% differ because the sets differ.)

## If asked

- **"Compared with what?"** MARS keypoints are another tracker's output, not human-marked points.
- **"Were these recordings unseen?"** Method C's network did not train on them, but they had been used in earlier classifier checks and in the scale-factor calculation.
- **"Did you fix it?"** Not as of December 5: the lock-out fix has not been built. It has a pre-registered gate it must pass first.
- **"Have you run it on the held-out recordings?"** Method C has not been run by us on them. One recording (1870368630) was removed from the held-out no-attack set on December 5 after clips of it were received from a teammate, leaving 6. The earlier keypoint classifier check used MARS keypoints from all 50 recordings, so "held-out" here means not run through the video method.
- **"What is MARS?"** The Mouse Action Recognition System (MARS), Segalin et al., eLife 2021;10:e63720, doi 10.7554/eLife.63720; its keypoints ship with the dataset, and we use them as the reference, not as a benchmarked system. Pixel error is measured against MARS tracker output, not human-marked points.

## Do not say

- "Never opened" or "untouched" about the reserved demo recording.
- "0.90" as the MARS reference. No calculation behind it was found; the traceable value for that one recording is 0.94.
- "98.3%" as accuracy. It only measured whether a crop box contained a mouse.
- "Benchmarked against MARS." MARS is our reference, not a competitor we beat.
