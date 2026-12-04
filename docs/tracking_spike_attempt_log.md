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

## Fold 1, attempt 2 smoke test (2026-12-03, Colab T4)

**Changes from attempt 1, and why.** Made after attempt 1 detected nothing, from training output only.
The reasons are hypotheses: sparse targets and slow escape from an all-zero output.

- confmap sigma 1.5 to 5.0 (larger target blobs)
- class_maps sigma 50 to 5.0 (local identity regions)
- learning rate 1e-4 to 3e-4 (faster learning)

**Test-only settings:** 8 frames from training video 1624285452, 400 steps, no augmentation, the same
data used for validation. The 21.8 px matching distance was a smoke-test threshold only, not a gate.

**Result: FAIL.**

- `train/confmaps_loss` 0.000796, `val/confmaps_loss` 0.000796 (estimate for all-zero output: about 8.0e-4)
- 0 instances predicted, 0 of 16 mice found

The model learned nothing at all, as opposed to learning slowly.

**Held-out video:** 1575593225 was never run.

## Diagnostic of the attempt 2 smoke test model (2026-12-03, training data only)

- Image is fine: uint8, min 28, max 254, mean 142.5.
- Confmap targets are real: sum 8796, 6111 pixels above 0.5 over 4 frames.
- Model output is constant: confmap output mean 0.001598, std 7.7e-05; largest change against a black
  image 0.0121.
- MSE: model 7.9640e-04, best constant 7.9640e-04, all zero 7.9895e-04.

**Reading:** the network ignores the image and has learned only the constant.

**Next change, from training output only:** `init_weights` from `xavier` to `default`. That xavier init
is the cause is a hypothesis; this evidence does not show it. Not yet run.

**Held-out video:** 1575593225 has not been run.

## Attempt 2 smoke test with default init (2026-12-03, training data only)

**Change:** `init_weights` from `xavier` to `default` (confirmed in the saved config).

**Result: FAIL.** `train/confmaps_loss` 0.000809, `val/confmaps_loss` 0.00079, 0 instances predicted,
0 of 16 mice found.

**Next change, from training output only:** confmap `loss_weight` 1 to 100. Reason: the
constant-output diagnostic, and a hypothesis that the gradient signal is too small for Adam.

**Decision rule, set in advance of that test:** if it also finds nothing, version 3 tracker work stops
tonight and version 2 is the deliverable.
