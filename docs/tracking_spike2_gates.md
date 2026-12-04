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
- **Stage A (screen):** run on videos other than held-out video 1575593225, scored against our labeled
  frames. Pass needs ALL of:
  - both mice found in at least 90% of frames;
  - median error at most 5.4 px;
  - p90 at most 10.9 px (median and p90 after scaling 1024x768 coordinates by 0.773765446567018);
  - classifier attack F1 on tracker keypoints at least 0.616.
- **Stage B (one shot):** run held-out video 1575593225 exactly once, only after Stage A passes, judged
  with the original gates in `docs/tracking_spike_gates.md`, including at most 5 minutes for a 100 s
  clip on a T4.
- Changes between runs are allowed only based on Stage A output, never held-out output.

## Licenses

- SuperAnimal is academic non-commercial.
- DANDI 000564 is CC BY-NC-SA 4.0.
- Do not commit videos or model weights.
