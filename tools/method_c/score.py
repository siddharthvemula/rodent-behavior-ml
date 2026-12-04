"""Score Method C against every bar in docs/tracking_spike3_gates.md. Runs once.

    python tools/method_c/score.py <main project folder> <folder with preds_test.npz and model_c.pt>

Test video: predictions come from preds_test.npz. The two training videos (bars 3 and 4 need every frame,
which would not fit in the uploaded dataset) are run here on the Mac with the same saved model and crop code.
Scoring reuses Method D's functions.
"""
import json
import sys
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "method_d")]
import build_data  # noqa: E402
import method_d as md  # noqa: E402
import train  # noqa: E402
from run_test import attack, f1  # noqa: E402  (applies the 0.773765446567018 scale factor)


def assemble(pred, frame, mouse, origin, present, side, n_frames):
    """Crop-unit predictions -> keypoints (T,2,7,2) in raw px and presence (T,2)."""
    assert len(pred) == 2 * n_frames, "frame count differs"
    kp = np.zeros((n_frames, 2, 7, 2))
    there = np.zeros((n_frames, 2), bool)
    kp[frame, mouse] = origin[:, None] + pred * float(side)
    there[frame, mouse] = present
    for m in range(2):
        kp[:, m] = md._fill(kp[:, m], there[:, m])  # as in Method D
    return np.clip(kp, 0, [1023, 767]).astype(np.float32), there


def run_video(root, v, model, device):
    rows = [(i, m, image, origin, present) for i, row in build_data.video_crops(build_data.video_file(root, v))
            for m, (image, origin, present) in enumerate(row)]
    frame, mouse, crops, origin, present = (np.array(x) for x in zip(*rows))
    return train.predict(model, crops, device), frame, mouse, origin, present, build_data.SIDE


def main():
    root, folder = Path(sys.argv[1]), Path(sys.argv[2]).expanduser()
    result_file = folder / "score_result.json"
    if result_file.exists():
        raise SystemExit("the test has already been scored: " + str(result_file))
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    model = train.build_model(pretrained=False)
    model.load_state_dict(torch.load(folder / "model_c.pt", map_location="cpu", weights_only=True))
    model.to(device)
    saved = np.load(folder / "preds_test.npz")
    test = build_data.TEST_VIDEO
    res = {}
    with np.load(root / "behavior_groups/data/version_b_test/mars.npz") as z:
        for v in (*build_data.TRAIN_VIDEOS, test):
            ref = z[f"kp_{v}"]
            parts = ([saved[k] for k in ("pred", "frame", "mouse", "origin", "present", "side")] if v == test
                     else run_video(root, v, model, device))
            kp, there = assemble(*parts, len(ref))
            both = there.all(1)
            pred, mars = attack(kp) & both, attack(ref)
            res[v] = {"present": float(both.mean()), "rate": float(pred.mean()), "rate_mars": float(mars.mean())}
            if v == test:
                e = md.errors(kp, ref, there)
                truth = z[f"human_{v}"].astype(bool)
                res[v].update(median=float(np.median(e)), p90=float(np.percentile(e, 90)), f1=f1(pred, truth),
                              f1_mars=f1(mars, truth), attack_frames=int(truth.sum()))
    t = res[test]
    rows = [("1 median error, " + test, "<= 15 px", f"{t['median']:.1f} px", t["median"] <= 15),
            ("1 p90 error, " + test, "<= 40 px", f"{t['p90']:.1f} px", t["p90"] <= 40),
            (f"2 attack F1 ({t['attack_frames']} frames)", ">= 0.40", f"{t['f1']:.3f} (MARS {t['f1_mars']:.3f})",
             t["f1"] >= 0.40)]
    for v in build_data.TRAIN_VIDEOS:
        r = res[v]
        rows.append((f"3 false attack, {v} *", "<= MARS + 10 points", f"{r['rate']:.1%} (MARS {r['rate_mars']:.1%})",
                     r["rate"] - r["rate_mars"] <= 0.10))
    for v, r in res.items():
        rows.append((f"4 both present, {v}", ">= 90%", f"{r['present']:.1%}", r["present"] >= 0.90))
    print(f"{'bar':34s} {'need':20s} {'result':26s} verdict")
    for name, need, got, ok in rows:
        print(f"{name:34s} {need:20s} {got:26s} {'PASS' if ok else 'FAIL'}")
    print("OVERALL:", "PASS" if all(r[3] for r in rows) else "FAIL")
    print("* Optimistic for Method C: these are its training videos, so this is not evidence of generalization.")
    result_file.write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
