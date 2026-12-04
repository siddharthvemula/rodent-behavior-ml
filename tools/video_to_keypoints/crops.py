"""448 px crops resized to 128 px, as in training. Copied unchanged from branch video-tracking-spike (tools/method_c/build_data.py)."""
import json
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

from method_b import HEIGHT, WIDTH, Tracker, blurred_arena, largest_blob, read_gray

SIDE, OUT = 448, 128
B = json.loads((Path(__file__).resolve().parent / "params.json").read_text())["method_b"]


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
