# Spike 6 results: broader test of Method C

Rules: `docs/tracking_spike6_gates.md`. Scored once, after keypoints for every recording were saved.

## Overall: FAIL

## Pooled

| bar | need | pooled result | pooled verdict | recordings passing |
|---|---|---|---|---|
| 1 Keypoint error, median / p90 | <= 15 / <= 40 px | 8.0 / 20.6 px | PASS | 15 of 15 |
| 2 Attack F1 | >= 0.40 | 0.500 (MARS 0.817) | PASS | 8 of 10 |
| 3 False attack rate | <= MARS + 10 points | 0/h (MARS 192/h) | PASS | 5 of 5 |
| 4 Both mice present | >= 90% | 94.7% | PASS | 14 of 15 |
| 5 Both present in attack frames | >= 90% | 67.2% | FAIL | 0 of 10 |

## Per recording

| recording | attack frames | 1 error | 2 F1 | 3 false attack | 4 present | 5 attack present | tool would reject |
|---|---|---|---|---|---|---|---|
| 148382937 | 446 | 8.4 / 20.0 px pass | 0.652 (MARS 0.908) pass | n/a | 97.3% pass | 76.7% FAIL | no |
| 193645959 | 802 | 7.9 / 19.0 px pass | 0.189 (MARS 0.803) FAIL | n/a | 95.7% pass | 54.5% FAIL | no |
| 329207849 | 3889 | 11.0 / 36.6 px pass | 0.456 (MARS 0.755) pass | n/a | 91.1% pass | 77.5% FAIL | no |
| 811519784 | 51 | 8.1 / 19.3 px pass | 0.528 (MARS 0.415) pass | n/a | 96.6% pass | 39.2% FAIL | no |
| 1266015456 | 3276 | 8.4 / 25.2 px pass | 0.529 (MARS 0.795) pass | n/a | 84.6% FAIL | 60.7% FAIL | yes |
| 1574549259 | 471 | 7.8 / 17.2 px pass | 0.639 (MARS 0.898) pass | n/a | 94.8% pass | 66.2% FAIL | no |
| 1613426084 | 1823 | 8.0 / 21.2 px pass | 0.602 (MARS 0.862) pass | n/a | 94.5% pass | 64.7% FAIL | no |
| 1700300193 | 2497 | 8.6 / 24.6 px pass | 0.509 (MARS 0.878) pass | n/a | 91.3% pass | 67.3% FAIL | no |
| 1737795006 | 638 | 7.6 / 16.8 px pass | 0.354 (MARS 0.929) FAIL | n/a | 94.7% pass | 50.9% FAIL | no |
| 2116375223 | 391 | 7.6 / 17.4 px pass | 0.434 (MARS 0.815) pass | n/a | 93.9% pass | 76.2% FAIL | no |
| 2161338 | 0 | 7.6 / 18.5 px pass | n/a | 0/h (MARS 0/h) pass | 96.0% pass | n/a | no |
| 29275550 | 0 | 7.2 / 16.4 px pass | n/a | 0/h (MARS 170/h) pass | 96.1% pass | n/a | no |
| 53935139 | 0 | 8.1 / 21.0 px pass | n/a | 0/h (MARS 0/h) pass | 97.5% pass | n/a | no |
| 262394522 | 0 | 7.7 / 18.7 px pass | n/a | 0/h (MARS 0/h) pass | 98.1% pass | n/a | no |
| 620922286 | 0 | 8.3 / 24.7 px pass | n/a | 0/h (MARS 789/h) pass | 97.8% pass | n/a | no |

In column 3, `/h` is false-attack frames per hour (recordings without human attack).

Excluded (could not be decoded): none.

## Alignment check (agreement by frame offset)

```
148382937 frames=200 -300:0.385 -30:0.775 +0:1.000 +30:0.805 +300:0.380 OK
193645959 frames=200 -300:0.335 -30:0.720 +0:0.985 +30:0.725 +300:0.325 OK
329207849 frames=200 -300:0.295 -30:0.595 +0:0.975 +30:0.545 +300:0.270 OK
811519784 frames=200 -300:0.230 -30:0.680 +0:0.995 +30:0.700 +300:0.295 OK
1266015456 frames=200 -300:0.270 -30:0.620 +0:0.990 +30:0.660 +300:0.250 OK
1574549259 frames=200 -300:0.490 -30:0.745 +0:0.995 +30:0.775 +300:0.470 OK
1613426084 frames=200 -300:0.295 -30:0.730 +0:1.000 +30:0.770 +300:0.300 OK
1700300193 frames=200 -300:0.440 -30:0.730 +0:0.990 +30:0.770 +300:0.460 OK
1737795006 frames=200 -300:0.370 -30:0.735 +0:0.995 +30:0.670 +300:0.335 OK
2116375223 frames=200 -300:0.350 -30:0.690 +0:0.995 +30:0.685 +300:0.395 OK
2161338 frames=200 -300:0.295 -30:0.735 +0:1.000 +30:0.790 +300:0.245 OK
29275550 frames=200 -300:0.280 -30:0.670 +0:1.000 +30:0.720 +300:0.310 OK
53935139 frames=200 -300:0.295 -30:0.810 +0:0.995 +30:0.775 +300:0.320 OK
262394522 frames=200 -300:0.235 -30:0.710 +0:1.000 +30:0.740 +300:0.200 OK
620922286 frames=200 -300:0.350 -30:0.745 +0:0.990 +30:0.780 +300:0.390 OK
```

## Notes on the run
- Code: `tools/spike6/`, committed in `741cf33` before any test recording was downloaded. Weights matched the pre-registered sha256. Pipeline code was `git archive` of `e8d5586`; the only change was the pose-window frame reader.
- Reading of "200 evenly spaced frames": the video files end where the pose window ends, so a +300 shift has no frame near the end. The 200 frames were spaced over the frames for which every shift exists. This was set after trying the check on the training videos (which gave 196 usable frames) and before any test download.
- MARS points drawn on 4 frames per recording were looked at before scoring and sat on the matching mouse.
- All downloaded videos were deleted after their keypoints were saved and reloaded.

## What this does and does not show
- Bar 5 fails pooled (67.2 percent) and in all 10 recordings with attack. This is the reason for the overall FAIL.
- Bars 1 to 4 pass pooled. Pooled attack F1 is 0.500 against 0.817 for MARS keypoints, and 2 of the 10 attack recordings are below 0.40.
- Bar 3 passing does not show good discrimination on its own: Method C predicted no attack at all in the 5 recordings without attack.
- The caveats in section 7 of the gates file apply: these recordings were in the 50-recording classifier check and the scale-factor calculation, the reference is MARS output, and the claim covers this one camera setup.
- The cause of the lost mice during attack was not tested.
