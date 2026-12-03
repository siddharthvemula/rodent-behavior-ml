"""Permutation importance of the deployed model on the CalMS21 Task 1 test set.

    python ml/feature_importance.py      # -> ml/feature_importance.json

Importance = drop in score when values are shuffled across test frames (mean of REPEATS shuffles).
Score = mean F1 of attack, investigation and mount.
 * "features": each of the model's inputs alone, on every STRIDE-th frame, without smoothing.
 * "quantities": all time-window versions of one underlying measurement shuffled together
   (same shuffle), on all frames with the deployed smoothing.
For interpretation only: nothing is selected or retrained, and model.joblib is only read.
"""
import json
import re
from pathlib import Path

import numpy as np
import sklearn

import features as F
import model as M
import preprocess as P
import train as T

HERE = Path(__file__).resolve().parent
STRIDE, REPEATS, SEED = 10, 3, 0


def base_name(feature):
    return re.sub(r"_(mean|std|past|fut|trend)\d+$", "", feature)


def score(y, pred):
    s = T.macro_and_per_class(y, pred)
    return np.array([s["mean_f1_excluding_other"], s["per_class_f1"]["attack"]])


def drops(X, cols, predict, y, baseline, rng):
    saved = X[:, cols].copy()
    out = []
    for _ in range(REPEATS):
        X[:, cols] = saved[rng.permutation(len(X))]
        out.append(baseline - score(y, predict(X)))
    X[:, cols] = saved
    out = np.array(out)
    return {"drop": round(float(out[:, 0].mean()), 5), "drop_std": round(float(out[:, 0].std()), 5),
            "attack_f1_drop": round(float(out[:, 1].mean()), 5)}


def main():
    recs = P.load_recordings(HERE.parent / "data" / "processed" / "calms21_task1_test.npz")
    clf, meta = M.load_model()
    X = np.concatenate(T.featurize(recs))
    y = np.concatenate([r.labels for r in recs])
    ends = np.cumsum([len(r.labels) for r in recs])[:-1]

    def smoothed(x):
        return np.concatenate([M.smooth_probs(p, meta["smoothing_window"]).argmax(1)
                               for p in np.split(clf.predict_proba(x), ends)])

    def raw(x):
        return clf.predict(x)

    full = score(y, smoothed(X))
    committed = json.loads((HERE / "metrics.json").read_text())["test"]["runs"][0]["mean_f1_excluding_other"]
    if abs(full[0] - committed) > 1e-9:
        raise SystemExit(f"baseline {full[0]} differs from metrics.json {committed}")

    rng = np.random.default_rng(SEED)
    groups = {}
    for j, name in enumerate(F.FEATURE_NAMES):
        groups.setdefault(base_name(name), []).append(j)
    quantities = []
    for k, (name, cols) in enumerate(groups.items()):
        quantities.append({"quantity": name, "n_features": len(cols), **drops(X, cols, smoothed, y, full, rng)})
        print(f"quantity {k + 1}/{len(groups)} {name}: {quantities[-1]['drop']:.4f}", flush=True)

    sub, ys = X[::STRIDE].copy(), y[::STRIDE]
    sub_base = score(ys, raw(sub))
    feats = []
    for j, name in enumerate(F.FEATURE_NAMES):
        feats.append({"feature": name, **drops(sub, [j], raw, ys, sub_base, rng)})
        if j % 50 == 49:
            print(f"feature {j + 1}/{len(F.FEATURE_NAMES)}", flush=True)

    out = {"method": "permutation importance, drop in mean F1 of attack/investigation/mount",
           "repeats": REPEATS, "seed": SEED,
           "quantities_setup": {"frames": len(y), "smoothing_window": meta["smoothing_window"], "baseline": round(float(full[0]), 4)},
           "features_setup": {"frames": len(ys), "smoothing_window": 1, "baseline": round(float(sub_base[0]), 4)},
           "quantities": sorted(quantities, key=lambda d: -d["drop"]),
           "features": sorted(feats, key=lambda d: -d["drop"]),
           "versions": {"scikit-learn": sklearn.__version__, "numpy": np.__version__}}
    (HERE / "feature_importance.json").write_text(json.dumps(out, indent=1) + "\n")
    for key, label in (("quantities", "quantity"), ("features", "feature")):
        print(f"\ntop 20 {key}")
        for d in out[key][:20]:
            print(f"  {d[label]:32s} drop {d['drop']:.4f} +- {d['drop_std']:.4f}  attack {d['attack_f1_drop']:.4f}")


if __name__ == "__main__":
    main()
