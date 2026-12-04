"""Score another method's keypoints on the 15 spike 6 recordings under the five spike 6 bars.

    ~/rodent_c_venv/bin/python tools/spike6/score_other.py <folder with kp_<id>.npz>
    ~/rodent_c_venv/bin/python tools/spike6/score_other.py --windows

Each kp_<id>.npz: array "kp", (T, 2, 7, 2), raw 1024x768 px, mouse 0 = resident, points in the order
nose, ear_left, ear_right, neck, hip_left, hip_right, tail_base. A mouse with any NaN point in a frame
counts as missing in that frame.
Frame window: row i is original video frame start + i (0-based, decoding order), for i in [0, T) with
T = stop - start. --windows prints start, stop and T per recording. Only T can be checked here: a file
of the right length taken from the wrong frames is NOT detected.
All the measuring, pooling and table code is score6.py's; gap filling is score_keypoints.load's.
Sanity check (Method C's saved keypoints, not-found mice set to NaN): the printed tables equal
docs/tracking_spike6_results.md. One raw count differs: 1266015456 has one more predicted (and true
positive) attack frame, frame 9315. Detected mouse-frames are identical; only gap-filled values differ,
probably because the saved file was already clipped to the image after filling.
All 15 files are required. Nothing is written. Needs ~/rodent_spike6/ref (made by prepare_refs.py).
"""
import argparse
import sys
from pathlib import Path

import numpy as np

from common import TEST_IDS, WORK

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import score6  # noqa: E402
import score_keypoints  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path, nargs="?")
    ap.add_argument("--windows", action="store_true")
    args = ap.parse_args()
    refs = {v: dict(np.load(WORK / "ref" / f"{v}.npz")) for v in TEST_IDS}
    if args.windows:
        print("recording start stop T")
        for v, r in refs.items():
            print(v, int(r["start"]), int(r["stop"]), len(r["kp"]))
        return
    if not args.folder:
        ap.error("give the folder with kp_<id>.npz files, or --windows")
    paths = {v: args.folder / f"kp_{v}.npz" for v in TEST_IDS}
    missing = [p.name for p in paths.values() if not p.exists()]
    if missing:
        raise SystemExit(f"missing in {args.folder}: {', '.join(missing)}. Nothing is scored.")
    # load every file (and so check every shape) before measuring any
    saved = {v: dict(zip(("kp", "found"), score_keypoints.load(p, len(refs[v]["kp"])))) for v, p in paths.items()}
    measures = {v: score6.measure(refs[v], saved[v]) for v in TEST_IDS}
    text = score6.report(measures, [], "")[0]
    print(f"Keypoints scored: {args.folder.resolve()}\n")
    print(text[text.index("## Overall"):text.index("Excluded (could not")].rstrip())


if __name__ == "__main__":
    main()
