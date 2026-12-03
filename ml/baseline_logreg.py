"""Logistic regression baseline on the same features, split and metrics as the deployed model.

    python ml/baseline_logreg.py      # -> ml/baseline_logreg.json

Regularization strength C and the smoothing window are chosen by grouped 5-fold CV on TRAIN only
(pooled macro-F1, the folds train.py uses). The chosen setting is then fit once and scored on test.
Never writes model.joblib or metrics.json.
"""
import json
import warnings
from pathlib import Path

import numpy as np
import sklearn
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import model as M
import preprocess as P
import train as T

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data" / "processed"
CS = [0.0001, 0.001, 0.01, 0.1]
WINDOWS = [1, 15, 31, 61]
MAX_ITER, STRIDE, SEED, N_BOOT = 1000, 2, 0, 2000


def fit(C, X, y):
    clf = make_pipeline(StandardScaler(), LogisticRegression(C=C, class_weight="balanced", max_iter=MAX_ITER))
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", ConvergenceWarning)
        clf.fit(X, y)
    return clf, not any(issubclass(w.category, ConvergenceWarning) for w in caught)


def predict(clf, feats, window):
    return [p.argmax(1) for p in T.predict_recordings(clf, feats, window)]


def main():
    train = P.load_recordings(DATA / "calms21_task1_train.npz")
    f_train = T.featurize(train)
    groups = np.arange(len(train))
    cv = {}
    for C in CS:
        true, pred, converged = [], {w: [] for w in WINDOWS}, []
        for tr, va in GroupKFold(n_splits=5).split(groups, groups=groups):
            clf, ok = fit(C, np.concatenate([f_train[i] for i in tr])[::STRIDE],
                          np.concatenate([train[i].labels for i in tr])[::STRIDE])
            converged.append(ok)
            true += [train[i].labels for i in va]
            for w in WINDOWS:
                pred[w] += predict(clf, [f_train[i] for i in va], w)
        for w in WINDOWS:
            cv[(C, w)] = {**T.macro_and_per_class(np.concatenate(true), np.concatenate(pred[w])),
                          "converged_folds": int(sum(converged))}
            print(f"C={C} window={w}: macro-F1 {cv[(C, w)]['macro_f1']:.4f} converged {sum(converged)}/5", flush=True)
    C, window = max(cv, key=lambda k: cv[k]["macro_f1"])
    print(f"chosen on train CV: C={C} window={window}")

    X = np.concatenate(f_train)
    y = np.concatenate([r.labels for r in train])
    keep = np.random.default_rng(SEED).random(len(y)) < 1.0 / STRIDE  # the same frames the deployed model saw
    clf, ok = fit(C, X[keep], y[keep])

    test = P.load_recordings(DATA / "calms21_task1_test.npz")
    f_test = T.featurize(test)
    true = [r.labels for r in test]
    ours, meta = M.load_model()
    preds = {"logreg": predict(clf, f_test, window), "logreg_unsmoothed": predict(clf, f_test, 1),
             "logreg_window31": predict(clf, f_test, 31), "deployed": predict(ours, f_test, meta["smoothing_window"])}
    scores = {k: T.macro_and_per_class(np.concatenate(true), np.concatenate(v)) for k, v in preds.items()}

    # paired bootstrap over test recordings: deployed minus logistic regression
    rng = np.random.default_rng(0)
    diffs = {"mean_f1_excluding_other": [], "macro_f1": [], "attack": []}
    for _ in range(N_BOOT):
        idx = rng.integers(0, len(test), len(test))
        yt = np.concatenate([true[i] for i in idx])
        a, b = (T.macro_and_per_class(yt, np.concatenate([preds[k][i] for i in idx])) for k in ("deployed", "logreg"))
        for key in ("mean_f1_excluding_other", "macro_f1"):
            diffs[key].append(a[key] - b[key])
        diffs["attack"].append(a["per_class_f1"]["attack"] - b["per_class_f1"]["attack"])

    out = {"chosen": {"C": C, "smoothing_window": window, "final_fit_converged": ok},
           "grid": {"C": CS, "windows": WINDOWS, "max_iter": MAX_ITER},
           "cv_train": cv[(C, window)], "cv_all": {f"C={c},w={w}": v["macro_f1"] for (c, w), v in cv.items()},
           "test": scores,
           "deployed_minus_logreg_ci95": {k: np.percentile(v, [2.5, 97.5]).round(4).tolist() for k, v in diffs.items()},
           "versions": {"scikit-learn": sklearn.__version__, "numpy": np.__version__}}
    (HERE / "baseline_logreg.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: out[k] for k in ("chosen", "cv_train", "test", "deployed_minus_logreg_ci95")}, indent=1))


if __name__ == "__main__":
    main()
