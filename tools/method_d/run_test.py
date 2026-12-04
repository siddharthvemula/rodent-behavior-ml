"""Score the frozen Method D against every bar in docs/tracking_spike3_gates.md. Runs once.

    python tools/method_d/run_test.py <main project folder> <cache folder outside the repo>

--dry-run uses a dev video in place of the test video, to check the script without opening the test video.
"""
import json
import sys
from pathlib import Path

import numpy as np

import method_d as md

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from ml.inference import predict_frames  # noqa: E402

TEST, DEV = "663682885", ("1622370886", "1624285452")
SCALE = 0.773765446567018  # 1024x768 keypoints to the 1024x570 training coordinates
ATTACK = 0


def attack(kp):
    labels = predict_frames((kp * SCALE).astype(np.float32))[0]
    assert len(labels) == len(kp)
    return labels == ATTACK


def f1(pred, truth):
    tp = int((pred & truth).sum())
    return 2 * tp / max(int(pred.sum()) + int(truth.sum()), 1)


def main():
    root, cache = Path(sys.argv[1]), Path(sys.argv[2])
    dry = "--dry-run" in sys.argv
    test = DEV[0] if dry else TEST
    result_file = cache / "test_result.json"
    if not dry and result_file.exists():
        raise SystemExit("the test has already been run")
    frozen = json.loads((Path(__file__).resolve().parent / "params.json").read_text())
    res = {}
    with np.load(root / "behavior_groups/data/version_b_test/mars.npz") as z:
        for v in (*DEV, test) if not dry else DEV:
            file = cache / f"{v}.npz"
            if not file.exists():
                shapes, present = md.extract(root / "frontend/public/video-demo" / f"{v}.mp4", frozen["method_b"])
                np.savez(file, shapes=shapes, present=present)
            c = np.load(file)
            ref = z[f"kp_{v}"]
            assert len(ref) == len(c["shapes"]), "frame count differs"
            kp = md.keypoints(c["shapes"], c["present"], frozen["method_d"])
            both = c["present"].all(1)
            pred, mars = attack(kp) & both, attack(ref)
            row = {"frames": len(ref), "both_present": float(both.mean()),
                   "attack_rate_d": float(pred.mean()), "attack_rate_mars": float(mars.mean())}
            if v == test:
                e = md.errors(kp, ref, c["present"])
                truth = z[f"human_{v}"].astype(bool)
                row.update(median=float(np.median(e)), p90=float(np.percentile(e, 90)),
                           attack_frames=int(truth.sum()), f1_d=f1(pred, truth), f1_mars=f1(mars, truth),
                           predicted_attack_frames=int(pred.sum()), true_positives=int((pred & truth).sum()))
            res[v] = row
    if not dry:
        result_file.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
