"""The spike 4 verdict for one candidate, including the checks score_keypoints.py does not make.

    ~/rodent_c_venv/bin/python tools/spike4_verdict.py <main project folder> <663682885.npz> <side folder>
        --trained <id> [<id> ...]      (or: --trained none)

<side folder>: every kp_*.npz in it is a side file, so it must hold exactly the 8 required ones.
--trained: the recordings the candidate's author declares having trained or tuned on. It fixes which 8
recordings are required (docs/tracking_spike4_gates.md, side-set amendment).
MARS references for the side recordings come from ~/rodent_spike6/ref (tools/spike6/prepare_refs.py).
No metric is defined here: bars 1 to 4 come from running score_keypoints.py unchanged, and the added
bar is the attack-frame presence bar. The misalignment warning never changes the verdict.
"""
import argparse
import ast
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "spike6"))
from common import ATTACK_IDS, NO_ATTACK_IDS, TRIAL_IDS, WORK  # noqa: E402

TEST = "663682885"
ORDER = (*NO_ATTACK_IDS, *sorted(ATTACK_IDS, key=int))  # first 8 are the side set, the rest replace in order
SIDE_COUNT = 8
OFFSETS = range(-5, 6)


def reserved_id():
    """The reserved recording: the demo video that is neither a training nor the test video. Never printed."""
    text = (HERE.parent / "behavior_groups/export_video_demo.py").read_text()
    demo = ast.literal_eval(re.search(r"^VIDEO_IDS = (\(.*\))", text, re.M)[1])
    rest = set(demo) - {TEST, *TRIAL_IDS}
    if len(rest) != 1:
        raise SystemExit("NO VERDICT: could not identify the reserved recording")
    return rest.pop()


def load_kp(path, n_frames):
    with np.load(path) as z:
        if "kp" not in z.files:
            return None, "no array named kp"
        kp = z["kp"].astype(np.float64)
    if kp.shape != (n_frames, 2, 7, 2):
        return None, f"shape {kp.shape}, expected {(n_frames, 2, 7, 2)}"
    return kp, None


def alignment(kp, ref):
    """(median error at offset 0, best offset, median error there) on the frames where MARS moves fastest."""
    centre = ref.mean(2)
    speed = np.zeros(len(ref))
    speed[5:-5] = np.linalg.norm(centre[10:] - centre[:-10], axis=-1).max(1)
    frames = np.flatnonzero(speed >= np.percentile(speed[5:-5], 90))
    frames = frames[(frames >= 5) & (frames < len(ref) - 5)]
    errors = {}
    for off in OFFSETS:
        e = np.linalg.norm(kp[frames] - ref[frames + off], axis=-1)
        e = e[np.isfinite(e)]
        errors[off] = float(np.median(e)) if len(e) else float("inf")
    best = min(errors, key=errors.get)
    return errors[0], best, errors[best]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("root", type=Path)
    ap.add_argument("test", type=Path)
    ap.add_argument("side_folder", type=Path)
    ap.add_argument("--trained", nargs="+", required=True)
    args = ap.parse_args()
    reserved = reserved_id()
    trained = set() if args.trained == ["none"] else set(args.trained)
    sides = sorted(args.side_folder.glob("kp_*.npz"))

    # checks that must hold before anything is measured
    if reserved in trained or any(reserved in p.name for p in (args.test, *args.side_folder.iterdir())):
        raise SystemExit("NO VERDICT: the reserved recording appears in the files or the training list.")
    problems = []
    if TEST in trained:
        problems.append(f"the training list includes the test recording {TEST}")
    if not all(t.isdigit() for t in trained):
        problems.append("--trained takes recording IDs, or the single word none")
    required = [v for v in ORDER if v not in trained][:SIDE_COUNT]
    given = [p.stem.removeprefix("kp_") for p in sides]
    if len(sides) != SIDE_COUNT:
        problems.append(f"{len(sides)} side files, exactly {SIDE_COUNT} needed")
    if len(required) < SIDE_COUNT:
        problems.append(f"only {len(required)} unused recordings remain for the side set")
    if set(given) != set(required):
        problems.append(f"side set differs from the rule. Missing: {sorted(set(required) - set(given), key=int)}; "
                        f"not allowed: {sorted(set(given) - set(required))}")
    with np.load(args.root / "behavior_groups/data/version_b_test/mars.npz") as z:
        refs = {TEST: z[f"kp_{TEST}"]}
        human = z[f"human_{TEST}"].astype(bool)
    side_refs = {}
    for v in required:
        with np.load(WORK / "ref" / f"{v}.npz") as r:
            refs[v] = r["kp"]
            side_refs[f"kp_{v}"], side_refs[f"human_{v}"] = r["kp"], r["human"]
    candidates = {}
    for v, path in [(TEST, args.test)] + [(p.stem.removeprefix("kp_"), p) for p in sides]:
        if v in refs:
            kp, error = load_kp(path, len(refs[v]))
            if error:
                problems.append(f"{path.name}: {error}")
            else:
                candidates[v] = kp
    if problems:
        raise SystemExit("NO VERDICT:\n  " + "\n  ".join(problems))

    print(f"Side set ({SIDE_COUNT}): {' '.join(required)}")
    print(f"Declared training recordings: {' '.join(sorted(trained)) or 'none'}\n")
    with tempfile.TemporaryDirectory() as folder:
        side_mars = Path(folder) / "side_mars.npz"
        np.savez(side_mars, **side_refs)
        run = subprocess.run([sys.executable, str(HERE / "score_keypoints.py"), str(args.root), str(args.test),
                              *map(str, sides), "--side-mars", str(side_mars)], capture_output=True, text=True)
    verdicts = [l for l in run.stdout.splitlines() if l.startswith("OVERALL:")]
    if run.returncode != 0 or len(verdicts) != 1:
        raise SystemExit(f"NO VERDICT: score_keypoints.py failed.\n{run.stdout}{run.stderr}")
    print(run.stdout.replace("OVERALL:", "score_keypoints.py only (not the verdict):"))
    scorer_pass = verdicts[0] == "OVERALL: PASS"

    both = np.isfinite(candidates[TEST]).all((1, 2, 3))
    share = float(both[human].mean())
    presence_pass = share >= 0.90
    print(f"attack-frame presence, {TEST}: need >= 90%, got {share:.1%} ({int(both[human].sum())} of "
          f"{int(human.sum())}) {'PASS' if presence_pass else 'FAIL'}\n")

    print("alignment (median error on the fastest-moving 10% of frames; warning only)")
    for v, kp in candidates.items():
        zero, best, error = alignment(kp, refs[v])
        flag = best != 0 and error <= 0.8 * zero and zero - error >= 2
        print(f"  {v:>10}: offset 0 {zero:6.1f} px, best offset {best:+d} {error:6.1f} px"
              + ("   WARNING: probably misaligned" if flag else ""))

    print(f"\nFINAL OVERALL: {'PASS' if scorer_pass and presence_pass else 'FAIL'}")


if __name__ == "__main__":
    main()
