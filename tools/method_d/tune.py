"""Tune Method D on the two dev videos only, against MARS keypoints.

    python tools/method_d/tune.py <main project folder> <cache folder outside the repo>
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

import method_d as md

DEV = ("1622370886", "1624285452")
# Frozen Method B values, copied from docs/tracking_spike2_gates.md
B = {"arena": [0, 0, 1024, 756], "dark_threshold": 90, "bright_threshold": 220, "kernel": 3, "smooth": 5,
     "crop_side": 448, "max_jump": 80, "area_range": [2207, 61965], "carry_cap": 15}
START = {"shape_kernel": 11, "bend": 0.0, "length_window": 1, "per_mouse": False, "output_smooth": 1,
         "motion_lag": 5, "motion_weight": 1.0, "speed_ref": 3.0, "taper_weight": 0.3, "flip_cost": 8.0}
ROUNDS = [
    ("start", {}),
    ("shape kernel 19", {"shape_kernel": 19}),
    ("shape kernel 3 (keeps tail)", {"shape_kernel": 3}),
    ("bent centre line", {"bend": 1.0}),
    ("median body length, 31 frames", {"length_window": 31}),
    ("separate fractions per mouse", {"per_mouse": True}),
    ("stronger taper", {"taper_weight": 1.0}),
    ("higher flip cost", {"flip_cost": 30.0}),
    ("lower flip cost", {"flip_cost": 3.0}),
    ("longer motion lag", {"motion_lag": 15}),
    ("smooth output 5", {"output_smooth": 5}),
    ("smooth output 9", {"output_smooth": 9}),
]


def fit_fractions(data, p):
    """Median body-frame position of each MARS keypoint, using Method D's own head choice."""
    pooled = [[], []]
    for shapes, present, ref in data:
        for m in range(2):
            f, good = md.aligned(shapes[:, m], present[:, m], p)
            frac, lat = md.body_coords(f, good, md.head_signs(f, good, p), ref[:, m], p)
            pooled[m].append(np.stack([frac[good], lat[good]], axis=-1))
    per = [np.concatenate(v) for v in pooled]
    groups = per if p["per_mouse"] else [np.concatenate(per)] * 2
    medians = [np.median(g, axis=0) for g in groups]
    return [m[:, 0].round(4).tolist() for m in medians], [m[:, 1].round(4).tolist() for m in medians]


def score(data, p):
    e = np.concatenate([md.errors(md.keypoints(s, pr, p), ref, pr).ravel() for s, pr, ref in data])
    return float(np.median(e)), float(np.percentile(e, 90))


def main():
    root, cache = Path(sys.argv[1]), Path(sys.argv[2])
    cache.mkdir(parents=True, exist_ok=True)
    start = time.time()
    data = []
    with np.load(root / "behavior_groups/data/version_b_test/mars.npz") as z:
        for v in DEV:
            file = cache / f"{v}.npz"
            if not file.exists():
                shapes, present = md.extract(root / "frontend/public/video-demo" / f"{v}.mp4", B)
                np.savez(file, shapes=shapes, present=present)
            c = np.load(file)
            ref = z[f"kp_{v}"].astype(np.float64)
            assert len(ref) == len(c["shapes"]), "frame count differs"
            data.append((c["shapes"], c["present"], ref))
            print(v, "extracted; both present", round(float(c["present"].all(1).mean()), 4),
                  f"[{time.time() - start:.0f} s]", flush=True)
    best, best_score, log = None, None, []
    for number, (name, change) in enumerate(ROUNDS, 1):
        if time.time() - start > 18 * 60:
            print("time limit")
            break
        p = {**(best or START), **change}
        p["frac"], p["lateral"] = fit_fractions(data, p)
        median, p90 = score(data, p)
        # keep a change only if the sum of both errors, each relative to its bar, goes down
        value = median / 15 + p90 / 40
        keep = best_score is None or value < best_score
        if keep:
            best, best_score, best_err = p, value, (median, p90)
        log.append({"round": number, "change": name, "median": round(median, 2), "p90": round(p90, 2), "kept": keep})
        print(f"round {number:2d} {name:32s} median {median:6.2f} p90 {p90:7.2f} {'kept' if keep else ''}"
              f" [{time.time() - start:.0f} s]", flush=True)
        if best_err[0] <= 12 and best_err[1] <= 35:
            break
    out = {"method_b": B, "method_d": best,
           "dev": {"median": round(best_err[0], 2), "p90": round(best_err[1], 2), "rounds": log,
                   "seconds": round(time.time() - start)}}
    (Path(__file__).resolve().parent / "params.json").write_text(json.dumps(out, indent=1) + "\n")
    print("best", best_err)


if __name__ == "__main__":
    main()
