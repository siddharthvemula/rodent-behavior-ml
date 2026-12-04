"""Method D: silhouette-geometry keypoints. No learned model.

Reuses Method B's masks, thresholds and lost/recovery rules (tools/method_b, not modified). Each mouse's
largest blob gives a principal axis and a width profile; the 7 keypoints sit at fixed fractions along the
axis with fixed left/right offsets. Rules are in docs/tracking_spike3_gates.md.
"""
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "method_b"))
from method_b import Tracker, blurred_arena, read_gray  # noqa: E402

KERNELS = (3, 11, 19)  # opening sizes computed for the shape; larger ones strip the tail
BINS = 20
STAGE_A = ("1622370886", "1624285452", "663682885")  # the only videos this code will open
_B = None


def _open(mask, k):
    return ndimage.maximum_filter(ndimage.minimum_filter(mask, k, mode="constant"), k, mode="constant")


def _largest(mask):
    """Boolean image of the largest 8-connected component, or None."""
    labels, n = ndimage.label(mask, structure=np.ones((3, 3)))
    if n == 0:
        return None
    areas = np.bincount(labels.ravel())
    areas[0] = 0
    return labels == int(areas.argmax())


def _shape(blob, x0, y0):
    """[cx, cy, ux, uy, lo, hi, mid x BINS, width x BINS] of a boolean blob."""
    y, x = np.nonzero(blob)
    p = np.stack([x + x0, y + y0], axis=1).astype(np.float64)
    c = p.mean(0)
    d = p - c
    u = np.linalg.eigh(d.T @ d)[1][:, 1]
    t = d @ u
    s = d @ np.array([u[1], -u[0]])
    lo, hi = np.percentile(t, [0.5, 99.5])
    which = np.clip(((t - lo) / max(hi - lo, 1e-6) * BINS).astype(int), 0, BINS - 1)
    top, bottom = np.full(BINS, -np.inf), np.full(BINS, np.inf)
    np.maximum.at(top, which, s)
    np.minimum.at(bottom, which, s)
    full = top >= bottom
    mid = np.where(full, (np.where(full, top, 0) + np.where(full, bottom, 0)) / 2, 0)
    width = np.where(full, np.where(full, top, 0) - np.where(full, bottom, 0), 0)
    return np.concatenate([c, u, [lo, hi], mid, width])


def _init(params):
    global _B
    _B = params


def frame_blobs(gray):
    """Per mouse: (centroid, area) as Method B computes it (or None), and shapes for each KERNELS size."""
    arena = _B["arena"]
    image = blurred_arena(gray, arena)
    out = []
    for mouse in range(2):
        mask = image < _B["dark_threshold"] if mouse == 0 else image > _B["bright_threshold"]
        rows, cols = np.nonzero(mask.any(1))[0], np.nonzero(mask.any(0))[0]
        shapes = np.full((len(KERNELS), 6 + 2 * BINS), np.nan)
        if len(rows) == 0:
            out.append((None, shapes))
            continue
        r0, c0 = rows[0], cols[0]
        sub = mask[r0:rows[-1] + 1, c0:cols[-1] + 1].view(np.uint8)
        blob = _largest(_open(sub, _B["kernel"]))
        if blob is None:
            out.append((None, shapes))
            continue
        y, x = np.nonzero(blob)
        found = (np.array([x.mean() + c0 + arena[0], y.mean() + r0 + arena[1]]), len(x))
        crop_r, crop_c = slice(y.min(), y.max() + 1), slice(x.min(), x.max() + 1)
        body = blob[crop_r, crop_c].view(np.uint8)
        ox, oy = c0 + arena[0] + x.min(), r0 + arena[1] + y.min()
        for j, k in enumerate(KERNELS):
            part = body if k == _B["kernel"] else _largest(_open(body, k))
            if part is None or part.sum() < 50:
                part = body  # opening removed the blob: fall back to the unopened one
            shapes[j] = _shape(part.astype(bool), ox, oy)
        out.append((found, shapes))
    return out


def extract(path, params):
    """Whole video -> (shapes (T, 2, K, 6+2B), present (T, 2) bool), using Method B's tracker rules."""
    trackers = [Tracker(params["area_range"], params["max_jump"], params["carry_cap"], params["smooth"])
                for _ in range(2)]
    shapes, present, batch = [], [], []
    with Pool(initializer=_init, initargs=(params,)) as pool:
        def flush():
            for result in pool.map(frame_blobs, batch, chunksize=8):
                present.append([trackers[m].update(result[m][0])[1] for m in range(2)])
                shapes.append(np.stack([result[0][1], result[1][1]]).astype(np.float32))
            batch.clear()
        for _, gray in read_gray(path):
            batch.append(gray)
            if len(batch) == 256:
                flush()
        flush()
    return np.stack(shapes), np.array(present)


def _fill(values, good):
    """Linear interpolation over frames where `good` is False (ends are held)."""
    idx = np.arange(len(values))
    if not good.any():
        return np.zeros_like(values)
    flat = values.reshape(len(values), -1)
    out = np.stack([np.interp(idx, idx[good], flat[good, c]) for c in range(flat.shape[1])], axis=1)
    return out.reshape(values.shape)


