# Identity spike: diagnostic of the baseline (2026-12-04)

Rules: `docs/identity_spike_gates.md` (commit `8011760`), written before this diagnostic.
Development recordings only. Nothing was downloaded, trained or changed. Inputs: saved spike 6 outputs for
ten recordings, saved Method C predictions for 663682885, MARS keypoints and human attack labels.
The reference is MARS tracker output, not human annotation.

## Attack frames, percent

| Recording | Attack frames | Presence | Usable-both | Swap | Resident lost only | Intruder lost only | Both lost | Present, not usable |
|---|---|---|---|---|---|---|---|---|
| 663682885 | 490 | 64.5 | 20.8 | 0.41 | 21.4 | 9.4 | 4.7 | 43.7 |
| 148382937 | 446 | 76.7 | 36.8 | 0.22 | 8.1 | 8.7 | 6.5 | 39.9 |
| 193645959 | 802 | 54.5 | 20.9 | 0.62 | 11.8 | 26.2 | 7.5 | 33.5 |
| 329207849 | 3889 | 77.5 | 39.5 | 0.10 | 9.7 | 9.6 | 3.2 | 38.0 |
| 811519784 | 51 | 39.2 | 25.5 | 0.00 | 0.0 | 58.8 | 2.0 | 13.7 |
| 1266015456 | 3276 | 60.7 | 27.9 | 0.27 | 14.6 | 14.4 | 10.3 | 32.8 |
| 1574549259 | 471 | 66.2 | 27.2 | 0.21 | 8.5 | 18.0 | 7.2 | 39.1 |
| 1613426084 | 1823 | 64.7 | 25.6 | 0.05 | 15.2 | 11.7 | 8.3 | 39.1 |
| 1700300193 | 2497 | 67.3 | 25.0 | 0.24 | 13.8 | 15.0 | 3.9 | 42.3 |
| 1737795006 | 638 | 50.9 | 16.5 | 0.63 | 23.7 | 17.4 | 8.0 | 34.5 |
| 2116375223 | 391 | 76.2 | 32.5 | 0.00 | 15.9 | 2.0 | 5.9 | 43.7 |
| **Pooled** | **14774** | **67.1** | **29.5** | **0.22** | **13.3** | **13.3** | **6.3** | **37.6** |

Outside attack: presence 96.1, usable-both 92.4, swap 0.02.

## Baseline against the thresholds (development numbers; adoption is judged on held-out)

| Metric | Baseline | Needed |
|---|---|---|
| Usable-both, attack | 29.5% | at least 39.5% (development gate) |
| Swap rate | 0.22% | at most 1.22% |
| Strict median / p90 error, 16 recordings, both present | 8.0 / 20.3 px | at most 9.0 / 23.3 px |
| Attack F1 | 0.500 (ten spike 6 recordings), 0.625 (663682885) | down no more than 0.02 |
| False attacks per hour | 0 | at most 100 |

## Loss runs (per mouse, runs touching attack, share of lost attack mouse-frames)

| 1 to 5 | 6 to 15 | exactly 16 | 17 to 30 | over 30 |
|---|---|---|---|---|
| 8.6% | 13.5% | 73.8% | 4.0% | 0.1% |

## The 16-frame lock-out

- 636 of all 1309 loss runs on the attack recordings are exactly 16 frames long. Lengths 14, 15 and 17 have
  7, 7 and 6.
- This matches the tracker code: a blob more than 80 px from the last accepted position is rejected, that
  position is not updated, and after 15 carried frames the mouse is declared lost. The next valid blob is
  then accepted with no distance limit.
- The saved outputs hold no reason code, so this is inferred from run lengths. What first triggers a
  rejection (real movement or the largest blob switching) is not known.
- Interpolated points in lost attack frames are within 30 px of MARS in only a few percent of cases.

## Swaps

33 of 14774 attack frames, in 24 runs, median 1 frame, longest 7.

## What a fix could recover

| Losses | Share of attack frames |
|---|---|
| Not both present, and every lost mouse is in a 16-frame run | 23.0% |
| Other not-both-present frames | 9.9% |
| Present, not usable | 37.6% |

If recovered frames are usable as often as today's present frames (44%), recovering the 16-frame cases adds
about 10.1 points of usable-both and recovering every lost frame about 14.4. This is an assumption, not a
measurement. The gate needs 10.

The cause of the "present, not usable" frames was not tested (network error and MARS error in overlap are
both possible). Their median worst-mouse error is 51 px. At 40 px instead of 30 the baseline would be
40.3%; the rule is not changed.

## Decision (2026-12-04)

The tracker is not built tonight. After the spike 4 scoring on Saturday 2026-12-05, a narrow lock-out fix
may be built on the development set only, capped at 3 hours. If it fails the 39.5% gate it stops and the
held-out set is not opened.
