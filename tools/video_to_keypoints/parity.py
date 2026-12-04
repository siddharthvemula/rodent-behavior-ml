"""Compare an output JSON (unscaled) with the Colab predictions for the same video, in raw px.

    python tools/video_to_keypoints/parity.py OUT.json preds_test.npz
Passes if the median point difference is under 1 px and the 90th percentile under 3 px.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mapping import assemble  # noqa: E402

PARTS = ["nose", "ear_left", "ear_right", "neck", "hip_left", "hip_right", "tail_base"]


def main():
    ours = np.array([[[m[p] for p in PARTS] for m in f["mice"]] for f in json.load(open(sys.argv[1]))["frames"]])
    with np.load(sys.argv[2]) as z:
        colab, found = assemble(*[z[k] for k in ("pred", "frame", "mouse", "origin", "present", "side")],
                                len(z["pred"]) // 2)
    n = len(ours)
    diff = np.linalg.norm(ours - colab[:n], axis=-1)
    median, p90 = np.median(diff), np.percentile(diff, 90)
    ok = median < 1 and p90 < 3
    print(f"{n} frames: median {median:.4f} px, p90 {p90:.4f} px, max {diff.max():.3f} px, "
          f"found in Colab {found[:n].all(1).mean():.1%}: {'PASS' if ok else 'FAIL'}")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
