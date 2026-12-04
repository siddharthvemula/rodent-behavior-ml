# Tracking spike 2: gates

Dated 2026-12-03. Written before any run of this spike.

## Goal

Test whether a pretrained tracker (first DeepLabCut SuperAnimal-TopViewMouse, then MARS if needed) can
produce keypoints that our existing classifier reads well enough for a live video demo. No training
from scratch.

## Hard stop

**Friday 2026-12-04 at 3:00 PM Eastern.** If Stage A is not passed by then, the spike ends and
version 2 ships.

## Rules fixed in advance

- The keypoint mapping from the tracker's names to our 7 (nose, ear_left, ear_right, neck, hip_left,
  hip_right, tail_base) is written down before any run. If any of the 7 has no clear counterpart, say
  so and count the model as not covering it.
- Mouse identity (which is the resident) must be assigned by a stated rule written before the run.
- **Stage A (screen):** run on videos other than held-out video 1575593225. Pass needs BOTH:
  - both mice found in at least 90% of frames;
  - classifier attack F1 on tracker keypoints at least 0.616 against the human behavior labels.

  Pixel error (median and p90) is reported as a diagnostic only. It is not a pass/fail condition.
- **Stage B (one shot):** run held-out video 1575593225 exactly once, only after Stage A passes, judged
  with the original gates in `docs/tracking_spike_gates.md`, including at most 5 minutes for a 100 s
  clip on a T4.
  The circularity caveat (correction 3 below) is stated next to the pixel-error result.
- Changes between runs are allowed only based on Stage A output, never held-out output.

## Licenses

- SuperAnimal is academic non-commercial.
- DANDI 000564 is CC BY-NC-SA 4.0.
- Do not commit videos or model weights.

## Pre-run corrections, 2026-12-03

No run of this spike has happened yet.

1. The limits of median error at most 5.4 px and p90 at most 10.9 px are measured in raw video pixels,
   the same units as `docs/tracking_spike_gates.md`. The 0.773765446567018 factor applies only when
   feeding keypoints to the classifier, never to the error gate.
2. Our frame labels are MARS pose output, not human annotation. Scoring MARS against them is circular,
   and SuperAnimal would be penalized for keypoint style differences. So in Stage A, pixel error is a
   diagnostic only. The Stage A pass conditions are: both mice found in at least 90% of frames, AND
   classifier attack F1 on tracker keypoints at least 0.616 against the human behavior labels.
3. Stage B keeps the original gates unchanged. This caveat must be stated next to its pixel-error
   result: **the reference is MARS pose output, not human annotation. The error measures agreement with
   MARS, not true accuracy. For a MARS tracker the comparison is circular, and another tracker is
   penalized for keypoint style differences.**
4. The MARS repository showed no license file. MARS use is for the hackathon only, and nothing from it
   is redistributed.

## Keypoint mapping, SuperAnimal-TopViewMouse, 2026-12-03, written before any run

| Classifier name | SuperAnimal name |
|---|---|
| nose | nose |
| ear_left | left_ear |
| ear_right | right_ear |
| neck | neck |
| hip_left | left_hip |
| hip_right | right_hip |
| tail_base | tail_base |

- SuperAnimal predicts 27 keypoints. None of our 7 are missing.
- Matching names do not guarantee identical placement. This is to be judged by Stage A, not assumed.
- SuperAnimal has no individual identity output, so an identity rule is still to be fixed before any run.

## Identity rule, 2026-12-03, written before any tracker run

1. **Evidence:** on videos 1622370886, 1624285452 and 663682885, mouse index 0 (resident) was the darker
   mouse in 100% of sampled non-touching frames (198, 195 and 200 frames; mean brightness about 75
   against about 220). Caveat: touching frames were excluded from this check.
2. **Rule:** the resident (index 0) is the darker of the two detected mice, measured as the mean of
   median grayscale values in 9x9 windows at neck, left hip and right hip of each detection. The other
   detection is the intruder (index 1).
3. **Fallback, fixed in advance:** when the two detections' neck points are closer than 60 px, do not
   use color; keep the identity assignment from the previous frame by nearest-keypoint matching. If only
   one mouse is detected in a frame, that frame counts as "both mice found: no" and its identity is
   assigned by the same color rule.
4. **Alignment:** keypoint index i corresponds to original video frame 4950+i (trimmed video frame i).
   Verify the frame count equals T before any run.
