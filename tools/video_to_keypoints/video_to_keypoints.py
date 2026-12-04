"""EXPERIMENTAL: raw top-view video -> keypoints JSON for the Your video tab.

    ~/rodent_c_venv/bin/python tools/video_to_keypoints/video_to_keypoints.py VIDEO OUT.json [--weights PATH]

Brightness tracking (Method B) -> 448 px crops -> Method C network -> raw video pixels. Mouse 0 is the
resident (dark), mouse 1 the intruder (bright).

Coordinates are written in 1024x768 video pixels by default, because the Your video tab applies the
0.773765446567018 factor itself (checkbox on) and draws the dots in video pixels. Use --scaled to write
coordinates already multiplied by that factor, for sending straight to /api/predict.
"""
import argparse
import functools
import json
import multiprocessing
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import torch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "backend")]
import crops  # noqa: E402
import limits  # noqa: E402
import model as network  # noqa: E402
from mapping import assemble  # noqa: E402
from method_b import HEIGHT, WIDTH  # noqa: E402
from validation import UploadRejected, validate_recording  # noqa: E402  (the app's own checks)

SCALE = 0.773765446567018  # 1024x768 pixels -> the classifier's 1024x570 frame
SIZE_TOLERANCE = 0.02      # "about 1024x768"
MIN_SECONDS = 3.0
MIN_BOTH_FOUND = 0.90
PARTS = ["nose", "ear_left", "ear_right", "neck", "hip_left", "hip_right", "tail_base"]
DEFAULT_WEIGHTS = Path("~/rodent_c_data/model_c.pt")


class Rejected(Exception):
    pass


def probe(path):
    """(width, height, fps, seconds or None) as ffmpeg reports them."""
    text = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-i", str(path)],
                          capture_output=True, text=True).stderr
    line = next((l for l in text.splitlines() if "Video:" in l), "")
    size = re.search(r", (\d{2,5})x(\d{2,5})", line)
    fps = re.search(r"([\d.]+) fps", line)
    if not size or not fps:
        raise Rejected(f"Could not read a video stream from {path}.")
    return int(size[1]), int(size[2]), float(fps[1]), limits.duration_seconds(text)


def check_size(width, height):
    if abs(width - WIDTH) > WIDTH * SIZE_TOLERANCE or abs(height - HEIGHT) > HEIGHT * SIZE_TOLERANCE:
        raise Rejected(f"This video is {width}x{height}. Only the lab's top-view {WIDTH}x{HEIGHT} setup is supported.")


def resized(path, folder):
    """A lossless 1024x768 copy of a video whose size is only slightly different."""
    out = Path(folder) / "resized.mkv"
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-i", str(path), "-an",
                    "-vf", f"scale={WIDTH}:{HEIGHT}", "-c:v", "ffv1", str(out)], check=True)
    return out


def limit_workers(count):
    """VIDEO_TO_KEYPOINTS_WORKERS: cap the worker processes and torch threads (unset means the usual defaults)."""
    if count:
        n = max(1, int(count))
        torch.set_num_threads(n)
        crops.Pool = functools.partial(multiprocessing.Pool, n)


def load_model(weights):
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    net = network.build_model(pretrained=False)
    net.load_state_dict(torch.load(weights, map_location="cpu", weights_only=True))
    return net.to(device), device


