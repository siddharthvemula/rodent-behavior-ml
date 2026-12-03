"""Retrain without a feature and measure the test F1 drop (CalMS21 Task 1).

    python ml/feature_ablation.py      # -> ml/feature_ablation.json   (reads ml/feature_importance.json)

Variants:
 * "features":   each of the TOP_FEATURES most important single features (by permutation) removed alone.
 * "quantities": each of the TOP_QUANTITIES most important measurements removed with all its time windows.
Every variant is trained like the deployed model (same settings, a random half of training frames,
same smoothing) once per seed in SEEDS, and compared with the all-features model of the SAME seed.
Interpretation only: model.joblib and metrics.json are only read, and nothing is saved over them.
"""
import json
import time
from pathlib import Path

import numpy as np
import sklearn

import features as F
import model as M
import preprocess as P
import train as T
from feature_importance import base_name

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data" / "processed"
TOP_FEATURES, TOP_QUANTITIES = 10, 5
SEEDS = [0, 1, 2]
STRIDE = 2
KEYS = ["attack", "investigation", "mount", "other", "mean_f1_excluding_other"]


def main():
    importance = json.loads((HERE / "feature_importance.json").read_text())
    metrics = json.loads((HERE / "metrics.json").read_text())
    train = P.load_recordings(DATA / "calms21_task1_train.npz")
    test = P.load_recordings(DATA / "calms21_task1_test.npz")
    X = np.concatenate(T.featurize(train))
    y = np.concatenate([r.labels for r in train])
    f_test = T.featurize(test)
    y_test = np.concatenate([r.labels for r in test])
    names = list(F.FEATURE_NAMES)

    def run(removed, seed):
        cols = np.setdiff1d(np.arange(len(names)), removed)
        keep = np.random.default_rng(seed).random(len(y)) < 1.0 / STRIDE
        clf = M.build_classifier(random_state=seed).fit(X[np.ix_(keep, cols)], y[keep])
        probs = T.predict_recordings(clf, [f[:, cols] for f in f_test], M.SMOOTHING_WINDOW)
        s = T.macro_and_per_class(y_test, np.concatenate([p.argmax(1) for p in probs]))
        return {**s["per_class_f1"], "mean_f1_excluding_other": s["mean_f1_excluding_other"]}

    variants = [("features", d["feature"], [names.index(d["feature"])], d) for d in importance["features"][:TOP_FEATURES]]
    variants += [("quantities", d["quantity"], [j for j, n in enumerate(names) if base_name(n) == d["quantity"]], d)
                 for d in importance["quantities"][:TOP_QUANTITIES]]

    base = []
    for seed in SEEDS:
        t = time.time()
        base.append(run([], seed))
        print(f"all features, seed {seed}: {base[-1]['mean_f1_excluding_other']:.4f} ({time.time() - t:.0f}s)", flush=True)
    committed = metrics["test"]["runs"][0]["per_class_f1"]
    reproduced = all(abs(base[0][k] - committed[k]) < 1e-9 for k in committed)
    print("seed 0 reproduces metrics.json:", reproduced, flush=True)

    out = {"dataset": "CalMS21 Task 1", "seeds": SEEDS, "smoothing_window": M.SMOOTHING_WINDOW,
           "seed0_reproduces_metrics_json": reproduced,
           "all_features": {k: {"mean": float(np.mean([b[k] for b in base])), "seed_std": float(np.std([b[k] for b in base], ddof=1)),
                                "by_seed": [b[k] for b in base]} for k in KEYS},
           "features": [], "quantities": [], "versions": {"scikit-learn": sklearn.__version__, "numpy": np.__version__}}
    for k, (kind, name, removed, perm) in enumerate(variants):
        runs = [run(removed, s) for s in SEEDS]
        drop = {key: [b[key] - r[key] for b, r in zip(base, runs)] for key in KEYS}  # positive = worse without it
        out[kind].append({
            "name": name, "n_removed": len(removed),
            "f1_drop": {key: round(float(np.mean(v)), 5) for key, v in drop.items()},
            "f1_drop_by_seed": {key: [round(float(x), 5) for x in v] for key, v in drop.items()},
            "permutation": {"drop": perm["drop"], "attack_f1_drop": perm["attack_f1_drop"]},
        })
        (HERE / "feature_ablation.json").write_text(json.dumps(out, indent=1) + "\n")  # keep partial results
        d = out[kind][-1]["f1_drop"]
        print(f"[{k + 1}/{len(variants)}] -{name} ({len(removed)}): " + " ".join(f"{key[:6]} {d[key]:+.4f}" for key in KEYS), flush=True)


if __name__ == "__main__":
    main()