5. Stage A pass conditions stay exactly as written earlier. The identity rule is part of the system
   under test, so identity swaps count against it.

### Gap fixes, written before any tracker run

1. **Lone detection:** when only one mouse is detected in a frame, compute its brightness score (mean of
   median grayscale in 9x9 windows at neck, left hip, right hip). Score below 150 means resident
   (index 0), 150 or above means intruder (index 1). The cutoff 150 is the midpoint of the measured
   means (about 75 to 79 for the resident, about 216 to 224 for the intruder) and must not be changed
   after seeing tracker output.
2. **Touching pair with no previous assignment** (first frame, or identity lost): apply the color rule to
   the two detections as best effort. No special handling; identity swaps from this case count against
   the tracker.

## Method B: brightness crops

Pre-registered 2026-12-04, before any Method B run.

**Method:**

1. Find each mouse by brightness. Resident (mouse index 0) = dark mask, intruder = bright mask, per the
   identity rule already in this file. Take the largest connected component of each mask after a small
   morphological opening, and use its centroid.
2. Smooth each mouse's centroid over time, then cut a fixed-size square window around it (clipped to the
   frame). Make one crop video per mouse.
3. Run SuperAnimal-TopViewMouse (hrnet_w32, fasterrcnn_resnet50_fpn_v2, `video_adapt=False`) on each
   crop video with `max_individuals=1`, then add the crop offsets back to get full-frame keypoints. Use
   the same 7-keypoint mapping already in this file.
4. The numeric parameters (dark and bright thresholds, kernel size, smoothing amount, crop size) are set
   once, from sampled frames of the three Stage A videos only (1622370886, 1624285452, 663682885),
   recorded in this file, and then frozen before any scored run. Never from the held-out video.

**Tests, in order, each with a pre-set stop rule:**

- **Box test** (CPU, no GPU): in the Stage A videos, the resident box and intruder box each contain all
  7 MARS keypoints of the matching mouse in at least 90 percent of frames. Diagnostic only, since MARS
  labels are not human labels. If it fails, stop Method B and ship version 2.
- **Pose sanity test:** first 600 frames of 663682885 (the same clip as the earlier unscored runs), both
  mice with all 7 keypoints (likelihood > 0) in at least 540 of 600 frames. If not, stop Method B.
- Then the existing Stage A gates (both found in at least 90 percent, attack F1 at least 0.616 against
  human labels, reported next to the 0.90 MARS reference and the attack frame count) and Stage B rules
  apply unchanged.
- Hard stop stays Friday 2026-12-04, 3:00 PM Eastern.

### Method B amendments (before any run)

1. The box test is a real stop rule. "Diagnostic only" means it is not scored against human labels and is
   not a headline result, because MARS keypoints are not human labels. If the box test fails its
   90 percent rule on the Stage A videos, Method B stops.
2. Dark mask and bright mask are separate, so identity is never decided by neck distance in Method B. The
   60 px neck rule in the identity section does not apply to the masking step. Touching mice do not swap
   identities by construction, because identity comes from the mask color.
3. **Blob fallback:** if a mask is empty, or its largest component jumps farther than a maximum centroid
   jump between consecutive frames, or its area is outside a plausible range, carry the previous
   smoothed centroid forward and count that frame as missing for the 90 percent target. Cap the
   carry-forward at a maximum number of frames, after which the mouse counts as lost until a valid blob
   returns.
4. The maximum centroid jump, the area range and the carry-forward cap are set once from sampled frames
   of the three Stage A videos only (1622370886, 1624285452, 663682885), recorded in this file, and
   frozen before any scored run.
5. After a mouse is marked lost, the maximum centroid jump limit does not apply to the first valid blob
   that returns. That blob is accepted if its area is in the plausible range and its mask color matches
   the mouse (dark for resident, bright for intruder). The frames while lost still count as missing for
   the 90 percent target.

## Method B frozen parameters

Recorded 2026-12-04. Frozen: no parameter was changed after the TEST numbers were seen. Code:
`tools/method_b/`. No pose model has been run with Method B.

**Videos and split:** Stage A videos only (1622370886, 1624285452, 663682885), trimmed copies, frame i
equals keypoint index i. Frame counts matched: 17127, 19092, 17126. 200 evenly spaced samples per video.
Calibration set: the samples in the first half of each video (300 frames in all). TEST set: the samples in
the second half (300 frames). This time-block split replaces the alternating split first proposed.

