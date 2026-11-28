import numpy as np
import pytest

import classifier_check as cc
from jellyfish_loader import Bout, Video


def mask(n, *spans):
    m = np.zeros(n, dtype=bool)
    for a, b in spans:
        m[a:b] = True
    return m


def video(bouts, n=100, first=5000):
    return Video("v", "naive", "train", "1", 30.0, n / 30, (first, first + n), frozenset(), bouts)


def test_protocol_is_locked():
    assert cc.HUMAN == ("mouse1", "mouse2", "attack") and cc.ATTACK_CLASS == 0
    assert cc.VARIANTS == ("primary_scaled_all", "scaled_unshifted", "scaled_shifted", "unscaled_all")


def test_human_mask_uses_window_frames_and_only_the_residents_attack():
    v = video([Bout("mouse1", "mouse2", "attack", 5010, 5020), Bout("mouse1", "mouse2", "attack", 5015, 5030),
               Bout("mouse2", "mouse1", "attack", 5050, 5060), Bout("mouse1", "mouse2", "sniff", 5070, 5080)])
    m = cc.human_attack_mask(v)
    assert np.flatnonzero(m).tolist() == list(range(10, 30))  # overlapping bouts merged; others ignored


def test_runs():
    assert cc.runs(mask(10, (1, 3), (5, 10))) == [(1, 3), (5, 10)]
    assert cc.runs(np.zeros(5, bool)) == []


def test_counts_and_scores_known_values():
    human = mask(100, (10, 30), (60, 70))      # 30 frames, 2 bouts
    pred = mask(100, (15, 35), (80, 90))       # overlaps first bout only; second run is a false alarm
    c = cc.counts(pred, human)
    assert (c["tp"], c["fp"], c["fn"], c["tn"]) == (15, 15, 15, 55)
    assert (c["human_bouts"], c["human_bouts_detected"], c["pred_runs"], c["pred_runs_correct"]) == (2, 1, 2, 1)
    s = cc.scores(c)
    assert s["precision"] == pytest.approx(0.5) and s["recall"] == pytest.approx(0.5)
    assert s["f1"] == pytest.approx(0.5) and s["bout_recall"] == 0.5 and s["bout_precision"] == 0.5
    assert s["human_frac"] == pytest.approx(0.3) and s["pred_frac"] == pytest.approx(0.3)


def test_undefined_scores_are_nan_not_zero():
    s = cc.scores(cc.counts(np.zeros(50, bool), np.zeros(50, bool)))
    assert np.isnan(s["precision"]) and np.isnan(s["recall"]) and np.isnan(s["f1"]) and np.isnan(s["bout_recall"])


def test_pooling_sums_counts_not_scores():
    a = cc.counts(mask(10, (0, 5)), mask(10, (0, 5)))
    b = cc.counts(mask(10), mask(10, (2, 4)))
    p = cc.pool([a, b])
    assert p["tp"] == 5 and p["fn"] == 2 and cc.scores(p)["recall"] == pytest.approx(5 / 7)


def test_bootstrap_is_deterministic_and_brackets_a_clear_estimate():
    recs = [cc.counts(mask(100, (10, 30)), mask(100, (10, 30))) for _ in range(10)] + \
           [cc.counts(mask(100, (10, 25)), mask(100, (10, 30))) for _ in range(10)]
    a = cc.bootstrap_scores(recs, np.random.default_rng(1), 2000)
    assert a == cc.bootstrap_scores(recs, np.random.default_rng(1), 2000)
    f1 = cc.scores(cc.pool(recs))["f1"]
    assert a["f1"][0] <= f1 <= a["f1"][1] and a["recall"][0] < a["recall"][1]


def test_average_precision_perfect_and_undefined():
    h = mask(20, (5, 10))
    assert cc.average_precision(h.astype(float), h) == pytest.approx(1.0)
    assert np.isnan(cc.average_precision(np.random.rand(20), np.zeros(20, bool)))


def test_json_safe_turns_nan_into_null():
    assert cc.json_safe({"a": float("nan"), "b": [1.0, float("nan")]}) == {"a": None, "b": [1.0, None]}


def test_scale_factor_rescales_pose_exactly():
    rng = np.random.default_rng(0)
    kp = rng.uniform(100, 900, (50, 2, 7, 2)).astype(np.float32)
    assert cc.body_length(kp * np.float32(0.5)) == pytest.approx(cc.body_length(kp) * 0.5, rel=1e-5)


def test_the_unmodified_model_runs_on_canonical_pose_and_is_scale_equivariant_in_shape():
    pytest.importorskip("sklearn")
    rng = np.random.default_rng(0)
    kp = (rng.normal(500, 40, (90, 2, 7, 2))).astype(np.float32)
    pred, prob = cc.predict_attack(kp)
    assert pred.shape == prob.shape == (90,) and pred.dtype == bool and ((0 <= prob) & (prob <= 1)).all()
