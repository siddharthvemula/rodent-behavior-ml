"""Export MARS keypoints from mars.npz as SLEAP-layout CSVs for fold 1 of the tracker spike.

    python scripts/export_fold1_labels.py path/to/mars.npz

Reads only the kp_<video_id> arrays of mars.npz (never the human labels). Writes text files into
spike_export/ (which ignores itself in git). No video or frame is read or written.

  spike_export/labels_<video_id>.csv  every frame, one row per mouse:
      track, frame_idx, instance.score, <node>.x, <node>.y  (the sleap-io "sleap" CSV layout)
  spike_export/frames_to_label.csv    video_id, frame_idx for the three training videos

frame_idx is the 0-based frame of the TRIMMED video (frontend/public/video-demo/<id>.mp4).
Coordinates are 1024x768 video pixels. The labels are MARS output, not human ground truth.
Data: DANDI 000564, CC BY-NC-SA 4.0; so are these outputs.
"""
import csv
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "spike_export"
HELD_OUT = "1575593225"
TRAIN = ("1624285452", "663682885", "1622370886")
NODES = ("nose", "ear_left", "ear_right", "neck", "hip_left", "hip_right", "tail_base")
TRACKS = ("resident", "intruder")  # array index 0 (black mouse), 1 (white mouse)
PER_VIDEO = 500


def sample_frames(kp: np.ndarray) -> np.ndarray:
    """PER_VIDEO frames evenly spaced over the frames that have every keypoint."""
    valid = np.flatnonzero(np.isfinite(kp).all(axis=(1, 2, 3)))
    if len(valid) < PER_VIDEO:
        raise ValueError(f"only {len(valid)} complete frames, need {PER_VIDEO}")
    return valid[np.round(np.linspace(0, len(valid) - 1, PER_VIDEO)).astype(int)]


def write_labels(path: Path, kp: np.ndarray) -> None:
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["track", "frame_idx", "instance.score"] + [f"{n}.{c}" for n in NODES for c in "xy"])
        for i, frame in enumerate(kp):
            for track, mouse in zip(TRACKS, frame):
                w.writerow([track, i, 1] + [f"{v:.2f}" if np.isfinite(v) else "" for v in mouse.ravel()])


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: python scripts/export_fold1_labels.py path/to/mars.npz")
    OUT.mkdir(exist_ok=True)
    (OUT / ".gitignore").write_text("*\n")
    picked = []
    with np.load(sys.argv[1], allow_pickle=False) as z:
        for video_id in (HELD_OUT,) + TRAIN:
            kp = z[f"kp_{video_id}"]
            if kp.ndim != 4 or kp.shape[1:] != (2, 7, 2):
                raise ValueError(f"{video_id}: unexpected shape {kp.shape}")
            path = OUT / f"labels_{video_id}.csv"
            write_labels(path, kp)
            missing = int((~np.isfinite(kp).all(axis=(1, 2, 3))).sum())
            role = "held out" if video_id == HELD_OUT else "training"
            print(f"{video_id} ({role}): {len(kp)} frames, {missing} with missing keypoints, "
                  f"{path.name} {path.stat().st_size / 1e6:.1f} MB")
            if video_id in TRAIN:
                frames = sample_frames(kp)
                picked += [(video_id, int(i)) for i in frames]
                print(f"  sampled {len(frames)} frames, first {frames[0]}, last {frames[-1]}")
    with open(OUT / "frames_to_label.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["video_id", "frame_idx"])
        w.writerows(picked)
    print(f"total frames to label: {len(picked)}")


if __name__ == "__main__":
    main()
