# Tracking spike: gates and pass thresholds

Written 2026-12-03, before any tracker training or tracker run. Status: **approved by Sid on 2026-12-03, before any tracker training or run**.
Branch: `video-tracking-spike`.

## 1. Tracker choice

Train our own two-mouse, seven-point tracker with **SLEAP**, on frames from the four DANDI 000564
demo videos (1624285452, 1575593225, 663682885, 1622370886). Training labels are the MARS keypoints
stored in `behavior_groups/data/version_b_test/mars.npz`.

Keypoints, in order: nose, ear_left, ear_right, neck, hip_left, hip_right, tail_base.
Mouse 0 is the resident (black), mouse 1 the intruder (white).

Not used: MARS code or weights (no license file), SuperAnimal code or weights.

**How this differs from Version B.** Version B used SuperAnimal-TopViewMouse weights as they came,
with no training on this footage, and the detector rarely found both mice. This tracker is trained
on this lab's camera, arena and mouse colors. That is a reason it may do better, not evidence that
it will.

## 2. Evaluation design: leave one video out

Four folds. Each fold trains on three videos and tests on the fourth.

Fold 1 holds out video 1575593225 (stress) and is trained on the other three. Folds 2 to 4 hold out
the remaining videos, in any order. This choice was fixed on 2026-12-03, before any run.

- No frame from the held-out video is used for training, early stopping or choosing settings.
- Any validation frames come from the three training videos.
- Training frames are chosen without reading the human behavior labels.
- Settings are the same in all four folds and are not changed after seeing a held-out result.
- The model input uses the committed scale factor, 0.773765446567018, unchanged.
- The classifier (`ml/model.joblib`) is unchanged.

## Environment

- Training and measurement run in Google Colab on a T4 GPU.
- The videos and labels stay in Google Drive and are never committed to the repository.
- The speed threshold is measured on that T4.

## 3. Why the test is not circular, and what it does not show

The MARS keypoints are only training targets. The held-out video's MARS keypoints are never trained
on. The independent check is attack F1 against the **human** attack labels, which the tracker never
sees.

Limits on that claim:

- Keypoint error versus MARS measures agreement with the teacher on an unseen video. It is not
  accuracy against ground truth. MARS mistakes count as correct if the new tracker copies them.
- The result can show generalization to an unseen video from this setup only. It says nothing about
  another lab, camera, arena or strain.
- The scale factor was computed from this lab's MARS pose, including these four videos. It uses no
  behavior labels and stays fixed.
- These four videos have been looked at before (video demo, Version B). The human labels are not new
  to us, only to the tracker.
- Only two of the four videos contain human-labelled attack, so the F1 check rests on those two,
  plus false alarms on all four.

## 4. Reference attack F1 (computed first, from mars.npz)

Computed 2026-12-03 with the unchanged classifier on `mars.npz` keypoints times the scale factor,
every frame, against the human attack labels in the same file. The counts match
`frontend/src/data/classifier_check.json` for the recordings compared.

| Video | Condition | Frames | Human attack frames | TP | FP | FN | F1 |
|---|---|---|---|---|---|---|---|
| 1624285452 | naive | 19,092 | 0 | 0 | 46 | 0 | undefined (no human attack) |
| 1575593225 | stress | 17,127 | 1,974 | 1,944 | 2,285 | 30 | 0.627 |
| 663682885 | social isolation | 17,126 | 490 | 476 | 47 | 14 | 0.940 |
| 1622370886 | mated | 17,127 | 0 | 0 | 0 | 0 | undefined (no human attack) |
| **Pooled** | | 70,472 | 2,464 | 2,420 | 2,378 | 44 | **0.666** |

## 5. Pass thresholds (set before any run)

All four must pass. Thresholds are not changed after a run.

| # | Measure | Pass |
|---|---|---|
| 1 | Both mice found, on the held-out video | at least 90% of frames, in each of the four folds |
| 2 | Keypoint error versus MARS, video px | median at most 5.4 **and** 90th percentile at most 10.9, in each fold |
| 3 | Attack F1 versus human labels, pooled over the four held-out predictions | at least 0.616 (reference 0.666 minus 0.05) |
| 4 | Speed on a T4 GPU, 100 s clip (3,000 frames at 30 fps) | at most 5 minutes, end to end (at least 10 frames per second) |

