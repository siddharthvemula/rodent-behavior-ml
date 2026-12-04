# Spike 3 gates (written before any Method D or C code or results)

Context: Spike 1, Spike 2 Method A and Method B all stopped without passing. These two further bounded attempts decide whether video-only input can ship as a feature labeled EXPERIMENTAL. Version 2 ships regardless.

## Methods and stop times
- Method D: silhouette-geometry keypoints, no learning. Stop: Fri 2026-12-04 2:00 PM ET.
- Method C: small ImageNet-pretrained pose network trained on our brightness crops with MARS keypoints. Train on 1622370886 and 1624285452, test on 663682885. Stop: Sat 2026-12-05 12:00 PM ET.

## Pass bars (all must pass, same for both methods)
1. Keypoint error on 663682885: median at most 15 px and 90th percentile (p90) at most 40 px.
2. Attack F1 at least 0.40 on the human-labeled frames of 663682885 (MARS keypoints reference: 0.90).
3. False attack rate on each of 1622370886 and 1624285452 no more than 10 percentage points above the MARS-keypoint baseline on the same video.
4. Both mice present in at least 90 percent of frames.

## Definitions
- Error: pixels in the original video resolution, pooled over all 7 keypoints, both mice, with the better of the two identity assignments per frame. Frames with a missing mouse are left out of the error and counted against bar 4.
- Bar 4 applies to each of the three Stage A videos separately.
- Frames with a missing mouse count as "not attack" predictions for bar 2.
- No change to bars, definitions or test videos after seeing results.

## Limitations, stated in advance
- Reference keypoints are MARS output, not human annotation, so error means disagreement with MARS.
- For Method C, the two no-attack videos are also its training videos, so bar 3 is likely optimistic and is not evidence of generalization.
- 663682885 was already used in earlier spike work, and it is a single video. Passing is preliminary evidence only.
- If a method misses any bar or its stop time, it stops and the result is logged as negative.
