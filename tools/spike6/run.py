"""Alignment check, then Method C keypoints, for each recording. Prints no presence figures and scores nothing.

    caffeinate -i ~/rodent_c_venv/bin/python tools/spike6/run.py trial   # training originals
    caffeinate -i ~/rodent_c_venv/bin/python tools/spike6/run.py test    # download the 15 in batches of 3
"""
import hashlib
import shutil
import sys

import numpy as np
from PIL import Image, ImageDraw

from common import MAIN, TEST_IDS, TOOL, TRIAL_IDS, WEIGHTS, WEIGHTS_SHA256, WORK

sys.path[:0] = [str(TOOL / "tools/video_to_keypoints"), str(TOOL / "backend")]
import crops  # noqa: E402
import method_b  # noqa: E402
import video_to_keypoints as tool  # noqa: E402

OFFSETS = (-300, -30, 0, 30, 300)
BATCH, MIN_FREE_GB = 3, 8


class Misaligned(SystemExit):
    pass


def window_reader(start, stop):
    """read_gray limited to original frames [start, stop), renumbered from 0. No re-encoding."""
    def read(path):
        for i, gray in method_b.read_gray(path):
            if i >= stop:
                return
            if i >= start:
                yield i - start, gray
    return read


def keypoints(path, net, device, start, stop):
    crops.read_gray = window_reader(start, stop)  # the only change to the pipeline
    try:
        return tool.keypoints_from_video(path, net, device)
    finally:
        crops.read_gray = method_b.read_gray


def brightness(gray, point):
    x, y = np.round(point).astype(int)
    x, y = min(max(x, 4), gray.shape[1] - 5), min(max(y, 4), gray.shape[0] - 5)
    return np.median(gray[y - 4:y + 5, x - 4:x + 5])


def check_alignment(v, path, kp, start, stop):
    """Gates section 5. Uses MARS points and pixels only."""
    width, height, fps = tool.probe(path)
    if (width, height) != (1024, 768) or abs(fps - 30) > 0.01:
        raise Misaligned(f"{v}: video is {width}x{height} at {fps} fps, stopping")
    # 200 frames spread over those for which every offset exists (the file ends with the pose window)
    samples = np.linspace(0, stop - start - 1 - max(OFFSETS), 200).round().astype(int)
    wanted = {int(start + i + off) for i in samples for off in OFFSETS if start + i + off >= 0}
    last = max(wanted)
    frames, count = {}, 0
    for j, gray in method_b.read_gray(path):
        count = j + 1
        if j in wanted:
            frames[j] = gray.copy()
        if j >= max(last, stop - 1):
            break
    if count < stop:
        raise Misaligned(f"{v}: only {count} frames, the pose window ends at {stop}, stopping")
    usable = [i for i in samples if all(int(start + i + off) in frames for off in OFFSETS)]
    agreement = {}
    for off in OFFSETS:
        agree = 0
        for i in usable:
            gray = frames[int(start + i + off)]
            res, intr = (np.mean([brightness(gray, kp[i, m, k]) for k in (3, 4, 5)]) for m in range(2))
            agree += res < 150 <= intr
        agreement[off] = agree / len(usable)
    tiles = []
    for i in usable[len(usable) // 8::len(usable) // 4][:4]:
        image = Image.fromarray(frames[int(start + i)]).convert("RGB")
        draw = ImageDraw.Draw(image)
        for m, colour in enumerate(((255, 0, 0), (0, 200, 255))):
            for x, y in kp[i, m]:
                draw.ellipse([x - 4, y - 4, x + 4, y + 4], fill=colour)
        draw.text((8, 8), f"{v} pose frame {i}", fill=(255, 255, 0), font_size=28)
        tiles.append(image.resize((512, 384)))
    sheet = Image.new("RGB", (1024, 768))
    for n, tile in enumerate(tiles):
        sheet.paste(tile, ((n % 2) * 512, (n // 2) * 384))
    sheet.save(WORK / "align" / f"{v}.png")
    text = " ".join(f"{off:+d}:{a:.3f}" for off, a in agreement.items())
    ok = agreement[0] >= 0.90 and all(agreement[0] > a for off, a in agreement.items() if off)
    print(f"{v}: alignment on {len(usable)} frames, agreement by offset {text} -> {'OK' if ok else 'FAIL'}", flush=True)
    with open(WORK / "align" / "agreement.txt", "a") as log:
        log.write(f"{v} frames={len(usable)} {text} {'OK' if ok else 'FAIL'}\n")
    if not ok:
        raise Misaligned(f"{v}: alignment check failed, stopping before any scoring")


def process(v, path, net, device, out):
    ref = np.load(WORK / "ref" / f"{v}.npz")
    start, stop = int(ref["start"]), int(ref["stop"])
    check_alignment(v, path, ref["kp"], start, stop)
    kp, found = keypoints(path, net, device, start, stop)
    if len(kp) != stop - start:
        raise Misaligned(f"{v}: got {len(kp)} frames, expected {stop - start}, stopping")
    np.savez_compressed(out, kp=kp, found=found, start=start, stop=stop)
    with np.load(out) as z:  # reload before anything is deleted
        assert z["kp"].shape == (stop - start, 2, 7, 2) and z["found"].shape == (stop - start, 2)
    print(f"{v}: keypoints saved, {len(kp)} frames", flush=True)


def main():
    mode = sys.argv[1]
    if hashlib.sha256(WEIGHTS.read_bytes()).hexdigest() != WEIGHTS_SHA256:
        raise SystemExit("weights differ from the pre-registered file")
    net, device = tool.load_model(WEIGHTS)
    if mode == "trial":
        for v in TRIAL_IDS:
            process(v, MAIN / "behavior_groups/data/videos" / f"{v}.mp4", net, device, WORK / f"trial_{v}.npz")
        return
    assert mode == "test"
    sys.path.insert(0, str(MAIN / "behavior_groups"))
    import download_data as dd
    assets = {p: (size, asset) for p, size, asset in dd.list_assets("InvincibleJellyfish/*")}
    named = {p.split("/")[-1]: value for p, value in assets.items()}
    todo = [v for v in TEST_IDS if not (WORK / "kp" / f"{v}.npz").exists()
            and not (WORK / "kp" / f"{v}.excluded").exists()]
    for a in range(0, len(todo), BATCH):
        batch = todo[a:a + BATCH]
        free = shutil.disk_usage(WORK).free / 1e9
        if free < MIN_FREE_GB:
            raise SystemExit(f"only {free:.1f} GB free, stopping")
        print(f"batch {batch}: {free:.1f} GB free, downloading", flush=True)
        for v in batch:
            size, asset = named[f"{v}.mp4"]
            dd.fetch(asset, size, WORK / "videos" / f"{v}.mp4")
        for v in batch:
            path = WORK / "videos" / f"{v}.mp4"
            for attempt in (1, 2):
                try:
                    process(v, path, net, device, WORK / "kp" / f"{v}.npz")
                    break
                except RuntimeError as error:
                    if not str(error).startswith("ffmpeg failed"):
                        raise
                    print(f"{v}: decode failed (attempt {attempt}): {error}", flush=True)
                    path.unlink()
                    if attempt == 1:
                        size, asset = named[f"{v}.mp4"]
                        dd.fetch(asset, size, path)
                    else:
                        (WORK / "kp" / f"{v}.excluded").write_text(str(error))
            path.unlink(missing_ok=True)
    print("all recordings processed", flush=True)


if __name__ == "__main__":
    main()
