"""A 2x2 video of the deployed model's predictions under keypoint noise, on an attack and a calm moment.

    python ml/noise_demo_clip.py      # -> ml/outputs/noise_demo_clip.mp4 and .png (git-ignored)

Recording 1575593225 (stress), times on the video demo's clock, at half speed:
  Part 1, 7:57.3-8:01.2: a human-labelled attack the model gets right.
  Part 2, 1:59.0-2:03.0: not labelled attack by the human, and not predicted attack without noise.
Part 2 is there because noise can add false attack calls, which an attack-only clip cannot show. It was
picked from the human labels and noise-free predictions only, before any noisy prediction on it: among
4 s windows with no predicted attack, no human attack within 3 s, and outside the excluded stretches
(within 10 s of 8:26.9, and 7:53.5-7:57.3), the one with the largest sum of the share of frames the
human labelled sniff and the share the model calls investigation (82% and 100%).

Noise is added to each part plus PAD frames on each side, features and predictions are computed on that
span exactly as for the video demo (inference.predict_frames on coordinates times the committed scale
factor), and the result is cut to the part. Both noise-free panels are checked against the demo's stored
predictions. In the video each level uses the same seed, so the levels are one noise pattern at different sizes.
The share of predicted-attack frames is also averaged over SEEDS seeds.

Needs the demo files (behavior_groups/export_video_demo.py and prepare_video_demo.py), the raw
tracking file, and: pip install pillow imageio-ffmpeg pyarrow. Source data: DANDI 000564,
CC-BY-NC-SA-4.0; so are these outputs.
"""
import json
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "behavior_groups"))

import inference  # noqa: E402
import preprocess as P  # noqa: E402
from jellyfish_loader import read_frame_range, read_keypoints  # noqa: E402

VIDEO_ID = "1575593225"
# (caption label, [start, stop) frames of the demo video)
PARTS = [("Part 1: real attack (human-labeled)", 14320, 14437),
         ("Part 2: calm moment (human-labeled not attack)", 3571, 3691)]
PAD = 300  # 10 s each side, well beyond the feature windows plus smoothing
LEVELS = [(0, "No noise"), (1, "1x typical movement"), (2, "2x typical movement"), (5, "5x typical movement")]
SEED = 0  # the one shown in the video
SEEDS = 20  # seeds 0..SEEDS-1 for the averaged shares
SLOWDOWN = 2  # each source frame is shown twice at the source frame rate (0.5x speed)

DEMO = ROOT / "frontend" / "public" / "video-demo"
TRACKING = ROOT / "behavior_groups" / "data" / f"{VIDEO_ID}.tracking.pkt"
OUT = HERE / "outputs"

# the site's colours: VideoOverlayPlayer.tsx (mice) and index.css (behaviors)
MOUSE_COLORS = ["#22d3ee", "#e879f9"]  # resident, intruder
BEHAVIOR_COLORS = {"attack": "#ff5500", "investigation": "#1a7cff", "mount": "#00b868", "other": "#8c88a6"}
CAPTION = ("Simulated random jitter on each keypoint. Noise can also create false attack calls. "
           "Does not test tracking drift, identity swaps, or lost points.")
CREDIT = "Footage: DANDI 000564 (CC-BY-NC-SA-4.0)"

PANEL_W, PANEL_H, HEADER_H, CAPTION_H = 640, 480, 44, 92


def font(size):
    return ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", size)


def read_frames(path, width, height, start, stop):
    """RGB frames [start, stop) of the demo video, selected by frame number."""
    raw = subprocess.run(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-i", str(path),
         "-vf", f"select=between(n\\,{start}\\,{stop - 1})", "-fps_mode", "passthrough",
         "-frames:v", str(stop - start), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        check=True, capture_output=True,
    ).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, height, width, 3)
    if len(frames) != stop - start:
        raise ValueError(f"read {len(frames)} frames, expected {stop - start}")
    return frames


