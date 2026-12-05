# Identity spike gates: tracker over time (written and frozen 2026-12-04)

Written before any identity-spike code, diagnostic or result. The baseline results from spike 6
(`docs/tracking_spike6_results.md` on branch `video-tracking-spike`) were already known.

## 1. Question and scope
Can a tracker that uses earlier frames reduce lost-mouse frames and identity swaps in attack frames,
without retraining? The baseline is Method C as spike 6 ran it: the same weights
(sha256 `30cba53fc9c1b25ce25b190bf954125b5eebd65b2bd2b59cfad919e30e12070b`), cropper parameters and
classifier. Only this tracker candidate is judged. Retraining and augmentation are not part of it.

**Deployment:** a candidate that wins is reported as "evaluated, not deployed". The live site, v3-video,
the demo and the write-up numbers stay on the baseline. A deploy happens only if the owner explicitly
asks for it by Sunday 2026-12-06 night.

## 2. Recordings (DANDI 000564, InvincibleJellyfish)

| Set | Recordings |
|---|---|
| Development, attack (11) | 663682885, 148382937, 193645959, 329207849, 811519784, 1266015456, 1574549259, 1613426084, 1700300193, 1737795006, 2116375223 |
| Development, no attack (5) | 2161338, 29275550, 53935139, 262394522, 620922286 |
| Held-out, attack (13, all 1280x960) | 1106234543, 1108562754, 1205744881, 1386249360, 1569549849, 1633648033, 1641568569, 1792494407, 415753207, 495514130, 639121386, 671081773, 911333935 |
| Held-out, no attack (7, 1024x768) | 1239781346, 1239915365, 1515302644, 1870368630, 2120950784, 648966646, 764405255 |

- The reserved demo recording is in neither set.
- 1622370886 and 1624285452 trained the network and are not scored.
- The held-out recordings are not downloaded or run until the rule in section 5 allows it. They were used
  earlier in the classifier check on MARS keypoints, so they are not unseen by the classifier pipeline.
  Method C has not been run on them.
- **Resizing:** each 1280x960 frame is scaled to 1024x768 (ffmpeg `scale`, default filter, no lossy
  re-encoding), and its MARS keypoints are multiplied by 0.8. Baseline and candidate get the same frames.
  Cropper parameters are not changed for these recordings.
- **Any claim from the held-out attack set must say it is on resized 1280x960 recordings.**
- Alignment is checked as in spike 6 gates section 5, after resizing. If a recording fails, the run stops
  before scoring and the cause is reported. The only allowed exclusion is a file that cannot be decoded
  after one fresh download of the listed size.

## 3. Definitions
- **Attack frame:** a human `mouse1 -> mouse2 attack` frame inside the pose window.
- **Strict assignment:** output mouse 0 is compared with MARS mouse1 (resident), output mouse 1 with
  mouse2 (intruder). Never the better of the two, except inside the swap test.
- **Present:** the pipeline's presence flag for that mouse in that frame.
- **Mouse error:** median over its 7 keypoints of the distance to the same-named MARS keypoint, in
  1024x768 pixels.
- **Usable-both rate (primary):** share of attack frames where both mice are present and each mouse error
  is at most 30 px under the strict assignment.
- **Swap rate:** share of attack frames where both mice are present and the mean distance over the 14
  keypoints is smaller with the two mice exchanged than under the strict assignment.
- **Presence rate:** share of attack frames where both mice are present (spike 6 bar 5).
- **Keypoint error:** median and 90th percentile of strict point distances, pooled over all held-out
  recordings, on frames where baseline and candidate both mark both mice present.
- **Attack F1:** summed frame counts over the attack recordings, unchanged classifier and
  0.773765446567018 scale factor, frames with a missing mouse counted as "not attack".
- **False attacks per hour:** predicted attack frames divided by frames, times 108,000, pooled over the
  no-attack recordings.
- **Speed:** wall time on the same machine and the same recording, candidate divided by baseline.

Pooled rates are summed counts. MARS keypoints are tracker output, not human annotation.

## 4. Development gate
The held-out set is opened only if the candidate raises the pooled usable-both rate on the 11 development
attack recordings by at least 10 percentage points over the baseline. Before opening it, candidate code and
parameters are frozen and committed. Development results are not evidence for the claim.