### Definitions

- **Both mice found:** two predicted animals, matched one to one with the two MARS mice, each with
  at least 5 of 7 points predicted and within 21.8 video px (4x the noise level) of the same-named
  MARS point.
- **Keypoint error:** distance from each predicted point to the same-named MARS point, pooled over
  all points in frames where both animals are predicted, whether or not the frame counts as "found".
  Resident and intruder identity is the tracker's own, so identity swaps and left/right swaps count
  as error. The share of points not predicted is reported alongside.
- **Identity:** the rule assigning resident and intruder uses only the video and tracker output, and
  is fixed before the first held-out run.
- **Missing points for the classifier:** interpolate gaps. Longer gaps hold the last pose, as in the
  Version B test. All frames are scored; none are dropped.
- **F1 threshold:** a score above the reference passes. Per-video F1 for the two attack videos and
  false-alarm frames for the other two are reported, but do not decide.
- **Speed:** from reading the video file to final per-frame behavior labels, including model loading.
  Training time is not included.

### Where the noise level comes from

5.4 video px is the median frame-to-frame keypoint movement in video 1575593225, the "1x typical
movement" level of `ml/noise_demo_clip.py`; 10.9 px is 2x. The other three videos move less (3.4 to
4.0 px). The noise study added Gaussian jitter with that standard deviation on each axis, which is
not the same statistic as a median or 90th percentile distance error. Real tracker errors (swaps,
drift, lost points) were not tested by it. These thresholds are chosen bars, not a guarantee that
F1 will hold.

## 6. Stop rule

**Go or no-go on the evening of December 5, 2026 (by 9 pm Eastern).**

- **Early stop after fold 1:** if fold 1 finds both mice in under 80% of frames, or its median
  keypoint error is above 10.9 video px, declare no-go immediately and do not run folds 2 to 4.
- **Go:** all four thresholds pass.
- **No-go:** any threshold fails, or any of the four folds is unfinished or unmeasured.
- On no-go, stop the spike. No extension, no retuning, no relaxed thresholds. Present Version A for
  the December 9 deadline.
- A go does not authorize deployment. Hosting and upload are a separate decision; the current Vercel
  backend caps request bodies at 4.5 MB and has no GPU.

## 7. License and attribution requirements

### DANDI 000564 data (CC BY-NC-SA 4.0)

- **Attribution:** credit the InvincibleJellyfish lab (Moriel Zelikowsky, Michael Conoscenti) and
  cite: Marks, M., Yang, R., Liu, Z., et al. (2026). Days of our Mice (DooM): a cross-laboratory
  dataset of mouse social behavior (Version 0.261015.2324) [Data set]. DANDI Archive (EMBER).
  https://doi.org/10.60533/ember-dandi.000564/0.261015.2324
- **License link:** https://creativecommons.org/licenses/by-nc-sa/4.0/
- **State changes:** say that videos were trimmed or re-encoded, frames extracted, keypoints used as
  training labels, and a model trained.
- **NonCommercial:** no commercial use of the data or anything made from it.
- **ShareAlike:** anything adapted from the data that we share carries the same license. As a
  cautious choice, treat trained weights, predictions, overlay images and videos this way.
- **Do not commit** videos, frames, labels or weights to the repository.

### SLEAP software (read from GitHub on 2026-12-03; not legal advice)

- `talmolab/sleap`: BSD 3-Clause Clear. The LICENSE text on `main` limits permitted redistribution
  to "academic and research use only", and grants no patent rights.
- `talmolab/sleap-nn` (the training and inference engine, per its README): **GPL-3.0**. Copyleft
  applies if we distribute it or a modified version.
- Before any public deployment, someone must confirm these terms allow it.
- Cite: Pereira, T. D., et al. (2022). SLEAP: A deep learning system for multi-animal pose tracking.
  Nature Methods.
- If pretrained backbone weights are used, record their source and license here first. Otherwise
  train from scratch.
