"""
Spread of the current model's test scores across training seeds 0-4 on CalMS21 Task 1.

    python ml/preprocess.py          # once: build data/processed/*.npz
    python ml/multi_seed_eval.py     # five fits, several minutes

Each seed is fitted and scored the way train.py does its final fits: same features, settings, smoothing window
and official train/test split. The seed picks the random half of the training frames and sets scikit-learn's
random_state. Nothing is chosen from these results, and the deployed model stays the seed-0 fit.

This never writes ml/model.joblib or ml/metrics.json. It reads data/processed/ and writes only
ml/multi_seed_results.json and its copy for the app, frontend/src/data/multi_seed.json.

It stops without writing if a rerun does not reproduce what is committed: seeds that metrics.json also has must
give the same scores, and the seed-0 refit must give the deployed model's test probabilities.
"""
import hashlib
import json
import platform
from typing import Dict, List

import numpy as np
import sklearn

import features as F
import model as M
import preprocess as P
import train as T

SEEDS = (0, 1, 2, 3, 4)
DEPLOYED_SEED = 0
STRIDE = 2  # train.py's default: each seed fits on a random 1/STRIDE of the training frames
RESULTS_PATH = T.METRICS_PATH.parent / "multi_seed_results.json"
FRONTEND_PATH = T.REPO_ROOT / "frontend" / "src" / "data" / "multi_seed.json"
# name in the results -> where train.macro_and_per_class puts it
METRICS = {
    "macro_f1_4class": lambda run: run["macro_f1"],  # includes `other`
    "macro_f1_calms21_3class": lambda run: run["mean_f1_excluding_other"],  # attack, investigation, mount
    "attack_f1": lambda run: run["per_class_f1"]["attack"],  # attack-class F1, not a macro-F1
}
TOLERANCE = 1e-12


def scores(run: Dict) -> Dict[str, float]:
    return {name: float(get(run)) for name, get in METRICS.items()}


def summarize(runs: List[Dict]) -> Dict:
    """Mean and sample standard deviation (n - 1) over seeds, for each metric."""
    out = {}
    for name in METRICS:
        values = np.array([r[name] for r in runs])
        out[name] = {"mean": float(values.mean()), "sd": float(values.std(ddof=1))}
    return out


def frontend_copy(results: Dict) -> Dict:
    return {
        "_source": "ml/multi_seed_results.json via ml/multi_seed_eval.py; do not edit by hand",
        "seeds": results["seeds"],
        "deployed_seed": results["deployed_seed"],
        "summary": {k: {s: round(v, 4) for s, v in d.items()} for k, d in results["summary"].items()},
    }


def sha256(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    protected = (M.MODEL_PATH, T.METRICS_PATH)
    before = [sha256(p) for p in protected]
    committed = json.loads(T.METRICS_PATH.read_text())
    deployed, meta = M.load_model()
    window = M.SMOOTHING_WINDOW
    assert meta["seed"] == DEPLOYED_SEED and meta["smoothing_window"] == window
    assert committed["params"] == M.DEFAULT_PARAMS and committed["n_features"] == len(F.FEATURE_NAMES)

    paths = {split: T.PROCESSED / f"calms21_task1_{split}.npz" for split in ("train", "test")}
    train = P.load_recordings(paths["train"])
    test = P.load_recordings(paths["test"])
    f_train, f_test = T.featurize(train), T.featurize(test)
    X_all = np.concatenate(f_train)
    y_all = np.concatenate([r.labels for r in train])
    y_test = np.concatenate([r.labels for r in test])
    deployed_probs = T.predict_recordings(deployed, f_test, window)

    runs, matched = [], []
    for seed in SEEDS:
        # the same two lines as train.py's final fit
        keep = np.random.default_rng(seed).random(len(y_all)) < 1.0 / STRIDE
        clf = M.build_classifier(random_state=seed).fit(X_all[keep], y_all[keep])
        probs = T.predict_recordings(clf, f_test, window)
        run = scores(T.macro_and_per_class(y_test, np.concatenate([p.argmax(1) for p in probs])))
        print(f"seed {seed}: " + ", ".join(f"{k} {v:.4f}" for k, v in run.items()), flush=True)

        if seed == DEPLOYED_SEED:
            gap = max(float(np.abs(a - b).max()) for a, b in zip(probs, deployed_probs))
            if gap > TOLERANCE:
                raise SystemExit(f"seed {seed} does not reproduce the deployed model (max probability gap {gap:g})")
        for old in committed["test"]["runs"]:
            if old["seed"] == seed:
                if any(abs(run[k] - v) > TOLERANCE for k, v in scores(old).items()):
                    raise SystemExit(f"seed {seed} does not reproduce ml/metrics.json: {run} vs {scores(old)}")
                matched.append(seed)
        runs.append({"seed": seed, **run})

    if [sha256(p) for p in protected] != before:
        raise SystemExit("model.joblib or metrics.json changed during the run")

    results = {
        "dataset": "CalMS21 Task 1, official train/test split",
        "n_train_recordings": len(train), "n_test_recordings": len(test), "n_test_frames": int(len(y_test)),
        "n_features": len(F.FEATURE_NAMES), "classifier": "HistGradientBoostingClassifier",
        "params_except_random_state": {k: v for k, v in M.DEFAULT_PARAMS.items() if k != "random_state"},
        "train_frame_fraction": 1.0 / STRIDE, "smoothing_window_frames": window,
        "metric_notes": "frame-level F1, all test frames pooled; sd is the sample standard deviation (n - 1)",
        "seeds": list(SEEDS), "deployed_seed": DEPLOYED_SEED,
        "runs": runs, "summary": summarize(runs),
        "checks": {"seeds_matching_metrics_json": matched, "seed0_matches_deployed_probabilities": True},
        "input_sha256": {**{f"{k}_npz": sha256(v) for k, v in paths.items()}, "deployed_model": before[0]},
        "versions": {"scikit-learn": sklearn.__version__, "numpy": np.__version__, "python": platform.python_version()},
    }
    RESULTS_PATH.write_text(json.dumps(results, indent=2) + "\n")
    FRONTEND_PATH.write_text(json.dumps(frontend_copy(results), indent=2) + "\n")
    for name, s in results["summary"].items():
        print(f"{name}: mean {s['mean']:.4f}, sd {s['sd']:.4f}")
    print(f"reproduced metrics.json seeds {matched} and the deployed model; wrote {RESULTS_PATH.name} and {FRONTEND_PATH.name}")


if __name__ == "__main__":
    main()
