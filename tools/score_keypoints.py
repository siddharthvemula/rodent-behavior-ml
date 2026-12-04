"""Score any keypoint file against the bars in docs/tracking_spike4_gates.md (with its amendment).

    python tools/score_keypoints.py <main project folder> <kp.npz> [kp_<id>.npz ...] [--side-mars <side.npz>]

<kp.npz>: array "kp", (T, 2, 7, 2), raw 1024x768 px, test recording 663682885, mouse 0 = resident.
A missing mouse in a frame must be NaN: it is left out of the error, counted as "not attack" and counted
against the presence bar. kp_<id>.npz: the same for one side-test video. --side-mars: npz holding the
MARS kp_<id> (and human_<id> where human labels exist) of the side-test videos, like mars.npz.
Needs the packages Method C's scorer needs (torch included).
"""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent / "method_c"))
import score  # noqa: E402  (Method C scoring: assemble, attack with the scale factor, f1, errors)

TEST = score.build_data.TEST_VIDEO
NOT_SIDE = (TEST, *score.build_data.TRAIN_VIDEOS)


def load(path, n_frames):
    """Keypoints (T,2,7,2) and presence (T,2), gaps filled by Method C's assemble."""
    with np.load(path) as z:
        kp = z["kp"].astype(np.float64)
    if kp.shape != (n_frames, 2, 7, 2):
        raise SystemExit(f"{path}: expected shape {(n_frames, 2, 7, 2)}, got {kp.shape}")
    present = np.isfinite(kp).all((2, 3))
    frame, mouse = np.repeat(np.arange(n_frames), 2), np.tile([0, 1], n_frames)
    # origin 0 and side 1: the values are already raw px
    return score.assemble(kp.reshape(-1, 7, 2), frame, mouse, np.zeros((2 * n_frames, 2)),
                          present.reshape(-1), 1, n_frames)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("test", type=Path)
    ap.add_argument("side", type=Path, nargs="*")
    ap.add_argument("--side-mars", type=Path)
    args = ap.parse_args()
    if args.side and not args.side_mars:
        ap.error("side-test files need --side-mars")

    with np.load(args.root / "behavior_groups/data/version_b_test/mars.npz") as z:
        ref, truth = z[f"kp_{TEST}"], z[f"human_{TEST}"].astype(bool)
    kp, there = load(args.test, len(ref))
    both = there.all(1)
    pred, mars = score.attack(kp) & both, score.attack(ref)
    error = score.md.errors(kp, ref, there)
    median, p90 = float(np.median(error)), float(np.percentile(error, 90))
    f1 = score.f1(pred, truth)
    rows = [("1 median error", "<= 15 px", f"{median:.1f} px", median <= 15),
            ("1 p90 error", "<= 40 px", f"{p90:.1f} px", p90 <= 40),
            (f"2 attack F1 ({int(truth.sum())} frames)", ">= 0.40",
             f"{f1:.3f} (MARS {score.f1(mars, truth):.3f})", f1 >= 0.40)]

    for path in args.side:
        v = path.stem.removeprefix("kp_")
        if not path.stem.startswith("kp_") or v in NOT_SIDE:
            raise SystemExit(f"{path.name}: not an allowed side-test file name")
        with np.load(args.side_mars) as z:
            side_ref = z[f"kp_{v}"]
            side_truth = z[f"human_{v}"].astype(bool) if f"human_{v}" in z.files else None
        side_kp, side_there = load(path, len(side_ref))
        side_pred = score.attack(side_kp) & side_there.all(1)
        extra = float((side_pred & ~score.attack(side_ref)).mean())
        note = "" if side_truth is None else f", false {float(side_pred[~side_truth].mean()):.1%}"
        rows.append((f"3 extra attack, {v}", "<= 10%", f"{extra:.1%}{note}", extra <= 0.10))
    rows.append((f"4 both present, {TEST}", ">= 90%", f"{both.mean():.1%}", bool(both.mean() >= 0.90)))

    print(f"{'bar':34s} {'need':10s} {'result':28s} verdict")
    for name, need, got, ok in rows:
        print(f"{name:34s} {need:10s} {got:28s} {'PASS' if ok else 'FAIL'}")
    if not args.side:
        print(f"{'3 extra attack, side test':34s} {'<= 10%':10s} {'no side files given':28s} NOT SCORED")
    failed = not all(r[3] for r in rows)
    print("OVERALL:", "FAIL" if failed else "PASS" if args.side else "INCOMPLETE (bar 3 not scored)")
    print(f"Side-test videos scored: {len(args.side)} (the gates call for about 8). "
          "'false' = share of human non-attack frames predicted attack.")


if __name__ == "__main__":
    main()
