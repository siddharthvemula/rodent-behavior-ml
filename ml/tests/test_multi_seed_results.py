"""The committed five-seed results must agree with metrics.json, the deployed model and the app's copy.
Needs no data. Fix a stale file with: python ml/multi_seed_eval.py"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import multi_seed_eval as E

RESULTS = json.loads(E.RESULTS_PATH.read_text())
METRICS = json.loads(E.T.METRICS_PATH.read_text())


def test_five_seeds_and_a_summary_computed_from_them():
    assert [r["seed"] for r in RESULTS["runs"]] == RESULTS["seeds"] == [0, 1, 2, 3, 4]
    expected = E.summarize(RESULTS["runs"])
    for name in E.METRICS:
        assert RESULTS["summary"][name] == pytest.approx(expected[name])


def test_seeds_shared_with_metrics_json_give_the_same_scores():
    by_seed = {r["seed"]: r for r in RESULTS["runs"]}
    for old in METRICS["test"]["runs"]:
        for name, value in E.scores(old).items():
            assert by_seed[old["seed"]][name] == pytest.approx(value, abs=E.TOLERANCE)


def test_results_describe_the_current_model():
    assert RESULTS["deployed_seed"] == 0
    assert RESULTS["input_sha256"]["deployed_model"] == E.sha256(E.M.MODEL_PATH)
    assert RESULTS["n_features"] == METRICS["n_features"] == len(E.F.FEATURE_NAMES)
    assert RESULTS["smoothing_window_frames"] == E.M.SMOOTHING_WINDOW
    assert RESULTS["params_except_random_state"] == {k: v for k, v in E.M.DEFAULT_PARAMS.items() if k != "random_state"}


def test_app_copy_is_current():
    assert json.loads(E.FRONTEND_PATH.read_text()) == E.frontend_copy(RESULTS)