## 5. Adoption rule (held-out only, one run, baseline and candidate side by side)

**Validity rule, checked first:** if the baseline's presence rate over **all frames** of the 13 held-out
attack recordings is under 85 percent, the resized set is not comparable and nothing is adopted.

"Adopt" means every row holds:

| Check | Threshold |
|---|---|
| Usable-both rate, pooled | up at least 10 percentage points |
| Held-out recordings with at least 100 attack frames (11 of 13) whose usable-both rate is strictly higher | at least 8 |
| Median keypoint error | worse by no more than 1 px |
| p90 keypoint error | worse by no more than 3 px |
| Attack F1 | lower by no more than 0.02 |
| Swap rate | higher by no more than 1 percentage point |
| False attacks per hour | no more than baseline + 100 |
| Speed | no more than 1.25 times baseline |

## 6. If it does not win
The current model and live site are kept, every number is reported as a negative result, and no second
variant is run on the held-out set. No threshold, definition or recording list changes after this commit.

## 7. Order of work and limits
1. Diagnostic on the saved spike 6 baseline outputs (development only, no downloads).
2. Building and tuning the tracker starts only when the owner says so.
3. Spike 4 scoring (Saturday 2026-12-05 12:00 PM ET) comes before this work.
4. Decision point: Sunday 2026-12-06 night. Feature freeze: Monday 2026-12-07.

A win would be evidence of relative improvement on resized recordings from one lab and one camera setup.
It would not remove the "experimental" label.

## Disclosure and exclusion, 2026-12-05: recording 1870368630

On 2026-12-05 Mehul sent 60 second rendered clips (a tracked clip and a live replay clip) of recording 1870368630, which is in the held-out no-attack set. The tool and model that made them are not yet known.

Before any held-out results exist, recording 1870368630 is excluded from the held-out no-attack set. The set now has 6 recordings: 1239781346, 1239915365, 1515302644, 2120950784, 648966646, 764405255. It must not be described as unopened.

We had not run Method C on this recording, and no result from it was used to make this decision.

## Disclosure, 2026-12-05 5:39 PM ET: a teammate's model used every held-out recording

A teammate's separate YOLO-pose model (e_v3, declared by him) was trained, tuned or tested on every identity held-out recording: all 13 attack recordings (9 trained, 2 tuned, 2 test) and all 6 no-attack recordings (5 trained, 1 test).

| Set | His use | Recording IDs |
|---|---|---|
| Held-out attack | Trained (9) | 1106234543, 1108562754, 1205744881, 1569549849, 1633648033, 415753207, 495514130, 671081773, 911333935 |
| Held-out attack | Tuned (2) | 1386249360, 1792494407 |
| Held-out attack | Test (2) | 1641568569, 639121386 |
| Held-out no-attack | Trained (5) | 1239781346, 1239915365, 1515302644, 2120950784, 648966646 |
| Held-out no-attack | Test (1) | 764405255 |

- Method C has not been run by us on these recordings.
- Any head-to-head comparison between the teammate's model and Method C on them would be invalid.
- Nothing in spike 4's bars (663682885 and the 8 side recordings) overlaps his declared lists.

## Disclosure, 2026-12-05: the teammate's answers about 1870368630 and 1624285452

These are the teammate's own statements as relayed to us. We have not independently verified them.

**1. Recording 1870368630**
- The submitted model e_v3 never used it.
- It was in the validation set of his earlier models e_v1 and e_v2, which used 40 of its frames only to pick a checkpoint and did not train on it.
- The tracked clip and the live clip were made from it with e_v1.
- He also measured e_v1 pixel error against MARS keypoints on it and ran the classifier on its MARS keypoints.
- It is among the 50 recordings in the old classifier check.

**2. Recording 1624285452**
- It was in the validation set of all three of his model versions and was never trained on.
- He ran e_v1 and the classifier on a 60 s clip of it from frame 6935.
- Earlier, he ran SAM 2 and a zero-shot YOLO segmentation on it.

**3. Scale factor**
- His behavior classifier's scale factor (0.774) was fitted on unlabeled pose from all 50 recordings before our hold-out request.
- It plays no part in his keypoint files.
