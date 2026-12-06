"""Per-frame model predictions for the four recordings of the video demo.

    python behavior_groups/export_video_demo.py [data_dir] [out_dir]
    -> <out_dir>/<video_id>.json   (default frontend/public/video-demo/, git-ignored)

These are PREDICTIONS of the unmodified CalMS21 model on the archive's MARS pose, computed offline.
The human annotations (.annotation.pkt) are never read for anything that is written out.

The model input is built exactly as in classifier_check.py's headline result: all coordinates times the
one committed pose-derived scale factor. The keypoints written out are NOT rescaled (video pixels).
Only "attack" has been checked against this lab's labels; the other classes are unvalidated here.

Time base: entry i of every per-frame array is frame i of the trimmed video that
prepare_video_demo.py writes, i.e. time i / fps. That is frame source_first_frame + i of the
archive's video, whose earlier frames have no pose.

Source data: DANDI 000564 (EMBER-DANDI, version 0.261015.2324), CC-BY-NC-SA-4.0; so are these outputs.
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "ml"))

from classifier_check import DEST as CHECK_JSON, predict_attack  # noqa: E402
from jellyfish_loader import GROUPS, read_frame_range, read_keypoints  # noqa: E402

VIDEO_IDS = ("1624285452", "1575593225", "663682885", "1622370886")
BODY_PARTS = ["nose", "ear_left", "ear_right", "neck", "hip_left", "hip_right", "tail_base"]  # read_keypoints order
OUT = ROOT / "frontend" / "public" / "video-demo"


def export(data_dir: Path, video_id: str, row: dict, scale: float) -> dict:
    from inference import predict_frames
    from preprocess import BEHAVIOR_LABELS

    tracking = data_dir / f"{video_id}.tracking.pkt"
    window = read_frame_range(tracking)
    kp = read_keypoints(tracking, window)
    fps = float(row["frames_per_second"])
    labels, probs = predict_frames(kp * np.float32(scale), fps)
    if len(labels) != len(kp):
        raise ValueError(f"{video_id}: {len(labels)} predictions for {len(kp)} frames")
    return {
        "video_id": video_id,
        "condition": row["mouse1_condition"],
        "video_file": f"{video_id}.mp4",
        "source": "DANDI 000564 (EMBER-DANDI 0.261015.2324), InvincibleJellyfish, CC-BY-NC-SA-4.0",
        "prediction": "CalMS21-trained model on pre-extracted MARS pose, computed offline",
        "scale_factor": scale,
        "fps": fps,
        "width": int(row["video_width_pix"]),
        "height": int(row["video_height_pix"]),
        "source_first_frame": window[0],
        "n_frames": len(kp),
        "mice": ["resident", "intruder"],
        "body_parts": BODY_PARTS,
        "behaviors": list(BEHAVIOR_LABELS),
        "labels": labels.tolist(),  # index into behaviors
        # The banner's model score is the winner's entry of `probabilities`, so the bars and the banner agree.
        "confidence": [round(float(p), 4) for p in probs[np.arange(len(labels)), labels]],
        "probabilities": np.round(probs, 4).tolist(),  # [frame][behavior], columns follow `behaviors`
        "keypoints": np.rint(kp).astype(int).tolist(),  # [frame][mouse][body part][x, y]
    }


def check_against_committed(data_dir: Path, scale: float, check: dict) -> None:
    """The same inputs must reproduce classifier_check.json's per-recording attack frame counts."""
    for video_id in VIDEO_IDS:
        tracking = data_dir / f"{video_id}.tracking.pkt"
        kp = read_keypoints(tracking, read_frame_range(tracking))
        is_attack, _ = predict_attack(kp * np.float32(scale))
        row = next(r for r in check["per_recording"] if r["video_id"] == video_id)
        if int(is_attack.sum()) != row["tp"] + row["fp"]:
            raise ValueError(f"{video_id}: {int(is_attack.sum())} attack frames, committed check has {row['tp'] + row['fp']}")


def main() -> None:
    data_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "data"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else OUT
    check = json.loads(CHECK_JSON.read_text())
    scale = check["protocol"]["scale_factor"]
    with open(data_dir / "videos.csv", newline="") as f:
        rows = {r["video_id"]: r for r in csv.DictReader(f) if r["video_id"] in VIDEO_IDS}
    check_against_committed(data_dir, scale, check)
    out.mkdir(parents=True, exist_ok=True)
    for video_id in VIDEO_IDS:
        row = rows[video_id]
        if row["split"] != "test" or row["mouse1_condition"] not in GROUPS:
            raise ValueError(f"{video_id}: split {row['split']!r}, condition {row['mouse1_condition']!r}")
        result = export(data_dir, video_id, row, scale)
        path = out / f"{video_id}.json"
        path.write_text(json.dumps(result, separators=(",", ":"), allow_nan=False))
        share = np.bincount(result["labels"], minlength=len(result["behaviors"])) / result["n_frames"]
        summary = ", ".join(f"{b} {s:.1%}" for b, s in zip(result["behaviors"], share))
        print(f"{video_id} {result['condition']:>16}: {result['n_frames']} frames, {summary} ({path.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
