"""The frontend bundles a trimmed copy of metrics.json; fail if it goes stale.
Fix: python ml/export_frontend_metrics.py"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import export_frontend_metrics as E


def test_frontend_metrics_copy_is_current():
    metrics = json.loads(E.SRC.read_text())
    expected = E.trimmed(metrics)
    assert json.loads(E.DEST.read_text()) == expected, "run: python ml/export_frontend_metrics.py"
    # every score is the saved seed-0 model's own, not an average over training seeds
    run = next(r for r in metrics["test"]["runs"] if r["seed"] == 0)
    assert expected["seed"] == 0
    assert expected["test_macro_f1"] == round(run["macro_f1"], 4)
    assert expected["test_mean_f1_excluding_other"] == round(run["mean_f1_excluding_other"], 4)
    assert expected["test_f1"] == {k: round(v, 4) for k, v in run["per_class_f1"].items()}
    assert expected["test_time_share_mae"] == {k: round(v, 4) for k, v in run["frequency_error"]["mae_by_label"].items()}
