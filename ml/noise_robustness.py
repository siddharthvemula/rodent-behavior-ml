"""How the deployed model's test F1 falls as synthetic keypoint noise grows.

    python ml/noise_robustness.py      # -> ml/noise_robustness.json, ml/figures/noise_robustness.svg

Noise: independent Gaussian jitter on x and y of every keypoint in every frame of the CalMS21 Task 1
test set. Its standard deviation is a fraction of the typical keypoint movement, defined here as the
median distance a keypoint moves between consecutive frames. All features are recomputed from the
noisy keypoints and the deployed model and smoothing are applied unchanged. model.joblib and
metrics.json are only read.

Real pose errors are not independent jitter (identity swaps, jumps, errors lasting many frames,
occlusion), so this measures sensitivity to jitter only.
"""
import json
from pathlib import Path

import numpy as np
import sklearn

import features as F
import model as M
import preprocess as P
import train as T

HERE = Path(__file__).resolve().parent
REQUESTED = [0.05, 0.10, 0.20, 0.30]
EXTENDED = [0.5, 1.0, 2.0, 5.0]  # added to find where performance actually breaks down
SEEDS = [0, 1, 2]
LABELS = ["attack", "investigation", "mount", "other"]
# colour + marker shape per behavior, so the lines don't rely on colour alone
STYLE = {"attack": ("#257de0", "circle"), "investigation": ("#f47230", "square"),
         "mount": ("#00b894", "triangle"), "other": ("#f2a600", "diamond")}