**Arena rectangle amendment (accepted before calibration):** both masks are limited to one fixed
rectangle for all three videos, the bounding box of the calibration-set MARS keypoints plus 20 px.
**Limitation:** the rectangle is specific to this camera and arena, so it does not carry over to uploaded
videos. It came out as nearly the whole frame, so here it excludes very little.

| Parameter | Value | How it was chosen |
|---|---|---|
| Arena (x0, y0, x1, y1) | 0, 0, 1024, 756 | as above, clipped to the frame |
| Blur | 5x5 mean | fixed in advance |
| Dark threshold (resident, below) | 90 | grid 40 to 140: most calibration frames with the blob centroid inside the MARS box (299 of 300) |
| Bright threshold (intruder, above) | 220 | grid 160 to 240: same rule (300 of 300) |
| Opening kernel (square) | 3 | grid 3, 5, 7: all tied at 599 of 600, smallest taken |
| Smoothing | 5 frames, trailing | fixed in advance |
| Crop side | 448 px | 1.5 x 99th percentile of the larger keypoint box side (295.0 px), both mice pooled, rounded up to a multiple of 32 |
| Maximum centroid jump | 80 px | 3 x 99th percentile of one-frame MARS center movement (26.4 px), rounded up to 10 |
| Area range | 2207 to 61965 px | half the 1st percentile (4416) to twice the 99th (30982) of correct blobs, both mice pooled |
| Carry-forward cap | 15 frames | fixed choice, MARS gives no basis for it |
| First frame | treated as lost | fixed in advance |

**Implementation choices not spelled out in the accepted proposal** (set in code before the run): tied
thresholds take the upper middle value (dark tie 80 and 90; bright tie 200 to 230); one kernel for both
masks; the jump is measured from the last accepted blob centroid; the average uses accepted blobs only and
restarts after "lost"; scipy and ffmpeg, no OpenCV.

Every frame was tracked and only the samples scored. A carried or lost frame counts as a failure.

**Box test, TEST set only** (box contains all 7 MARS keypoints of the matching mouse; pass is at least 90
percent for each mouse in each video):

| Video | Resident | Intruder |
|---|---|---|
| 1622370886 | 98/100 (98%) | 99/100 (99%) |
| 1624285452 | 99/100 (99%) | 97/100 (97%) |
| 663682885 | 99/100 (99%) | 99/100 (99%) |
| Pooled (shown only) | 296/300 (98.7%) | 295/300 (98.3%) |

**Result: the box test passes.**

**Limits on what this shows:**

- A 448 px box is large against a 1024x768 frame, so containment is an easy test. When the mice are near
  each other, one crop holds both, and `max_individuals=1` may pick the wrong mouse. The box test does
  not check this.
- In at least one close overlay frame (663682885, frame 10717) the MARS resident points lie on top of the
  intruder's, so MARS is unreliable there.
- Calibration and TEST frames come from the same videos, so this is not a test on a new video.

## Method B amendment: pose sanity correctness check

Added 2026-12-04, before any Method B pose run.

The pose sanity test (first 600 frames of 663682885) passes only if BOTH:

- (a) both mice have all 7 keypoints (likelihood > 0) in at least 540 of 600 frames, AND
- (b) in at least 90 percent of the frames where both are present, the resident-crop skeleton is closer to
  the MARS resident than to the MARS intruder, AND the intruder-crop skeleton is closer to the MARS
  intruder than to the MARS resident (closeness = mean distance over the 7 keypoints in full-frame
  pixels).

**Reason:** the 448 px crops can contain both mice, so presence alone could pass when both crops show the
same mouse. MARS is a diagnostic reference, not human truth. If the test fails, Method B stops and we ship
version 2.

**How it is computed, fixed before the run:**

- A frame where a mouse's blob is carried forward or lost counts as that mouse not present (as in
  amendment 3), whatever the pose model returns.
- A box clipped at the frame edge is placed at the top left of a black 448x448 crop frame, so full-frame
  keypoints are crop keypoints plus the box's top-left corner. A lost mouse gets an all-black crop frame.
- Crop videos are grayscale.

### Compatibility fix (2026-12-04)

The mask is now cast to integer before `scipy.ndimage.find_objects` for newer SciPy (the first Colab run
failed there with a TypeError). Behavior unchanged: boxes and present flags verified identical on the first
600 frames of 663682885. No parameter changes. The error was not reproduced on the Mac used for the check
(SciPy 1.18.1, NumPy 2.2.6).
