"""The committed JSON the frontend reads must be exactly what the code produces from the committed inputs."""
import json

import pytest

import group_comparison as gc
import group_metrics as gm


def test_group_comparison_json_regenerates_exactly_from_jellyfish_videos_json():
    committed = json.loads(gc.DEST.read_text())
    assert gc.analyze(json.loads(gc.SRC.read_text())) == committed


def test_jellyfish_videos_json_matches_the_locked_design():
    d = json.loads(gm.DEST.read_text())
    assert d["parameters"]["primary_metrics"] == list(gm.PRIMARY)
    assert d["parameters"]["group_sizes"] == {"naive": 8, "stress": 14, "isolation": 14, "mated": 14}
    assert len(d["videos"]) == 50 and len({v["mouse1_id"] for v in d["videos"]}) == 50
    assert not any(k.startswith(("allogroom", "escape")) for v in d["videos"] for k in v)
    for v in d["videos"]:
        assert all(0 <= v[f"{b}_time_pct"] <= 100 and v[f"{b}_bouts_per_min"] >= 0 for b in gm.BEHAVIORS)


def test_classifier_check_reference_matches_the_shipped_metrics():
    """The CalMS21 side of the comparison is attack-class F1 (not macro-F1) and must follow ml/metrics.json."""
    import classifier_check as cc

    ref = json.loads(cc.DEST.read_text())["calms21_reference"]
    assert ref == cc.calms21_reference()
    metrics = json.loads(cc.METRICS_JSON.read_text())
    # one run (seed 0, the saved model) for all three figures, never an average over seeds
    run = next(r for r in metrics["test"]["runs"] if r["seed"] == 0)
    assert ref["seed"] == 0
    assert ref["attack_f1_seed0"] == run["per_class_f1"]["attack"]
    p, r = ref["attack_precision_seed0"], ref["attack_recall_seed0"]
    assert 2 * p * r / (p + r) == pytest.approx(ref["attack_f1_seed0"])


def test_classifier_check_json_is_internally_consistent():
    import classifier_check as cc

    d = json.loads(cc.DEST.read_text())
    v = d["variants"]
    assert set(v) == set(cc.VARIANTS)
    p = v["primary_scaled_all"]
    # shifted + unshifted recordings are exactly the primary set
    for k in ("tp", "fp", "fn", "tn", "human_bouts", "human_bouts_detected", "pred_runs", "pred_runs_correct"):
        assert p["counts"][k] == v["scaled_shifted"]["counts"][k] + v["scaled_unshifted"]["counts"][k]
    assert v["unscaled_all"]["counts"]["tp"] + v["unscaled_all"]["counts"]["fn"] == p["counts"]["tp"] + p["counts"]["fn"]  # same human labels
    assert p["n_recordings"] == 50 == len(d["per_recording"]) == sum(g["n_recordings"] for g in d["by_group_scaled"].values())
    # scores are recomputable from counts, and the intervals bracket them
    assert p["scores"] == cc.json_safe(cc.scores(p["counts"]))
    assert p["ci95"]["f1"][0] <= p["scores"]["f1"] <= p["ci95"]["f1"][1]
    assert p["counts"]["tp"] + p["counts"]["fn"] == sum(r["tp"] + r["fn"] for r in d["per_recording"])
    assert d["protocol"]["scale_factor"] == d["protocol"]["reference_resident_body_length_px"] / d["protocol"]["jellyfish_resident_body_length_px"]
