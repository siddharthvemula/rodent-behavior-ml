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