def run_chart(levels, path):
    W, H, left, right, top, bottom = 900, 620, 80, 190, 130, 120
    xs = [left + i * (W - left - right) / (len(levels) - 1) for i in range(len(levels))]

    def y(v):
        return top + (1 - v) * (H - top - bottom)

    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif">',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>']

    def text(x, yy, t, size=14, fill="#191919", anchor="middle", weight="normal"):
        s.append(f'<text x="{x:.1f}" y="{yy:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{t}</text>')

    def mark(shape, x, yy, color):
        style = f'fill="{color}" stroke="#ffffff" stroke-width="2"'
        if shape == "circle":
            s.append(f'<circle cx="{x:.1f}" cy="{yy:.1f}" r="6" {style}/>')
        elif shape == "square":
            s.append(f'<rect x="{x - 5.5:.1f}" y="{yy - 5.5:.1f}" width="11" height="11" {style}/>')
        else:
            pts = [(0, -7.5), (7, 5), (-7, 5)] if shape == "triangle" else [(0, -8), (8, 0), (0, 8), (-8, 0)]
            s.append(f'<polygon points="{" ".join(f"{x + a:.1f},{yy + b:.1f}" for a, b in pts)}" {style}/>')

    text(24, 36, "F1 as synthetic keypoint noise increases", 24, anchor="start", weight="bold")
    text(24, 62, "Deployed model, CalMS21 Task 1 test set, features recomputed at each level (mean of 3 noise draws)", 14, "#666666", "start")
    for i, name in enumerate(LABELS):
        lx = 30 + i * 150
        mark(STYLE[name][1], lx, 86, STYLE[name][0])
        text(lx + 14, 91, name, anchor="start")
    for v in (0, 0.2, 0.4, 0.6, 0.8, 1.0):
        s.append(f'<line x1="{left}" x2="{W - right}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#e6e6e6"/>')
        text(left - 10, y(v) + 5, f"{v:.1f}", 13, "#666666", "end")
    text(24, top - 8, "F1", 13, "#666666", "start")
    for x, lv in zip(xs, levels):
        text(x, H - bottom + 24, "none" if lv["fraction"] == 0 else f"{lv['fraction']:.0%}")
        text(x, H - bottom + 42, f"{lv['sigma_px']:.1f} px", 12, "#666666")
    text((left + W - right) / 2, H - bottom + 66, "Noise standard deviation (share of median per-frame keypoint movement)", 13, "#666666")
    last = xs[-1]
    ends = sorted(LABELS, key=lambda n: y(levels[-1]["f1"][n]))
    label_y = []
    for n in ends:  # keep end labels from overlapping
        label_y.append(max(y(levels[-1]["f1"][n]), label_y[-1] + 18 if label_y else 0))
    for name in LABELS:
        color, shape = STYLE[name]
        pts = [(x, y(lv["f1"][name])) for x, lv in zip(xs, levels)]
        s.append(f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" fill="none" stroke="{color}" stroke-width="2"/>')
        for a, b in pts:
            mark(shape, a, b, color)
        text(last + 16, label_y[ends.index(name)] + 5, f"{name} {levels[-1]['f1'][name]:.2f}", anchor="start")
    text(24, H - 20, "Levels are evenly spaced, not to scale. Independent jitter only: no identity swaps, jumps or occlusion.", 12, "#666666", "start")
    s.append("</svg>")
    path.parent.mkdir(exist_ok=True)
    path.write_text("\n".join(s))


def main():
    recs = P.load_recordings(HERE.parent / "data" / "processed" / "calms21_task1_test.npz")
    clf, meta = M.load_model()
    y = np.concatenate([r.labels for r in recs])
    movement = float(np.median(np.concatenate(
        [np.linalg.norm(np.diff(r.keypoints, axis=0), axis=-1).ravel() for r in recs])))
    body = float(np.median(np.concatenate(
        [np.linalg.norm(r.keypoints[:, :, F.NOSE] - r.keypoints[:, :, F.TAIL], axis=-1).ravel() for r in recs])))

    def evaluate(sigma, seed):
        rng = np.random.default_rng(seed)
        feats = [F.compute_features(r.keypoints + rng.normal(0.0, sigma, r.keypoints.shape).astype(np.float32)
                                    if sigma else r.keypoints) for r in recs]
        probs = T.predict_recordings(clf, feats, meta["smoothing_window"])
        return T.macro_and_per_class(y, np.concatenate([p.argmax(1) for p in probs]))

    committed = json.loads((HERE / "metrics.json").read_text())["test"]["runs"][0]["per_class_f1"]
    levels = []
    for fraction in [0.0] + REQUESTED + EXTENDED:
        runs = [evaluate(fraction * movement, s) for s in (SEEDS if fraction else [0])]
        if not fraction and any(abs(runs[0]["per_class_f1"][n] - committed[n]) > 1e-9 for n in LABELS):
            raise SystemExit(f"noise-free scores differ from metrics.json: {runs[0]['per_class_f1']}")
        per = {n: [r["per_class_f1"][n] for r in runs] for n in LABELS}
        levels.append({
            "fraction": fraction, "requested": fraction in REQUESTED, "sigma_px": round(fraction * movement, 3),
            "sigma_share_of_body_length": round(fraction * movement / body, 4),
            "f1": {n: round(float(np.mean(v)), 4) for n, v in per.items()},
            "f1_range": {n: [round(min(v), 4), round(max(v), 4)] for n, v in per.items()},
            "mean_f1_excluding_other": round(float(np.mean([r["mean_f1_excluding_other"] for r in runs])), 4),
            "macro_f1": round(float(np.mean([r["macro_f1"] for r in runs])), 4),
        })
        lv = levels[-1]
        print(f"{fraction:>5.0%}  {lv['sigma_px']:6.2f} px  " + "  ".join(f"{n} {lv['f1'][n]:.3f}" for n in LABELS)
              + f"  | 3-behavior {lv['mean_f1_excluding_other']:.3f}", flush=True)

    out = {"dataset": "CalMS21 Task 1 test", "n_recordings": len(recs), "n_frames": len(y),
           "noise": "independent Gaussian on x and y of every keypoint and frame",
           "typical_movement_px_per_frame": round(movement, 3), "median_body_length_px": round(body, 1),
           "seeds": SEEDS, "smoothing_window": meta["smoothing_window"], "levels": levels,
           "versions": {"scikit-learn": sklearn.__version__, "numpy": np.__version__}}
    (HERE / "noise_robustness.json").write_text(json.dumps(out, indent=1) + "\n")
    run_chart(levels, HERE / "figures" / "noise_robustness.svg")


if __name__ == "__main__":
    main()
