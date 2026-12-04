"""Calibrate Method B on the Stage A videos, freeze the parameters, then run the box test once.

    python tools/method_b/calibrate.py <main project folder> <output folder outside the repo>

Parameters come from the sampled frames in the first half of each video only. The box test uses the
sampled frames in the second half. Videos are the trimmed copies, so frame i is keypoint index i.
"""
import json
import subprocess
import sys
from multiprocessing import Pool
from pathlib import Path

import imageio_ffmpeg
import numpy as np

from method_b import HEIGHT, WIDTH, blurred_arena, largest_blob, read_gray, track

VIDEOS = {"1622370886": 17127, "1624285452": 19092, "663682885": 17126}  # Stage A only: id -> T
SAMPLES, MARGIN, SMOOTH, CAP = 200, 20, 5, 15
DARK = range(40, 141, 10)
BRIGHT = range(160, 241, 10)
KERNELS = (3, 5, 7)


def sample_indices(n):
    idx = np.linspace(0, n - 1, SAMPLES).round().astype(int)
    return idx[idx < n / 2], idx[idx >= n / 2]


def video_path(root, vid):
    return Path(root) / "frontend/public/video-demo" / f"{vid}.mp4"


def inside(point, kp):
    return bool((point >= kp.min(0)).all() and (point <= kp.max(0)).all())


def grid_one(job):
    """For one video's calibration frames: every blob for every (mouse, threshold, kernel)."""
    root, vid, kp, arena = job
    wanted = set(sample_indices(len(kp))[0].tolist())
    out = {}
    for i, gray in read_gray(video_path(root, vid)):
        if i in wanted:
            image = blurred_arena(gray, arena)
            for mouse, grid in enumerate((DARK, BRIGHT)):
                for threshold in grid:
                    for kernel in KERNELS:
                        blob = largest_blob(image, mouse, threshold, kernel, arena)
                        hit = blob is not None and inside(blob[0], kp[i, mouse])
                        out.setdefault((mouse, threshold, kernel), []).append((hit, blob[1] if hit else 0))
    return out


