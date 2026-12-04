"""Crop-to-raw coordinate mapping. Copied unchanged from branch video-tracking-spike (tools/method_c/score.py and
method_d.py); only the `md._fill` prefix is now `_fill`."""
import numpy as np


def _fill(values, good):
    """Linear interpolation over frames where `good` is False (ends are held)."""
    idx = np.arange(len(values))
    if not good.any():
        return np.zeros_like(values)
    flat = values.reshape(len(values), -1)
    out = np.stack([np.interp(idx, idx[good], flat[good, c]) for c in range(flat.shape[1])], axis=1)
    return out.reshape(values.shape)


def assemble(pred, frame, mouse, origin, present, side, n_frames):
    """Crop-unit predictions -> keypoints (T,2,7,2) in raw px and presence (T,2)."""
    assert len(pred) == 2 * n_frames, "frame count differs"
    kp = np.zeros((n_frames, 2, 7, 2))
    there = np.zeros((n_frames, 2), bool)
    kp[frame, mouse] = origin[:, None] + pred * float(side)
    there[frame, mouse] = present
    for m in range(2):
        kp[:, m] = _fill(kp[:, m], there[:, m])  # as in Method D
    return np.clip(kp, 0, [1023, 767]).astype(np.float32), there