def keypoints_from_video(path, net, device, max_frames=None, frame_limit=None, over_limit=""):
    """(keypoints (T,2,7,2) in 1024x768 px, found (T,2) bool)."""
    rows = []
    for i, row in crops.video_crops(path):
        if max_frames is not None and i >= max_frames:
            break
        if frame_limit is not None and i >= frame_limit:  # the header can understate the length
            raise Rejected(over_limit)
        rows += [(i, m, image, origin, present) for m, (image, origin, present) in enumerate(row)]
    if not rows:
        raise Rejected("No frames could be decoded.")
    frame, mouse, images, origin, present = (np.array(x) for x in zip(*rows))
    pred = network.predict(net, images, device)
    return assemble(pred, frame, mouse, origin, present, crops.SIDE, len(rows) // 2)


def to_json(kp, fps):
    return {"frame_rate": fps, "frames": [
        {"mice": [{name: [round(float(x), 2), round(float(y), 2)] for name, (x, y) in zip(PARTS, mouse)}
                  for mouse in frame]} for frame in kp]}


def convert(video, out, weights, scaled=False, max_frames=None, stats=None, max_seconds=None):
    width, height, fps, reported = probe(video)
    check_size(width, height)
    frame_limit, over_limit = None, ""
    if max_seconds is not None:
        frame_limit, over_limit = limits.max_frames_allowed(fps, max_seconds), limits.too_long(max_seconds)
        if reported is not None and reported > max_seconds + 1 / fps + 0.005:  # before any heavy work
            raise Rejected(over_limit)
    net, device = load_model(weights)
    start = time.perf_counter()
    with tempfile.TemporaryDirectory() as folder:
        source = video if (width, height) == (WIDTH, HEIGHT) else resized(video, folder)
        kp, found = keypoints_from_video(source, net, device, max_frames, frame_limit, over_limit)
    seconds = len(kp) / fps
    if seconds < MIN_SECONDS:
        raise Rejected(f"The video is only {seconds:.1f} s long. At least {MIN_SECONDS:g} s is needed.")
    both = float(found.all(axis=1).mean())
    if stats is not None:
        resident, intruder = (float(x) for x in found.mean(axis=0))
        Path(stats).write_text(json.dumps({"frames": len(kp), "fps": fps, "both_found": both,
                                           "resident_found": resident, "intruder_found": intruder}))
    if both < MIN_BOTH_FOUND:
        raise Rejected(f"Both mice (one dark, one bright) were found in only {both:.1%} of frames; "
                       f"at least {MIN_BOTH_FOUND:.0%} is needed. Check the lighting and camera setup.")
    # What the classifier sees is always the scaled version, so that is what the app's check runs on.
    body = json.dumps(to_json(kp * SCALE, fps), separators=(",", ":")).encode()
    checked = validate_recording(body, "file")
    if not scaled:
        body = json.dumps(to_json(kp, fps), separators=(",", ":")).encode()
        validate_recording(body, "file")
    Path(out).write_bytes(body)
    elapsed = time.perf_counter() - start
    print(f"wrote {out}: {len(kp)} frames at {fps:g} fps, {len(body)} bytes, both mice found {both:.1%}")
    print(f"validate_recording: accepted ({checked.duration:.1f} s); warnings: {checked.warnings or 'none'}")
    print(f"timing on {device}: {elapsed:.1f} s, {elapsed / seconds * 60:.1f} s per minute of video")
    if len(body) > 4 * 1024 * 1024:
        print("NOTE: over the app's 4 MB upload limit; use a shorter clip.")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("video", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--weights", type=Path, default=DEFAULT_WEIGHTS)
    ap.add_argument("--scaled", action="store_true", help="write coordinates already scaled by 0.773765446567018")
    ap.add_argument("--max-frames", type=int, help="only process the first N frames")
    ap.add_argument("--stats", type=Path, help="also write presence statistics to this JSON file")
    ap.add_argument("--max-seconds", type=float, help="reject (never trim) videos longer than this")
    args = ap.parse_args(argv)
    limit_workers(os.environ.get("VIDEO_TO_KEYPOINTS_WORKERS"))
    try:
        convert(args.video.expanduser(), args.output.expanduser(), args.weights.expanduser(), args.scaled, args.max_frames, args.stats, args.max_seconds)
    except (Rejected, UploadRejected) as exc:
        raise SystemExit(f"REJECTED: {exc}")


if __name__ == "__main__":
    main()