def panel(frame, keypoints, title, behavior, score):
    image = Image.fromarray(frame.copy())
    draw = ImageDraw.Draw(image)
    for mouse, color in zip(keypoints, MOUSE_COLORS):
        for x, y in mouse:
            draw.ellipse([x - 8, y - 8, x + 8, y + 8], fill=color, outline="#000000", width=2)
    out = Image.new("RGB", (PANEL_W, HEADER_H + PANEL_H), "#111111")
    out.paste(image.resize((PANEL_W, PANEL_H), Image.LANCZOS), (0, HEADER_H))
    draw = ImageDraw.Draw(out)
    draw.text((12, HEADER_H // 2), title, font=font(21), fill="#ffffff", anchor="lm")
    color = BEHAVIOR_COLORS[behavior]
    # as the site shows it: the score at the demo files' 2 decimals, as a whole percentage
    text = f"{behavior}  model score {round(round(float(score), 2) * 100)}%"
    width = draw.textlength(text, font=font(21))
    draw.rounded_rectangle([PANEL_W - width - 32, 6, PANEL_W - 8, HEADER_H - 6], radius=6, fill=color)
    draw.text((PANEL_W - 20, HEADER_H // 2), text, font=font(21), fill="#000000", anchor="rm")
    return out


def predict_part(kp, start, stop, sigma, seed, scale, fps):
    """(noisy keypoints, labels, score of the chosen label) for frames [start, stop)."""
    span = kp[start - PAD:stop + PAD]
    if sigma:
        span = span + np.random.default_rng(seed).normal(0.0, sigma, span.shape).astype(np.float32)
    labels, probs = inference.predict_frames(span * np.float32(scale), fps)
    cut = slice(PAD, PAD + stop - start)
    labels = labels[cut]
    return span[cut], labels, probs[cut][np.arange(stop - start), labels]


def compose(frame, i, results, part_label, width, height):
    canvas = Image.new("RGB", (width, height), "#111111")
    for p, (title, points, labels, scores) in enumerate(results):
        tile = panel(frame, points[i], title, P.BEHAVIOR_LABELS[labels[i]], scores[i])
        canvas.paste(tile, ((p % 2) * PANEL_W, (p // 2) * (HEADER_H + PANEL_H)))
    draw = ImageDraw.Draw(canvas)
    top = height - CAPTION_H
    draw.line([(PANEL_W, 0), (PANEL_W, top)], fill="#ffffff", width=2)
    draw.line([(0, HEADER_H + PANEL_H), (width, HEADER_H + PANEL_H)], fill="#ffffff", width=2)
    for y, text, size, color in ((20, part_label, 22, "#ffffff"), (50, CAPTION, 17, "#ffffff"),
                                 (76, CREDIT, 14, "#bbbbbb")):
        if draw.textlength(text, font=font(size)) > width - 16:
            raise ValueError(f"caption does not fit: {text}")
        draw.text((width // 2, top + y), text, font=font(size), fill=color, anchor="mm")
    return canvas


def main():
    demo = json.loads((DEMO / f"{VIDEO_ID}.json").read_text())
    scale, fps = demo["scale_factor"], demo["fps"]
    kp = read_keypoints(TRACKING, read_frame_range(TRACKING))
    if len(kp) != demo["n_frames"] or fps != P.FRAME_RATE:
        raise ValueError("tracking file and demo predictions do not describe the same frames")
    movement = float(np.median(np.linalg.norm(np.diff(kp, axis=0), axis=-1)))
    print(f"typical movement: {movement:.3f} video px/frame ({movement * scale:.3f} px at model scale {scale:.4f})")

    parts = []
    for part_label, start, stop in PARTS:
        print(f"{part_label}: frames [{start}, {stop})")
        results = []
        for multiple, title in LEVELS:
            sigma = multiple * movement
            points, labels, scores = predict_part(kp, start, stop, sigma, SEED, scale, fps)
            results.append((title, points, labels, scores))
            attack = [(predict_part(kp, start, stop, sigma, seed, scale, fps)[1] == 0).mean()
                      for seed in range(SEEDS if multiple else 1)]
            share = np.bincount(labels, minlength=len(P.BEHAVIOR_LABELS)) / len(labels)
            print(f"{title:>20}: sigma {sigma:6.2f} video px ({sigma * scale:5.2f} model px)  seed {SEED}: "
                  + "  ".join(f"{n} {v:.1%}" for n, v in zip(P.BEHAVIOR_LABELS, share))
                  + f"  | attack over {len(attack)} seed(s): mean {np.mean(attack):.1%}, "
                  + f"range {min(attack):.1%}-{max(attack):.1%}")

        _, _, labels, scores = results[0]
        label_diff = int((labels != np.array(demo["labels"][start:stop])).sum())
        # Files written before `probabilities` existed keep the score to 2 decimals, newer ones to 4.
        places = 4 if "probabilities" in demo else 2
        score_diff = int((np.abs(np.round(scores, places) - np.array(demo["confidence"][start:stop])) > 1e-6).sum())
        print(f"sanity check vs demo predictions: {label_diff} label and {score_diff} score mismatches "
              f"in {stop - start} frames")
        if label_diff or score_diff:
            raise SystemExit("a noise-free panel does not match the demo predictions; no video written")
        parts.append((part_label, start, stop, results))

    OUT.mkdir(exist_ok=True)
    video, preview = OUT / "noise_demo_clip.mp4", OUT / "noise_demo_clip.png"
    W, H = 2 * PANEL_W, 2 * (HEADER_H + PANEL_H) + CAPTION_H
    encoder = subprocess.Popen(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", f"{fps}", "-i", "-",
         "-c:v", "libx264", "-preset", "slow", "-crf", "24", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", str(video)],
        stdin=subprocess.PIPE,
    )
    stills = []
    for part_label, start, stop, results in parts:
        frames = read_frames(DEMO / f"{VIDEO_ID}.mp4", demo["width"], demo["height"], start, stop)
        for i, frame in enumerate(frames):
            canvas = compose(frame, i, results, part_label, W, H)
            if i == len(frames) // 2:
                stills.append(canvas)
            for _ in range(SLOWDOWN):
                encoder.stdin.write(canvas.tobytes())
    encoder.stdin.close()
    if encoder.wait():
        raise SystemExit("ffmpeg failed")
    sheet = Image.new("RGB", (W, H * len(stills) + 16 * (len(stills) - 1)), "#ffffff")
    for n, still in enumerate(stills):
        sheet.paste(still, (0, n * (H + 16)))
    sheet.save(preview)
    print(f"wrote {video} ({video.stat().st_size / 1e6:.1f} MB) and {preview}")


if __name__ == "__main__":
    main()
