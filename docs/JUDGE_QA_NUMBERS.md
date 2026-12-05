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
- **"Have you run it on the held-out recordings?"** Method C has not been run by us on them. One recording (1870368630) was removed from the held-out no-attack set on December 5 after clips of it were received from a teammate, leaving 6. For the remaining held-out recordings, a teammate's separate model trained, tuned or tested on all of them, so they cannot serve as an independent test of that model. The earlier keypoint classifier check used the MARS keypoints of all 50 recordings from the one lab we use, so "held-out" here means only that we have not run our video method on them.
- **"What is MARS?"** The Mouse Action Recognition System (MARS), Segalin et al., eLife 2021;10:e63720, doi 10.7554/eLife.63720; we use its keypoints as the reference, not as a benchmarked system. For the recordings we use (one lab, 50 videos), `videos.csv` lists `tracking_method` MARS with the same seven body points; the dataset as a whole mixes DeepLabCut (342), SLEAP (195) and MARS (50). Pixel error is measured against MARS tracker output, not human-marked points.
- **"Is the whole dataset MARS-tracked?"** No. For the recordings we use (one lab, 50 videos), `videos.csv` lists `tracking_method` MARS with the same seven body points; the dataset as a whole mixes DeepLabCut (342), SLEAP (195) and MARS (50).
- **"Does it generalize to other labs?"** For the video method: we have not tested it. All our recordings for it come from one lab with one tracker and one 7-point layout; 10 of the other 14 labs in the dataset track different points (4 use the same seven). This is not about the keypoint classifier, which was trained on CalMS21 and checked on this lab (0.78 attack F1, not a fully independent test).
- **"Is the held-out set untouched?"** No. Method C has not been run by us on those 19 recordings (13 attack, 6 no-attack), but a teammate's separate model trained, tuned or tested on all of them, so they cannot serve as an independent test of that model. The earlier keypoint classifier check also used their MARS keypoints. One further recording (1870368630) was removed from the set on December 5.

## Do not say

- "Never opened" or "untouched" about the reserved demo recording.
- "0.90" as the MARS reference. No calculation behind it was found; the traceable value for that one recording is 0.94.
- "98.3%" as accuracy. It only measured whether a crop box contained a mouse.
- "Benchmarked against MARS." MARS is our reference, not a competitor we beat.
