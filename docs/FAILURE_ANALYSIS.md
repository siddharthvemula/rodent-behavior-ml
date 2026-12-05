# Where our video method fails

**Method C**, which estimates keypoints from raw video, is **EXPERIMENTAL**. It **failed the attack-frame presence bar** we set in advance.

## What fails

During attacks, points for one or both mice go missing or land far off. The main problem is **not** identity swaps: only **0.22%** of attack frames (33 frames in 24 runs, the longest 7).

## The numbers

Measured on 14,774 human-labeled attack frames from 11 development recordings. "Usable" means both mice were found and each was typically within 30 pixels of the reference.

| In attack frames | Share |
|---|---|
| Both mice found | 67.1% |
| **Usable on both mice** | **29.5%** |
| Both found, but not usable | 37.6% |
| Only the resident lost | 13.3% |
| Only the intruder lost | 13.3% |
| Both lost | 6.3% |

Outside attacks, both mice were found in 96.1% of frames and were usable in 92.4%.

## One traced cause: cropper lock-out

Before our network, a cropper finds each mouse by brightness. If a mouse seems to jump more than 80 pixels, the cropper rejects it but keeps comparing with the old position until a timeout.

- **636 of 1,309** loss runs are exactly 16 frames long, matching that timeout.
- Those runs hold **73.8%** of the lost mouse-frames during attacks.

We inferred this from run lengths and code; saved results do not record why frames were lost, and we do not know what first triggers a rejection.

It does **not** explain the 37.6% found but not usable (cause untested).

## What we committed to in advance

- A fix is tried on development recordings first and must raise "usable on both mice" by at least **10 points** (to at least 39.5%).
- A held-out set, including attack data **on resized 1280x960 recordings**, is not run through Method C unless the fix passes that gate.
- A fix that does not pass is not adopted.

**Status on December 5, 2026:** the lock-out fix has not been built, and Method C has not been run by us on the held-out recordings. One recording (1870368630) was removed from the held-out no-attack set on December 5 after clips of it were received from a teammate, leaving 6. For the remaining held-out recordings, a teammate's separate model trained, tuned or tested on all of them, so they cannot serve as an independent test of that model. The earlier keypoint classifier check used MARS keypoints from all our 50 recordings, so "held-out" here means only that we have not run our video method on them. Our own estimate is that fixing the lock-out alone may not be enough to pass.

## Limits

"Error" means disagreement with **MARS keypoints**, from another tracking program, not human-marked points. For our 50 recordings (one lab), `videos.csv` lists MARS and the same seven body points; the whole dataset mixes DeepLabCut (342), SLEAP (195) and MARS (50). MARS can be wrong, especially when mice overlap, so some counted failure may be its error. We have not measured how much.

All results are from one lab's recordings; cross-lab generalization is untested.

*Source: `docs/identity_spike_diagnostic.md` on branch `identity-tracking-spike`.*
