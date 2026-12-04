# Tracking spike 2: attempt log

The rules are in `docs/tracking_spike2_gates.md`. This file records what was run.

## Attempt 1, 2026-12-03, unscored sanity run

**Setup:** SuperAnimal-TopViewMouse, hrnet_w32 pose model with fasterrcnn_resnet50_fpn_v2 detector,
DeepLabCut 3.0.3, Colab T4, default thresholds, `max_individuals=2`, `video_adapt=False`. Clip: first
600 frames (20 s) of the Drive copy of video 663682885 (trimmed copy, 17126 frames, keypoint index i
equals video frame i).

**Speed:** detector 93 s for 600 frames (about 6.4 frames/s) at batch size 1, pose 8 s (about 70
frames/s). Extrapolated to 3000 frames (100 s clip), the detector alone is about 8 minutes, over the
5 minute gate unless batching helps.

**Detection:**

- animal0 had real detections (confidence above 0) in 43 of 600 frames, animal1 in 3 of 600.
- Both animals with all 7 mapped keypoints: 3 of 600 frames (0.5%).
- Max confidence 0.985 and 0.847. First detections at frame 283.
- Visual check: frames 100 and 350 show both mice clearly visible and apart with no detection. Frame
  399 shows detections that are scattered and noisy.

**Note:** an earlier count of 600 of 600 was a bug (DeepLabCut 3 fills undetected keypoints with -1,
not NaN). The corrected count uses confidence above 0.

**Status:** this is a sanity run, not a scored Stage A result. The Stage A pass conditions were not
evaluated. Held-out video 1575593225 untouched.

**Options under consideration, not decided:**

- detector threshold change
- color-based mouse cropping before the pose model
- fine-tuning SuperAnimal on MARS-labeled frames from two videos and testing on the third
- MARS pretrained models

## SuperAnimal scale and threshold sanity runs (entry dated 2026-12-04)

Unscored sanity runs, not Stage A results. First 600 frames of video 663682885, 1024x768, T4,
DeepLabCut 3.0.3, SuperAnimal-TopViewMouse hrnet_w32 with fasterrcnn_resnet50_fpn_v2 detector,
`max_individuals=2`. A frame counts as present only if likelihood > 0 for all 7 mapped keypoints.

**Results:**

| Run | animal0 present (of 600) | animal1 present | both present |
|---|---|---|---|
| 1. Default settings, original scale | 43 | 3 | 3 |
| 2. 2x upscaled video (2048x1536), detector 5.5 frames/s | 45 | 4 | 4 |
| 3. `bbox_threshold=0.3`, original scale | 43 | 3 | 3 |
| 4. `bbox_threshold=0.01`, original scale | 43 | 3 | 3 |

Run 4 detector boxes: 0 in 557 frames, 1 in 40, 2 in 3.

**Notes:**

- Counts were identical at `bbox_threshold` 0.9 (default), 0.3 and 0.01, so that setting does not appear
  to change the results in the video path. In the installed code it is passed along as `bboxes_pcutoff`;
  the detector's own `box_score_thresh` defaults to 0.01. Whether the setting reaches the detector is
  unconfirmed.
- **Deviation from my own rule:** the pre-set rule said to try 3x after the 2x run came back under 50%.
  I skipped it on purpose because 2x changed almost nothing (3 to 4 frames), so the scale hypothesis
  looked falsified.
- The `_full.pickle` was reported as saved but not found on disk; the `_before_adapt.json` file was used
  instead.
- No held-out data was touched (video 1575593225 never opened). No gates or mapping were changed.
- **Conclusion so far:** the default off-the-shelf pipeline finds both mice in under 1 percent of frames.
  Root cause not established.

**Candidate next steps, not yet run:**

- brightness-based mouse crops fed to the pose model
- fine-tuning on MARS-labeled frames (train on the two no-attack videos, test on 663682885)
- ship version 2 at the 3:00 PM Friday hard stop

## Method B results and stop (2026-12-04)

**Box test** (frozen parameters, TEST set = second half of each Stage A video): all mice at 97 percent or
higher in every video, pooled 98.7 percent resident and 98.3 percent intruder. **Passed.**

**Pose sanity test** (first 600 frames of 663682885, Colab T4, DeepLabCut 3.0.3, SuperAnimal-TopViewMouse
hrnet_w32 with fasterrcnn_resnet50_fpn_v2, `max_individuals=1`, on the 448 px crops):

- Blob found for both mice in 600 of 600 frames.
- All 7 keypoints (likelihood > 0) present in the resident crop in 3 frames, in the intruder crop in
  7 frames, and in both in 1 of 600 frames (the rule needed 540).
- The correct-mouse check was 100 percent of that single frame, which is not meaningful.
- **Result: FAIL** under the pre-registered rule.

**Decision:** Method B stopped per the pre-registered stop rule. No Stage A scored run and no Stage B
(held-out) run was done. Version 2 ("Your video" tab) is the deliverable.

**Notes:**

- A SciPy compatibility fix (commit `bb92365`, one line, identical on 600 frames on the Mac) was needed
  to run in Colab.
- Root cause of the pose failure is not established (possible domain mismatch for black and white mice or
  grayscale crops; untested).
- The detector took about 85 and 93 seconds per 600-frame crop video on a T4.
- The held-out video was never opened.

No post hoc variants were run, because that would not be covered by the pre-registration.
