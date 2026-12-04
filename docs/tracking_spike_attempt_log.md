# Tracking spike: attempt log

The rules are in `docs/tracking_spike_gates.md`. This file records what was run.

## Fold 1, attempt 1 (2026-12-03)

Held-out video: 1575593225.

**Config:** scale 1.0, max_stride 32, confmap sigma 1.5, class_maps sigma 50, learning rate 1e-4,
batch size 4, xavier initialization, no pretrained weights, rotation +-180 degrees, 40 epochs, seed 42.

**Training:** 40 epochs. `val/loss` was 2.10e-4 at epoch 0 and 1.37e-4 at epoch 37.

**Inference:**

- Training video 1624285452, frames 0-99: 0 instances at `peak_threshold` 0.2, 0.1, 0.05, 0.02 and 0.01.
- The 150 validation frames, at 0.2: 0 instances.
- The 1350 training frames, at 0.2: 0 instances.

**Held-out video:** the format check on a training video failed, so 1575593225 was never run or
looked at. No held-out frame was inspected.

**Outcome:** the model detects nothing.

## Attempt 2

Any attempt 2 is a documented change made from training output only. Its changes are to be recorded
here before it is run.
