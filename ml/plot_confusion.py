"""Check the committed test confusion matrix against the shipped model, then draw it as an SVG.

    python ml/plot_confusion.py      # -> ml/figures/confusion_matrix.svg
"""
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import confusion_matrix

import preprocess as P
import train as T
from model import load_model

HERE = Path(__file__).resolve().parent
# one-hue sequential ramp, light to dark
RAMP = ["#f4f8fd", "#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
STOPS = [0, .02, .08, .2, .45, .7, .88, 1.0]


def color(v):
    i = max(j for j, s in enumerate(STOPS) if s <= v)
    if i == len(STOPS) - 1:
        return RAMP[i]
    t = (v - STOPS[i]) / (STOPS[i + 1] - STOPS[i])
    a, b = (np.array([int(c[k:k + 2], 16) for k in (1, 3, 5)]) for c in RAMP[i:i + 2])
    return "#%02x%02x%02x" % tuple(np.rint(a + (b - a) * t).astype(int))


def main():
    metrics = json.loads((HERE / "metrics.json").read_text())
    committed = metrics["test_confusion_matrix_seed0"]
    labels = committed["labels"]
    recs = P.load_recordings(HERE.parent / "data" / "processed" / "calms21_task1_test.npz")
    clf, _ = load_model()
    probs = T.predict_recordings(clf, T.featurize(recs), metrics["smoothing_window_frames"])
    pred = np.concatenate([p.argmax(1) for p in probs])
    true = np.concatenate([r.labels for r in recs])
    cm = confusion_matrix(true, pred, labels=range(len(labels)))
    if cm.tolist() != committed["rows_true_cols_pred"]:
        raise SystemExit(f"recomputed matrix differs from metrics.json:\n{cm}")
    print(f"matches metrics.json: {len(recs)} recordings, {cm.sum()} frames")

    share = cm / cm.sum(1, keepdims=True)
    W, H, x0, y0, c = 800, 725, 220, 150, 130
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif">',
         f'<rect width="{W}" height="{H}" fill="#fcfcfb"/>']

    def text(x, y, t, size=18, fill="#0b0b0b", anchor="middle", weight="normal"):
        s.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{t}</text>')

    text(30, 42, "Where the classifier gets confused", 26, anchor="start", weight="bold")
    text(30, 70, f"CalMS21 Task 1 test set: {len(recs)} recordings, {cm.sum():,} frames. Each row adds to 100%.", 16, "#52514e", "start")
    text(x0 + 2 * c, 105, "Model predicted", 16, "#52514e")
    for i, name in enumerate(labels):
        text(x0 + i * c + c / 2, y0 - 14, name)
        text(x0 - 16, y0 + i * c + c / 2 + 2, name, anchor="end")
        text(x0 - 16, y0 + i * c + c / 2 + 22, f"{cm[i].sum():,} frames", 13, "#52514e", "end")
        for j in range(len(labels)):
            v = share[i, j]
            ink = "#ffffff" if v > .4 else "#0b0b0b"
            s.append(f'<rect x="{x0 + j * c + 1}" y="{y0 + i * c + 1}" width="{c - 2}" height="{c - 2}" rx="4" fill="{color(v)}"/>')
            text(x0 + j * c + c / 2, y0 + i * c + c / 2 + 2, f"{v:.1%}", 22, ink, weight="bold" if i == j else "normal")
            text(x0 + j * c + c / 2, y0 + i * c + c / 2 + 24, f"{cm[i, j]:,}", 13, ink)
    text(30, y0 - 14, "Human label", 16, "#52514e", "start")
    text(30, H - 20, "Frames within a recording are correlated, so these are not independent samples.", 13, "#52514e", "start")
    s.append("</svg>")
    out = HERE / "figures" / "confusion_matrix.svg"
    out.write_text("\n".join(s))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