def aligned(shapes, present, p):
    """One mouse: shape fields with the axis sign made continuous over present frames."""
    s = shapes[:, KERNELS.index(p["shape_kernel"])].astype(np.float64)
    good = present & np.isfinite(s[:, 0])
    u = s[good, 2:4]
    sign = np.ones(len(u))
    if len(u) > 1:
        sign[1:] = np.cumprod(np.where((u[1:] * u[:-1]).sum(1) < 0, -1.0, 1.0))
    flip = np.zeros(len(s), bool)
    flip[good] = sign < 0
    f = s.copy()
    f[flip, 2:4] = -s[flip, 2:4]
    f[flip, 4], f[flip, 5] = -s[flip, 5], -s[flip, 4]
    f[flip, 6:6 + BINS] = -s[flip, 6:6 + BINS][:, ::-1]
    f[flip, 6 + BINS:] = s[flip, 6 + BINS:][:, ::-1]
    return f, good


def head_signs(f, good, p):
    """Viterbi over which axis end is the head: motion direction, taper tiebreaker, flip penalty."""
    c = _fill(f[:, :2], good)
    lag = p["motion_lag"]
    idx = np.arange(len(c))
    velocity = (c[np.minimum(idx + lag, len(c) - 1)] - c[np.maximum(idx - lag, 0)]) / (2 * lag)
    g = np.nan_to_num(f)
    along = (velocity * g[:, 2:4]).sum(1)
    width = g[:, 6 + BINS:]
    taper = (width[:, 1:6].mean(1) - width[:, -6:-1].mean(1)) / (width.mean(1) + 1e-6)  # + : hi end narrower
    score = p["motion_weight"] * np.clip(along / p["speed_ref"], -1, 1) + p["taper_weight"] * np.clip(taper, -1, 1)
    score = np.where(good, score, 0.0)
    total = np.array([score[0], -score[0]])
    back = np.zeros((len(score), 2), np.int8)
    for t in range(1, len(score)):
        # an actual turn is carried by the continuous axis, so changing state means swapping ends
        keep0, swap0 = total[0], total[1] - p["flip_cost"]
        keep1, swap1 = total[1], total[0] - p["flip_cost"]
        back[t] = (0 if keep0 >= swap0 else 1, 1 if keep1 >= swap1 else 0)
        total = np.array([max(keep0, swap0) + score[t], max(keep1, swap1) - score[t]])
    state = np.zeros(len(score), np.int8)
    state[-1] = int(total.argmax())
    for t in range(len(score) - 1, 0, -1):
        state[t - 1] = back[t, state[t]]
    return np.where(state == 0, 1.0, -1.0)


def _frame_terms(f, good, p):
    g = np.nan_to_num(f)
    length = g[:, 5] - g[:, 4]
    if p["length_window"] > 1:
        length_used = ndimage.median_filter(_fill(length[:, None], good)[:, 0], p["length_window"])
    else:
        length_used = np.maximum(length, 1.0)
    u = g[:, 2:4]
    return g, np.maximum(length_used, 1.0), u, np.stack([u[:, 1], -u[:, 0]], axis=1)


def _mid_at(g, t):
    """Centre-line offset at axial position t (n_frames, n_points)."""
    pos = (t - g[:, 4:5]) / np.maximum(g[:, 5:6] - g[:, 4:5], 1e-6) * BINS - 0.5
    pos = np.clip(pos, 0, BINS - 1)
    low = np.floor(pos).astype(int)
    high = np.minimum(low + 1, BINS - 1)
    mid = g[:, 6:6 + BINS]
    w = pos - low
    return np.take_along_axis(mid, low, 1) * (1 - w) + np.take_along_axis(mid, high, 1) * w


def body_coords(f, good, sign, points, p):
    """Express reference points (T, 7, 2) as (fraction from tail end, lateral / length). Used for tuning."""
    g, length, u, n = _frame_terms(f, good, p)
    d = points - g[:, None, :2]
    t = (d * u[:, None]).sum(-1)
    side = (d * n[:, None]).sum(-1) - p["bend"] * _mid_at(g, t)
    mid_t = (g[:, 4] + g[:, 5])[:, None] / 2
    frac = 0.5 + sign[:, None] * (t - mid_t) / length[:, None]
    return frac, sign[:, None] * side / length[:, None]


def place(f, good, sign, frac, lateral, p):
    """The 7 keypoints (T, 7, 2) from body fractions."""
    g, length, u, n = _frame_terms(f, good, p)
    mid_t = (g[:, 4] + g[:, 5])[:, None] / 2
    t = mid_t + sign[:, None] * (np.asarray(frac)[None] - 0.5) * length[:, None]
    side = p["bend"] * _mid_at(g, t) + sign[:, None] * np.asarray(lateral)[None] * length[:, None]
    return g[:, None, :2] + t[..., None] * u[:, None] + side[..., None] * n[:, None]


def keypoints(shapes, present, p):
    """(T, 2, 7, 2) raw 1024x768 px, index 0 = resident. Missing frames are interpolated."""
    out = np.zeros((len(shapes), 2, 7, 2))
    for m in range(2):
        f, good = aligned(shapes[:, m], present[:, m], p)
        sign = head_signs(f, good, p)
        key = m if p["per_mouse"] else 0
        kp = place(f, good, sign, p["frac"][key], p["lateral"][key], p)
        kp = _fill(kp, good)
        if p["output_smooth"] > 1:
            kp = ndimage.uniform_filter1d(kp, p["output_smooth"], axis=0, mode="nearest")
        out[:, m] = kp
    return np.clip(out, 0, [1023, 767]).astype(np.float32)


def errors(pred, ref, present):
    """Pooled keypoint errors over frames with both mice present, better identity assignment per frame."""
    both = present.all(1)
    same = np.linalg.norm(pred[both] - ref[both], axis=-1)
    swapped = np.linalg.norm(pred[both][:, ::-1] - ref[both], axis=-1)
    use = swapped.sum((1, 2)) < same.sum((1, 2))
    return np.where(use[:, None, None], swapped, same)
