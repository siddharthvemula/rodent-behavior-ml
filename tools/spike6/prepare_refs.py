"""Save MARS keypoints, human attack frames and the pose window per recording. No scoring.

    <main .venv>/bin/python tools/spike6/prepare_refs.py
"""
import sys

import numpy as np

from common import MAIN, TEST_IDS, TRIAL_IDS, WORK

sys.path.insert(0, str(MAIN / "behavior_groups"))
import jellyfish_loader as jl  # noqa: E402

data = MAIN / "behavior_groups/data"
for v in TRIAL_IDS + TEST_IDS:
    start, stop = jl.read_frame_range(data / f"{v}.tracking.pkt")
    kp = jl.read_keypoints(data / f"{v}.tracking.pkt", (start, stop))
    human = np.zeros(stop - start, bool)
    for b in jl.read_bouts(data / f"{v}.annotation.pkt"):
        if (b.agent, b.target, b.action) == ("mouse1", "mouse2", "attack"):
            human[max(b.start - start, 0):max(min(b.stop, stop) - start, 0)] = True
    np.savez(WORK / "ref" / f"{v}.npz", kp=kp, human=human, start=start, stop=stop)
    print(v, "window", start, stop, "human attack frames", int(human.sum()))
with np.load(data / "version_b_test/mars.npz") as z:
    for v in TRIAL_IDS:  # training videos only: the loader must give the reference used before
        print(v, "loader equals mars.npz:", bool(np.allclose(np.load(WORK / "ref" / f"{v}.npz")["kp"], z[f"kp_{v}"])))
