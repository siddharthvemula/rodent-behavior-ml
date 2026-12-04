# Spike 6 gates: broader test of Method C

Written 2026-12-04, before any of the recordings below was downloaded or run through Method C. Written after seeing the Method C results on 663682885, including its attack-frame presence of 64.5 percent.

## 1. Test set (by rule, not by choice)
All DANDI 000564 InvincibleJellyfish recordings at 1024x768 with human attack labels, excluding the videos already used or reserved, plus the 5 lowest-numbered ones at 1024x768 without attack. "Attack" means at least one `mouse1 -> mouse2 attack` frame inside the pose window.

- **With attack (10):** 148382937, 193645959, 329207849, 811519784, 1266015456, 1574549259, 1613426084, 1700300193, 1737795006, 2116375223
- **Without attack (5):** 2161338, 29275550, 53935139, 262394522, 620922286

## 2. Method C is unchanged
- Network weights `model_c.pt`, sha256 `30cba53fc9c1b25ce25b190bf954125b5eebd65b2bd2b59cfad919e30e12070b`.
- Method B cropper parameters as in `tools/video_to_keypoints/params.json`.
- Pipeline: `keypoints_from_video` in `tools/video_to_keypoints/video_to_keypoints.py`, branch v3-offline, commit `e8d5586`.
- No retraining and no retuning on any of these recordings.
- The command-line tool rejects a video with both mice found in under 90 percent of frames. That rejection is **not** used here, so no recording can drop out through it. Whether the tool would have rejected each recording is reported.
- Classifier, 0.773765446567018 scale factor, error definition and missing-mouse handling are those of `docs/tracking_spike3_gates.md` and `tools/method_c/score.py`.

## 3. Bars
Each is computed per recording and pooled. For each bar the number of recordings that pass it is reported.

| Bar | Requirement | Applies to | Pooled as |
|---|---|---|---|
| 1 Keypoint error vs MARS, raw px | median at most 15 and p90 at most 40 | all 15 | all keypoints together |
| 2 Attack F1 vs human labels | at least 0.40 (MARS-keypoint F1 reported beside it) | 10 with attack | summed frame counts |
| 3 False attack rate | at most 10 percentage points above MARS keypoints on the same frames | 5 without attack | all frames together |
| 4 Both mice present | at least 90 percent of frames | all 15 | all frames together |
| 5 Both mice present in human-attack frames | at least 90 percent | 10 with attack | all attack frames together |

- Bars 2 and 5 (attack-frame bars) apply only to recordings with human attack labels.
- For recordings without attack the reported metric is **false-attack frames per hour** (predicted attack frames divided by frames, times 108,000 at 30 fps), for Method C and for MARS keypoints. Bar 3 above remains the pass rule.
- A bar passes for this camera setup only if its pooled value passes. The overall result is PASS only if all five pooled bars pass. Per-recording values and counts are always reported with it.
- A failing recording is reported, never dropped.
- **Only allowed exclusion:** a video file that cannot be decoded, after one fresh download whose size matches the archive listing. It is named in the report.
- One run. No re-tuning and no re-run after results are seen.

## 4. Scope
Only 1024x768 recordings. The 24 recordings at 1280x960 are out of scope. Any claim covers this camera setup only.

## 5. Frame alignment
- The pose window `[start, stop)` of each recording comes from `read_frame_range` on its `.tracking.pkt`. Pose index i is original video frame start + i.
- A wrapper feeds exactly the frames `[start, stop)` of the original file, in decoding order, into the unchanged crop, tracker and network code. The tracker starts at the first frame of the window. No re-encoded copy is made.
- The wrapper and the check below are written and tried on the full-size originals of the training videos 1622370886 and 1624285452 before any test recording is downloaded.
- **Check, using MARS keypoints and pixels only, never Method C output:** on 200 evenly spaced frames, take the median gray in 9x9 windows at neck and both hips. A frame agrees if the resident value is under 150 and the intruder value is 150 or more. Agreement at offset 0 must be at least 90 percent and strictly higher than at offsets -300, -30, +30 and +300 frames. MARS points are also drawn on 4 frames and looked at.
- The video must also be 1024x768, 30 fps, and have at least `stop` frames.
- If a recording fails the check, the run stops before any scoring and the cause is reported. It is not an exclusion.
- This check would not detect an offset of only a few frames.

## 6. Disk plan
- Everything goes in `~/rodent_spike6/`, outside the repo. Nothing there is committed.
- Download in batches of 3 videos (about 1.7 GB) and start a batch only with at least 8 GB free.
- For each video: check alignment, save keypoints and presence flags, reload the saved file to confirm its shape, then delete that video.
- Only the 15 listed recordings are downloaded.
- **No scoring until keypoints for all 15 (less any allowed exclusion) are saved.**

## 7. Caveats
- These recordings were in the 50-recording classifier check and in the scale-factor calculation, so they are not unseen by the evaluation pipeline. Method C's network never trained on them.
- Method C was trained and first tested on smaller local copies of its videos. These are original files, so encoding may differ.
- MARS output is the keypoint reference, not human ground truth.
- All recordings are from one lab with one camera setup, a black resident and a white intruder.
- Some recordings have few attack frames (811519784 has 51, in one bout), so their per-recording values are noisy.
- On no-attack recordings a 10 point margin is lenient (it allows 10,800 extra frames per hour), so the per-hour numbers should be read directly.
