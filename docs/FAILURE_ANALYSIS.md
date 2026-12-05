# Where our video method fails

**Method C**, which estimates keypoints from raw video, is **EXPERIMENTAL**. It **failed the attack-frame presence bar** we set in advance: during attacks it does not find both mice often enough.

## What fails

During attacks, points for one or both mice go missing or land far from where they should be. The main problem is **not** the two mice trading identities: that happens in only **0.22%** of attack frames (33 frames in 24 short runs, the longest 7 frames).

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

## One cause we traced: a lock-out in the cropper

Before our network runs, a simple cropper finds each mouse by brightness. If a mouse seems to jump more than 80 pixels, the cropper rejects it but keeps comparing with the old position. It stays locked out until a timeout, then picks the mouse up again.

- **636 of 1,309** loss runs are exactly 16 frames long, the length of that timeout.
- Those runs hold **73.8%** of the lost mouse-frames during attacks.

We inferred this from the run lengths and the code; the saved results do not record why each frame was lost. We do not know what first triggers a rejection.

This does **not** explain the 37.6% of frames where both mice are found but the points are not usable. We have not tested what causes those.

## What we committed to in advance

- A fix is tried on development recordings first. It must raise "usable on both mice" by at least **10 points** (to at least 39.5%).
- A separate held-out set, which includes attack data **on resized 1280x960 recordings**, is not run through Method C unless the fix passes that gate.
- A fix that does not pass is not adopted.

**Status on December 5, 2026:** the lock-out fix has not been built, and Method C has not been run by us on the held-out recordings. One recording (1870368630) was removed from the held-out no-attack set on December 5 after clips of it were received from a teammate, leaving 6. The earlier keypoint classifier check used MARS keypoints from all 50 recordings, so "held-out" here means not run through the video method. Our own estimate is that fixing the lock-out alone may not be enough to pass.

## A caution about the reference

"Error" here means disagreement with **MARS keypoints**, which come from another tracking program, not from a person marking points. MARS can itself be wrong, especially when mice overlap, so some of what we count as failure may be the reference's error. We have not measured how much.

*Source: `docs/identity_spike_diagnostic.md` on branch `identity-tracking-spike`.*
