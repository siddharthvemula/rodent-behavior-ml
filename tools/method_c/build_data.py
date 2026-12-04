"""Method C dataset: 448 px crops around each mouse (Method B tracking), resized to 128x128 grayscale.

    python tools/method_c/build_data.py <main project folder> <output folder outside the repo>

train.npz / val.npz: every 3rd frame of the two training videos where the mouse's blob was found; the last
10 percent of each video is validation. test_crops.npz: every frame of the test video, crops only, no keypoints.
Mouse 0 = resident. A lost mouse gets a black crop and present=False.
"""
import json
import sys
import zipfile
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "method_b"))
from method_b import HEIGHT, WIDTH, Tracker, blurred_arena, largest_blob, read_gray  # noqa: E402

TRAIN_VIDEOS, TEST_VIDEO = ("1622370886", "1624285452"), "663682885"
SIDE, OUT, STEP, VAL_FRACTION = 448, 128, 3, 0.10
# frozen Method B values (copied from docs/tracking_spike2_gates.md in Method D's params file)
B = json.loads((HERE.parent / "method_d" / "params.json").read_text())["method_b"]


def _blobs(gray):
    image = blurred_arena(gray, B["arena"])
    return [largest_blob(image, m, B[key], B["kernel"], B["arena"])
            for m, key in enumerate(("dark_threshold", "bright_threshold"))]


def crop(gray, center):
    """(128x128 uint8, origin of the 448 px window in raw px, black outside the frame)."""
    canvas = np.zeros((SIDE, SIDE), np.uint8)
    x0, y0 = np.round(center - SIDE / 2).astype(int)
    xa, ya = max(x0, 0), max(y0, 0)
    xb, yb = min(x0 + SIDE, WIDTH), min(y0 + SIDE, HEIGHT)
    canvas[ya - y0:yb - y0, xa - x0:xb - x0] = gray[ya:yb, xa:xb]
    return np.asarray(Image.fromarray(canvas).resize((OUT, OUT), Image.BILINEAR)), (x0, y0)


def video_crops(path, step=1):
    """Yield (frame, [(crop, origin, present) for resident, intruder]) for every `step`th frame.
    The tracker sees every frame."""
    trackers = [Tracker(B["area_range"], B["max_jump"], B["carry_cap"], B["smooth"]) for _ in range(2)]
    batch, start = [], 0
    with Pool() as pool:
        def flush():
            for offset, (gray, blobs) in enumerate(zip(batch, pool.map(_blobs, batch, chunksize=8))):
                states = [trackers[m].update(blobs[m]) for m in range(2)]
                i = start + offset
                if i % step == 0:
                    row = []
                    for center, present in states:
                        image, origin = ((np.zeros((OUT, OUT), np.uint8), (0, 0)) if center is None
                                         else crop(gray, center))
                        row.append((image, origin, present))
                    yield i, row
        for _, gray in read_gray(path):
            batch.append(gray)
            if len(batch) == 256:
                yield from flush()
                start += len(batch)
                batch.clear()
        yield from flush()


def save_npz(path, **arrays):
    """A normal .npz, but LZMA-compressed so the upload stays under 600 MB. np.load reads it."""
    with zipfile.ZipFile(path, "w", zipfile.ZIP_LZMA) as archive:
        for name, value in arrays.items():
            with archive.open(name + ".npy", "w", force_zip64=True) as handle:
                np.lib.format.write_array(handle, np.asanyarray(value))


def video_file(root, v):
    return Path(root) / "frontend/public/video-demo" / f"{v}.mp4"


def main():
    root, out = Path(sys.argv[1]), Path(sys.argv[2]).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    sets = {name: {k: [] for k in ("crops", "kp", "video", "frame", "mouse", "origin")} for name in ("train", "val")}
    with np.load(root / "behavior_groups/data/version_b_test/mars.npz") as z:
        for v in TRAIN_VIDEOS:
            kp = z[f"kp_{v}"]
            cut = int(len(kp) * (1 - VAL_FRACTION))
            for i, row in video_crops(video_file(root, v), STEP):
                for m, (image, origin, present) in enumerate(row):
                    if present:
                        s = sets["train" if i < cut else "val"]
                        for key, value in (("crops", image), ("kp", (kp[i, m] - origin) / SIDE), ("video", int(v)),
                                           ("frame", i), ("mouse", m), ("origin", origin)):
                            s[key].append(value)
            assert i >= len(kp) - STEP, "frame count differs"
            print(v, "done", flush=True)
    for name, s in sets.items():
        save_npz(out / f"{name}.npz", crops=np.stack(s["crops"]), kp=np.stack(s["kp"]).astype(np.float32),
                            video=np.array(s["video"]), frame=np.array(s["frame"], np.int32),
                            mouse=np.array(s["mouse"], np.int8), origin=np.array(s["origin"], np.int32),
                            side=SIDE)
        print(name, len(s["frame"]), "crops")
    t = {k: [] for k in ("crops", "frame", "mouse", "origin", "present")}
    for i, row in video_crops(video_file(root, TEST_VIDEO)):
        for m, (image, origin, present) in enumerate(row):
            for key, value in (("crops", image), ("frame", i), ("mouse", m), ("origin", origin), ("present", present)):
                t[key].append(value)
    save_npz(out / "test_crops.npz", crops=np.stack(t["crops"]), frame=np.array(t["frame"], np.int32),
                        mouse=np.array(t["mouse"], np.int8), origin=np.array(t["origin"], np.int32),
                        present=np.array(t["present"]), side=SIDE)
    print("test", len(t["frame"]), "crops")
    total = 0
    for name in ("train", "val", "test_crops"):
        size = (out / f"{name}.npz").stat().st_size
        total += size
        print(f"{name}.npz {size / 1e6:.1f} MB")
    print(f"total {total / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
