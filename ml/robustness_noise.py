"""How the deployed model's test F1 degrades when Gaussian noise is added to the keypoints.

    python ml/robustness_noise.py      # -> ml/robustness_noise.json

"Typical keypoint movement" is the median frame-to-frame displacement of a keypoint over all test
frames, mice and body parts. At level L, independent N(0, (L * typical)^2) pixel noise is added to
every x and every y of every frame, then all features are recomputed and the deployed model and
its smoothing window are applied. Labels are untouched. Never writes model.joblib or metrics.json.

Limitation: real pose errors are correlated over time and between points, and include swapped
identities and lost points. None of that is simulated here.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import sklearn
from sklearn.metrics import confusion_matrix

import features as F
import preprocess as P
import train as T
from model import load_model

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data" / "processed"
REQUESTED = [0.05, 0.10, 0.20, 0.30]
EXTENDED = [0.50, 1.0, 2.0, 4.0]  # added to find where the model breaks
SEEDS = [0, 1, 2]                 # independent noise draws per level


def typical_movement(recs):
    """(median, mean) per-frame keypoint displacement in pixels, never across recordings."""
    d = np.concatenate([np.linalg.norm(np.diff(r.keypoints, axis=0), axis=-1).ravel() for r in recs])
    return float(np.median(d)), float(d.mean())


def evaluate(clf, window, recs, sigma, seed):
    rng = np.random.default_rng(seed)
    pred = []
    for r in recs:  # one recording at a time keeps memory low
        kp = r.keypoints
        if sigma > 0:
            kp = kp + rng.normal(0.0, sigma, kp.shape).astype(np.float32)
        pred.append(T.predict_recordings(clf, [F.compute_features(kp)], window)[0].argmax(1))
    true = np.concatenate([r.labels for r in recs])
    pred = np.concatenate(pred)
    return T.macro_and_per_class(true, pred), confusion_matrix(true, pred, labels=range(len(P.BEHAVIOR_LABELS)))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--data-dir", type=Path, default=DATA)
    args = ap.parse_args()

    recs = P.load_recordings(args.data_dir / "calms21_task1_test.npz")
    clf, meta = load_model()
    window = meta["smoothing_window"]
    median, mean = typical_movement(recs)
    body = float(np.median(np.concatenate(
        [np.linalg.norm(r.keypoints[:, :, 0] - r.keypoints[:, :, 6], axis=-1).ravel() for r in recs])))

    # the zero-noise run must reproduce the committed matrix, or the comparison means nothing
    clean, cm = evaluate(clf, window, recs, 0.0, 0)
    committed = json.loads((HERE / "metrics.json").read_text())["test_confusion_matrix_seed0"]
    if cm.tolist() != committed["rows_true_cols_pred"]:
        raise SystemExit(f"zero-noise matrix differs from metrics.json:\n{cm}")
    print(f"zero noise matches metrics.json; typical movement {median:.2f} px", flush=True)

    levels = [{"level": 0.0, "sigma_px": 0.0, "requested": False, "mean": clean, "runs": [clean]}]
    for level in REQUESTED + EXTENDED:
        sigma = level * median
        runs = [evaluate(clf, window, recs, sigma, s)[0] for s in SEEDS]
        avg = {
            "macro_f1": float(np.mean([r["macro_f1"] for r in runs])),
            "mean_f1_excluding_other": float(np.mean([r["mean_f1_excluding_other"] for r in runs])),
            "per_class_f1": {k: float(np.mean([r["per_class_f1"][k] for r in runs])) for k in P.BEHAVIOR_LABELS},
        }
        levels.append({"level": level, "sigma_px": sigma, "requested": level in REQUESTED, "mean": avg, "runs": runs})
        print(f"{level:>5.0%} sigma {sigma:5.2f} px: macro {avg['macro_f1']:.3f}  "
              + "  ".join(f"{k} {v:.3f}" for k, v in avg["per_class_f1"].items()), flush=True)

    out = {"n_test_recordings": len(recs), "n_frames": int(cm.sum()), "smoothing_window": window,
           "typical_movement_px": {"median": median, "mean": mean}, "median_nose_to_tail_px": body,
           "noise": "iid Gaussian per x and y, sigma = level * median movement", "seeds": SEEDS,
           "levels": levels, "versions": {"scikit-learn": sklearn.__version__, "numpy": np.__version__}}
    (HERE / "robustness_noise.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
