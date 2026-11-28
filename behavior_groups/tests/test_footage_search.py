"""The search must find footage that IS shared (under crop, rotation, rescaling) and not match footage that is not."""
import numpy as np
import pytest

import footage_search as fs


def pose(seed, n=2000):
    """Two mice wandering on smooth random paths, canonical (T, 2, 7, 2)."""
    rng = np.random.default_rng(seed)
    kernel = np.ones(61) / 61
    steps = rng.normal(0, 25, (n + 60, 2, 2))
    centers = np.stack([np.convolve(steps[:, m, k], kernel, "valid") for m in range(2) for k in range(2)], 1)
    centers = np.cumsum(centers.reshape(n, 2, 2), axis=0) + np.array([[300.0, 300.0], [600.0, 400.0]])
    body = np.stack([np.linspace(90, -90, 7), np.array([0, 25, -25, 0, 30, -30, 0])], 1)  # nose ... tail_base
    return (centers[:, :, None, :] + body + rng.normal(0, 2, (n, 2, 7, 2))).astype(np.float32)


def moved(kp, scale=0.7, angle=0.4, shift=(50.0, -20.0)):
    rot = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
    return scale * kp @ rot.T + np.array(shift)


def test_signal_ignores_crop_rotation_and_uniform_scale():
    kp = pose(0)
    assert fs.signal(moved(kp)) == pytest.approx(fs.signal(kp), rel=1e-4)


def test_a_shared_clip_is_found_at_the_right_recording_and_frame():
    recordings = {f"v{i}": pose(i) for i in range(3)}
    index = fs.Index({k: fs.signal(v) for k, v in recordings.items()})
    clip = moved(recordings["v1"][640:640 + fs.WIN])
    r, found, start = index.best(fs.signal(clip))
    assert (found, start) == ("v1", 640) and r > 0.99  # not 1: smoothing a cut clip differs at its edges
    assert fs.best_mismatch(clip, recordings[found], start) < 0.01


def test_unrelated_footage_does_not_overlay():
    recordings = {f"v{i}": pose(i) for i in range(3)}
    index = fs.Index({k: fs.signal(v) for k, v in recordings.items()})
    other = pose(99)[:fs.WIN]
    _, found, start = index.best(fs.signal(other))
    assert fs.best_mismatch(other, recordings[found], start) > fs.MATCH_BELOW


def test_mismatch_is_zero_only_for_a_similarity_copy():
    kp = pose(1)[:fs.WIN]
    assert fs.mismatch(moved(kp), kp) == pytest.approx(0, abs=1e-4)
    mirrored = kp * np.array([-1.0, 1.0], np.float32)
    assert fs.mismatch(mirrored, kp) > fs.MATCH_BELOW  # mirroring is a documented blind spot, not silently handled


def test_windows_cover_the_whole_sequence_and_short_ones_are_skipped():
    assert fs.window_starts(fs.WIN - 1) == []
    assert fs.window_starts(fs.WIN) == [0]
    assert fs.window_starts(2000) == [0, 450, 900, 1100]


def test_planted_clips_are_reproducible():
    raw = {f"v{i}": pose(i) for i in range(6)}
    a, b = (list(fs.planted_clips(raw, 3, np.random.default_rng(fs.SEED))) for _ in range(2))
    assert [x[:2] for x in a] == [x[:2] for x in b] and [x[0] for x in a] == ["v0", "v5"]
    assert all(np.array_equal(x[2], y[2]) for x, y in zip(a, b))