def calibrate(root, kp):
    calib = {v: sample_indices(len(k))[0] for v, k in kp.items()}
    points = np.concatenate([kp[v][calib[v]] for v in kp])  # (n, 2, 7, 2)
    low = np.floor(points.reshape(-1, 2).min(0) - MARGIN)
    high = np.ceil(points.reshape(-1, 2).max(0) + MARGIN) + 1
    arena = [int(max(low[0], 0)), int(max(low[1], 0)), int(min(high[0], WIDTH)), int(min(high[1], HEIGHT))]

    side = np.ptp(points, axis=2).max(axis=-1)  # larger bounding box side per frame and mouse
    crop_side = int(np.ceil(1.5 * np.percentile(side, 99) / 32) * 32)

    moves = []
    for v, k in kp.items():
        centers = k.mean(axis=2)
        for i in calib[v]:
            a = max(int(i), 1)
            moves += np.linalg.norm(centers[a] - centers[a - 1], axis=-1).tolist()
    max_jump = int(np.ceil(3 * np.percentile(moves, 99) / 10) * 10)

    with Pool(len(kp)) as pool:
        results = pool.map(grid_one, [(root, v, kp[v], arena) for v in kp])
    merged = {key: sum((r[key] for r in results), []) for key in results[0]}
    hits = {key: sum(h for h, _ in value) for key, value in merged.items()}

    # One kernel for both masks. Ties: smallest kernel, then the middle of the tied thresholds.
    def best(mouse, grid, kernel):
        top = max(hits[mouse, t, kernel] for t in grid)
        tied = [t for t in grid if hits[mouse, t, kernel] == top]
        return top, tied[len(tied) // 2]

    totals = {k: best(0, DARK, k)[0] + best(1, BRIGHT, k)[0] for k in KERNELS}
    kernel = min(k for k in KERNELS if totals[k] == max(totals.values()))
    dark, bright = best(0, DARK, kernel)[1], best(1, BRIGHT, kernel)[1]
    areas = [a for key in ((0, dark, kernel), (1, bright, kernel)) for h, a in merged[key] if h]
    area_range = [int(np.floor(0.5 * np.percentile(areas, 1))), int(np.ceil(2 * np.percentile(areas, 99)))]
    n = len(merged[0, dark, kernel])
    params = {"dark_threshold": dark, "bright_threshold": bright, "kernel": kernel, "smooth": SMOOTH,
              "crop_side": crop_side, "max_jump": max_jump, "area_range": area_range, "carry_cap": CAP,
              "arena": arena}
    info = {"calibration_frames": n, "dark_hits": hits[0, dark, kernel], "bright_hits": hits[1, bright, kernel],
            "side_p99": float(np.percentile(side, 99)), "move_p99": float(np.percentile(moves, 99)),
            "area_p1": float(np.percentile(areas, 1)), "area_p99": float(np.percentile(areas, 99)),
            "kernel_totals": totals,
            "dark_hits_by_threshold": {t: hits[0, t, kernel] for t in DARK},
            "bright_hits_by_threshold": {t: hits[1, t, kernel] for t in BRIGHT}}
    return params, info


def evaluate_one(job):
    root, vid, kp, params = job
    wanted = set(sample_indices(len(kp))[1].tolist())
    rows, count = {}, 0
    for i, _, boxes, present in track(video_path(root, vid), params):
        count += 1
        if i in wanted:
            row = []
            for mouse in range(2):
                box = boxes[mouse]
                contains = box is not None and bool((kp[i, mouse] >= box[:2]).all() and (kp[i, mouse] <= box[2:]).all())
                row.append((present[mouse], present[mouse] and contains, None if box is None else box.tolist()))
            rows[i] = row
    assert count == len(kp)
    return vid, rows


def draw(frame, boxes, present, kp):
    rgb = np.repeat(frame[:, :, None], 3, axis=2).copy()
    for mouse, color in enumerate(((255, 0, 0), (0, 200, 255))):  # resident red, intruder cyan
        if boxes[mouse] is not None:
            x0, y0, x1, y1 = boxes[mouse]
            shade = color if present[mouse] else (255, 255, 0)  # yellow: carried forward
            rgb[y0:y0 + 3, x0:x1] = rgb[max(y1 - 3, 0):y1, x0:x1] = shade
            rgb[y0:y1, x0:x0 + 3] = rgb[y0:y1, max(x1 - 3, 0):x1] = shade
        for x, y in np.round(kp[mouse]).astype(int):
            rgb[max(y - 2, 0):y + 3, max(x - 2, 0):x + 3] = color
    return rgb


def overlays_one(job):
    root, vid, kp, params, out = job
    second = sample_indices(len(kp))[1]
    gap = np.linalg.norm(kp[:, 0, 3] - kp[:, 1, 3], axis=-1)  # neck to neck
    touching = np.flatnonzero((gap < 60) & (np.arange(len(kp)) >= len(kp) / 2))
    pool = touching if len(touching) >= 2 else np.argsort(gap)[:200]
    chosen = {int(pool[len(pool) // 3]): "close", int(pool[2 * len(pool) // 3]): "close"}
    apart = second[gap[second] >= 60]
    for i in (apart[len(apart) // 4], apart[3 * len(apart) // 4]):
        chosen[int(i)] = "apart"
    for i, frame, boxes, present in track(video_path(root, vid), params):
        if i in chosen:
            png = Path(out) / f"{vid}_{i:05d}_{chosen[i]}.png"
            subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo",
                            "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}", "-i", "-", "-frames:v", "1", str(png)],
                           input=draw(frame, boxes, present, kp[i]).tobytes(), check=True)
    return vid, int((gap < 60).sum())


def main():
    root, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    with np.load(Path(root) / "behavior_groups/data/version_b_test/mars.npz") as z:
        kp = {v: z[f"kp_{v}"] for v in VIDEOS}  # only the three Stage A arrays are read
    for v, expected in VIDEOS.items():
        frames = imageio_ffmpeg.count_frames_and_secs(str(video_path(root, v)))[0]
        print(f"{v}: video frames {frames}, keypoint T {len(kp[v])}, expected {expected}", flush=True)
        if not frames == len(kp[v]) == expected:
            raise SystemExit("frame count differs, stopping")

    params, info = calibrate(root, kp)
    (out / "params.json").write_text(json.dumps({"params": params, "info": info}, indent=1))
    print(json.dumps({"params": params, "info": info}), flush=True)  # frozen from here on

    with Pool(len(kp)) as pool:
        results = dict(pool.map(evaluate_one, [(root, v, kp[v], params) for v in kp]))
    table = {}
    for v, rows in results.items():
        for mouse in range(2):
            table[f"{v} {mouse}"] = [sum(r[mouse][1] for r in rows.values()), sum(r[mouse][0] for r in rows.values()), len(rows)]
    (out / "test.json").write_text(json.dumps(table, indent=1))
    for key, (ok, present, n) in table.items():
        print(f"TEST {key}: contains all 7 in {ok}/{n} = {100 * ok / n:.1f}% (blob present {present}/{n})")
    for mouse in range(2):
        ok = sum(table[f"{v} {mouse}"][0] for v in kp)
        n = sum(table[f"{v} {mouse}"][2] for v in kp)
        print(f"TEST pooled mouse {mouse}: {ok}/{n} = {100 * ok / n:.1f}%")

    with Pool(len(kp)) as pool:
        print("frames with necks under 60 px:", pool.map(overlays_one, [(root, v, kp[v], params, str(out)) for v in kp]))


if __name__ == "__main__":
    main()
